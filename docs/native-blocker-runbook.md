# Vayu Physical-Device Verification & Evidence Submission Runbook

This runbook documents exact prerequisites, step-by-step operator checklists, expected results, and evidence submission formats for every gate that requires **owner-supplied secrets, physical hardware, manual screen readers, or owner-approved live staging**.

**Current Release Gate Decision: `NOT READY`** until all required items below have submitted real evidence and owner sign-off.

---

## How to Submit Evidence
Reply in the repo or attach redacted logs/screenshots (never include raw API keys, pairing keys, or private tokens) using this record format:
```text
AT-ID / Check: <e.g. AT-155>
Date (UTC): <YYYY-MM-DDTHH:MMZ>
Host / Device: <e.g. Windows 11 23H2 150% DPI / Pixel 8 Android 15>
Build / SHA-256: <exact installer/APK hash from CI SHA256SUMS>
Result: PASS | FAIL
Evidence: <screenshot filename, redacted curl/log output, or measured p50/p95 ms>
Notes / Defects: <exact repro steps if FAIL>
```

---

## 1. General Web Search Live Activation (`AT-164`, `AT-167`–`AT-169`, `AT-210`)
**Required Vault / Env Secret Names (choose one or both — both enables automatic failover):**
- `TAVILY_API_KEY` (Tavily Search API, sent via `Authorization: Bearer` header)
- `BRAVE_API_KEY` (Brave Web Search API, sent via `X-Subscription-Token` header)

**Secure Setup (never paste keys in Git or chat):**
1. Add `TAVILY_API_KEY` and/or `BRAVE_API_KEY` via **Settings → Owner AI Vault** (requires owner pairing key + fresh re-auth) **or** as server-side environment variables (`TAVILY_API_KEY`, `BRAVE_API_KEY`) on your isolated Vayu backend.
2. Verify status: `GET /research/providers` → expect `"general_web_search_enabled": true`, `"active_scope": "general_web"`.
3. Run 3 cross-domain live queries via **Research** mode (`Quick`/`Standard`/`Deep`):
   - **Science / Tech**: `python 3.13 release highlights site:docs.python.org` → expect non-Wikipedia URLs, retrieval timestamps, grounded citations.
   - **Government / Policy (`AT-167`)**: current official government/statistical page → expect official `.gov`/agency domain cited.
   - **Freshness / Contemporary (`AT-168`, `AT-169`)**: current news query with `freshness_days: 7` → expect recent `published_at` dates and explicit staleness flags for older sources.
4. **Failure & Fallback Check**: Temporarily disable the primary key in Owner AI Vault (or pass `preferred_provider`) and confirm automatic failover to Brave, or honest `source_mode: "fallback_wikipedia"` (`general_web_search_used: false`) when no general provider succeeds. With `require_general_search: true`, confirm `status: "unavailable"` with zero fabricated citations.
5. **Zero-Leak Check**: Inspect browser DevTools Network/Console/`localStorage` and backend responses — confirm zero raw key strings appear anywhere.

---

## 2. Windows 11 Native Tauri App Checklist (`AT-003`, `AT-041`–`AT-044`, `AT-097`, `AT-153`, `AT-155`, `AT-207`)
**CI Installer Artifact:** Download `vayu-windows-installers` from GitHub Actions workflow **Vayu Native Builds (Windows & Android)** (`native-builds.yml`). Contains `.msi` / `.exe` (NSIS) + `SHA256SUMS-windows.txt`.

**Step-by-step Physical Windows Checklist:**
1. Verify checksum before installing:
   `Get-FileHash .\Vayu_*.msi -Algorithm SHA256` (compare with `SHA256SUMS-windows.txt`).
2. Install & launch Vayu; record startup time until pairing gate is interactive.
3. Confirm native window renders cleanly at **100%**, **125%**, **150%**, and **175%** Windows DPI scaling (zero clipped buttons or blurred text).
4. In **Settings → Floating assistant**, switch **Show floating voice orb** and **Always on top** off and on. Confirm each change over Notepad and Explorer, then drag the orb and confirm that it follows the pointer, stops at a screen edge and keeps its place after a restart.
   - **PC control:** grant **PC control** in **Permissions**, select **Turn on**, then try "open notepad", "type hello in notepad", "snap notepad to the left" and "close notepad". Confirm that typing and closing ask first.
   - **Stop:** approve a long typing command and press `Esc`. Confirm that typing ends at once. Repeat with `Ctrl+Alt+X` and confirm that PC control turns off.
   - **Speech:** with `VAYU_SPEECH_DIR` set, dictate ten commands each in Hindi, Telugu and Hinglish through the real microphone. Record what was heard and whether each was right.
