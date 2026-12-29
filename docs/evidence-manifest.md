# Vayu Evidence Manifest (v0.3.0 Supreme Candidate)

Generated on branch `vayu/private-voice`. No real secrets, tokens, or personal credentials appear in any artifact listed below.

## Automated Test Suites & Audits
| Artifact / Command | Result | Scope |
|---|---|---|
| `backend` `ruff check vayu_engine tests` | **0 errors** | Python lint & formatting |
| `backend` `pytest -v` | **52 / 52 passed** (4.56s) | Includes `test_diamond_elite.py` + `test_supreme.py` (incl. live Wikipedia API) |
| `desktop` `npm run typecheck` | **0 errors** | TypeScript strict check |
| `desktop` `npm run build` | **0 errors** (2.96s) | `dist/assets/index-CeO40WBp.js` (254.18 kB / 77.07 kB gzip), CSS 15.17 kB |
| `desktop` `npm audit` | **0 vulnerabilities** | Frontend npm dependency audit |
| `.venv/bin/pip-audit --skip-editable` | **0 known vulnerabilities** | Python dependency audit |
| `rustc --test` (`safety.rs` + `window.rs`) | **7 / 7 passed** | 4 safety guard + 3 multi-monitor geometry tests |
| `desktop/smoke.mjs` | **PASSED** (0 axe violations) | Pairing, core flows, offline handling |
| `desktop/boundaries.mjs` | **PASSED** | Denied mic, cancel, approval, undo, filter, logout |
| `desktop/diamond_e2e.mjs` | **PASSED** (0 axe, 0 overflow, 0 errors) | Modes, orb drag, 9 settings sections, `en-XA`, 320px, 130%, `Ctrl+K` |
| `desktop/supreme_e2e.mjs` | **PASSED** (0 axe, 0 overflow, 0 errors) | Non-owner 403/UI hide, Owner AI Vault lifecycle, Settings search, `Ctrl+Shift+P` palette, live Wikipedia research, XSS check, `AT-100` 600ms slow-network (`p50=850ms, p95=866ms`) |
| Secret scan (`git grep` + `rg desktop/dist`) | **0 hits** | Tracked source & built production bundle |

## Container Images
| Image | Digest | Smoke Checks |
|---|---|---|
| `vayu-engine:supreme` | `sha256:d9bc1734cf868eb45ddcbcb32c6d3505f9434719bba642bed9d28060f39eb2e6` | `/health` `0.3.0`, `/ready` `checkpoint_ok: true`, `401 /tasks`, `403 /auth/register`, `403 /owner/credentials` (user_b) |
| `vayu-desktop-web:supreme` | `sha256:8c1146e43b855dca2286f31d95f5a8c70dee3a23b74af6eb5dd17bf705a1824e` | `--read-only` `/healthz` `ok` |
| `docker compose config -q` | **OK** | Validated with synthetic env keys |

## Visual Screenshots (`docs/screens/`)
- `docs/screens/desktop.png` — Light workspace
- `docs/screens/desktop-dark-orb.png` — Dark theme + floating voice orb
- `docs/screens/mobile.png` — Mobile viewport
- `docs/screens/settings.png` — Settings center
- `docs/screens/owner-vault.png` — Owner AI Vault (owner-only, masked hint `****3210`, zero raw secrets)
- `docs/screens/research.png` — Grounded live Wikipedia research (distinct Answer & Retrieved Evidence cards)

## Traceability & Runbook Documents
- `docs/traceability.md` — Dual denominators: **387/468** orig, **202/216** Supreme, **589/684** combined
- `docs/acceptance-matrix.md` — Dual denominators: **73/102** orig, **51/61** Supreme, **124/163** combined
- `docs/native-blocker-runbook.md` — Operator steps for Windows Tauri, Android Gradle HTTP 429/device, physical audio, manual NVDA/TalkBack, and owner-approved staging
- `docs/threat-model.md`, `docs/adr.md`, `docs/architecture.md`, `docs/demo-plan.md`
