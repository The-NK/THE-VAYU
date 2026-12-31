# Local TinyASR speech

TinyASR recognises Hindi, Hinglish, Telugu and English on the PC that runs the engine. It is off until you set `VAYU_SPEECH_DIR`. It never sends audio to a provider and never runs a command from speech: the text is a draft until you send it. Vosk stays the browser's own English recogniser. Use a trusted local build only. A shared library executes with your privileges.

## Turn on dictation

1. Build the library for your system, using one of the two sections below.
2. Create a folder that only you can write to. Copy the library into it as `tinyasr.dll` on Windows or `libtinyasr.so` on Linux.
3. Install the packs you want into the same folder, using **Select a pack** below: `en-es-it-pt.tzf.gz` for English, `hi-mr-ur.tzf.gz` for Hindi and Hinglish, and `ta-te-kn-ml.tzf.gz` for Telugu. The installer adds the voice activity model.
4. Set `VAYU_SPEECH_DIR` to that folder and restart the engine. Only languages whose pack is installed are offered.
5. In the app, allow the microphone in **Permissions**, choose the language and select **Dictate**.

A recording can be up to 30 seconds. In the installed app, the text appeared 3.4 to 3.7 seconds after the last sound, including 1.45 seconds of waiting for silence.

## Measured accuracy

Measured on 30 December 2026 on the Windows Server 2022 virtual machine with 4 virtual CPUs, TinyASR `c2e03f2` (ABI 10) and the pinned packs. No microphone was involved. Case and punctuation are ignored. Spelling variants count as errors.

Native speakers, 20 clips per language from the test split of [FLEURS](https://huggingface.co/datasets/google/fleurs) (CC BY 4.0):

| Language | Word error rate | Character error rate | Empty results | Time per clip, p50 | p95 |
|---|---:|---:|---:|---:|---:|
| English | 9.1% | 5.3% | 0 | 0.78 s | 0.88 s |
| Hindi | 10.1% | 6.4% | 0 | 1.09 s | 1.57 s |
| Telugu | 16.9% | 3.0% | 0 | 1.30 s | 2.04 s |

The time covers loading the pack and recognising a clip of about 11 seconds. The CPUs were otherwise idle. Five of the 20 Hindi clips contain numbers. Every value was right, but three number words came back as digits (11, 16 and 5), which count as errors.

Synthetic voices:

- **The three original CE-082 sentences.** English had no errors with any voice. Hindi had none with Kokoro voices. Telugu had two words joined into one (ఈరోజు) in one of four Piper clips in file mode and two of four in stream mode. With the robotic eSpeak voice, Hindi comes back empty and Telugu comes back empty or incomplete. A voice of that kind probably explains the earlier failure, but the engine used for the first test was not recorded.
- **Hinglish, 32 clips.** The Hindi pack in stream mode had a 23.6% word error rate and no empty results. The English pack had 72.2%, so Vayu uses the Hindi pack.
- **Spoken PC commands**, from voice to the right action, on clips not used for tuning: 36 of 40 in Hindi and 32 of 42 in Telugu, at different speeds or with 15 dB noise. No miss became a different valid action.

These figures don't promise the same accuracy with your voice, room or microphone.

## Reproduce the Windows build

Fetch the source as in the Linux section, then run this in PowerShell with Rust and the Visual Studio C++ build tools installed:

```powershell
rustc --edition=2024 --crate-type cdylib --crate-name tinyasr --cfg 'feature=\"std\"' --cfg 'feature=\"c-api\"' -C opt-level=3 -C panic=abort src/lib.rs -o tinyasr.dll
Get-FileHash tinyasr.dll
```

## Reproduce the Linux build

The source is [dkaraush/tinyasr](https://github.com/dkaraush/tinyasr/tree/c2e03f26442ab2e4b9e14c3919a85eede2f86d84). Use an empty working directory outside the repository. The tested compiler was Rust 1.101.0 on x86_64-unknown-linux-gnu. The C interface must report ABI 10.

```sh
git init tinyasr
cd tinyasr
git remote add origin https://github.com/dkaraush/tinyasr.git
git fetch --depth=1 --filter=blob:none origin c2e03f26442ab2e4b9e14c3919a85eede2f86d84
git restore --source=FETCH_HEAD -- src include LICENSE Cargo.toml
rustc --edition=2024 --crate-type cdylib --crate-name tinyasr \
  --cfg 'feature="std"' --cfg 'feature="c-api"' -C opt-level=3 -C panic=abort \
  src/lib.rs -o libtinyasr.so
sha256sum libtinyasr.so
```

## Select a pack

From the Vayu backend folder, use the first command to check disk requirements. The second explicitly downloads the selected pack and Silero VAD. Use a fresh folder for each model revision. The installer verifies the compressed lengths, hashes and bounded decompression before linking each file. It leaves existing files intact. An interrupted transfer starts again on retry. The filesystem must support hard links.

```sh
python -m vayu_engine.voice.install_pack ./packs en-es-it-pt.tzf.gz
python -m vayu_engine.voice.install_pack ./packs en-es-it-pt.tzf.gz --download
python -m vayu_engine.voice.tinyasr /path/to/libtinyasr.so ./packs en-es-it-pt.tzf.gz en /path/to/sample.wav
```

Use a 16 kHz mono PCM16 WAV up to ten minutes. The output contains the model's language codes and timed words. Protect stdout as transcript data. The CLI checks the pack again before inference. Keep the previous working folder until a local probe succeeds. No automatic pack switching, resumable transfer, uninstall manager or native UI is included.

## Provenance and release boundary

The 38 ASR archives and VAD in `voice/pins.py` use [TelegramMessenger/TinyASR](https://huggingface.co/TelegramMessenger/TinyASR/tree/0b8ad96c026b90e3d47e20fa2b3d7b0c87a68239/models) LFS metadata. The English, Hindi and Telugu packs were loaded and tested here. Upstream declares Apache-2.0 for TinyASR and models, MIT for Silero VAD, YODAS v3 training attribution and a separate Uzbek credit. See the [upstream notices](https://github.com/dkaraush/tinyasr/blob/c2e03f26442ab2e4b9e14c3919a85eede2f86d84/README.md#license). No weights or native binaries are committed. Distribution remains blocked pending independent license and notice review.
