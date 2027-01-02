"""Rust lockfile scan record for CE-014."""

from __future__ import annotations

import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LOCK = ROOT / "desktop" / "src-tauri" / "Cargo.lock"
REPORT = ROOT / "docs" / "parallel" / "rust-dependency-scan.md"


def test_ce014_rust_lockfile_scan_records_findings_without_claiming_a_native_build():
    digest = hashlib.sha256(LOCK.read_bytes()).hexdigest()
    text = REPORT.read_text(encoding="utf-8")
    assert digest in text
    assert "436" in text
    assert "RUSTSEC-2026-0752" in text
    assert "zbus" in text
    assert "No critical or high advisory" in text
    assert "native desktop build was not run" in text
    assert "NOT READY" in text
    lock = LOCK.read_text(encoding="utf-8")
    assert 'name = "zbus"' in lock
    assert 'version = "5.19.2"' in lock
