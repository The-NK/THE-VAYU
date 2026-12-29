# Vayu

A private, single-owner voice and text assistant. The verified client is Chromium on loopback. This is a development candidate with open release gates. Read [verification and limitations](docs/verification.md) before using real data.

![Light desktop conversation with a note and a temporary calendar entry](docs/screens/desktop.png)

[Mobile screenshot](docs/screens/mobile.png) · [Architecture and feature inventory](docs/architecture.md) · [Deployment](docs/deployment.md) · [Engineering log](HANDOFF.md)

## Run locally

Use Python 3.12, Node 22 or newer and two terminals. Run each block from the repository root. Keep the first terminal open.

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -e 'backend[dev]'
export VAYU_PAIRING_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
# Transfer the generated value privately before starting Uvicorn.
# On macOS, for example, use printf %s "$VAYU_PAIRING_KEY" | pbcopy
uvicorn vayu_engine.api.app:app --host 127.0.0.1 --port 8420 --no-access-log
```

To use a secret manager instead, supply its random key through the environment before starting Uvicorn. For the generated key, save it privately before starting the server or use a private local clipboard. Avoid screen sharing and shell tracing. Restarting with a different pairing key invalidates all previous sessions. Development uses a separate encryption key file in .vayu_data. Keep it with the data and restrict access to both.

```sh
cd desktop
npm ci
sh prepare-speech.sh
npm run dev -- --host 127.0.0.1
```

The optional speech step uses curl, unzip, sha256sum and tar. It downloads the [Vosk small US English 0.15 model](https://alphacephei.com/vosk/models) under Apache 2.0 and verifies a pinned checksum. The model stays out of Git. Run this step before a production build to include it. Without it, browser recognition depends on available language packs and providers. A remote speech provider requires consent on every recording. Cancel to stay local.

1. Open http://127.0.0.1:1420 and enter your pairing key. Reloading the page requires pairing again.
2. Select **Permissions**. Enable only the tools you want. Fresh stores start with all grants off. Review existing grants when upgrading.
3. Try **Write note Buy tea**, then **Delete that note**. Inspect the target and cancel or approve. Use **Undo** to reverse a supported step.
4. Enable microphone access and select **en-US**. For short calendar queries and app links, choose **Quick commands · EN** instead. This restricted English mode recognizes only the five phrases shown in the interface. Press the mic and wait until Listening appears. Dictate, review the text, then send it. Press Escape to interrupt or Ctrl/Command K to return to the command field.
5. Try **Schedule Reading at 18:00 then list events**. Events last until the engine restarts. **Remind me in 5 minutes to stretch** creates a visible alert only in the current tab.

## Privacy

Everyone with the pairing key controls the same private workspace. Use a separate installation, keys and data root per owner. Avoid entering secrets. Submitted text goes to your configured engine. It stays in process memory until cleared or restarted. Explicit notes and trash are plaintext files in the isolated engine workspace. Delete history and wipe memory separately. Neither removes note files, trash, calendar events or audit records. For sensitive data use encrypted volumes and a defined retention policy.

## Checks

```sh
. .venv/bin/activate
(cd backend && ruff check . && pytest -q)
(cd desktop && npm run build && npm audit)
```

Use the [test guide](docs/verification.md) for disposable browser tests, recorded speech and the Docker benchmark.
