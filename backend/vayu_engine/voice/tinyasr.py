"""Local-only TinyASR file inference. No downloads, microphone or cloud fallback."""

import argparse
import ctypes as c
import gzip
import hashlib
import io
import json
import sys
import wave
from array import array
from collections.abc import Callable
from pathlib import Path
from typing import BinaryIO

from .pins import PACKS

VAD = "silero_vad.onnx.gz"


def verified_bytes(folder: Path, name: str) -> bytes:
    if name not in PACKS:
        raise ValueError("Unknown language pack")
    size, digest = PACKS[name]
    path = folder / name
    if path.is_symlink() or not path.is_file():
        raise ValueError("Missing or linked pack")
    with path.open("rb") as stream:
        raw = stream.read(size + 1)
    if len(raw) != size or hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Pack integrity check failed")
    limit = (8 if name == VAD else 96) * 1024**2
    with gzip.GzipFile(fileobj=io.BytesIO(raw)) as stream:
        data = stream.read(limit + 1)
    if not data or len(data) > limit:
        raise ValueError("Invalid pack size")
    if name != VAD and data[:4] not in [b"TZF%d" % i for i in range(1, 8)]:
        raise ValueError("Unsupported model format")
    return data


def _bind(library: Path):
    lib = c.CDLL(str(library.resolve(strict=True)))
    ptr, string, size = c.c_void_p, c.c_char_p, c.c_size_t

    def bind(name, result, *args):
        fn = getattr(lib, "tinyasr_" + name)
        fn.restype, fn.argtypes = result, args

    bind("version", c.c_uint32)
    if lib.tinyasr_version() != 10:
        raise ValueError("Incompatible TinyASR ABI")
    bind("load", ptr, string, size, string, size, ptr, size)
    bind("free", None, ptr)
    bind("lang_count", c.c_uint32, ptr)
    bind("lang", string, ptr, c.c_uint32)
    bind("file_new", ptr, ptr, string, c.c_uint32, ptr, size)
    bind("file_push", None, ptr, c.POINTER(c.c_float), size)
    bind("file_finish", None, ptr)
    bind("file_next", string, ptr)
    bind("file_free", None, ptr)
    bind("session_new", ptr, ptr, string, ptr, c.c_uint32, c.c_int, ptr, size)
    bind("session_push", string, ptr, c.POINTER(c.c_float), size)
    bind("session_finish", string, ptr)
    bind("session_free", None, ptr)
    return lib


def frames(audio):
    if (audio.getframerate(), audio.getnchannels(), audio.getsampwidth()) != (16000, 1, 2):
        raise ValueError("Expected 16 kHz mono PCM16 WAV")
    left = audio.getnframes()
    if not 0 < left <= 16000 * 600:
        raise ValueError("Expected up to ten minutes of audio")
    while left:
        n = min(left, 8000)
        chunk = audio.readframes(n)
        if len(chunk) != 2 * n:
            raise ValueError("Truncated WAV")
        samples = array("h", chunk)
        if sys.byteorder != "little":
            samples.byteswap()
        yield (c.c_float * n)(*(x / 32768 for x in samples))
        left -= n


def text(segments) -> str:
    """Join words as the model marked them and drop a stray closing quote it can append."""
    joined = "".join(("" if s.get("join") else " ") + s["text"] for s in segments).strip()
    for quote in "'\"":
        if joined.endswith(quote) and joined.count(quote) == 1 and joined[-2:-1] in tuple(".!?।"):
            joined = joined[:-1]
    return joined


def _open(recording):
    return wave.open(recording if hasattr(recording, "read") else str(recording), "rb")


def _stream(lib, model, language, recording, on_preview, cancelled):
    """Only committed segments leave the session. Partial text is display-only."""
    err = c.create_string_buffer(512)
    session = lib.tinyasr_session_new(model, language.encode(), None, 4, 0, err, len(err))
    if not session:
        raise ValueError("Cannot start streaming recognition")
    committed = []

    def consume(raw):
        if not raw:
            raise ValueError("Missing recognition events")
        for event in json.loads(raw):
            kind = event["type"]
            if kind == "partial":
                on_preview(" ".join(w["text"] for w in event["open"] + event["tail"]))
            elif kind == "commit":
                committed.extend(event["words"])
                on_preview("")
            elif kind == "replace":
                committed[:] = event["words"]

    try:
        with _open(recording) as audio:
            for chunk in frames(audio):
                if cancelled():
                    return []
                consume(lib.tinyasr_session_push(session, chunk, len(chunk)))
        if cancelled():
            return []
        consume(lib.tinyasr_session_finish(session))
        return [] if cancelled() else committed
    finally:
        lib.tinyasr_session_free(session)
        on_preview("")


def transcribe(
    library: Path,
    folder: Path,
    pack: str,
    language: str,
    recording: Path | BinaryIO,
    *,
    on_preview: Callable[[str], None] | None = None,
    cancelled: Callable[[], bool] = lambda: False,
):
    if pack == VAD:
        raise ValueError("Select an ASR pack")
    weights = verified_bytes(folder, pack)
    vad = verified_bytes(folder, VAD)
    lib = _bind(library)
    err = c.create_string_buffer(512)
    model = lib.tinyasr_load(weights, len(weights), vad, len(vad), err, len(err))
    if not model:
        raise ValueError("Model rejected by TinyASR")
    del weights, vad
    try:
        languages = [
            lib.tinyasr_lang(model, i).decode() for i in range(lib.tinyasr_lang_count(model))
        ]
        if language not in languages:
            raise ValueError(f"Select one of {languages}")
        if on_preview is not None:
            return {
                "languages": languages,
                "segments": _stream(lib, model, language, recording, on_preview, cancelled),
            }
        session = lib.tinyasr_file_new(model, language.encode(), 4, err, len(err))
        if not session:
            raise ValueError("Unable to start recognition")
        try:
            segments = []

            def drain():
                while result := lib.tinyasr_file_next(session):
                    segments.extend(json.loads(result))

            with _open(recording) as audio:
                for chunk in frames(audio):
                    if cancelled():
                        return {"languages": languages, "segments": []}
                    lib.tinyasr_file_push(session, chunk, len(chunk))
                    drain()
            if cancelled():
                return {"languages": languages, "segments": []}
            lib.tinyasr_file_finish(session)
            drain()
            return {"languages": languages, "segments": segments}
        finally:
            lib.tinyasr_file_free(session)
    finally:
        lib.tinyasr_free(model)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("library", type=Path, help="Trusted local TinyASR v10 library")
    parser.add_argument("folder", type=Path)
    parser.add_argument("pack", choices=sorted(set(PACKS) - {VAD}))
    parser.add_argument("language")
    parser.add_argument("recording", type=Path, help="A WAV file, or - for standard input")
    parser.add_argument(
        "--text", action="store_true", help="Streaming recognition, printed as one line of text"
    )
    options = vars(parser.parse_args())
    as_text = options.pop("text")
    if str(options["recording"]) == "-":
        options["recording"] = io.BytesIO(sys.stdin.buffer.read())
    if as_text:
        result = {"text": text(transcribe(**options, on_preview=lambda _: None)["segments"])}
    else:
        result = transcribe(**options)
    print(json.dumps(result, ensure_ascii=False))
