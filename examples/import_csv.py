import csv
import sys
from pathlib import Path

from common import run

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "people.csv"
RESULT = HERE / "people-tokens.csv"


def import_file(core0):
    rows = core0.import_csv(
        SOURCE.read_bytes(),
        personal_columns=("name", "email", "phone"),
        record_id_column="customer_no",
        purpose="example-import",
    )
    with RESULT.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} rows written to {RESULT.name}")


if RESULT.exists():
    sys.exit(f"{RESULT.name} already exists, erase those people first and remove the file")

run(import_file)
