import sys

from common import run

if len(sys.argv) != 2:
    sys.exit("usage: python3 erase.py RECORD_ID")


def erase(core0):
    record_id = sys.argv[1]
    fields = core0.subject(record_id)
    if not fields:
        sys.exit(f"Core0 holds nothing for {record_id}")
    for field in fields:
        core0.erase(field["token"])
        print(f"{field['field_name']:<6} erased")
    left = core0.subject(record_id)
    print(f"left for {record_id}: {len(left)}")


run(erase)
