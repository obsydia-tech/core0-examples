import sys

from common import run

if len(sys.argv) != 2:
    sys.exit("usage: python3 read.py TOKEN")

run(lambda core0: print(core0.read(sys.argv[1])))
