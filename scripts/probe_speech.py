"""Measure file ASR on three synthetic WAVs. No credentials or network needed."""

import hashlib
import json
import sys
import time
import unicodedata
from pathlib import Path

from vayu_engine.voice.local_speech import _LIBRARY
from vayu_engine.voice.tinyasr import text as joined
from vayu_engine.voice.tinyasr import transcribe

try:
    import resource
except ImportError:  # Windows
    resource = None

CASES = [
    ("en", "en-es-it-pt", "please open my calendar"),
    ("hi", "hi-mr-ur", "आज मौसम अच्छा है"),
    ("te", "ta-te-kn-ml", "ఈ రోజు వాతావరణం బాగుంది"),
]


def words(text):
    text = unicodedata.normalize("NFC", text.casefold())
    return "".join(
        ch for ch in text if not unicodedata.category(ch).startswith("P")
    ).split()


def wer(reference, result):
    a, b = words(reference), words(result)
    row = list(range(len(b) + 1))
    for i, token in enumerate(a, 1):
        new = [i]
        for j, candidate in enumerate(b, 1):
            new.append(min(row[j] + 1, new[-1] + 1, row[j - 1] + (token != candidate)))
        row = new
    return row[-1] / len(a)


def offline(event, args):
    if event.startswith("socket."):
        raise RuntimeError("Unexpected socket operation")


if __name__ == "__main__":
    root = Path(sys.argv[1])
    sys.addaudithook(offline)
    for lang, pack, ref in CASES:
        wav = root / (lang + ".wav")
        start = time.monotonic()
        output = transcribe(root / _LIBRARY, root, pack + ".tzf.gz", lang, wav)
        text = joined(output["segments"])
        elapsed = time.monotonic() - start
        previews = []
        args = (root / _LIBRARY, root, pack + ".tzf.gz", lang, wav)
        streamed = transcribe(*args, on_preview=previews.append)
        interrupted = transcribe(
            *args, on_preview=lambda _: None, cancelled=lambda: True
        )
        if interrupted["segments"] or previews[-1] != "":
            raise RuntimeError("Cancellation or preview cleanup failed")
        print(
            json.dumps(
                {
                    "language": lang,
                    "reference": ref,
                    "transcript": text,
                    "wer": wer(ref, text),
                    "seconds": round(elapsed, 3),
                    "stream_text": joined(streamed["segments"]),
                    "nonempty_previews": sum(bool(t) for t in previews),
                    "cancelled_segments": len(interrupted["segments"]),
                    "peak_kib": resource and resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                    "wav_sha256": hashlib.sha256(wav.read_bytes()).hexdigest(),
                },
                ensure_ascii=False,
            ),
            flush=True,
        )
