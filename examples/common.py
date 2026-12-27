import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core0_client import Core0, Core0Error, FingerprintError


def run(action):
    try:
        with Core0.from_env() as core0:
            action(core0)
    except (Core0Error, FingerprintError, OSError, ValueError) as error:
        sys.exit(str(error))
