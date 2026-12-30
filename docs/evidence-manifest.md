# Windows control, HTTPS pairing and local speech · 30 December 2026

Everything in this section ran on a Windows Server 2022 virtual machine with one 1024x768 monitor and no sound device. It is not evidence for a physical PC, phone, microphone or second monitor. Older sections below are history.

| Check | Result |
|---|---|
| Backend `pytest` and `ruff` | 229 passed, ruff clean. The baseline at `6ca196e` was 131 |
| Desktop TypeScript and build | Clean |
| Rust unit tests | 13 passed |
| Rust live tests, `desktop/src-tauri/live/live.ps1` | 5 passed against Notepad, Calculator and a fixture app |
| Browser scripts | `smoke`, `boundaries`, `diamond_e2e`, `supreme_e2e`, `beast_e2e`, `voice_lifecycle`, `pairing_lifecycle`, `reminder_lifecycle` and `speech_e2e` (Hindi and Telugu) passed. `boundaries` must run after `smoke` on the same engine, because `smoke` grants the microphone |
| Android unit tests and debug build | 16 passed, 1 skipped. The skipped test needs a live engine and passed separately |
| `detect-secrets` 1.5.0 on changed files | 1 match, a policy category name. The test pairing key is not in the history |

## What each new ledger status rests on

| IDs | Evidence |
|---|---|
| BX-049, BX-053 | "open notepad" started the registered app. "open photoshop" reported that no such app is available. Two windows of the same app were refused as ambiguous |
| BX-051, BX-059 | Closing Notepad with unsaved text left its save question open, forced nothing and reported that Notepad was still open. Typing was then refused until the question was answered |
| BX-052, BX-055 | Fixture buttons changed the state they should. "click File in notepad" opened the menu, seen in a screenshot |
| BX-056 | 10 steps down moved Notepad 30 lines and 4 steps up moved it back 12, seen in the recording |
| BX-057, BX-054 (partial), BX-047 (partial) | Approved text arrived exactly, in English, Hindi and Telugu. Password fields, payment buttons, one-time codes, PowerShell, Command Prompt and Services were refused. Elevated dialogs, a locked session and other users' processes were not tested |
| BX-060 | Three runs of a 900-character typing step followed by "open paint". The last character arrived 25, 69 and 119 ms after `Esc`. Nothing more arrived in the next 3.9 seconds. Paint never opened and its step was marked skipped |
| BX-061, BX-062 | Notepad and Paint each took half of the 1024x728 work area. Paint was minimized and came back to the same place |
| BX-045, BX-050 (partial) | Ambiguous controls and windows are refused with a count. The app does not list the choices yet |
| AT-041, AT-042, AT-044 | Windows' own window state followed both settings, and both survived a restart. In three drags, the control was 0 px from the pointer, stopped at a screen edge and kept its place after a restart |
| AT-323, R35.01, R35.07, R140.04 | `test_pairing_challenge_revocation_and_account_isolation` and `test_expired_pairing_code_pairs_nothing` |
| R31.03, R31.09 | Tauri grants only named commands. `test_blocked_targets`, `test_no_permission_or_no_pc_never_looks_done` and `live_4_refusals` |
| CE-082, AT-293, EXEC-122, EXEC-123, R130.03, R130.09 | The accuracy tables in [local speech](tinyasr-local.md) |
| R130.08, R131.02, R131.05 | A transcript is a draft and runs nothing (`speech_e2e`). TinyASR was compiled with the Windows toolchain and runs in a child process |

Strict counts, from `strict-verification.csv`. These are verified checks, not implementation percentages.

| Family | Before | Now | Total |
|---|---:|---:|---:|
| R | 27 | 37 | 1440 |
| AT | 9 | 14 | 385 |
| EXEC | 20 | 22 | 342 |
| CE | 31 | 32 | 140 |
| BX | 6 | 17 | 162 |
| WQ | 4 | 4 | 528 |

---

# Vayu Evidence Manifest (v0.4.0 Beast-Class Universal Candidate)

Generated on branch `vayu/private-voice`. No real secrets, tokens, or personal credentials appear in any artifact listed below.

