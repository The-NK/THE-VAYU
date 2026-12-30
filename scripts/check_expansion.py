"""Verify the uploaded expansion and both earlier files without copying them into Git."""
import argparse
import hashlib
from pathlib import Path

from check_contract import cases, check, requirements


def verify(master, original, continuation):
    raw = master.read_bytes()
    for prior in (original, continuation):
        if raw.count(prior.read_bytes()) != 1:
            raise ValueError(f"Expected exactly one unmodified copy of {prior.name}")
    text = raw.decode("utf-8")
    print("SHA256", hashlib.sha256(raw).hexdigest())
    print("Both prior documents preserved byte-for-byte")
    print("R", check(text, r"^(R\d+\.\d+) ", requirements(160)))
    print("AT", check(text, r"^(AT-\d+):", cases(385)))
    for prefix, size, sep in (("EXEC", 342, ":"), ("CE", 140, " "), ("BX", 162, " ")):
        expected = {f"{prefix}-{i:03}" for i in range(1, size + 1)}
        print(prefix, check(text, rf"^({prefix}-\d+){sep}", expected))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("master", "original", "continuation"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    verify(args.master, args.original, args.continuation)
