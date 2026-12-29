# Vayu

**The unseen force that moves the world.**

Vayu is a production-grade foundation for an autonomous AI action agent across **Android** (primary) and **Desktop**. Users direct Vayu with natural voice or concise text; Vayu plans, validates against a strict safety policy engine, asks explicit confirmation when impact is high, executes inside a sandboxed environment, and maintains an auditable, reversible log of every action.

---

## Architecture Overview

```
┌────────────────────────┐          ┌────────────────────────┐
│   Android Client       │          │   Desktop Client       │
│  Kotlin + Compose      │          │  Tauri (Rust + React)  │
│  • Voice Orb & Text    │          │  • Command Center      │
│  • LocalSafetyGuard    │          │  • Computer View       │
│  • AccessibilityBridge │          │  • Cmd+K Power Flows   │
└───────────┬────────────┘          └───────────┬────────────┘
            │         HTTPS / WebSocket         │
            └─────────────────┬─────────────────┘
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                Vayu Agent Orchestration Engine              │
│                      (Python / FastAPI)                     │
│                                                             │
│  1. Voice Pipeline (Low-latency STT/TTS + normalization)    │
│  2. Intent & Context Resolver (Session + Memory + Followup) │
│  3. Safety Policy Engine (Hard Blocks & Confirmation Gates) │
│  4. Structured Action Planner                               │
│  5. Sandboxed Tool Executor (Filesystem jail + Allowlist)   │
│  6. Encrypted Memory Store & Routines Scheduler             │
│  7. Immutable Audit Logger with Reversal Tokens             │
└─────────────────────────────────────────────────────────────┘
```

---

## Safety & Trust Principles

Vayu treats **safety and user trust** as non-negotiable invariants enforced across three independent layers (Android client pre-flight, Desktop Rust IPC guard, and Backend Policy Engine):

1. **Hard Blocks (Zero Exceptions)**
   - Banking, payments, wallets, UPI/wire transfers, and cryptocurrency apps or sites.
   - Password managers (1Password, Bitwarden, KeePass, LastPass, etc.).
   - Authenticator / 2FA apps (Google Authenticator, Authy, Microsoft Authenticator, etc.).
   - System security setting modifications without extraordinary verification.
   - Unapproved software or APK installation.
2. **Explicit Confirmation Gates**
   - Sending any message or email to another person (WhatsApp, Telegram, Slack, SMS, Email).
   - Deleting, overwriting, or moving critical user data.
   - Modifying shared or external resources (shared calendars, cloud drives).
   - High-volume / batch operations.
3. **Sandboxed & Reversible Execution**
   - File operations are confined to explicit workspace jails and prefer reversible trash/move over destructive deletion.
   - Network actions inside the sandbox obey strict host allowlists.
   - Every action emits an immutable audit entry with reversal metadata where possible.
4. **Zero-Credential Memory**
   - Memory fields for preferences, contacts, and projects are encrypted at rest (Fernet / AES-128-CBC + HMAC-SHA256).
   - Passwords, PINs, OTPs, seed phrases, and payment card numbers are actively rejected from memory storage.
   - Users can inspect, export, or permanently wipe all memory at any time.

---

## Repository Layout

```text
THE-VAYU/
├── README.md
├── docs/
│   └── architecture.md          # Detailed system design, 12-step execution flow, threat model
├── backend/                     # Python FastAPI orchestration engine
│   ├── pyproject.toml
│   ├── .env.example
│   ├── vayu_engine/
│   │   ├── config.py            # Environment-driven config (no hardcoded secrets)
│   │   ├── safety/
│   │   │   └── policy_engine.py # Hard blocks, confirmation gates, evasion checks
│   │   ├── models/
│   │   │   └── memory.py        # Encrypted memory, routines, permissions, tasks
│   │   ├── audit/
│   │   │   └── logger.py        # Append-only audit log + action reversal
│   │   ├── sandbox/
│   │   │   └── executor.py      # Isolated execution, FS jail, network allowlist, retries
│   │   ├── voice/
│   │   │   └── pipeline.py      # Low-latency STT/TTS contracts + correction normalization
│   │   ├── tools/
│   │   │   └── registry.py      # Messaging, Calendar, File Organizer, App, Browser adapters
│   │   ├── agent/
│   │   │   └── orchestrator.py  # 12-step execution pipeline + routine suggestions
│   │   └── api/
│   │       └── app.py           # FastAPI REST + WebSocket cross-device endpoints
│   └── tests/                   # Safety, orchestrator, memory, audit, voice tests
├── android/                     # Kotlin + Jetpack Compose Android client
│   ├── settings.gradle.kts
│   ├── build.gradle.kts
│   ├── gradle/libs.versions.toml
│   └── app/
│       ├── build.gradle.kts
│       └── src/
│           ├── main/
│           │   ├── AndroidManifest.xml
│           │   └── java/com/vayu/agent/...
│           └── test/
│               └── java/com/vayu/agent/...
└── desktop/                     # Tauri (Rust + React/TypeScript) Desktop client
    ├── package.json
    ├── tsconfig.json
    ├── vite.config.ts
    ├── index.html
    ├── src/                     # Calm dark-first multi-panel workspace
    └── src-tauri/               # Rust minimal-privilege host & safety IPC bridge
```

---

## Quick Start

### 1. Backend Agent Engine

```bash
cd backend
cp .env.example .env
pip install -e ".[dev]"
pytest
uvicorn vayu_engine.api.app:app --reload --port 8420
```

API documentation will be available locally at `http://127.0.0.1:8420/docs`.

### 2. Desktop Client (Tauri + React)

```bash
cd desktop
npm install
npm run typecheck
npm run dev        # Web UI preview
npm run tauri dev  # Full Tauri desktop app (requires Rust + system WebView deps)
```

### 3. Android Client (Kotlin + Jetpack Compose)

Open `android/` in Android Studio (Ladybug+ / JDK 21) or run unit tests via Gradle:

```bash
cd android
./gradlew testDebugUnitTest
```

### 4. Docker Compose (Hardened Self-Hosted Deployment)

Run both the sandboxed backend (`127.0.0.1:8420`) and the unprivileged web command center (`127.0.0.1:8080`) with non-root users, read-only root filesystems, and dropped Linux capabilities:

```bash
cp backend/.env.example .env
# Optional: set a persistent Fernet key in .env as VAYU_ENCRYPTION_KEY
docker compose up --build -d
docker compose ps
```

### 5. CI/CD Pipeline (GitHub Actions)

Every push and pull request to `main` runs `.github/workflows/ci.yml`:
- **Backend**: `ruff check` + full `pytest` safety, orchestrator, memory, voice, and API suite.
- **Desktop**: `npm ci`, strict `tsc --noEmit`, Vite production build, and Rust `safety.rs` unit tests.
- **Containers**: Builds hardened `backend` and `desktop-web` images and publishes them to GitHub Container Registry (`ghcr.io`) on pushes to `main`.

---

## Development Roadmap

- **Phase 1 — Foundation**: Project layout, text command loop, safety policy skeleton & hard blocks, dark-first command UI shell. *(Implemented)*
- **Phase 2 — Voice & Core Actions**: Low-latency voice pipeline, messaging confirmation gate, calendar events, reversible file organization, immutable audit log. *(Implemented)*
- **Phase 3 — Memory, Routines & Sync**: Encrypted memory store, routine scheduler, cross-platform task continuation, proactive pattern suggestions. *(Implemented foundation)*
- **Phase 4 — Hardening & Deep Integrations**: Production OS accessibility bridges, local Whisper/Piper models, signed installers & Play Store release pipelines.
