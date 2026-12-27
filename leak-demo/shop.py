import sqlite3
from pathlib import Path

import storage_core0
import storage_plain
from people import CUSTOMERS, ORDERS, PERSONAL_FIELDS

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
STORAGE = {"plain": storage_plain, "core0": storage_core0}

SCHEMA = """
CREATE TABLE customers (customer_no TEXT PRIMARY KEY, name TEXT, email TEXT, phone TEXT, address TEXT);
CREATE TABLE orders (order_no TEXT PRIMARY KEY, customer_no TEXT, item TEXT, pence INTEGER, ordered_on TEXT);
"""


class Shop:
    def __init__(self, mode):
        self.mode = mode
        self.storage = STORAGE[mode]
        self.path = DATA / f"{mode}.db"

    def query(self, sql, args=()):
        db = sqlite3.connect(f"file:{self.path}?mode=ro", uri=True)
        db.row_factory = sqlite3.Row
        try:
            return [dict(row) for row in db.execute(sql, args)]
        finally:
            db.close()

    def write(self, action):
        db = sqlite3.connect(self.path)
        try:
            with db:
                action(db)
        finally:
            db.close()

    def create(self):
        people = [dict(zip(("customer_no", *PERSONAL_FIELDS), row)) for row in CUSTOMERS]
        rows = self.storage.protect(people)
        DATA.mkdir(exist_ok=True)
        db = sqlite3.connect(self.path)
        try:
            db.executescript(SCHEMA)
            with db:
                db.executemany(
                    "INSERT INTO customers VALUES (:customer_no, :name, :email, :phone, :address)", rows
                )
                db.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?)", ORDERS)
        finally:
            db.close()

    def customers(self):
        rows = self.query("SELECT * FROM customers ORDER BY customer_no")
        return [{**row, **self.storage.reveal(row, ("name",))} for row in rows]

    def customer(self, customer_no):
        rows = self.query("SELECT * FROM customers WHERE customer_no = ?", (customer_no,))
        if not rows:
            return None
        return {"customer_no": customer_no, **self.storage.reveal(rows[0], PERSONAL_FIELDS)}

    def orders(self, customer_no):
        return self.query("SELECT * FROM orders WHERE customer_no = ? ORDER BY order_no", (customer_no,))

    def erase(self, customer_no):
        self.storage.forget(customer_no)
        self.write(lambda db: db.execute("DELETE FROM customers WHERE customer_no = ?", (customer_no,)))
