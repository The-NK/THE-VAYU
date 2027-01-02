#!/usr/bin/env python3
"""Update AT-287 and AT-308 only. Never marks verified."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

ROOT = Path("/agent/repos/THE-VAYU/internal/a2-android-verification")
LEDGER = ROOT / "acceptance-ledger.json"
FOLLOW = "internal/a2-android-verification/evidence/followup-20270102T1426Z"
NESTED = "internal/a2-android-verification/evidence/nested-20270102T1325Z"

AT287_EVIDENCE = (
    "Generated espeak-ng English/Hindi/Telugu clips and 440 Hz tones at 16, 44.1 and 48 kHz. "
    "Peak-normalized resample to 16 kHz kept duration within 0.005 s; English 16/44.1/48 kHz durations were 1.5648125 / 1.5648073 / 1.5648125 s. "
    "POST /voice/validate accepted short 16/44.1/48 kHz tones. POST /voice/transcribe rejected every speech fixture with 409 speech_language_not_installed because VAYU_SPEECH_DIR and TinyASR packs were absent. "
    "Local check_recording accepted 16 kHz and rejected 44.1/48 kHz. Android listening showed Listening quietly and an RMS orb; the app never exposed PCM microphone samples. "
    "Listen timeout returned Idle with no transcript. This is emulator plus engine stand-in, not a physical microphone. Older Windows evidence-manifest results were not copied."
)
AT308_EVIDENCE = (
    "Engine inventory: TinyASR code is in backend/, but libtinyasr.so, language packs, Vosk, and Whisper were absent; /capabilities speech_languages was []. "
    "Android has live SpeechRecognizer only and no WAV corpus entry point. Desktop vosk-browser is declared and was not run; Windows A2 UI checks were not repeated. "
    "English/Hindi/Telugu fixture IDs AT287-en/hi/te-{16000,44100,48000} were submitted to /voice/transcribe and all returned 409 speech_language_not_installed. "
    "Quality, latency, and resource scores cannot be produced because a second runnable engine is absent. Not marked verified."
)


def main() -> None:
    data = json.loads(LEDGER.read_text())
    for row in data["rows"]:
        if row["id"] == "AT-287":
            row["result"] = "PARTIAL_EMULATOR"
            row["evidence_kind"] = "emulator"
            row["emulator_evidence"] = AT287_EVIDENCE
            row["reason"] = (
                "Fixture comparison ran on this VM. Duration retained on the stand-in resample. "
                "Engine transcript unavailable. Android app never exposed a microphone waveform. Not a physical microphone result."
            )
            row["verified"] = False
            row["evidence_root"] = FOLLOW
            row["followup_evidence_root"] = FOLLOW
            row["nested_evidence_root"] = NESTED
        elif row["id"] == "AT-308":
            row["result"] = "BLOCKED"
            row["evidence_kind"] = "stand-in"
            row["emulator_evidence"] = AT308_EVIDENCE
            row["reason"] = (
                "Second runnable engine absent. Inventory and fixture IDs recorded. Quality/latency/resource scores cannot be produced."
            )
            row["verified"] = False
            row["evidence_root"] = FOLLOW
            row["followup_evidence_root"] = FOLLOW
            row["nested_evidence_root"] = NESTED
        else:
            row["verified"] = False
    counts = Counter(r["result"] for r in data["rows"])
    data["counts"] = {
        "recorded": len(data["rows"]),
        "verified": 0,
        "blocked": counts.get("BLOCKED", 0),
        "fail_emulator": counts.get("FAIL_EMULATOR", 0),
        "not_run_windows_scope": counts.get("NOT_RUN_WINDOWS_SCOPE", 0),
        "observed_emulator": counts.get("OBSERVED_EMULATOR", 0),
        "partial_emulator": counts.get("PARTIAL_EMULATOR", 0),
        "unresolved_physical": counts.get("UNRESOLVED_PHYSICAL", 0),
    }
    data["status"] = "FIXTURE_AT287_AT308_RECORDED"
    data["fixture_run"] = {
        "base_sha": "e3d4371ccc85ded3330e1f2712e5134c588556d5",
        "evidence_root": FOLLOW,
        "rows_updated": ["AT-287", "AT-308"],
        "new_defect": "AND-MIC-BANNER-STALE-001",
        "apk_sha256": "7c8f09c8ea28ab726ef5368941961cfc59facd0dc7ba7d594ab3a26dfbf44ce8",
        "primaryCpuAbi": "x86_64",
    }
    LEDGER.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(data["counts"], indent=2))


if __name__ == "__main__":
    main()
