"""Turn one short recording into draft text on this machine.

TinyASR is a native library that aborts its process on an internal error, so it
runs in a short-lived child. A crash there cannot take sessions, approvals or
PC jobs with it. Audio reaches the child through a pipe and never touches disk.
"""

from __future__ import annotations

import io
import json
import os
import subprocess
import sys
import threading
import wave
from pathlib import Path

from .tinyasr import VAD

SAMPLE_RATE = 16000
MAX_SECONDS = 30
MAX_BYTES = 2 * SAMPLE_RATE * MAX_SECONDS + 1024
TIMEOUT_SECONDS = 45
# Hinglish goes through the Hindi pack: the English pack loses the Hindi words.
PACKS = {
    "en": "en-es-it-pt.tzf.gz",
    "hi": "hi-mr-ur.tzf.gz",
    "te": "ta-te-kn-ml.tzf.gz",
}
_LIBRARY = {"win32": "tinyasr.dll", "darwin": "libtinyasr.dylib"}.get(
    sys.platform, "libtinyasr.so"
)
# The child needs these to start. It never sees keys, tokens or provider settings.
_CHILD_ENV = ("PATH", "SYSTEMROOT", "TEMP", "TMP", "LANG", "LD_LIBRARY_PATH")


class SpeechUnavailable(RuntimeError):
    """Nothing installed for this language."""


class SpeechBusy(RuntimeError):
    """Another recording is still being recognised."""


class SpeechFailed(RuntimeError):
    """The recogniser stopped without a usable answer."""


def check_recording(raw: bytes) -> None:
    """Raise ValueError unless this is a complete 16 kHz mono PCM16 WAV of 30 s or less."""
    try:
        with wave.open(io.BytesIO(raw), "rb") as audio:
            shape = (audio.getframerate(), audio.getnchannels(), audio.getsampwidth())
            count = audio.getnframes()
            complete = len(audio.readframes(count)) == 2 * count
    except (wave.Error, EOFError) as exc:
        raise ValueError("Expected a WAV recording") from exc
    if shape != (SAMPLE_RATE, 1, 2) or not complete:
        raise ValueError("Expected a complete 16 kHz mono PCM16 WAV")
    if not 0 < count <= SAMPLE_RATE * MAX_SECONDS:
        raise ValueError("Expected 30 seconds of audio or less")


class LocalSpeech:
    def __init__(self, folder: Path | None) -> None:
        self.folder = folder
        self._one_at_a_time = threading.Lock()

    def languages(self) -> list[str]:
        if not self.folder or not all(
            (self.folder / name).is_file() for name in (_LIBRARY, VAD)
        ):
            return []
        return [lang for lang, pack in PACKS.items() if (self.folder / pack).is_file()]

    def transcribe(self, language: str, recording: bytes) -> str:
        if language not in self.languages():
            raise SpeechUnavailable(language)
        check_recording(recording)
        if not self._one_at_a_time.acquire(timeout=5):
            raise SpeechBusy
        try:
            return self._run(language, recording)
        finally:
            self._one_at_a_time.release()

    def _run(self, language: str, recording: bytes) -> str:
        assert self.folder
        command = [
            sys.executable, "-X", "utf8", "-m", "vayu_engine.voice.tinyasr", "--text",
            str(self.folder / _LIBRARY), str(self.folder), PACKS[language], language, "-",
        ]  # fmt: skip
        try:
            done = subprocess.run(
                command,
                input=recording,
                capture_output=True,
                timeout=TIMEOUT_SECONDS,
                cwd=Path(__file__).parents[2],
                env={k: os.environ[k] for k in _CHILD_ENV if k in os.environ},
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                check=True,
            )
            return str(json.loads(done.stdout)["text"])
        except (OSError, subprocess.SubprocessError, ValueError, KeyError, TypeError):
            # The original error can quote the child's output, which is private speech.
            raise SpeechFailed from None
