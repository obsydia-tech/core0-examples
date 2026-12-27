# Examples

Four short programs, one per task. Set up the connection first, as the [main README](../README.md) describes.

| Task | Command | API |
| --- | --- | --- |
| Store a person, get tokens | `python3 store.py` | `POST /v1/pii` |
| Read the value behind a token | `python3 read.py TOKEN` | `GET /v1/pii/{token}` |
| Turn a CSV file into tokens | `python3 import_csv.py` | `POST /v1/import/csv` |
| Erase a person | `python3 erase.py E-2001` | `GET /v1/subjects/{record_id}`, `DELETE /v1/pii/{token}` |

## The record ID

Every token is stored under a record ID, your own identifier for that person, such as a customer number. It is what lets you find and erase everything about one person later. Core0 keeps it in plain text, so it must not be personal data: a customer number is fine, an e-mail address is not.

## The CSV import

`import_csv.py` reads `people.csv` and writes `people-tokens.csv`, with tokens in the `name`, `email` and `phone` columns and the other columns unchanged. The request is a multipart form:

| Field | Meaning |
| --- | --- |
| `file` | The CSV file, column names in the first row |
| `pii_fields` | A column with personal data, repeated once per column |
| `record_id_column` | The column with your record ID; without it, each row gets a new UUID |
| `purpose` | Why the data is stored, in plain text |

The answer can be 200 and still hold rows that failed, so the client compares it with the file, row by row. If anything is missing, it erases the tokens it received and stops.

The original file still contains the personal data. Delete it, and its copies, once the tokens are in your database.

`store.py` uses 3 new tokens and `import_csv.py` uses 9.
