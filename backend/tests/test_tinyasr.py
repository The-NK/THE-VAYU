import gzip
import hashlib
import io
import wave

import pytest

from vayu_engine.voice import install_pack, tinyasr


def test_pack_integrity(tmp_path, monkeypatch):
    name = "test.tzf.gz"
    blob = gzip.compress(b"TZF3payload")
    monkeypatch.setitem(tinyasr.PACKS, name, (len(blob), hashlib.sha256(blob).hexdigest()))
    path = tmp_path / name
    path.write_bytes(blob)
    assert tinyasr.verified_bytes(tmp_path, name) == b"TZF3payload"
    path.write_bytes(blob[:-1] + b"x")
    with pytest.raises(ValueError, match="integrity"):
        tinyasr.verified_bytes(tmp_path, name)
    with pytest.raises(ValueError, match="Unknown"):
        tinyasr.verified_bytes(tmp_path, "../test.tzf.gz")


def test_interruption(tmp_path, monkeypatch):
    class Opener:
        def open(self, url, timeout):
            return io.BytesIO(b"incomplete")

    monkeypatch.setattr(install_pack, "build_opener", lambda *_: Opener())
    with pytest.raises(ValueError, match="Incomplete"):
        install_pack.install(tmp_path, tinyasr.VAD)
    assert not list(tmp_path.iterdir())


@pytest.mark.parametrize("rate,cut", [(16000, 0), (16000, 1), (44100, 0)])
def test_pcm(rate, cut):
    buf = io.BytesIO()
    with wave.open(buf, "wb") as out:
        out.setparams((1, 2, rate, 0, "NONE", ""))
        out.writeframes(b"\x00\x80\xff\x7f")
    with wave.open(io.BytesIO(buf.getvalue()[: 44 + 4 - cut]), "rb") as audio:
        if rate != 16000 or cut:
            with pytest.raises(ValueError):
                list(tinyasr.frames(audio))
        else:
            assert list(next(tinyasr.frames(audio))) == [-1, 32767 / 32768]


@pytest.mark.parametrize("stop", [False, True])
def test_stream_discards_previews_and_disposes_on_cancel(tmp_path, stop):
    path = tmp_path / "speech.wav"
    with wave.open(str(path), "wb") as out:
        out.setparams((1, 2, 16000, 0, "NONE", ""))
        out.writeframes(bytes(32000))

    events = []

    class Session:
        def tinyasr_session_new(self, *args):
            return 1

        def tinyasr_session_push(self, *args):
            return b'[{"type":"partial","open":[{"text":"draft"}],"tail":[]}]'

        def tinyasr_session_finish(self, session):
            assert not stop
            return b'[{"type":"commit","words":[{"text":"final"}]}]'

        def tinyasr_session_free(self, session):
            events.append("disposed")

    result = tinyasr._stream(Session(), 1, "en", path, events.append, lambda: stop and bool(events))
    assert events[-2:] == ["disposed", ""]
    assert result == ([] if stop else [{"text": "final"}])
