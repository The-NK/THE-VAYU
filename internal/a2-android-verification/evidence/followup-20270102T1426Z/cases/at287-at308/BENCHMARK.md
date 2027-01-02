# AT-308 benchmark table

This table is from the fixture run on verification branch `cursor/vayu-a2-android-verification-ed5b` at base `e3d4371`. It is not a Windows A2 UI check. No row is verified.

## Engine inventory

| Engine | Where looked | Present and runnable |
| --- | --- | --- |
| TinyASR | `backend/vayu_engine/voice/`, running `vayu_engine.serve`, VM filesystem | Code present. `libtinyasr.so`, packs, and `VAYU_SPEECH_DIR` absent. `/capabilities` `speech_languages` `[]`. |
| Android SpeechRecognizer | installed Google APIs image, `VoiceInputManager` | Live mic path present. No WAV corpus input. App never exposed PCM samples. |
| Browser Vosk | `desktop/package.json` `vosk-browser` | Declared in the desktop tree. No model files on this VM. Not run. |
| Whisper / faster-whisper / vosk Python | host PATH and Python modules | Absent |

A second runnable engine for the same English/Telugu/Hindi corpus is absent. Quality, latency, and resource scores cannot be produced.

## Fixture IDs

| Fixture ID | Language | Rate | SHA-256 |
| --- | --- | --- | --- |
| AT287-en-16000 | en | 16000 | `46a72d19966df6134aaf648142063df3d3a889bfe343f7f6f7b370c9f06cce57` |
| AT287-en-44100 | en | 44100 | `ad639e30dc5b08858fc49ca5de240887b673c49e403eb3538aebfa7cb4e05e26` |
| AT287-en-48000 | en | 48000 | `665cbb370ed580daaa6623c8b97adb5bd11f34fc8c3a6e99a57b0c2a34e5899f` |
| AT287-hi-16000 | hi | 16000 | `b07fa47617486e15c58c3101d6700f7696505199af27da6f78a5c31343a410a2` |
| AT287-hi-44100 | hi | 44100 | `f2d55a0d5dd69fa36d71c0e55198ed9e1ce83dd1e5456d423148e00353880a9f` |
| AT287-hi-48000 | hi | 48000 | `b079d09d739bf43a62e3fe89e84ea42170b648064a3238b27b13ccbf09f7e3a2` |
| AT287-te-16000 | te | 16000 | `f55ee2d1c141cc7f961e7d3c805aee04fa9d8948e0b28324e7bfb418fb043e76` |
| AT287-te-44100 | te | 44100 | `407868b863ae9fc87b4c75baa75f5720082adf5cf8d17024484b935ab3a2b3bf` |
| AT287-te-48000 | te | 48000 | `8d36fdd1c5e8e4cbff2bede509d19514310b41d74e43f2f1d6d6497d3ecf5df9` |

## Scores

| Engine | Fixture ID | Quality | Latency | Resource |
| --- | --- | --- | --- | --- |
| TinyASR via `/voice/transcribe` | AT287-en-16000 | unavailable: HTTP 409 `speech_language_not_installed` | 1 ms rejection, not a recognition score | engine RSS snapshot 75360 kB after rejections; not a per-engine score |
| TinyASR via `/voice/transcribe` | AT287-hi-16000 | unavailable: HTTP 409 `speech_language_not_installed` | 1 ms rejection, not a recognition score | not scored |
| TinyASR via `/voice/transcribe` | AT287-te-16000 | unavailable: HTTP 409 `speech_language_not_installed` | 1 ms rejection, not a recognition score | not scored |
| Android SpeechRecognizer | same corpus | unavailable: no WAV input path; live listen on emulator silence returned Idle with no transcript | not scored | not scored |
| Browser Vosk | same corpus | not run | not run | not run |
