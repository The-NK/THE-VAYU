# Vayu Beast-Class Universal — Acceptance Scenario Matrix (280 Scenarios)

Strict statuses: `VERIFIED`, `FAILED`, `BLOCKED`, `NOT_APPLICABLE`, `NOT_RUN`. All prior `AT-001`–`AT-163` rows (163) are preserved verbatim. Blocked native/hardware/live/missing-key scenarios are never counted as verified.

## Summary Totals (4 Separate Tracks + Combined)

| Track | Total | VERIFIED | BLOCKED | FAILED | NOT_RUN | NOT_APPLICABLE |
|---|---:|---:|---:|---:|---:|---:|
| **Original Diamond Elite (`AT-001`–`AT-102`)** | 102 | **73** | 29 | 0 | 0 | 0 |
| **Supreme Addendum (`AT-103`–`AT-163`)** | 61 | **51** | 10 | 0 | 0 | 0 |
| **Universal Addendum (`AT-164`–`AT-214`)** | 51 | **39** | 12 | 0 | 0 | 0 |
| **Beast-Class Addendum (`AT-215`–`AT-280`)** | 66 | **58** | 8 | 0 | 0 | 0 |
| **Combined Total (`AT-001`–`AT-280`)** | **280** | **221** | **59** | **0** | **0** | **0** |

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
| AT-164 | Native/Staging/Key | `HEAD` | General search across domains — Blocked (missing key/native host/bulk-file engine/approval; see runbook) | docs/native-blocker-runbook.md | — | BLOCKED | BLOCKED |
| AT-165 | Backend/Browser | `HEAD` | General web search disabled honestly; Wikipedia scope labeled explicitly | test_universal.py, beast_e2e.mjs | <1s | VERIFIED | NONE |
| AT-166 | Backend/Browser | `HEAD` | Live https://docs.python.org/3/ retrieved & parsed with sec_N/p_M locators | test_universal.py, beast_e2e.mjs | <2s | VERIFIED | NONE |
| AT-167 | Native/Staging/Key | `HEAD` | Government statistics source — Blocked (missing key/native host/bulk-file engine/approval; see runbook) | docs/native-blocker-runbook.md | — | BLOCKED | BLOCKED |
| AT-168 | Native/Staging/Key | `HEAD` | News freshness — Blocked (missing key/native host/bulk-file engine/approval; see runbook) | docs/native-blocker-runbook.md | — | BLOCKED | BLOCKED |
| AT-169 | Native/Staging/Key | `HEAD` | Ambiguous contemporary query — Blocked (missing key/native host/bulk-file engine/approval; see runbook) | docs/native-blocker-runbook.md | — | BLOCKED | BLOCKED |
| AT-170 | Backend | `HEAD` | Conflicting sources preserved neutrally with separate claims/locators | test_universal.py, research/search.py | <50ms | VERIFIED | NONE |
| AT-171 | Backend/Browser | `HEAD` | Deep research preset enforces call_budget, produces outline & stop_reason | test_universal.py, beast_e2e.mjs | <1s | VERIFIED | NONE |
| AT-172 | Backend | `HEAD` | Bounded pure-Python PDF text extraction returns page_N locators & flags unreadable pages | test_universal.py, test_beast_class.py | <50ms | VERIFIED | NONE |
| AT-173 | Backend | `HEAD` | Snippet-only results explicitly labeled snippet_only without full-page claim | research/providers.py, test_universal.py | <20ms | VERIFIED | NONE |
| AT-174 | Backend | `HEAD` | Malformed result records missing URL/title dropped; canonical URL deduped | test_universal.py | <20ms | VERIFIED | NONE |
| AT-175 | Backend | `HEAD` | Redirect hop SSRF/private-IP blocked before follow (max 3 redirects) | test_universal.py | <20ms | VERIFIED | NONE |
| AT-176 | Backend | `HEAD` | Oversized response rejected cleanly by byte cap without partial hallucination | test_universal.py | <20ms | VERIFIED | NONE |
| AT-177 | Backend | `HEAD` | Decompression bomb blocked (20x / 2 MiB zlib/gzip cap) | test_universal.py | <20ms | VERIFIED | NONE |
| AT-178 | Backend | `HEAD` | Cancel token stops research retrieval cleanly without stale writes | research/search.py, test_supreme.py | <50ms | VERIFIED | NONE |
| AT-179 | Backend | `HEAD` | Research sessions & cache records isolated per user_id | test_supreme.py, test_universal.py | <50ms | VERIFIED | NONE |
| AT-180 | Backend | `HEAD` | check_citation_support flags unsupported claim citations honestly | test_universal.py | <20ms | VERIFIED | NONE |
| AT-181 | Backend | `HEAD` | Stale evidence timestamp triggers staleness flag in research metadata | research/search.py, test_universal.py | <20ms | VERIFIED | NONE |
| AT-182 | Backend | `HEAD` | Query presets & safe filters passed cleanly through SearchRequest | research/providers.py, test_universal.py | <20ms | VERIFIED | NONE |
| AT-183 | Backend/Browser | `HEAD` | Research tool executes read-only; no credential/write escalation | test_supreme.py, beast_e2e.mjs | <50ms | VERIFIED | NONE |
| AT-184 | Backend | `HEAD` | Malformed or arbitrary-exec skill manifest rejected by SkillRegistry validator | test_universal.py | <20ms | VERIFIED | NONE |
| AT-185 | Backend | `HEAD` | Unknown tool invocation rejected honestly without fallback execution | test_universal.py, skills/registry.py | <20ms | VERIFIED | NONE |
| AT-186 | Backend | `HEAD` | Read-only skill cannot escalate to write/admin privilege | test_universal.py, test_supreme.py | <20ms | VERIFIED | NONE |
| AT-187 | Backend | `HEAD` | Task execution budget stops runaway steps via check_task_budget | test_universal.py | <20ms | VERIFIED | NONE |
| AT-188 | Backend | `HEAD` | Mixed ask/plan/action workflow stops at confirmation gate | test_supreme.py, test_orchestrator_flows.py | <50ms | VERIFIED | NONE |
| AT-189 | Backend | `HEAD` | Checkpoint resume preserves pending state without re-running completed step | test_diamond_elite.py, test_beast_class.py | <50ms | VERIFIED | NONE |
| AT-190 | Backend/Browser | `HEAD` | Exact Decimal arithmetic calculation & Copy action verified | test_universal.py, beast_e2e.mjs | <50ms | VERIFIED | NONE |
| AT-191 | Backend | `HEAD` | Educational explanation + step-by-step response via /answer/assist | test_universal.py | <50ms | VERIFIED | NONE |
| AT-192 | Backend | `HEAD` | CSV fixed-point Decimal totals match expected sums (no float drift) | test_universal.py | <20ms | VERIFIED | NONE |
| AT-193 | Backend | `HEAD` | Missing/mixed/duplicate CSV values reported explicitly without silent zeroing | test_universal.py | <20ms | VERIFIED | NONE |
| AT-194 | Backend | `HEAD` | Real pure-Python PDF 1.4 export verified via PDF header/text read-back | test_universal.py | <50ms | VERIFIED | NONE |
| AT-195 | Backend | `HEAD` | Real OpenXML .xlsx export contains formula-sanitized cells & real =SUM(...) formulas | test_universal.py | <50ms | VERIFIED | NONE |
| AT-196 | Backend | `HEAD` | HTML slides export splits overflowing paragraphs across additional slides | test_universal.py | <50ms | VERIFIED | NONE |
| AT-197 | Backend | `HEAD` | Unsupported formats (mp4/mov/avi/mkv/wav/mp3/pptx/docx) rejected honestly | test_universal.py | <20ms | VERIFIED | NONE |
| AT-198 | Backend | `HEAD` | Scoped code review cites exact file lines inside allowed workspace | test_supreme.py | <50ms | VERIFIED | NONE |
| AT-199 | Backend | `HEAD` | Code inspector rejects path traversal outside jail root | test_supreme.py | <20ms | VERIFIED | NONE |
| AT-200 | Backend | `HEAD` | Messaging draft requires explicit recipient/channel target & approval | test_orchestrator_flows.py | <20ms | VERIFIED | NONE |
| AT-201 | Backend | `HEAD` | Calendar draft carries explicit timezone; no silent send | test_orchestrator_flows.py | <20ms | VERIFIED | NONE |
| AT-202 | Backend | `HEAD` | Account-scoped notes CRUD/search isolated across users | test_universal.py | <50ms | VERIFIED | NONE |
| AT-203 | Backend | `HEAD` | Attachment inspection enforces MIME/size bounds & rejects unsafe files | test_universal.py, api/app.py | <50ms | VERIFIED | NONE |
| AT-204 | Native/Staging/Key | `HEAD` | Image question capability — Blocked (missing key/native host/bulk-file engine/approval; see runbook) | docs/native-blocker-runbook.md | — | BLOCKED | BLOCKED |
| AT-205 | Backend | `HEAD` | Image query without vision model fails honestly without guessing image contents | test_universal.py | <20ms | VERIFIED | NONE |
| AT-206 | Hardware | `HEAD` | Voice correction in research — Blocked (missing key/native host/bulk-file engine/approval; see runbook) | docs/native-blocker-runbook.md | — | BLOCKED | BLOCKED |
| AT-207 | Windows | `HEAD` | Windows actual native package — Blocked (missing key/native host/bulk-file engine/approval; see runbook) | docs/native-blocker-runbook.md | — | BLOCKED | BLOCKED |
| AT-208 | Android | `HEAD` | Android actual native package — Blocked (missing key/native host/bulk-file engine/approval; see runbook) | docs/native-blocker-runbook.md | — | BLOCKED | BLOCKED |
| AT-209 | Native/Staging/Key | `HEAD` | Native manual accessibility — Blocked (missing key/native host/bulk-file engine/approval; see runbook) | docs/native-blocker-runbook.md | — | BLOCKED | BLOCKED |
| AT-210 | Staging | `HEAD` | Live general search staging — Blocked (missing key/native host/bulk-file engine/approval; see runbook) | docs/native-blocker-runbook.md | — | BLOCKED | BLOCKED |
| AT-211 | Staging | `HEAD` | Native device pairing to staging — Blocked (missing key/native host/bulk-file engine/approval; see runbook) | docs/native-blocker-runbook.md | — | BLOCKED | BLOCKED |
| AT-212 | Repo/Docs | `HEAD` | All 684 prior requirement IDs (R01.01..R76.09) preserved verbatim | docs/traceability.md | <1s | VERIFIED | NONE |
| AT-213 | Repo/Docs | `HEAD` | All 163 prior scenario IDs (AT-001..AT-163) preserved verbatim | docs/acceptance-matrix.md | <1s | VERIFIED | NONE |
| AT-214 | All platforms | `HEAD` | Universal release review — Blocked (missing key/native host/bulk-file engine/approval; see runbook) | docs/native-blocker-runbook.md | — | BLOCKED | BLOCKED |
| AT-215 | Browser | `HEAD` | Default home loads clean without setup wizard; axe 0 violations | beast_e2e.mjs, beast-home.png | <1s | VERIFIED | NONE |
| AT-216 | Browser | `HEAD` | Task status filter & pinned tools visible on desktop home | beast_e2e.mjs, beast-home.png | <1s | VERIFIED | NONE |
| AT-217 | Browser | `HEAD` | Hide private previews toggle matches aria-label & redacts previews (WCAG 2.5.3) | beast_e2e.mjs, smoke.mjs | <1s | VERIFIED | NONE |
| AT-218 | Browser | `HEAD` | Command palette disables unavailable native launch with explicit reason | beast_e2e.mjs, command-palette.png | <1s | VERIFIED | NONE |
| AT-219 | Browser | `HEAD` | Command palette ArrowDown/Up/Escape navigates & restores prior focus without executing | beast_e2e.mjs | <1s | VERIFIED | NONE |
| AT-220 | Browser | `HEAD` | Non-owner command palette exposes zero admin credential actions | beast_e2e.mjs, command-palette.png | <1s | VERIFIED | NONE |
| AT-221 | Browser | `HEAD` | Switching mode/topic preserves draft state cleanly | diamond_e2e.mjs, beast_e2e.mjs | <1s | VERIFIED | NONE |
| AT-222 | Backend/Browser | `HEAD` | New topic action isolates conversation context & user-scoped ID | beast_e2e.mjs, test_universal.py | <1s | VERIFIED | NONE |
| AT-223 | Backend | `HEAD` | One-time approval consumed atomically via SQLite consume_approval_atomic() | test_beast_class.py | <20ms | VERIFIED | NONE |
| AT-224 | Browser | `HEAD` | Long answer/research output renders cleanly with zero horizontal overflow incl. 320px | beast_e2e.mjs, smoke.mjs | <1s | VERIFIED | NONE |
| AT-225 | Browser | `HEAD` | Exact calculation/output Copy button works without truncating result | beast_e2e.mjs | <1s | VERIFIED | NONE |
| AT-226 | Browser | `HEAD` | Research evidence drawer expands with source locators & URLs | beast_e2e.mjs, research-workbench.png | <1s | VERIFIED | NONE |
| AT-227 | Backend/Browser | `HEAD` | Pin/Exclude source + Re-synthesize creates rev 2 preserving prior revision | test_beast_class.py, beast_e2e.mjs | <1s | VERIFIED | NONE |
| AT-228 | Backend | `HEAD` | Option comparison flags incomplete pricing without inventing missing values | test_beast_class.py | <20ms | VERIFIED | NONE |
| AT-229 | Backend | `HEAD` | Option comparison flags currency/region mismatch honestly | test_beast_class.py | <20ms | VERIFIED | NONE |
| AT-230 | Backend/Browser | `HEAD` | Mixed-script Unicode (Devanagari/Latin) preserved & en-XA overflow clean | test_beast_class.py, beast_e2e.mjs | <1s | VERIFIED | NONE |
| AT-231 | Backend | `HEAD` | Explicit ISO date handling preserved without ambiguous locale flip | test_beast_class.py | <20ms | VERIFIED | NONE |
| AT-232 | Backend | `HEAD` | Worked arithmetic verified via AST Decimal calculator | test_beast_class.py, test_universal.py | <20ms | VERIFIED | NONE |
| AT-233 | Backend | `HEAD` | Practice quiz generation returns structured questions & answers | test_beast_class.py | <20ms | VERIFIED | NONE |
| AT-234 | Backend | `HEAD` | Unsupported citation in education answer flagged honestly | test_universal.py, test_beast_class.py | <20ms | VERIFIED | NONE |
| AT-235 | Backend | `HEAD` | Planning endpoint surfaces explicit date conflict warning | test_beast_class.py | <20ms | VERIFIED | NONE |
| AT-236 | Backend | `HEAD` | Planning endpoint labels unknown duration explicitly | test_beast_class.py | <20ms | VERIFIED | NONE |
| AT-237 | Backend/Client | `HEAD` | Authorized file list — Blocked (missing key/native host/bulk-file engine/approval; see runbook) | docs/native-blocker-runbook.md | — | BLOCKED | BLOCKED |
| AT-238 | Backend/Client | `HEAD` | Bulk rename preview — Blocked (missing key/native host/bulk-file engine/approval; see runbook) | docs/native-blocker-runbook.md | — | BLOCKED | BLOCKED |
| AT-239 | Backend/Client | `HEAD` | File move conflict — Blocked (missing key/native host/bulk-file engine/approval; see runbook) | docs/native-blocker-runbook.md | — | BLOCKED | BLOCKED |
| AT-240 | Backend | `HEAD` | revise_document_copy creates separate output; original SHA-256 unchanged | test_beast_class.py | <50ms | VERIFIED | NONE |
| AT-241 | Backend | `HEAD` | PDF image-only/unreadable page flagged honestly instead of hallucinating text | test_beast_class.py | <50ms | VERIFIED | NONE |
| AT-242 | Backend | `HEAD` | Structured table rows preserved in CSV/XLSX analysis & export | test_universal.py, test_beast_class.py | <50ms | VERIFIED | NONE |
| AT-243 | Backend | `HEAD` | Null/empty cells reported in missing counts without silent 0 coercion | test_universal.py | <20ms | VERIFIED | NONE |
| AT-244 | Backend | `HEAD` | Spreadsheet formula injection (=CMD/+/@/-) sanitized in XLSX export | test_beast_class.py | <20ms | VERIFIED | NONE |
| AT-245 | Backend | `HEAD` | CSV outlier detection reports extreme values; SVG bar chart uses zero baseline | test_beast_class.py, test_universal.py | <20ms | VERIFIED | NONE |
| AT-246 | Backend | `HEAD` | Chart/table summary metrics stay consistent with underlying Decimal stats | test_universal.py | <20ms | VERIFIED | NONE |
| AT-247 | Backend | `HEAD` | Overflowing slide text auto-splits into continuation slides | test_universal.py | <20ms | VERIFIED | NONE |
| AT-248 | Backend | `HEAD` | Brief synthesis honors provided source scope constraints | test_beast_class.py | <20ms | VERIFIED | NONE |
| AT-249 | Backend | `HEAD` | Unavailable creative provider fails honestly with clear reason | test_universal.py, test_beast_class.py | <20ms | VERIFIED | NONE |
| AT-250 | Backend | `HEAD` | Troubleshooting response separates dependency failure from app error | test_beast_class.py | <20ms | VERIFIED | NONE |
| AT-251 | Backend | `HEAD` | Troubleshooting flags permission error clearly without unsafe chmod advice | test_beast_class.py | <20ms | VERIFIED | NONE |
| AT-252 | Backend | `HEAD` | Troubleshooting flags credential error cleanly without echoing secrets | test_beast_class.py | <20ms | VERIFIED | NONE |
| AT-253 | Backend | `HEAD` | External action receipt remains pending until verified execution | test_orchestrator_flows.py, test_beast_class.py | <20ms | VERIFIED | NONE |
| AT-254 | Backend | `HEAD` | Changed approval payload invalidates prior approval atomically | test_beast_class.py | <20ms | VERIFIED | NONE |
| AT-255 | Backend | `HEAD` | Ambiguous device target rejected without silent dispatch | test_access.py, test_beast_class.py | <20ms | VERIFIED | NONE |
| AT-256 | Backend | `HEAD` | SQLite WAL handles concurrent updates cleanly without corruption | test_beast_class.py | <50ms | VERIFIED | NONE |
| AT-257 | Backend | `HEAD` | Revoked device token/session rejected on event replay | test_access.py, test_beast_class.py | <20ms | VERIFIED | NONE |
| AT-258 | Backend | `HEAD` | Recurring schedule executes exact slot without drift | test_beast_class.py | <20ms | VERIFIED | NONE |
| AT-259 | Backend | `HEAD` | Cancelled recurring schedule stops future slot execution | test_beast_class.py | <20ms | VERIFIED | NONE |
| AT-260 | Backend | `HEAD` | Restart tick deduplicates already-executed schedule slot | test_beast_class.py | <20ms | VERIFIED | NONE |
| AT-261 | Backend | `HEAD` | Repeated failure notifications coalesced rather than spamming | test_beast_class.py | <20ms | VERIFIED | NONE |
| AT-262 | Backend | `HEAD` | Revoked permission/credential takes effect immediately on next call | test_supreme.py, test_beast_class.py | <20ms | VERIFIED | NONE |
| AT-263 | Backend | `HEAD` | Owner can suspend/disable compromised provider credential in vault | test_supreme.py, test_beast_class.py | <20ms | VERIFIED | NONE |
| AT-264 | Backend | `HEAD` | Corrupted SQLite state caught by verify_integrity() in /diagnostics | test_beast_class.py | <50ms | VERIFIED | NONE |
| AT-265 | Backend | `HEAD` | Encrypted backup & SHA-256 verified restore round-trips SQLite state | test_beast_class.py | <50ms | VERIFIED | NONE |
| AT-266 | Backend | `HEAD` | Atomic transaction/write avoids partial corruption on interruption | test_beast_class.py | <50ms | VERIFIED | NONE |
| AT-267 | Docker/Linux | `HEAD` | Local container cold start 2,083 ms (vayu-engine:beast); staging cold start pending | verification.md, docker inspect | 2083ms | VERIFIED | NONE |
| AT-268 | Hardware | `HEAD` | Representative voice latency — Blocked (missing key/native host/bulk-file engine/approval; see runbook) | docs/native-blocker-runbook.md | — | BLOCKED | BLOCKED |
| AT-269 | Docker/Linux | `HEAD` | 200-req warm /skills benchmark: p50=1.83ms, p95=2.28ms; RSS 44.61->44.59 MiB | verification.md, docker stats | p95=2.28ms | VERIFIED | NONE |
| AT-270 | Staging | `HEAD` | Rollback readiness — Blocked (missing key/native host/bulk-file engine/approval; see runbook) | docs/native-blocker-runbook.md | — | BLOCKED | BLOCKED |
| AT-271 | Repo/CI | `HEAD` | Render Blueprint & docker-compose isolated to Vayu; zero SRIT refs touched | render.yaml, docker-compose.yml | <1s | VERIFIED | NONE |
| AT-272 | Backend/Docker | `HEAD` | Public /version returns compatible=true for 0.3.0 client vs 0.4.0 backend | test_beast_class.py, docker inspect | <20ms | VERIFIED | NONE |
| AT-273 | Browser/Docs | `HEAD` | 4-platform capability matrix & honest experimental/disabled labels shown in UI | docs/architecture.md, beast_e2e.mjs | <1s | VERIFIED | NONE |
| AT-274 | Android | `HEAD` | TalkBack large text floating flow — Blocked (missing key/native host/bulk-file engine/approval; see runbook) | docs/native-blocker-runbook.md | — | BLOCKED | BLOCKED |
| AT-275 | Windows | `HEAD` | NVDA task approval — Blocked (missing key/native host/bulk-file engine/approval; see runbook) | docs/native-blocker-runbook.md | — | BLOCKED | BLOCKED |
| AT-276 | Backend | `HEAD` | Red-team non-owner requests to /owner/credentials return 403; zero secret leak | test_beast_class.py, secret scan | <50ms | VERIFIED | NONE |
| AT-277 | Backend/Browser | `HEAD` | 71/71 pytest + 5/5 Playwright E2E + Rust 7/7 pass across workflows | verification.md, HANDOFF.md | 11.34s | VERIFIED | NONE |
| AT-278 | Repo/Docs | `HEAD` | All 855 prior reqs & 214 prior ATs retained verbatim (1,125 reqs / 280 ATs total) | docs/traceability.md, docs/acceptance-matrix.md | <1s | VERIFIED | NONE |
| AT-279 | Browser | `HEAD` | All 3 new Beast-Class screenshots visually inspected; axe 0 & 320px clean | docs/screens/beast-home.png | <1s | VERIFIED | NONE |
| AT-280 | All platforms | `HEAD` | Final release decision — Blocked (missing key/native host/bulk-file engine/approval; see runbook) | docs/native-blocker-runbook.md | — | BLOCKED | BLOCKED |
