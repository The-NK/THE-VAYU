# Vayu Verification Report (v0.4.0 Beast-Class Universal Candidate)

> The newest results are in the [evidence manifest](evidence-manifest.md). They replace the statements below that Windows control, always-on-top and the Windows and Android builds are unverified, but only for a virtual machine. The text below is history.

**Branch:** `vayu/private-voice` · **Release Gate Decision:** **`NOT READY`**

All software, API, research, skill, exporter, SQLite integrity, UI, container, security, and dependency checks supported in this headless Linux environment passed. The release gate stays **`NOT READY`** until the blocked general web search key, Windows/Android native hosts, bulk file rename/move engine, physical audio, manual screen-reader audits, and owner-approved live staging/rollback checks listed in `docs/native-blocker-runbook.md` are completed.

## Verified Results Summary
- **Backend (`backend/`)**: `ruff check vayu_engine tests` → **0 errors**; `pytest -v` → **71/71 passed** (11.34s), covering Diamond Elite, Supreme, Universal (`test_universal.py`), and Beast-Class (`test_beast_class.py`), including live `en.wikipedia.org` search, live `https://docs.python.org/3/` HTML retrieval with `sec_N/p_M` locators, redirect/SSRF/oversize/decompression-bomb guards, malformed search normalization, citation support checks, `SkillRegistry` validation & task budgets, fixed-point `Decimal` CSV analysis & zero-baseline SVG charts, real pure-Python PDF 1.4 & OpenXML `.xlsx` (formula-sanitized + `=SUM(...)`) & overflow-splitting HTML slide exporters, safe-copy SHA-256 preservation, honest unsupported-format rejection, account-scoped notes/conversations, source pin/exclude/resynthesize revisions (`rev 2`), incomplete/region-mismatch option comparisons, mixed-script preservation, SQLite WAL `verify_integrity()`, atomic approvals, recurring schedules with slot dedup, coalesced notifications, encrypted backup/restore, `/version` compatibility handshake, and owner red-team checks.
- **Desktop Typecheck, Build & Audit (`desktop/`)**: `tsc --noEmit` → **0 errors**; `vite build` → clean (`dist/assets/index-D8pMeUiI.js` `261.89 kB` / `78.97 kB` gzip, `index-Dg7nIr_N.css` `15.25 kB`); `npm audit` → **0 vulnerabilities**.
- **Python Dependency Audit**: `pip-audit --skip-editable` → **0 known vulnerabilities**.
- **Secret Scan**: `git grep` + `rg` over `desktop/dist` → **0 hits**.
- **Tauri Rust Unit Tests (`desktop/src-tauri/src/`)**: `safety.rs` **4/4 passed**; `window.rs` **3/3 passed** (compiled standalone without `serde` derive crates; full Tauri binary remains blocked without `webkit2gtk-4.1`/Windows host).
- **Playwright Browser E2E (Chromium — 5 / 5 PASSED, 0 page errors, 0 `axe-core` violations, 0 horizontal overflow incl. `320px`, `en-XA`, `130%`)**:
  - `smoke.mjs`: **PASSED** (WCAG 2.5.3 `label-content-name-mismatch` fixed on `Hide private previews` / `Show private previews`)
  - `boundaries.mjs`: **PASSED**
  - `diamond_e2e.mjs`: **PASSED**
  - `supreme_e2e.mjs`: **PASSED** (updated for `role="option"` palette; `AT-100` 600ms slow-network `samples=846,846,850,851,860ms`, **`p50=850ms`, `p95=860ms`**)
  - `beast_e2e.mjs`: **PASSED** (honest general-search banner, calc+Copy, privacy toggle, New topic, palette no-admin/disabled/Escape focus restore, Deep outline+Pin+Re-synthesize `rev 2`, live `https://docs.python.org/3/` reader, 320px axe clean)
- **Visual Inspection**: All 3 new screenshots (`docs/screens/beast-home.png`, `docs/screens/command-palette.png`, `docs/screens/research-workbench.png`) visually inspected and clean.
- **Docker Production Containers (`beast` tags)**:
  - `vayu-engine:beast` (`sha256:3482b65ca827399d670ee5ac8674faa6868fedf6b15bf3c16657da3512fa6a23`): cold start **`2,083 ms`**; `/health` `version: "0.4.0"`; `/ready` `checkpoint_ok: true`; `/version` `compatible: true` (`0.3.0` client); `401 /tasks`; `403 /auth/register`; `403 /owner/credentials` (`user_b`); `/research/providers` `general_web_search_enabled: false`; `skills_count: 9`.
  - **200-req warm loopback benchmark (`/skills`, under 240 req/min rate limit)**: **`p50=1.83 ms`, `p95=2.28 ms`, `max=23.59 ms`**; RSS **`44.61 MiB → 44.59 MiB`** (zero growth). *Loopback container metrics do not imply production staging latency.*
  - `vayu-desktop-web:beast` (`sha256:87a8ea794dc41558282b8bb679e91c629057605e017c986caadb899aec276188`): `--read-only` `/healthz` `ok`.
  - `docker compose config -q`: **OK**.

## 4-Track Verification Totals (+ Combined)
| Matrix | Original (`R01–R52` / `AT-001–102`) | Supreme (`R53–R76` / `AT-103–163`) | Universal (`R77–R95` / `AT-164–214`) | Beast-Class (`R96–R125` / `AT-215–280`) | Combined Total |
|---|---|---|---|---|---|
| **Requirements (`docs/traceability.md`)** | **387 / 468** (51 impl-nv, 30 blocked) | **202 / 216** (14 blocked) | **150 / 171** (21 blocked) | **257 / 270** (13 blocked) | **996 / 1,125** (`51` impl-nv, `78` blocked; P0 `498/567`, P1 `498/558`) |
| **Acceptance (`docs/acceptance-matrix.md`)** | **73 / 102** (29 blocked) | **51 / 61** (10 blocked) | **39 / 51** (12 blocked) | **58 / 66** (8 blocked) | **221 / 280** (`59` blocked, `0` failed, `0` not run) |

## Remaining Blocked Gates (See `docs/native-blocker-runbook.md`)
1. **General paid web search API key (Tavily or Brave)** (`AT-164`, `AT-167`, `AT-168`, `AT-169`, `AT-210`; `R78.01`, `R78.07`).
2. **Windows native Tauri build, MSI/NSIS checksum, always-on-top & multi-monitor unplug** (`AT-003`, `AT-041..044`, `AT-097`, `AT-153`, `AT-155`, `AT-207`).
3. **Android Gradle build & physical device test** — Maven Central HTTP `429 Too Many Requests` on VM (`AT-004`, `AT-046..049`, `AT-098`, `AT-154`, `AT-156`, `AT-208`).
4. **Physical microphone/headset/Bluetooth audio, voice latency & optional live vision model** (`AT-018`, `AT-020..024`, `AT-026..033`, `AT-157`, `AT-204`, `AT-206`, `AT-268`).
5. **Manual screen-reader audits (NVDA & TalkBack)** (`AT-013`, `AT-158`, `AT-159`, `AT-209`, `AT-274`, `AT-275`).
6. **Client-side bulk file rename/move preview & conflict rollback engine** (`AT-237`, `AT-238`, `AT-239`; `R108.05`, `R108.06`, `R108.09`).
7. **Owner-approved live cloud provider, Render staging deployment, pairing & rollback test** (`AT-160`, `AT-161`, `AT-163`, `AT-211`, `AT-214`, `AT-270`, `AT-280`).
