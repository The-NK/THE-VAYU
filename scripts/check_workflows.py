"""Check all five older ID sets and the 66 eight-case workflow families."""

import argparse
import re
from pathlib import Path

from check_expansion import verify


def workflows(master, previous):
    raw = master.read_bytes()
    if raw.count(previous.read_bytes()) != 1:
        raise ValueError("The 8141-line master must be preserved exactly once")
    checks = {}
    family = 0
    for number, line in enumerate(raw.decode("utf8").splitlines(), 1):
        if match := re.fullmatch(r"WORKFLOW CERTIFICATION FAMILY (\d+) — (.+)", line):
            family += 1
            if match[1] != f"{family:02}":
                raise ValueError(f"Unexpected workflow family on line {number}")
            title = match[2]
        if match := re.fullmatch(r"(WQ-\d+) — (.+)", line):
            if (
                not family
                or family != len(checks) // 8 + 1
                or match[1] != f"WQ-{len(checks) + 1:03}"
            ):
                raise ValueError(f"Unexpected workflow check on line {number}")
            checks[match[1]] = (family, title, match[2], number)
    if len(checks) != 528 or family != 66:
        raise ValueError("Incomplete workflow ledger")
    return checks


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("master", "previous", "original", "continuation"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    verify(args.master, args.original, args.continuation)
    print("All three prior files retained verbatim")
    print("WQ", len(workflows(args.master, args.previous)), "in 66 families")
