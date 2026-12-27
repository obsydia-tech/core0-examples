# Leak demo

One small shop, stored twice. The code is the same except for one module: [`storage_plain.py`](storage_plain.py) writes personal data to the database, [`storage_core0.py`](storage_core0.py) writes tokens. Then both databases leak.

Set up the connection first, as the [main README](../README.md) describes.

## Run it

```bash
cd leak-demo
python3 demo.py create
python3 app.py --storage plain --port 8000
python3 app.py --storage core0 --port 8001
```

Run the two shops in separate terminals and open both in a browser. They look the same, because the second one asks Core0 for each value it shows.

Now leak both databases. The command copies the two files, as a stolen backup would, and looks for the personal data inside them. A copy that has leaked stays as it was, whatever the shop does later:

```bash
python3 demo.py leak
```

Take a token from the leaked copy and try it against Core0, without a key and with one:

```bash
python3 demo.py token C-1003
```

Erase that customer and try the same stolen token again. Core0 has destroyed the key of that record, so the token in the old copy leads nowhere, even with a valid API key. The plain copy still holds the person:

```bash
python3 demo.py erase C-1003
python3 demo.py token C-1003
```

`python3 demo.py reset` erases the tokens and removes both databases.

One `create` uses 40 of the 100 new tokens that Community Edition allows per day. Erasing does not give them back, so you can run it twice a day.

## What you get

From a run on a fresh install of Community Edition 1.0.22 on 27 December 2026, shortened to one customer. Both leaked copies:

```text
=== leaked/plain.db, table customers ===
  customer_no  C-1003
  name         Ines Calloway
  email        ines.calloway@example.com
  phone        07700 900103
  address      Flat 2, 88 Tannery Row, Eastmere

  personal values found anywhere in the file: 40 of 40

=== leaked/core0.db, table customers ===
  customer_no  C-1003
  name         1c4b760f-2337-4773-8b30-95207f419b62
  email        35a78413-e6b4-486e-8329-ffea2993699c
  phone        f974a8a7-7ff2-4dcc-9d3f-f56cba0b9378
  address      77dbd87b-9c2f-4949-aa53-2c51925c4de4

  personal values found anywhere in the file: 0 of 40

=== readable in both copies ===
  O-5003  C-1003  Blood pressure monitor  4299  2026-11-04
```

The stolen token before and after the customer is erased:

```text
token from leaked/core0.db: 1c4b760f-2337-4773-8b30-95207f419b62
without an API key:         401
with the shop's API key:    200 Ines Calloway
C-1003 erased, storage: core0
C-1003 erased, storage: plain
token from leaked/core0.db: 1c4b760f-2337-4773-8b30-95207f419b62
without an API key:         401
with the shop's API key:    404
```

## What this does not show

- **The rest of the database still leaks.** Customer numbers, items, prices and dates are readable in both copies. If an order description names a person, it leaks too.
- **A breached application server is a different case.** Whoever holds the API key and can reach Core0 can read tokens, one at a time, within the key's scope and the rate limit, and each read is recorded in the audit log. Keep the key out of the database and out of its backups.
- **You cannot search by a tokenised field.** Tokens are random, so `WHERE email = ...` finds nothing. The shop looks customers up by number.
- **The shop has no login.** It listens on localhost only and is not a template for a real application.
