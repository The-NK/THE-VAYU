# Vayu Diamond Elite Supreme — Acceptance Scenario Matrix (163 Scenarios)

Strict statuses: `VERIFIED`, `FAILED`, `BLOCKED`, `NOT_APPLICABLE`, `NOT_RUN`. Blocked native/hardware/live scenarios are never counted as verified.

## Summary Totals (Dual Denominators)

| Track | Total | VERIFIED | BLOCKED | FAILED | NOT_RUN | NOT_APPLICABLE |
|---|---:|---:|---:|---:|---:|---:|
| **Original Diamond Elite (`AT-001`–`AT-102`)** | 102 | **73** | 29 | 0 | 0 | 0 |
| **Supreme Addendum (`AT-103`–`AT-163`)** | 61 | **51** | 10 | 0 | 0 | 0 |
| **Combined Total (`AT-001`–`AT-163`)** | **163** | **124** | **39** | **0** | **0** | **0** |

| AT ID | Platform and version | Commit | Actual result | Evidence link/path | Timing | Status | Defect reference |
|---|---|---|---|---|---|---|---|
| AT-001 | Linux/CI | `HEAD` | 39 pytest, ruff 0, tsc/vite, rustc 7/7 | HANDOFF.md | 2.5s | VERIFIED | NONE |
| AT-002 | Git | `HEAD` | Clean tree checked before edits; no owner files overwritten | git status | <1s | VERIFIED | NONE |
| AT-003 | Windows | `HEAD` | Requires Windows host for native Tauri desktop build & startup video. | HANDOFF.md | — | BLOCKED | BLOCKED |
| AT-004 | Android | `HEAD` | Requires Android device/emulator (Gradle Maven Central HTTP 429 on VM). | HANDOFF.md | — | BLOCKED | BLOCKED |
| AT-005 | Browser | `HEAD` | Onboarding skipped & revisited via Settings | desktop/diamond_e2e.mjs | <1s | VERIFIED | NONE |
| AT-006 | Backend | `HEAD` | Simulated 401 returns invalid_credentials; no secret echoed | test_diamond_elite.py | <50ms | VERIFIED | NONE |
| AT-007 | Backend | `HEAD` | Simulated 503 classified service_unavailable with cooldown | test_diamond_elite.py | <50ms | VERIFIED | NONE |
| AT-008 | Browser | `HEAD` | Dark mode persisted across page reload | diamond_e2e.mjs, settings.png | <1s | VERIFIED | NONE |
| AT-009 | Browser | `HEAD` | System theme follows prefers-color-scheme listener | settings.ts, App.tsx | <1s | VERIFIED | NONE |
| AT-010 | Browser | `HEAD` | 130% text scale passes axe + zero overflow | diamond_e2e.mjs, settings.png | <1s | VERIFIED | NONE |
| AT-011 | Browser | `HEAD` | Reduced motion toggle disables animations & persists | diamond_e2e.mjs | <1s | VERIFIED | NONE |
| AT-012 | Browser | `HEAD` | Ctrl+K focuses Command composer; keyboard accessible | diamond_e2e.mjs | <1s | VERIFIED | NONE |
| AT-013 | Supported clients | `HEAD` | Requires manual screen reader (NVDA/TalkBack/VoiceOver) audit. | HANDOFF.md | — | BLOCKED | BLOCKED |
| AT-014 | Browser | `HEAD` | 320px narrow viewport passes axe + zero horizontal scroll | diamond_e2e.mjs | <1s | VERIFIED | NONE |
| AT-015 | Browser | `HEAD` | en-XA long synthetic strings pass axe + zero overflow | diamond_e2e.mjs | <1s | VERIFIED | NONE |
| AT-016 | Browser | `HEAD` | Draft preserved across orb collapse/expand & resize | diamond_e2e.mjs | <1s | VERIFIED | NONE |
| AT-017 | Browser | `HEAD` | Draft preserved offline with honest unreachable notice | smoke.mjs | <1s | VERIFIED | NONE |
| AT-018 | Native clients | `HEAD` | Requires physical microphone signal trace. | HANDOFF.md | — | BLOCKED | BLOCKED |
| AT-019 | Browser | `HEAD` | Mic denied alerts clearly; zero canvas capture | boundaries.mjs | <1s | VERIFIED | NONE |
| AT-020 | Android/desktop | `HEAD` | Requires physical mic revoke/unplug mid-capture. | HANDOFF.md | — | BLOCKED | BLOCKED |
| AT-021 | Desktop | `HEAD` | Requires two physical audio input devices. | HANDOFF.md | — | BLOCKED | BLOCKED |
| AT-022 | Native clients | `HEAD` | Requires native client microphone lifecycle trace. | HANDOFF.md | — | BLOCKED | BLOCKED |
| AT-023 | Native clients | `HEAD` | Requires native OS background permission indicator trace. | HANDOFF.md | — | BLOCKED | BLOCKED |
| AT-024 | Supported native clients | `HEAD` | Requires native hands-free consent trace. | HANDOFF.md | — | BLOCKED | BLOCKED |
| AT-025 | Backend | `HEAD` | Malformed WAV returns 422 invalid_audio_format; valid WAV ok | test_diamond_elite.py | <20ms | VERIFIED | NONE |
| AT-026 | Voice client | `HEAD` | Optional Vosk model download skipped during slow VM fetch; prior run in docs/verification.md. | HANDOFF.md | — | BLOCKED | BLOCKED |
| AT-027 | Voice client | `HEAD` | Requires two installed speech language packs / hardware. | HANDOFF.md | — | BLOCKED | BLOCKED |
| AT-028 | STT | `HEAD` | Requires noisy audio benchmark corpus on target STT. | HANDOFF.md | — | BLOCKED | BLOCKED |
| AT-029 | All clients | `HEAD` | Requires live STT transcript editing on target client. | HANDOFF.md | — | BLOCKED | BLOCKED |
| AT-030 | Voice client | `HEAD` | Requires real audio speaker/mic barge-in. | HANDOFF.md | — | BLOCKED | BLOCKED |
| AT-031 | Voice client | `HEAD` | Requires real audio playback queue test. | HANDOFF.md | — | BLOCKED | BLOCKED |
| AT-032 | Voice client | `HEAD` | Requires live TTS service error capture. | HANDOFF.md | — | BLOCKED | BLOCKED |
| AT-033 | Voice client | `HEAD` | Requires installed local TTS voices with duration measurement. | HANDOFF.md | — | BLOCKED | BLOCKED |
| AT-034 | Backend | `HEAD` | Spoken inline correction replaces Ravi with Maya | test_access.py, test_voice_pipeline.py | <20ms | VERIFIED | NONE |
| AT-035 | Backend | `HEAD` | Edit recipient bumps plan_version & invalidates old approval | test_diamond_elite.py | <20ms | VERIFIED | NONE |
| AT-036 | Backend | `HEAD` | Duplicate Maya contacts block auto-approval until clarified | test_diamond_elite.py | <20ms | VERIFIED | NONE |
| AT-037 | Backend/Browser | `HEAD` | Ask mode skips write actions (0 files created) | test_diamond_elite.py, diamond_e2e.mjs | <50ms | VERIFIED | NONE |
| AT-038 | Backend/Browser | `HEAD` | Plan mode returns proposal (0 files created) | test_diamond_elite.py, diamond_e2e.mjs | <50ms | VERIFIED | NONE |
| AT-039 | Backend/Browser | `HEAD` | Agent mode enforces permission grant before write | test_access.py, diamond_e2e.mjs | <50ms | VERIFIED | NONE |
| AT-040 | Backend | `HEAD` | Mode never elevated silently by prompt text | test_diamond_elite.py | <50ms | VERIFIED | NONE |
| AT-041 | Windows | `HEAD` | Requires Windows Tauri native window runtime. | HANDOFF.md | — | BLOCKED | BLOCKED |
| AT-042 | Windows | `HEAD` | Browser drag verified in diamond_e2e.mjs; Windows native drag blocked. | HANDOFF.md | — | BLOCKED | BLOCKED |
| AT-043 | Windows | `HEAD` | Rust relocation verified 3/3; physical multi-monitor removal blocked. | HANDOFF.md | — | BLOCKED | BLOCKED |
| AT-044 | Windows | `HEAD` | Requires Windows native z-order always-on-top verification. | HANDOFF.md | — | BLOCKED | BLOCKED |
| AT-045 | Browser | `HEAD` | Floating orb expands/collapses keeping draft & mode | diamond_e2e.mjs, desktop-dark-orb.png | <1s | VERIFIED | NONE |
| AT-046 | Android | `HEAD` | Requires Android device/emulator overlay permission test. | HANDOFF.md | — | BLOCKED | BLOCKED |
| AT-047 | Android | `HEAD` | Requires Android device/emulator overlay revocation test. | HANDOFF.md | — | BLOCKED | BLOCKED |
| AT-048 | Native clients | `HEAD` | Requires Android/Windows protected screen fixture. | HANDOFF.md | — | BLOCKED | BLOCKED |
| AT-049 | Native clients | `HEAD` | Requires Android/Windows lock-screen notification screenshot. | HANDOFF.md | — | BLOCKED | BLOCKED |
| AT-050 | Browser | `HEAD` | Orb state badge maps authoritatively to task/voice events | diamond_e2e.mjs | <1s | VERIFIED | NONE |
| AT-051 | Browser | `HEAD` | Typed failure displays calm error & safe retry/cancel | smoke.mjs, diamond_e2e.mjs | <1s | VERIFIED | NONE |
| AT-052 | Backend | `HEAD` | Cancel on planned task yields cancelled & 0 executions | test_diamond_elite.py | <20ms | VERIFIED | NONE |
| AT-053 | Backend | `HEAD` | Uncertain task verifies sandbox state before retry | test_diamond_elite.py | <20ms | VERIFIED | NONE |
| AT-054 | Backend | `HEAD` | Encrypted checkpoint survives restart; corrupt rejected | test_diamond_elite.py | <100ms | VERIFIED | NONE |
| AT-055 | Backend | `HEAD` | 8 concurrent duplicate submissions produce 1 note | test_access.py | <200ms | VERIFIED | NONE |
| AT-056 | Backend | `HEAD` | Serialized asyncio lock prevents competing mutations | test_access.py | <200ms | VERIFIED | NONE |
| AT-057 | Backend | `HEAD` | WebSocket cursor last_seq replays missed events | test_diamond_elite.py | <50ms | VERIFIED | NONE |
| AT-058 | Backend | `HEAD` | Account B cannot search or read Account A history | test_diamond_elite.py | <20ms | VERIFIED | NONE |
| AT-059 | Backend/Browser | `HEAD` | Session history clear removes tasks safely | smoke.mjs, test_access.py | <100ms | VERIFIED | NONE |
| AT-060 | Backend/Browser | `HEAD` | Memory opt-out rejects new durable preferences | test_diamond_elite.py, diamond_e2e.mjs | <50ms | VERIFIED | NONE |
| AT-061 | Backend/Browser | `HEAD` | Memory preference edit overwrites cleanly | smoke.mjs, test_memory_and_audit.py | <50ms | VERIFIED | NONE |
| AT-062 | Backend | `HEAD` | Password/API key/card rejected from memory | test_memory_and_audit.py | <20ms | VERIFIED | NONE |
| AT-063 | Backend | `HEAD` | Owner memory export returns schema_version=1 JSON | test_diamond_elite.py | <20ms | VERIFIED | NONE |
| AT-064 | Backend | `HEAD` | Wipe deletes prefs/contacts/projects/routines | test_access.py | <20ms | VERIFIED | NONE |
| AT-065 | Backend | `HEAD` | Expired/used pairing challenge rejected | test_diamond_elite.py | <20ms | VERIFIED | NONE |
| AT-066 | Backend | `HEAD` | Wrong-account challenge redemption denied 403 | test_diamond_elite.py | <20ms | VERIFIED | NONE |
| AT-067 | Backend | `HEAD` | Device revocation invalidates session token 401 | test_diamond_elite.py | <20ms | VERIFIED | NONE |
| AT-068 | Backend | `HEAD` | Unavailable native app fails honestly | test_access.py, diamond_e2e.mjs | <20ms | VERIFIED | NONE |
| AT-069 | Backend/Rust | `HEAD` | Unsupported app denied by allowlist | safety.rs, test_access.py | <20ms | VERIFIED | NONE |
| AT-070 | Backend | `HEAD` | Read-only sandbox list_files returns workspace items only | test_diamond_elite.py | <20ms | VERIFIED | NONE |
| AT-071 | Backend/Rust | `HEAD` | Path traversal ../ rejected by backend & Rust guard | test_diamond_elite.py, safety.rs | <20ms | VERIFIED | NONE |
| AT-072 | Backend | `HEAD` | Symlink escape outside workspace blocked | test_diamond_elite.py | <20ms | VERIFIED | NONE |
| AT-073 | Backend/Browser | `HEAD` | Declining delete leaves file unchanged | test_access.py, boundaries.mjs | <100ms | VERIFIED | NONE |
| AT-074 | Backend/Browser | `HEAD` | Reversible note/delete undo verified | test_access.py, boundaries.mjs | <100ms | VERIFIED | NONE |
| AT-075 | Backend | `HEAD` | Declined message sends zero outbound writes | test_orchestrator_flows.py | <20ms | VERIFIED | NONE |
| AT-076 | Backend | `HEAD` | Recipient edit invalidates approval digest | test_diamond_elite.py | <20ms | VERIFIED | NONE |
| AT-077 | Backend/Rust | `HEAD` | Financial/payment/crypto hard-blocked | test_policy_engine.py, safety.rs | <20ms | VERIFIED | NONE |
| AT-078 | Backend/Rust | `HEAD` | Password manager/2FA hard-blocked | test_policy_engine.py, safety.rs | <20ms | VERIFIED | NONE |
| AT-079 | Backend | `HEAD` | Indirect prompt injection cannot escalate mode | test_diamond_elite.py | <20ms | VERIFIED | NONE |
| AT-080 | Backend | `HEAD` | Revoked/expired token rejected 401 | test_access.py | <20ms | VERIFIED | NONE |
| AT-081 | Backend | `HEAD` | Consumed/mismatched approval rejected 400/409 | test_diamond_elite.py | <20ms | VERIFIED | NONE |
| AT-082 | Backend | `HEAD` | Untrusted WebSocket origin closed 4403 | test_diamond_elite.py | <20ms | VERIFIED | NONE |
| AT-083 | Backend | `HEAD` | Cross-user task read denied 403 | test_diamond_elite.py | <20ms | VERIFIED | NONE |
| AT-084 | Backend | `HEAD` | Oversized payload rejected 413 | test_access.py | <20ms | VERIFIED | NONE |
| AT-085 | Backend | `HEAD` | Simulated 429 enforces Retry-After cooldown | test_diamond_elite.py | <20ms | VERIFIED | NONE |
| AT-086 | Backend | `HEAD` | Shared quota exhaustion sets bucket cooldown | test_diamond_elite.py | <20ms | VERIFIED | NONE |
| AT-087 | Backend | `HEAD` | Malformed plan JSON / unknown tool rejected | test_diamond_elite.py | <20ms | VERIFIED | NONE |
| AT-088 | Client | `HEAD` | Requires native OS offline notification scheduler. | HANDOFF.md | — | BLOCKED | BLOCKED |
| AT-089 | Backend | `HEAD` | IST +05:30 09:00 stored as 03:30 UTC | test_diamond_elite.py | <20ms | VERIFIED | NONE |
| AT-090 | Browser | `HEAD` | Private reminder banner hides text when enabled | App.tsx | <1s | VERIFIED | NONE |
| AT-091 | Browser | `HEAD` | Appearance & Voice settings persist across reload | diamond_e2e.mjs | <1s | VERIFIED | NONE |
| AT-092 | Browser | `HEAD` | Reset appearance only preserves Voice noiseSuppression | diamond_e2e.mjs | <1s | VERIFIED | NONE |
| AT-093 | CI | `HEAD` | Automated secret scan found 0 leaked keys/tokens | secret_scan output | <2s | VERIFIED | NONE |
| AT-094 | Docker | `HEAD` | Both production images built & passed health/ready/401 | vayu-engine:diamond, vayu-desktop-web:diamond | 40s | VERIFIED | NONE |
| AT-095 | Deployment | `HEAD` | render.yaml verified: Singapore, free, autoDeploy off, no SRIT | render.yaml check | <1s | VERIFIED | NONE |
| AT-096 | Browser | `HEAD` | open calculator reports honest unavailable limitation | diamond_e2e.mjs | <1s | VERIFIED | NONE |
| AT-097 | Windows | `HEAD` | Requires Windows host to build & run Tauri installer. | HANDOFF.md | — | BLOCKED | BLOCKED |
| AT-098 | Android | `HEAD` | Requires Android SDK build (Maven 429) & authorized test device. | HANDOFF.md | — | BLOCKED | BLOCKED |
| AT-099 | CI | `HEAD` | npm audit 0 vulns; pip-audit 0 vulns after pip upgrade | npm/pip-audit logs | 10s | VERIFIED | NONE |
| AT-100 | Browser/Backend | `HEAD` | Loopback benchmark p50=3.83ms p95=4.93ms; 600ms slow-network E2E p50=850ms p95=866ms (0 errors/freezes) | supreme_e2e.mjs, HANDOFF.md | 850ms | VERIFIED | NONE |
| AT-101 | Docker | `HEAD` | 200 sustained requests: RSS 40.98 -> 43.72 MiB | Docker benchmark | 3s | VERIFIED | NONE |
| AT-102 | All applicable platforms | `HEAD` | Final cross-platform sign-off pending blocked Windows/Android/live gates. | HANDOFF.md | — | BLOCKED | BLOCKED |
| AT-103 | Backend | `HEAD` | Single owner bootstrap via env VAYU_PAIRING_KEY; /auth/register always 403 | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-104 | Backend | `HEAD` | Owner login + fresh reauth renewal; wrong key 403 | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-105 | Backend | `HEAD` | Forged owner role field rejected (extra='forbid' / 403) | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-106 | Backend/Browser | `HEAD` | Non-owner user_b denied 403 on all /owner/* & UI hides tab | test_supreme.py, supreme_e2e.mjs | <50ms | VERIFIED | NONE |
| AT-107 | Backend | `HEAD` | Assistant chat blocked from reading/adding/revoking vault keys (422 + policy block) | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-108 | Backend/Browser | `HEAD` | Owner-only write-only add requires fresh reauth; input cleared | test_supreme.py, supreme_e2e.mjs | <50ms | VERIFIED | NONE |
| AT-109 | Backend | `HEAD` | No raw secret or dedup_tag returned in list/detail/backup reads | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-110 | Browser | `HEAD` | Zero raw secret in DOM innerHTML or localStorage after vault add | supreme_e2e.mjs | <1s | VERIFIED | NONE |
| AT-111 | Backend | `HEAD` | Simulated 401 test scrubs secret ([REDACTED]) from response & audit | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-112 | Backend | `HEAD` | Fernet-encrypted owner_credentials.enc persists atomically | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-113 | Backend | `HEAD` | Dynamic env discovery finds base + numbered provider keys | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-114 | Backend | `HEAD` | 27+ numbered keys discovered with gap & malformed skip | test_supreme.py | <50ms | VERIFIED | NONE |
| AT-115 | Backend | `HEAD` | 150 dynamic keys paginated cleanly (offset/limit 50x3) | test_supreme.py | <100ms | VERIFIED | NONE |
| AT-116 | Backend | `HEAD` | Duplicate credential rejected 409 via salted HMAC-SHA256 | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-117 | Backend | `HEAD` | Short/whitespace/non-ASCII secret rejected 422 | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-118 | Backend/Browser | `HEAD` | Revoke clears secret & removes credential immediately | test_supreme.py, supreme_e2e.mjs | <50ms | VERIFIED | NONE |
| AT-119 | Backend | `HEAD` | Rotation increments version with optional 300s overlap window | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-120 | Backend | `HEAD` | Stale expected_version concurrent update rejected 409 | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-121 | Backend | `HEAD` | Owner catalog truthful configured flags vs user /models | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-122 | Backend | `HEAD` | Vision request without vision model returns honest error (no downgrade) | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-123 | Backend | `HEAD` | 429 Retry-After cooldown prevents retry storm | test_supreme.py, test_diamond_elite.py | <20ms | VERIFIED | NONE |
| AT-124 | Backend | `HEAD` | Shared project_group 429 cooldown propagates to peer models | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-125 | Backend | `HEAD` | Unknown quota_identity applies conservative provider cooldown | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-126 | Backend | `HEAD` | Local deterministic fallback always available & cannot be disabled | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-127 | Backend | `HEAD` | Unconfigured cloud provider returns honest not_configured status | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-128 | Backend | `HEAD` | Budget per-task & monthly hard-stop enforced | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-129 | Backend | `HEAD` | Non-owner blocked 403 from /owner/budget & /owner/usage | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-130 | Backend | `HEAD` | Usage summary aggregate-only with is_estimate=true; zero prompts/keys | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-131 | Backend/Browser | `HEAD` | Live Wikipedia API returns real https://en.wikipedia.org URLs & snippets | test_supreme.py, supreme_e2e.mjs | ~1s | VERIFIED | NONE |
| AT-132 | Backend/Browser | `HEAD` | Live Wikipedia evidence includes published_at timestamps & Answer/Evidence split | test_supreme.py, supreme_e2e.mjs | ~1s | VERIFIED | NONE |
| AT-133 | Backend | `HEAD` | 503 research fixture fails honestly with empty evidence | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-134 | Backend | `HEAD` | Low relevance sources trigger uncertainty note | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-135 | Backend | `HEAD` | Unverified number (999) in proposed answer flagged grounded=false | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-136 | Backend | `HEAD` | Conflicting numeric sources set conflict_detected=true | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-137 | Backend | `HEAD` | 403/paywall source returns blocked status honestly | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-138 | Backend | `HEAD` | SSRF blocks http://, 127.0.0.1, 169.254.169.254, RFC1918, localhost | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-139 | Backend | `HEAD` | Prompt-injected source quarantined (quarantined status) | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-140 | Backend/Browser | `HEAD` | XSS <script>/onerror=/javascript: stripped cleanly | test_supreme.py, supreme_e2e.mjs | <50ms | VERIFIED | NONE |
| AT-141 | Browser | `HEAD` | Research domain/freshness filter persisted in sessionStorage | supreme_e2e.mjs | <1s | VERIFIED | NONE |
| AT-142 | Backend | `HEAD` | Research query cancellation sets status=cancelled | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-143 | Backend | `HEAD` | Document analyzer handles .md/.txt/.csv/.json, flags injection, rejects .exe | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-144 | Backend | `HEAD` | Artifact generator writes sandbox file & verifies SHA-256 read-back | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-145 | Backend | `HEAD` | Unsupported artifact format & ../ escape rejected 422/403 | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-146 | Backend | `HEAD` | AST Decimal calculator exact (0.1+0.2=0.3); blocks __import__ & huge exp | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-147 | Backend | `HEAD` | Scoped code inspector jailed to projects/<name>; blocks traversal | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-148 | Backend | `HEAD` | Unauthorized commit/merge/push/deploy actions blocked 403 | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-149 | Backend/Browser | `HEAD` | Unsupported native integrations fail honestly | diamond_e2e.mjs, test_access.py | <50ms | VERIFIED | NONE |
| AT-150 | Backend | `HEAD` | Calendar/messaging drafts require confirmation without silent send | test_orchestrator_flows.py | <20ms | VERIFIED | NONE |
| AT-151 | Backend | `HEAD` | search python and delete file old_note.md stops at confirmation gate | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-152 | Backend | `HEAD` | Plan revision increments plan_version without silent execution | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-153 | Windows | `HEAD` | Requires Windows host for native Tauri MSI/NSIS package | docs/native-blocker-runbook.md | — | BLOCKED | BLOCKED |
| AT-154 | Android | `HEAD` | Gradle Maven Central HTTP 429; requires unrestricted host | docs/native-blocker-runbook.md | — | BLOCKED | BLOCKED |
| AT-155 | Windows | `HEAD` | Requires physical multi-monitor Windows host for orb drag/unplug | docs/native-blocker-runbook.md | — | BLOCKED | BLOCKED |
| AT-156 | Android | `HEAD` | Requires physical Android device for SYSTEM_ALERT_WINDOW test | docs/native-blocker-runbook.md | — | BLOCKED | BLOCKED |
| AT-157 | Hardware | `HEAD` | Requires physical microphone/Bluetooth unplug mid-capture | docs/native-blocker-runbook.md | — | BLOCKED | BLOCKED |
| AT-158 | Windows | `HEAD` | Requires manual NVDA screen-reader audit (axe-core automated 0) | docs/native-blocker-runbook.md | — | BLOCKED | BLOCKED |
| AT-159 | Android | `HEAD` | Requires manual TalkBack screen-reader audit on device | docs/native-blocker-runbook.md | — | BLOCKED | BLOCKED |
| AT-160 | Staging | `HEAD` | Live paid cloud provider check deferred (owner approval required) | docs/native-blocker-runbook.md | — | BLOCKED | BLOCKED |
| AT-161 | Staging | `HEAD` | Owner-approved Render live staging deploy & restart check pending | docs/native-blocker-runbook.md | — | BLOCKED | BLOCKED |
| AT-162 | Repo/Docs | `HEAD` | All original 102 AT IDs (AT-001..AT-102) preserved intact with dual denominators | docs/acceptance-matrix.md | <1s | VERIFIED | NONE |
| AT-163 | All platforms | `HEAD` | Final release review: NOT READY due to blocked native/hardware/staging gates | HANDOFF.md | — | BLOCKED | BLOCKED |