## Automated Test Suites & Audits
| Artifact / Command | Result | Scope |
|---|---|---|
| `backend` `ruff check vayu_engine tests` | **0 errors** | Python lint & formatting |
| `backend` `pytest -v` | **71 / 71 passed** (11.34s) | `test_diamond_elite.py`, `test_supreme.py`, `test_universal.py`, `test_beast_class.py` (incl. live `en.wikipedia.org` search & live `https://docs.python.org/3/` retrieval) |
| `desktop` `npm run typecheck` | **0 errors** | TypeScript strict check |
| `desktop` `npm run build` | **0 errors** | `dist/assets/index-D8pMeUiI.js` (261.89 kB / 78.97 kB gzip), `index-Dg7nIr_N.css` (15.25 kB) |
| `desktop` `npm audit` | **0 vulnerabilities** | Frontend npm dependency audit |
| `.venv/bin/pip-audit --skip-editable` | **0 known vulnerabilities** | Python dependency audit |
| `rustc --test` (`safety.rs` + `window.rs`) | **7 / 7 passed** | 4 safety guard + 3 multi-monitor geometry tests |
| `desktop/smoke.mjs` | **PASSED** (0 axe violations) | Pairing, core flows, offline handling, WCAG 2.5.3 label-content-name match |
| `desktop/boundaries.mjs` | **PASSED** | Denied mic, cancel, approval, undo, filter, logout |
| `desktop/diamond_e2e.mjs` | **PASSED** (0 axe, 0 overflow, 0 errors) | Modes, orb drag, 9 settings sections, `en-XA`, 320px, 130%, `Ctrl+K` |
| `desktop/supreme_e2e.mjs` | **PASSED** (0 axe, 0 overflow, 0 errors) | Non-owner 403/UI hide, Owner AI Vault lifecycle, Settings search, `role="option"` Command Palette, live Wikipedia research, XSS check, `AT-100` 600ms slow-network (`samples=846,846,850,851,860ms`, `p50=850ms`, `p95=860ms`) |
| `desktop/beast_e2e.mjs` | **PASSED** (0 axe, 0 overflow, 0 errors) | Honest general-search banner, calc+Copy, privacy toggle, New topic, palette no-admin/disabled/Escape focus restore, Deep outline+Pin+Re-synthesize (`rev 2`), live `https://docs.python.org/3/` reader, 320px axe clean |
| Secret scan (`git grep` + `rg desktop/dist`) | **0 hits** | Tracked source & built production bundle |

## Container Images & Local Loopback Benchmarks
| Image | Digest | Smoke Checks & Measurements |
|---|---|---|
| `vayu-engine:beast` | `sha256:3482b65ca827399d670ee5ac8674faa6868fedf6b15bf3c16657da3512fa6a23` | Cold start **2,083 ms**; `/health` `version: "0.4.0"`; `/ready` `checkpoint_ok: true`; `/version` `compatible: true` (`0.3.0` client); `401 /tasks`; `403 /auth/register`; `403 /owner/credentials` (`user_b`); `/research/providers` `general_web_search_enabled: false`; `skills_count: 9`; warm 200-req `/skills`: **`p50=1.83 ms`, `p95=2.28 ms`, `max=23.59 ms`**; RSS **`44.61 MiB → 44.59 MiB`** |
| `vayu-desktop-web:beast` | `sha256:87a8ea794dc41558282b8bb679e91c629057605e017c986caadb899aec276188` | `--read-only` `/healthz` `ok` |
| `docker compose config -q` | **OK** | Validated with synthetic env keys |

*Prior Phase 2 digests retained for rollback reference: `vayu-engine:supreme` (`sha256:d9bc1734...`), `vayu-desktop-web:supreme` (`sha256:8c1146e4...`).*

## Visual Screenshots (`docs/screens/`)
- `docs/screens/beast-home.png` — v0.4.0 desktop home (privacy toggle, New topic, task status filter)
- `docs/screens/command-palette.png` — Upgraded Command Palette (`role="listbox"`, keyboard nav, disabled native launch reason, zero admin key actions for non-owner)
- `docs/screens/research-workbench.png` — Honest provider banner (`General web search: not configured`), `Quick`/`Standard`/`Deep` presets, direct `Read URL`, expandable evidence drawer with `Pin`/`Exclude`/`Re-synthesize`
- `docs/screens/owner-vault.png` — Owner AI Vault (owner-only, masked hint, Tavily/Brave options, zero raw secrets)
- `docs/screens/research.png` — Grounded live Wikipedia research (distinct Answer & Retrieved Evidence cards)
- `docs/screens/desktop.png`, `desktop-dark-orb.png`, `mobile.png`, `settings.png` — Refreshed Phase 1/2 screens

## Traceability & Runbook Documents
- `docs/traceability.md` — 4 separate tracks + combined: **387/468** orig, **202/216** Supreme, **150/171** Universal, **257/270** Beast-Class → **996/1,125** combined (`51` `IMPLEMENTED_NOT_VERIFIED`, `78` `BLOCKED`)
- `docs/acceptance-matrix.md` — 4 separate tracks + combined: **73/102** orig, **51/61** Supreme, **39/51** Universal, **58/66** Beast-Class → **221/280** combined (`59` `BLOCKED`, `0` `FAILED`, `0` `NOT_RUN`)
- `docs/native-blocker-runbook.md` — Operator steps for Windows Tauri, Android Gradle HTTP 429/device, physical audio, manual NVDA/TalkBack, Tavily/Brave key setup (`AT-164`/`AT-210`), and owner-approved staging/rollback (`AT-270`)
- `docs/architecture.md` (4-platform `R123.01` matrix), `docs/threat-model.md`, `docs/adr.md`, `docs/demo-plan.md`
