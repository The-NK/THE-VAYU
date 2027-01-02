"""Fetch missing commits when CI checks out a shallow history."""

from __future__ import annotations

import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def ensure_commit(sha: str) -> None:
    probe = subprocess.run(
        ["git", "cat-file", "-e", sha],
        cwd=ROOT,
        check=False,
        capture_output=True,
    )
    if probe.returncode == 0:
        return
    subprocess.run(
        ["git", "fetch", "--unshallow", "origin"],
        cwd=ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    probe = subprocess.run(
        ["git", "cat-file", "-e", sha],
        cwd=ROOT,
        check=False,
        capture_output=True,
    )
    if probe.returncode != 0:
        subprocess.run(
            ["git", "fetch", "origin", sha],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
    subprocess.run(
        ["git", "cat-file", "-e", sha],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
