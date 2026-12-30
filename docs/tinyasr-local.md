# Local TinyASR file recognition

This opt-in Python CLI processes one WAV on the machine running it. It has no HTTP route. It does not replace Vosk, send audio to a provider, run commands from speech or enable live microphone capture. Use a trusted local build only. A shared library executes with your privileges.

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

The 38 ASR archives and VAD in `voice/pins.py` use [TelegramMessenger/TinyASR](https://huggingface.co/TelegramMessenger/TinyASR/tree/0b8ad96c026b90e3d47e20fa2b3d7b0c87a68239/models) LFS metadata. Only the English/Spanish/Italian/Portuguese pack was loaded here. Only English speech was tested. Upstream declares Apache-2.0 for TinyASR and models, MIT for Silero VAD, YODAS v3 training attribution and a separate Uzbek credit. See the [upstream notices](https://github.com/dkaraush/tinyasr/blob/c2e03f26442ab2e4b9e14c3919a85eede2f86d84/README.md#license). No weights or native binaries are committed. Distribution remains blocked pending independent license and notice review.
