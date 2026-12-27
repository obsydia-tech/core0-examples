import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core0_client import Core0


def protect(customers):
    records = [
        {
            "record_id": customer["customer_no"],
            "purpose": "leak-demo",
            "fields": {k: v for k, v in customer.items() if k != "customer_no"},
        }
        for customer in customers
    ]
    with Core0.from_env() as core0:
        tokens = core0.store_batch(records)
    return [{"customer_no": c["customer_no"], **tokens[c["customer_no"]]} for c in customers]


def reveal(customer, fields):
    with Core0.from_env() as core0:
        return {field: core0.read(customer[field]) for field in fields}


def forget(customer_no):
    with Core0.from_env() as core0:
        for field in core0.subject(customer_no):
            core0.erase(field["token"])
