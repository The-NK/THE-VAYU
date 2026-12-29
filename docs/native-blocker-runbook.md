# Vayu Native & Staging Blocker Runbook

This runbook documents the exact host prerequisites, commands, verification steps, checksum captures, and manual screen-reader checklists required to close the remaining **BLOCKED** gates that cannot execute in the current headless Linux VM.

**Current Release Gate Decision: `NOT READY`** until all required gates below are executed and signed off by the owner.

---

## 1. Windows Native Tauri Desktop Build & Multi-Monitor Overlay
**Blocked scenarios:** `AT-003`, `AT-004`, `AT-018`–`AT-024`, `AT-097`, `AT-098`, `AT-153`–`AT-155`

**Why blocked in this VM:** No Windows 11 host and no `webkit2gtk-4.1` / `gtk+-3.0` Linux system libraries.

**Host prerequisites:**
- Windows 10/11 x64
- Visual Studio Build Tools 2022 (Desktop development with C++)
- WebView2 Runtime
- Rust stable toolchain (`rustup default stable`)
- Node.js 22 LTS + npm

**Exact commands:**
```powershell
cd desktop
npm ci
npm run typecheck
npm run build
cd src-tauri
cargo test
cd ..
npx tauri build
```

**Verification checklist:**
- Confirm MSI/NSIS installer checksum: `Get-FileHash src-tauri\target\release\bundle\msi\*.msi -Algorithm SHA256`
- Launch installed app; verify floating orb stays always-on-top over Notepad/Explorer (`AT-018`).
- Drag orb across primary and secondary monitors, then disconnect secondary monitor (`AT-020`): confirm orb relocates inside primary work area.
- Test multi-DPI scaling (`100%`, `125%`, `150%`, `175%`) and confirm zero clipped controls.
- Confirm global shortcut `Ctrl+Shift+V` toggles orb while unfocused, and `Escape` stops capture.

---

## 2. Android Gradle Build & Physical Device Verification
**Blocked scenarios:** `AT-025`–`AT-033`, `AT-041`–`AT-049`, `AT-156`–`AT-158`

**Why blocked in this VM:** Maven Central returned **HTTP 429 Too Many Requests** during Gradle dependency resolution, and no Android emulator system images or physical USB device are attached.

**Host prerequisites:**
- Android Studio Ladybug+ (or OpenJDK 17/21 + Android SDK Platform 35 + Build Tools 35.0.0)
- Unrestricted Maven Central / Google Maven access
- Physical Android 12–15 device with USB debugging enabled (or AVD with Play Store image)

**Exact commands:**
```bash
cd android
./gradlew testDebugUnitTest assembleDebug
adb install -r app/build/outputs/apk/debug/app-debug.apk
shasum -a 256 app/build/outputs/apk/debug/app-debug.apk
```

**Verification checklist:**
- Run `VayuModeAndPolicyTest` and verify all assertions pass.
- Grant & revoke `SYSTEM_ALERT_WINDOW` ("Draw over other apps"): confirm `VayuFloatingOrbService` handles denial cleanly without crashing.
- Test lock-screen privacy: confirm foreground notification uses `Notification.VISIBILITY_PRIVATE`.
- Verify microphone permission denial, mid-call Bluetooth/headset disconnect, and background Stop action.
- Confirm Ask/Plan/Agent/Research modes and Owner AI Vault visibility rules match desktop parity.

---

## 3. Physical Microphone, Audio & Wake-Word Latency Testing
**Blocked scenarios:** `AT-013`, `AT-026`–`AT-030`, `AT-159`

**Why blocked in this VM:** Headless VM uses Chromium `--use-fake-device-for-media-stream`; no real microphone hardware, speakers, or ambient room noise.

**Verification checklist:**
- Test built-in mic, USB mic, and Bluetooth headset switching mid-session without stale capture streams.
- Test quiet room, fan/cafe background noise, and silent input timeout.
- Measure real end-to-end voice latency (speech end → transcript → TTS start) across 10 commands; record p50/p95 ms.
- Optional: run `sh desktop/prepare-speech.sh` on a host with stable connectivity to verify offline Vosk WASM model loading.

---

## 4. Manual Screen-Reader Audits (NVDA & TalkBack)
**Blocked scenarios:** `AT-013`, `AT-160`

**Why blocked in this VM:** Automated `axe-core` catches programmatic WCAG defects (0 violations), but cannot replace live screen-reader announcements, focus cadence, and gesture navigation.

