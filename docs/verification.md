# Vayu Verification Report (v0.3.0 Supreme Candidate)

**Branch:** `vayu/private-voice` · **Release Gate Decision:** **`NOT READY`**

All software, API, security, research, UI, container, and dependency checks supported in this headless Linux environment passed. The release gate stays **`NOT READY`** until the blocked native, hardware, manual accessibility, and owner-approved live staging checks listed in `docs/native-blocker-runbook.md` are completed.

## Verified Results Summary
- **Backend (`backend/`)**: `ruff check vayu_engine tests` → **0 errors**; `pytest -v` → **52/52 passed** (4.56s), including live Wikipedia API retrieval (`test_at131_at132_live_wikipedia_research`), 27-key & 150-key dynamic env discovery, salted HMAC dedup, optimistic concurrency race, SSRF/XSS/prompt-injection guards, safe AST `Decimal` calculator, SHA-256 verified artifact generation, jailed scoped code inspector, assistant privilege isolation, and search-then-action confirmation separation.
- **Desktop Typecheck, Build & Audit (`desktop/`)**: `tsc --noEmit` → **0 errors**; `vite build` → clean (`254.18 kB` JS / `77.07 kB` gzip, `15.17 kB` CSS); `npm audit` → **0 vulnerabilities**.
- **Python Dependency Audit**: `pip-audit --skip-editable` → **0 known vulnerabilities**.
- **Secret Scan**: `git grep` + `rg` over `desktop/dist` → **0 hits**.
- **Tauri Rust Unit Tests (`desktop/src-tauri/src/`)**: `safety.rs` **4/4 passed**; `window.rs` **3/3 passed** (compiled standalone without `serde` derive crates; full Tauri binary remains blocked without `webkit2gtk-4.1`/Windows host).
- **Playwright Browser E2E (Chromium)**:
  - `smoke.mjs`: **PASSED** (0 axe violations)
  - `boundaries.mjs`: **PASSED**
  - `diamond_e2e.mjs`: **PASSED** (0 errors, 0 axe violations, 0 overflow incl. `en-XA`, 320px, 130%)
  - `supreme_e2e.mjs`: **PASSED** (0 errors, 0 axe violations, 0 overflow): non-owner `user_b` UI hides Owner AI Vault & gets HTTP `403`, owner write-only vault lifecycle (zero raw secrets in DOM/`localStorage`), Settings search (`R74.05`), Command Palette (`Ctrl+Shift+P`), live Wikipedia research with distinct Answer/Evidence & persisted filter, XSS check, and `AT-100` controlled 600ms slow-network (`samples=839,849,850,854,866ms`, **`p50=850ms`, `p95=866ms`**).
- **Docker Production Containers**:
  - `vayu-engine:supreme` (`sha256:d9bc1734cf868eb45ddcbcb32c6d3505f9434719bba642bed9d28060f39eb2e6`): `/health` `version: "0.3.0"`, `/ready` `checkpoint_ok: true`, `401 /tasks`, `403 /auth/register`, `403 /owner/credentials` for `user_b`.
  - `vayu-desktop-web:supreme` (`sha256:8c1146e43b855dca2286f31d95f5a8c70dee3a23b74af6eb5dd17bf705a1824e`): `--read-only` `/healthz` `ok`.
  - `docker compose config -q`: **OK**.

## Dual-Denominator Verification Totals
| Matrix | Original Track | Supreme Addendum | Combined Total |
|---|---|---|---|
| **Requirements (`docs/traceability.md`)** | **387 / 468** VERIFIED (51 impl-not-ver, 30 blocked) | **202 / 216** VERIFIED (14 blocked) | **589 / 684** VERIFIED (P0: 337/378, P1: 252/306) |
| **Acceptance (`docs/acceptance-matrix.md`)** | **73 / 102** VERIFIED (29 blocked) | **51 / 61** VERIFIED (10 blocked) | **124 / 163** VERIFIED (39 blocked, 0 failed, 0 not run) |

## Remaining Blocked Gates (See `docs/native-blocker-runbook.md`)
1. **Windows native Tauri build, MSI/NSIS checksum, always-on-top & multi-monitor unplug** (`AT-003`, `AT-041..044`, `AT-097`, `AT-153`, `AT-155`).
2. **Android Gradle build & physical device test** — Maven Central HTTP `429 Too Many Requests` on VM (`AT-004`, `AT-046..049`, `AT-098`, `AT-154`, `AT-156`).
3. **Physical microphone/headset/Bluetooth audio & optional Vosk download** (`AT-018`, `AT-020..024`, `AT-026..033`, `AT-157`).
4. **Manual screen-reader audits (NVDA & TalkBack)** (`AT-013`, `AT-158`, `AT-159`).
5. **Owner-approved live cloud provider & Render staging deployment** (`AT-160`, `AT-161`, `AT-163`).
