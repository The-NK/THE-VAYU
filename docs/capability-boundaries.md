# Capability boundaries

This note separates the browser page, the Windows app, and the Android app. It does not mark any release gate passed. Release stays **NOT READY**.

## Browser page

The development page can pair, send Ask, Plan, Agent, and Research commands, show task state, and open settings. Session-state checks on this branch used a browser stand-in. Those checks do not prove the native windows, the tray, a physical microphone, or a phone.

The page cannot prove always-on-top, tray commands, or system shortcuts. It cannot measure a microphone signal. It cannot complete phone pairing.

Local English speech loads `vosk-browser` 0.0.8. That package starts a blob worker and does not use `SharedArrayBuffer`. Cross-origin isolation stays off. The native content security policy still allows `wasm-unsafe-eval` and `worker-src 'self' blob:`, and `connect-src` stays on the loopback engine. Those headers were not weakened to enable speech. The browser stand-in loaded the verified English pack and reused that model. A native header response was not observed.

## Windows app

The Windows app owns the native window, tray, floating control, and PC control. Those surfaces were not observed on the current rebuild because usable virtualization is unavailable. Do not treat a browser stand-in as tray or orb evidence.

PC control stays off until the owner turns it on. Typing, clicking, and closing still ask first. `Esc` stops the current action.

## Android app

The Android app owns pairing completion, the phone microphone, overlay permission, and notification entry. The current build sets minimum SDK 26 and target SDK 35. On-device speech recognition requires Android 12 or later and a device that offers it. The debug APK from this branch was not installed over an existing app. Android unit tests are not device evidence.

## UI, native bridge, and engine

- The UI sends commands to `POST /commands/stream`. The request accepts `text`, `voice_transcript_hint`, `session_id`, `device`, and `mode`. It has no attachment field.
- `POST /attachments/inspect` accepts `filename`, `content_type`, and `size_bytes`, plus optional `question` and `require_vision`. It does not receive file contents. Files over 5 MB are refused.
- `POST /research/query` returns the research id only when the request finishes. The UI cannot cancel an in-flight research request until that id is available earlier.
- The native tray command `tray_locale` must stay listed in `desktop/src-tauri/build.rs` and granted as `allow-tray-locale`.
- Owner credential routes stay under `/owner/*`. A user session must not receive those controls.
- Stop must cancel the running task even while a command is in flight.

## Existing architecture

Android still uses Kotlin and Jetpack Compose. The desktop app still uses Tauri, Rust, and React. The engine still uses FastAPI. This branch did not replace those stacks. Native runtime soundness was not retested on the current rebuild.

## Shared dependencies

Agent B owns the research-cancel contract and the command attachment field. Agent A can show the missing capability. Agent A cannot treat a finished research reply as cancel evidence.

Agent C owns independent certification. Browser, unit, and document checks on this branch stay `IMPLEMENTED_NOT_VERIFIED`.

Tested desktop client: `df464054d6836ecc3e4c5a64d447f00c323204a0`.
