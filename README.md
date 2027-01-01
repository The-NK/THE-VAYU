# Vayu

A private, single-owner voice and text assistant (`v0.4.0`). The verified client is Chromium on loopback. This is a development candidate with open release gates (`NOT READY`). Read [verification and limitations](docs/verification.md) before using real data.

![v0.4.0 desktop home with privacy toggle, New topic, and task status filter](docs/screens/beast-home.png)

[User quick start](docs/user-quick-start.md) · [Capability boundaries](docs/capability-boundaries.md) · [Command palette](docs/screens/command-palette.png) · [Research workbench](docs/screens/research-workbench.png) · [Owner AI Vault](docs/screens/owner-vault.png) · [Grounded Research](docs/screens/research.png) · [Dark mode + floating orb](docs/screens/desktop-dark-orb.png) · [Mobile screenshot](docs/screens/mobile.png) · [Settings](docs/screens/settings.png) · [Architecture & capability matrix](docs/architecture.md) · [Deployment](docs/deployment.md) · [Engineering log](HANDOFF.md) · [Traceability (1,125)](docs/traceability.md) · [Acceptance matrix (280)](docs/acceptance-matrix.md) · [Native blocker runbook](docs/native-blocker-runbook.md) · [3-min demo plan](docs/demo-plan.md) · [Threat model](docs/threat-model.md) · [ADRs](docs/adr.md) · [Evidence manifest](docs/evidence-manifest.md)

## Run locally

Use Python 3.12, Node 22 or newer and two terminals. Run each block from the repository root. Keep the first terminal open.

```sh
python3 -m venv .venv
. .venv/bin/activate
pip install -e 'backend[dev]'
export VAYU_PAIRING_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
uvicorn vayu_engine.api.app:app --host 127.0.0.1 --port 8420 --no-access-log
```

To use a secret manager instead, supply its random key through the environment before starting Uvicorn. Restarting with a different pairing key invalidates all previous sessions. Development uses a separate encryption key file in `.vayu_data` alongside WAL SQLite (`vayu_state.db`). Keep it with the data and restrict access to both.

```sh
cd desktop
npm ci
sh prepare-speech.sh
npm run dev -- --host 127.0.0.1
```

The optional speech step uses curl, unzip, sha256sum and tar. It downloads the [Vosk small US English 0.15 model](https://alphacephei.com/vosk/models) under Apache 2.0 and verifies a pinned checksum. The model stays out of Git.

1. Open http://127.0.0.1:1420 and enter your pairing key. Dismiss or step through the skippable onboarding card.
2. Select **Permissions**. Enable only the tools you want. Fresh stores start with all grants off.
3. Choose **Ask** (read-only), **Plan** (proposal-only, zero side effects), **Agent** (policy-gated execution), or **Research** (honest provider status banner, `Quick`/`Standard`/`Deep` presets, SSRF-guarded live Wikipedia & direct public HTTPS/PDF URL reading, and expandable evidence drawer with `Pin`/`Exclude`/`Re-synthesize`).
4. Click the **Floating orb** (bottom-right, or `Ctrl/⌘ + Shift + V`) to drag, expand, type, or toggle voice while staying synchronized with your main draft. System-wide always-on-top requires the Tauri desktop or Android native host.
5. Open **Settings** (searchable via `Search settings`) for General, Voice, Appearance, Floating assistant, AI, **Owner AI Vault** (owner-only, write-only encrypted credential registry supporting `Tavily Search` / `Brave Search` and LLM keys with re-authentication, dynamic N-key env discovery, rotation, catalog toggles, and estimated spend caps), Tools & devices, Privacy, Accessibility, and About/Diagnostics (`Vayu v0.4.0`, `/version`, SQLite integrity).
6. Press `Enter` to send, `Shift+Enter` for newline, `Escape` to cancel/interrupt, `Ctrl/⌘ + K` to focus the command box, or `Ctrl/⌘ + Shift + P` for the keyboard-navigable **Command Palette** (`role="listbox"`, focus restore on Escape, disabled native launch reason, zero admin actions for non-owners).

## Control this PC, pair a phone and dictate in Hindi or Telugu

These need the Windows app, built with `npx @tauri-apps/cli@2 build` in `desktop` or taken from the native build workflow. They were tested on a Windows Server 2022 virtual machine, not on a physical PC or phone.

**PC control.** In **Permissions**, the owner grants **PC control**, then selects **Turn on** in the app. It turns off each time the app closes. Vayu can open, arrange and close apps, scroll, click and type. Typing, clicking and closing always ask first. `Esc` stops the current action, `Ctrl+Alt+X` stops it and turns PC control off, and `Ctrl+Alt+V` opens the floating control. Other apps must be allowed one by one. Command shells, administration tools, password managers and payment buttons stay blocked.

**Study space.** Say or type "set up my study space", or the same in Telugu or Hindi, to put a browser and Notepad side by side. Vayu shows the plan first. You can choose between matching windows, swap sides, approve, stop and undo. If a reply is lost, **Verify current state** asks the PC what happened and never repeats the move. Undo still works after Vayu closes and opens again, once you connect and turn PC control on. A window you moved yourself stays where it is.

**Phone over HTTPS.** Set `VAYU_PAIRING_KEY`, then start the engine with `python -m vayu_engine.serve --lan` from `backend`. The app shows a QR code and a separate one-time code. The phone trusts only the certificate named in that link, so nothing is installed in Windows or Android. Without `--lan`, the engine is reachable only from this PC.

**Local dictation.** Set `VAYU_SPEECH_DIR` to a folder with a trusted TinyASR library and its packs, as described in [local speech](docs/tinyasr-local.md). The microphone list then offers English, Hindi with Hinglish, and Telugu. Audio stays on this PC and the text is a draft until you send it.

## Privacy

The primary `VAYU_PAIRING_KEY` authenticates the sole **owner** (`role: "owner"`). Optional `VAYU_SECONDARY_KEYS` authenticate non-owner users (`role: "user"`) who are strictly isolated from `/owner/*` routes (`HTTP 403`) and cannot see Owner AI Vault UI. Public registration (`POST /auth/register`) always returns `HTTP 403`. Raw API keys are write-only, never returned in reads or client storage, and never exposed to assistant chat. Memory, checkpoints, and SQLite backups are Fernet-encrypted at rest.

## Checks

```sh
. .venv/bin/activate
(cd backend && ruff check vayu_engine tests && pytest -q)
(cd desktop && npm run typecheck && npm run build && npm audit)
rustc --test desktop/src-tauri/src/safety.rs -o /tmp/vayu_safety_test && /tmp/vayu_safety_test
```

Use the [verification report](docs/verification.md) for disposable browser tests (`smoke.mjs`, `boundaries.mjs`, `diamond_e2e.mjs`, `supreme_e2e.mjs`, `beast_e2e.mjs`), Docker `beast` health/RSS benchmarks, and open release gates ([native blocker runbook](docs/native-blocker-runbook.md)).
