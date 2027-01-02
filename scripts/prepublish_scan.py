"""Flag credential-like values in a patch before it is committed."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PATTERN = re.compile(
    r"(sk-[A-Za-z0-9_\-]{8,}|sk_live_[A-Za-z0-9]{8,}|ghp_[A-Za-z0-9]{8,}|"
    r"AIza[A-Za-z0-9_\-]{10,}|AKIA[0-9A-Z]{16})"
)


def scan_text(text: str) -> list[str]:
    return [match.group(0)[:8] + "…" for match in PATTERN.finditer(text)]


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--diff", required=True)
    args = parser.parse_args()
    path = Path(args.diff)
    text = path.read_text(encoding="utf-8")
    hits = scan_text(text)
    if hits:
        print(f"flagged {len(hits)} credential-like value(s) before commit")
        return 1
    print("no credential-like value found")
    return 0


if __name__ == "__main__":
    sys.exit(main())
