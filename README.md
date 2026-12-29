# Vayu

A private, single-owner voice and text assistant. The verified client is Chromium on loopback. This is a development candidate with open release gates. Read [verification and limitations](docs/verification.md) before using real data.

![Light desktop conversation with a note and a temporary calendar entry](docs/screens/desktop.png)

[Mobile screenshot](docs/screens/mobile.png) · [Dark mode + floating orb](docs/screens/desktop-dark-orb.png) · [Settings](docs/screens/settings.png) · [Architecture & capability matrix](docs/architecture.md) · [Deployment](docs/deployment.md) · [Engineering log](HANDOFF.md) · [Traceability (468)](docs/traceability.md) · [Acceptance matrix (102)](docs/acceptance-matrix.md) · [3-min demo plan](docs/demo-plan.md) · [Threat model](docs/threat-model.md) · [ADRs](docs/adr.md) · [Evidence manifest](docs/evidence-manifest.md)

## Run locally

Use Python 3.12, Node 22 or newer and two terminals. Run each block from the repository root. Keep the first terminal open.

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -e 'backend[dev]'
export VAYU_PAIRING_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
uvicorn vayu_engine.api.app:app --host 127.0.0.1 --port 8420 --no-access-log
```

To use a secret manager instead, supply its random key through the environment before starting Uvicorn. Restarting with a different pairing key invalidates all previous sessions. Development uses a separate encryption key file in `.vayu_data`. Keep it with the data and restrict access to both.

```sh
cd desktop
npm ci
sh prepare-speech.sh
npm run dev -- --host 127.0.0.1
```

The optional speech step uses curl, unzip, sha256sum and tar. It downloads the [Vosk small US English 0.15 model](https://alphacephei.com/vosk/models) under Apache 2.0 and verifies a pinned checksum. The model stays out of Git.

1. Open http://127.0.0.1:1420 and enter your pairing key. Dismiss or step through the skippable onboarding card.
2. Select **Permissions**. Enable only the tools you want. Fresh stores start with all grants off.
3. Choose **Ask** (read-only), **Plan** (proposal-only, zero side effects), or **Agent** (policy-gated execution) right above the composer.
4. Click the **Floating orb** (bottom-right, or `Ctrl/⌘ + Shift + V`) to drag, expand, type, or toggle voice while staying synchronized with your main draft. System-wide always-on-top requires the Tauri desktop or Android native host.
5. Open **Settings** for all 9 sections: General, Voice (real mic device selector & level meter, TTS voice/rate, opt-in hands-free), Appearance (Light/Dark/System, density, 100/115/130% text, high contrast, reduced motion, scoped reset), Floating assistant, AI (provider check & latency), Tools & devices (pairing challenges, device revocation, capability inventory), Privacy (memory opt-out, export, wipe), Accessibility, and About/Diagnostics.
6. Press `Enter` to send, `Shift+Enter` for newline, `Escape` to cancel/interrupt, or `Ctrl/⌘ + K` to focus the command box.

## Privacy

Everyone with the pairing key controls the same private workspace. Use a separate installation, keys and data root per owner. Optional secondary account keys (`VAYU_SECONDARY_KEYS`) isolate tasks, search, and devices per account. Submitted text goes to your configured engine; raw audio never leaves the browser. Memory and state checkpoints are Fernet-encrypted at rest. Never store passwords, PINs, OTPs, API keys, or payment cards.

## Checks

```sh
. .venv/bin/activate
(cd backend && ruff check vayu_engine tests && pytest -q)
(cd desktop && npm run typecheck && npm run build && npm audit)
rustc --test desktop/src-tauri/src/safety.rs -o /tmp/vayu_safety_test && /tmp/vayu_safety_test
```

Use the [test guide](docs/verification.md) for disposable browser tests (`smoke.mjs`, `boundaries.mjs`, `diamond_e2e.mjs`), Docker health/benchmark checks, and open release gates.
