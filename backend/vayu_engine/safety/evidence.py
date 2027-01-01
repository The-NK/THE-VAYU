"""Decide whether a stored proof can count as a current pass."""

from __future__ import annotations

from typing import Any


def assess_proof_applicability(proof: dict[str, Any], current_sha: str) -> dict[str, Any]:
    tested = str(proof.get("tested_sha") or "")
    if not tested or tested != current_sha:
        return {
            "current_pass": False,
            "annotation": (
                f"Stale proof from {tested or 'an unnamed commit'} is not a current pass "
                f"for {current_sha}."
            ),
        }
    passed = str(proof.get("status") or "") == "pass"
    return {
        "current_pass": passed,
        "annotation": (
            "Proof matches the current candidate."
            if passed
            else "Proof matches the current candidate and is not a pass."
        ),
    }
