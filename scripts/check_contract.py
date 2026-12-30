"""Verify the retained specification against the original four matrices."""

import re
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"


def check(text, pattern, expected):
    ids = re.findall(pattern, text, re.MULTILINE)
    if len(ids) != len(set(ids)) or set(ids) != expected:
        raise ValueError(f"Duplicate or mismatched IDs: {set(ids) ^ expected}")
    return len(ids)


def requirements(n):
    return {f"R{i:02}.{j:02}" for i in range(1, n + 1) for j in range(1, 10)}


def cases(n):
    return {f"AT-{i:03}" for i in range(1, n + 1)}


def main():
    registry = (DOCS / "contract.txt").read_text(encoding="utf-8")
    check(
        (DOCS / "traceability.md").read_text(encoding="utf-8"),
        r"^\| (R\d+\.\d+) ",
        requirements(125),
    )
    check(
        (DOCS / "acceptance-matrix.md").read_text(encoding="utf-8"),
        r"^\| (AT-\d+) ",
        cases(280),
    )
    check(registry, r"^(R\d+\.\d+) ", requirements(160))
    check(registry, r"^(AT-\d+):", cases(385))
    check(registry, r"^(EXEC-\d+):", {f"EXEC-{i:03}" for i in range(1, 343)})
    mappings = re.findall(
        r"^Runbook (\d+): R(\d+)\.01-09 / (AT-\d+)$", registry, re.MULTILINE
    )
    if len(mappings) != 57:
        raise ValueError("Expected 57 runbook links")
    for i, (number, module, case) in enumerate(mappings, 1):
        if (
            int(number) != i
            or f"R{module}.01" not in requirements(160)
            or case not in cases(385)
        ):
            raise ValueError(f"Invalid runbook {number}")
        block = registry.split(f"Runbook {number}: ")[1].split("\nRunbook ")[0]
        check(
            block,
            r"^(EXEC-\d+):",
            {f"EXEC-{j:03}" for j in range(6 * i - 5, 6 * i + 1)},
        )
    print(
        "Retained 1125/1125 requirements and 280/280 scenarios. Total 1440 requirements, 385 scenarios, 342 supplemental fixtures. No duplicate IDs."
    )


if __name__ == "__main__":
    main()
