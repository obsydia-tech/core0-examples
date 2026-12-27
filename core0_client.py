import csv
import hashlib
import hmac
import http.client
import io
import json
import os
import ssl
import sys
import uuid
from urllib.parse import quote, urlsplit


class Core0Error(Exception):
    def __init__(self, status, message):
        super().__init__(f"Core0 answered {status}: {message}")
        self.status = status


class FingerprintError(Exception):
    pass


class PinnedConnection(http.client.HTTPSConnection):
    def __init__(self, host, port, fingerprint):
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        context.minimum_version = ssl.TLSVersion.TLSv1_3
        context.check_hostname = False
        context.verify_mode = ssl.CERT_NONE
        super().__init__(host, port, timeout=15, context=context)
        self.fingerprint = fingerprint

    def connect(self):
        super().connect()
        certificate = self.sock.getpeercert(binary_form=True)
        seen = hashlib.sha256(certificate).hexdigest()
        if not hmac.compare_digest(seen, self.fingerprint):
            self.close()
            raise FingerprintError(f"certificate fingerprint mismatch, the server presented {seen}")


class Core0:
    def __init__(self, url, api_key, fingerprint):
        parts = urlsplit(url)
        if parts.scheme != "https" or not parts.hostname:
            raise ValueError("CORE0_URL must look like https://192.0.2.10:8443")
        pin = fingerprint.split("=")[-1].replace(":", "").strip().lower()
        if len(pin) != 64 or any(c not in "0123456789abcdef" for c in pin):
            raise ValueError("CORE0_FINGERPRINT must be a SHA-256 fingerprint, 64 hex digits")
        self.api_key = api_key
        self.connection = PinnedConnection(parts.hostname, parts.port or 8443, pin)

    @classmethod
    def from_env(cls):
        names = ("CORE0_URL", "CORE0_API_KEY", "CORE0_FINGERPRINT")
        missing = [name for name in names if not os.environ.get(name)]
        if missing:
            sys.exit("Set these environment variables first: " + ", ".join(missing))
        try:
            return cls(*(os.environ[name] for name in names))
        except ValueError as error:
            sys.exit(str(error))

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.connection.close()

    def request(self, method, path, body=None, with_key=True, content_type="application/json"):
        headers = {"Accept": "application/json"}
        if with_key:
            headers["X-API-Key"] = self.api_key
        data = None
        if body is not None:
            data = body if isinstance(body, bytes) else json.dumps(body).encode()
            headers["Content-Type"] = content_type
        self.connection.request(method, path, body=data, headers=headers)
        response = self.connection.getresponse()
        return response.status, response.read()

    def call(self, method, path, body=None, content_type="application/json"):
        status, raw = self.request(method, path, body, content_type=content_type)
        try:
            answer = json.loads(raw) if raw else {}
        except ValueError:
            answer = {}
        if status >= 300:
            message = answer.get("error") if isinstance(answer, dict) else None
            raise Core0Error(status, message or raw[:200].decode(errors="replace").strip())
        return answer

    def store(self, record_id, field_name, value, purpose):
        body = {"record_id": record_id, "field_name": field_name, "value": value, "purpose": purpose}
        return self.call("POST", "/v1/pii", body)["token"]

    def store_batch(self, records):
        results = self.call("POST", "/v1/pii/batch", {"records": records}).get("results") or []
        by_id = {result["record_id"]: result for result in results}
        problem = None
        for record in records:
            result = by_id.get(record["record_id"], {})
            if result.get("error"):
                problem = result["error"]
                break
            if set(result.get("tokens") or {}) != set(record["fields"]):
                problem = f"no complete answer for {record['record_id']}"
                break
        if problem:
            for result in results:
                for token in (result.get("tokens") or {}).values():
                    self.erase(token)
            raise Core0Error("with an incomplete batch", problem)
        return {record_id: result["tokens"] for record_id, result in by_id.items()}

    def import_csv(self, content, personal_columns, record_id_column, purpose):
        rows = list(csv.DictReader(io.StringIO(content.decode("utf-8"), newline=""), strict=True))
        for number, row in enumerate(rows, 1):
            if None in row or None in row.values():
                raise ValueError(f"row {number} does not have the same number of columns as the header")
            if not row[record_id_column]:
                raise ValueError(f"row {number} has an empty {record_id_column}")
        ids = [row[record_id_column] for row in rows]
        if len(set(ids)) != len(ids):
            raise ValueError(f"{record_id_column} repeats, each row needs its own")

        boundary = uuid.uuid4().hex
        fields = [("pii_fields", column) for column in personal_columns]
        fields += [("record_id_column", record_id_column), ("purpose", purpose)]
        parts = [
            f'--{boundary}\r\nContent-Disposition: form-data; name="{name}"\r\n\r\n{value}\r\n'.encode()
            for name, value in fields
        ]
        parts.append(
            f'--{boundary}\r\nContent-Disposition: form-data; name="file"; filename="import.csv"\r\n'
            "Content-Type: text/csv\r\n\r\n".encode() + content + b"\r\n"
        )
        parts.append(f"--{boundary}--\r\n".encode())
        answer = self.call(
            "POST", "/v1/import/csv", b"".join(parts), f"multipart/form-data; boundary={boundary}"
        )

        results = {result["record_id"]: result for result in answer.get("results") or []}
        problem = None
        for row in rows:
            wanted = {column for column in personal_columns if row[column]}
            result = results.get(row[record_id_column], {})
            missing = wanted - set(result.get("tokens") or {})
            if result.get("error") or missing:
                problem = result.get("error") or f"no complete answer for {row[record_id_column]}"
                break
        if problem:
            for result in results.values():
                for column in personal_columns:
                    if column in (result.get("tokens") or {}):
                        self.erase(result["tokens"][column])
            raise Core0Error("with an incomplete import", problem)
        for row in rows:
            for column in personal_columns:
                if row[column]:
                    row[column] = results[row[record_id_column]]["tokens"][column]
        return rows

    def read(self, token):
        return self.call("GET", "/v1/pii/" + quote(token, safe=""))["value"]

    def erase(self, token):
        try:
            self.call("DELETE", "/v1/pii/" + quote(token, safe=""))
        except Core0Error as error:
            if error.status != 404:
                raise

    def subject(self, record_id):
        try:
            return self.call("GET", "/v1/subjects/" + quote(record_id, safe=""))["fields"] or []
        except Core0Error as error:
            if error.status == 404:
                return []
            raise
