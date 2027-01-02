"""Build a license notice list from the backend lockfile and installed metadata."""

from __future__ import annotations

import argparse
from importlib import metadata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOCK = ROOT / "backend" / "requirements.lock"


def _distribution(name: str) -> metadata.PackageMetadata | None:
    candidates = [name, name.replace("_", "-"), name.replace("-", "_")]
    for candidate in candidates:
        try:
            return metadata.metadata(candidate)
        except metadata.PackageNotFoundError:
            continue
    return None


def inventory() -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for line in LOCK.read_text(encoding="utf-8").splitlines():
        clean = line.strip()
        if not clean or clean.startswith("#") or "==" not in clean:
            continue
        name, version = clean.split("==", 1)
        meta = _distribution(name)
        if meta is None:
            rows.append(
                {
                    "name": name,
                    "locked": version,
                    "installed": "",
                    "license": "NOT_INSTALLED",
                }
            )
            continue
        license_name = meta.get("License-Expression") or meta.get("License") or ""
        if not license_name.strip():
            classifiers = [
                item.split("::")[-1].strip()
                for item in (meta.get_all("Classifier") or [])
                if item.startswith("License ::")
            ]
            license_name = ", ".join(classifiers) if classifiers else "MISSING"
        rows.append(
            {
                "name": name,
                "locked": version,
                "installed": metadata.version(meta["Name"]),
                "license": " ".join(license_name.split()),
            }
        )
    return rows


def render(rows: list[dict[str, str]]) -> str:
    lines = [
        "# Backend license inventory",
        "",
        "Generated from `backend/requirements.lock` and installed package metadata.",
        "A missing package is disclosed. This list is not a product LICENSE file.",
        "",
        f"Product LICENSE file present: {'yes' if (ROOT / 'LICENSE').is_file() else 'no'}",
        "",
        "| Package | Locked | Installed | License |",
        "| --- | --- | --- | --- |",
    ]
    for row in rows:
        lines.append(
            f"| {row['name']} | {row['locked']} | {row['installed'] or 'not installed'} | {row['license']} |"
        )
    lines.extend(
        [
            "",
            "## Bundled fonts",
            "",
            "| Font | License |",
            "| --- | --- |",
            "| NotoSans-Regular.ttf | SIL Open Font License 1.1 |",
            "| NotoSansDevanagari-Regular.ttf | SIL Open Font License 1.1 |",
            "| NotoSansTelugu-Regular.ttf | SIL Open Font License 1.1 |",
            "",
            "## Speech components",
            "",
            "No pinned speech pack is installed on this runner. That omission stays unresolved.",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out")
    args = parser.parse_args()
    text = render(inventory())
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8", newline="\n")
    else:
        print(text, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