5. **Multi-monitor unplug (`AT-155`)**: Drag orb onto secondary monitor, disconnect monitor (or switch display mode to "PC screen only"), confirm orb relocates inside primary work area.
6. Verify keyboard shortcuts: `Ctrl+K` focuses composer, `Ctrl+Shift+P` opens Command Palette, `Ctrl+Shift+V` toggles orb, `Escape` cancels/restores focus.
7. Verify privacy toggle (`Hide private previews` / `Show private previews`) masks previews on shared screen.
8. Close window & check Task Manager — confirm clean shutdown with zero orphan `vayu-desktop.exe` processes.

---

## 3. Android Physical Device Checklist (`AT-004`, `AT-046`–`AT-049`, `AT-098`, `AT-154`, `AT-156`, `AT-208`)
**CI APK Artifact:** Download `vayu-android-debug-apk` from GitHub Actions workflow **Vayu Native Builds (Windows & Android)** (`native-builds.yml`). Contains `app-debug.apk` + `SHA256SUMS-android.txt`.

> **Important:** Emulator tests never substitute for physical-device verification on Android 12–15 OEM power managers.

**Step-by-step Physical Android Checklist:**
1. Verify SHA-256: `shasum -a 256 app-debug.apk` (compare with `SHA256SUMS-android.txt`).
2. Install via ADB: `adb install -r app-debug.apk` on a physical Android 12–15 device.
3. Start the engine with `python -m vayu_engine.serve --lan`. Scan the QR code from the PC's settings, confirm the address on the phone, then enter the one-time code. Confirm that a plain `http://` address is refused.
   - Send "open notepad" from the phone and confirm that the phone shows it as done only after Notepad opens on the PC.
   - Remove the phone from the device list on the PC and confirm that its next command is refused.
4. Confirm Ask / Plan / Agent / Research modes work and Owner AI Vault is hidden for non-owner keys.
5. **Overlay permission (`SYSTEM_ALERT_WINDOW`)**: Deny permission first → confirm clean notice and zero crash. Grant permission → confirm floating orb starts with `specialUse` foreground service and persistent notification showing **Stop** button.
6. **Lock-screen privacy**: Lock phone → confirm notification uses `VISIBILITY_PRIVATE` (no message/task body exposed on lock screen).
7. **Revoke overlay mid-session**: Disable "Display over other apps" in Android Settings → confirm service removes overlay and stops cleanly.
8. **Background lifecycle & battery**: Background app for 5 min under normal/restricted battery optimization, tap notification **Stop**, confirm zero crash/ANR.
9. Verify orientation rotation (portrait ↔ landscape) and display cutout/safe areas (`R124.07`).

---

## 4. Physical Microphone, Bluetooth Audio & Live Vision Checklist (`AT-018`, `AT-020`–`AT-024`, `AT-157`, `AT-204`, `AT-206`, `AT-268`)
1. Test built-in microphone, USB mic, and Bluetooth headset switching mid-session — verify no frozen/stale capture track.
2. Unplug mic or disconnect Bluetooth mid-utterance — verify calm recovery alert and draft text preservation.
3. Test mute/cancel (`Escape` / Stop button) and barge-in interruption while TTS speaks.
4. Measure **10 real voice commands** across quiet room + moderate background noise; record `p50` / `p95` ms for speech-end → transcript → TTS start.
5. Optional offline speech: run `sh desktop/prepare-speech.sh` and confirm Vosk small US English 0.15 loads with pinned SHA-256 checksum.
6. **Live Vision (`AT-204`)**: Add an authorized vision-capable model key in Owner AI Vault, attach a synthetic PNG/photo, verify actual image description vs honest `no_vision_model_configured` refusal when removed.

---

## 5. Manual Screen-Reader Audits (`AT-013`, `AT-158`, `AT-159`, `AT-209`, `AT-274`, `AT-275`)
Automated `axe-core` passes with 0 violations, but cannot substitute for manual NVDA/TalkBack runs.

- **Windows NVDA (record exact NVDA version + Windows version)**:
  - Keyboard-only (`Tab`, `Shift+Tab`, `Arrow`, `Enter`, `Escape`) through pairing gate, mode switcher (`Ask`/`Plan`/`Agent`/`Research`), composer, `Hide private previews`, Settings search, Command Palette (`Ctrl+Shift+P`), Owner AI Vault, Research citations, and approval dialogs (`AT-275`).
  - Confirm `aria-live` announces status cleanly without flooding during streaming or exposing secrets.
  - Repeat at **130% text scale** + Windows **High Contrast** theme.
- **Android TalkBack (record exact TalkBack/Android version + device model)**:
  - Swipe through command screen, mode pills, floating orb controls, and approval cards at **largest font size** (`AT-274`).
  - Confirm ≥48×48dp touch targets and accurate labels.

---

## 6. Owner-Approved Live Render Staging & Rollback (`AT-160`, `AT-161`, `AT-211`, `AT-270`)
See [`docs/deployment.md`](deployment.md) for the exact isolated Vayu Singapore Blueprint, cost table (`$0` free eval vs `$7/mo` starter + disk), secret names, health/auth verification commands, pairing steps, and rollback drill (`v0.4.0` ↔ `caec208` `v0.3.0`). **Requires explicit owner approval before deploying.**
