import argparse
import shutil
import sqlite3
import sys

from people import CUSTOMERS, PERSONAL_FIELDS
from shop import HERE, Shop
from storage_core0 import Core0
from core0_client import Core0Error, FingerprintError

LEAKED = HERE / "leaked"
MODES = ("plain", "core0")


def leaked_rows(mode, sql, args=()):
    path = LEAKED / f"{mode}.db"
    if not path.exists():
        sys.exit("Nothing has leaked yet, run: python3 demo.py leak")
    db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    try:
        return db.execute(sql, args).fetchall()
    finally:
        db.close()


def create(_):
    existing = [mode for mode in MODES if Shop(mode).path.exists()]
    if existing:
        sys.exit("Already created. To start again: python3 demo.py reset")
    for mode in reversed(MODES):
        Shop(mode).create()
        print(f"data/{mode}.db created, {len(CUSTOMERS)} customers")


def leak(_):
    for mode in MODES:
        if not Shop(mode).path.exists():
            sys.exit("No database yet, run: python3 demo.py create")
    LEAKED.mkdir(exist_ok=True)
    for mode in MODES:
        copy = LEAKED / f"{mode}.db"
        if not copy.exists():
            shutil.copyfile(Shop(mode).path, copy)
        print(f"\n=== leaked/{mode}.db, table customers ===")
        for row in leaked_rows(mode, "SELECT * FROM customers ORDER BY customer_no LIMIT 3"):
            for column, value in zip(("customer_no", *PERSONAL_FIELDS), row):
                print(f"  {column:<12} {value}")
            print()
        content = copy.read_bytes()
        values = [value for person in CUSTOMERS for value in person[1:]]
        found = sum(value.encode() in content for value in values)
        print(f"  personal values found anywhere in the file: {found} of {len(values)}")
    print("\n=== readable in both copies ===")
    for row in leaked_rows("core0", "SELECT * FROM orders ORDER BY order_no LIMIT 3"):
        print("  " + "  ".join(str(value) for value in row))


def token(args):
    rows = leaked_rows("core0", "SELECT name FROM customers WHERE customer_no = ?", (args.customer_no,))
    if not rows:
        sys.exit(f"{args.customer_no} is not in the leaked copy")
    stolen = rows[0][0]
    print(f"token from leaked/core0.db: {stolen}")
    with Core0.from_env() as core0:
        status, _ = core0.request("GET", f"/v1/pii/{stolen}", with_key=False)
        print(f"without an API key:         {status}")
        try:
            print(f"with the shop's API key:    200 {core0.read(stolen)}")
        except Core0Error as error:
            print(f"with the shop's API key:    {error.status}")


def erase(args):
    if args.customer_no not in {person[0] for person in CUSTOMERS}:
        sys.exit(f"{args.customer_no} is not a demo customer")
    for mode in reversed(MODES):
        if not Shop(mode).path.exists():
            sys.exit("No database yet, run: python3 demo.py create")
        Shop(mode).erase(args.customer_no)
        print(f"{args.customer_no} erased, storage: {mode}")


def reset(_):
    for mode in reversed(MODES):
        shop = Shop(mode)
        if shop.path.exists():
            for row in shop.query("SELECT customer_no FROM customers"):
                shop.erase(row["customer_no"])
            shop.path.unlink()
        (LEAKED / f"{mode}.db").unlink(missing_ok=True)
    print("Databases and leaked copies removed, tokens erased in Core0")


def main():
    parser = argparse.ArgumentParser(description="One shop, stored twice, leaked twice")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("create", help="store the same customers in both databases").set_defaults(run=create)
    commands.add_parser("leak", help="copy both databases and show what the copies hold").set_defaults(run=leak)
    for name, run, text in (
        ("token", token, "try a token from the leaked copy against Core0"),
        ("erase", erase, "erase one customer in both shops"),
    ):
        command = commands.add_parser(name, help=text)
        command.add_argument("customer_no")
        command.set_defaults(run=run)
    commands.add_parser("reset", help="erase the tokens and remove both databases").set_defaults(run=reset)
    args = parser.parse_args()
    try:
        args.run(args)
    except (Core0Error, FingerprintError, OSError) as error:
        sys.exit(str(error))


if __name__ == "__main__":
    main()