**Checklist (Windows NVDA / Narrator):**
- Navigate pairing gate, mode switcher (`Ask`/`Plan`/`Agent`/`Research`), command composer, Settings search, Command Palette (`Ctrl+Shift+P`), Owner AI Vault, and Research citation cards using keyboard only (`Tab`, `Shift+Tab`, `Arrow`, `Enter`, `Escape`).
- Verify `aria-live` announces task completion, mode changes, and voice state transitions concisely without leaking secrets.
- Verify High Contrast mode + 130% text scale preserve focus outlines and readability.

**Checklist (Android TalkBack):**
- Swipe through main command screen, mode pills, floating orb controls, and confirmation cards.
- Confirm minimum 48×48dp touch targets and accurate content descriptions.

---

## 5. Owner-Approved Live Staging Deployment (Render — Separate Vayu Workspace Only)
**Blocked scenarios:** `AT-161`

**Why blocked in this VM:** Hard safety boundary prohibits merging to `main`, deploying to Render, purchasing paid resources, or exposing secrets without explicit owner approval. **Never touch SRIT repos, services, or secrets.**

**Steps after explicit owner approval:**
1. Confirm `render.yaml` targets only the separate Vayu service (`vayu-engine`, `region: singapore`, `autoDeployTrigger: "off"`).
2. Configure secrets strictly in Render dashboard (never in Git): `VAYU_PAIRING_KEY` (≥32 chars ASCII), `VAYU_ENCRYPTION_KEY` (Fernet), `VAYU_CORS_ORIGINS` (exact HTTPS client origin), optional `VAYU_SECONDARY_KEYS`.
3. Trigger manual deploy of `vayu-engine` and verify:
   - `GET https://<vayu-host>/health` → HTTP 200, `version: "0.4.0"`
   - `GET https://<vayu-host>/ready` → HTTP 200, `checkpoint_ok: true`
   - `GET https://<vayu-host>/version` → HTTP 200, `api_version: "0.4.0"`
   - `GET https://<vayu-host>/tasks` (no auth) → HTTP 401
   - `POST https://<vayu-host>/auth/register` → HTTP 403 `public_owner_bootstrap_forbidden`
   - `GET https://<vayu-host>/owner/credentials` (with non-owner token) → HTTP 403 `owner_required`
4. Capture response headers confirming `Cache-Control: no-store`, `X-Request-ID`, and TLS termination.
5. **Rollback Drill (`AT-270`)**: Pin previous Render image/commit (`caec208` / `v0.3.0`), trigger manual rollback in Vayu staging only, confirm `/health` returns `200`, then restore `v0.4.0` candidate.

---

## 6. Owner-Authorized General Web Search Key (`AT-164`, `AT-210`)
**Why blocked in this VM:** No owner-provided `TAVILY_API_KEY` or `BRAVE_API_KEY` is configured. Wikipedia lookup and direct public HTTPS URL retrieval (`docs.python.org`) are verified live, but are honestly labeled **`encyclopedia_and_direct_url_only`** — NOT general web search.

**Steps after owner provides key in Settings → Owner AI Vault (or server env):**
1. Add `TAVILY_API_KEY` or `BRAVE_API_KEY` strictly via the owner vault (never in Git or chat).
2. Confirm `GET /research/providers` reports `"general_web_search_enabled": true`.
3. Execute 3 unrelated cross-domain queries (science, public policy, software documentation) and verify non-Wikipedia URLs, retrieval dates, and cited claims.
4. Capture redacted query logs and zero secret leakage.

---

## 7. Remaining Open / Deferred Release Review Gates
- **`AT-163`, `AT-214`, `AT-280`**: Final cross-platform release review — stays **`NOT READY`** until all applicable mandatory gates above pass and the owner signs off.
- **`AT-204`**: Vision image Q&A (requires owner-configured vision-capable model; UI currently refuses honestly with `no_vision_model_configured`).
- **`AT-206`, `AT-268`**: Physical microphone research correction & representative voice latency corpus.
- **`AT-237`–`AT-239`**: Native OS filesystem bulk rename/move collision tests outside backend sandbox.
- **Note on Render free tier**: Ephemeral filesystem and sleeping apply on Render free tier; do NOT rely on free-tier sleeping for reliable always-on recurring schedules (`R116.08`).
