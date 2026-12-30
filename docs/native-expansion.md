# Native expansion review · 2f0ae95 · NOT READY

## Reference and design decision

Reviewed [Jiwa 0.9.5 at ce31c17](https://github.com/AryaBandhu/jiwa/tree/ce31c17e8b9f8cadfa18e2dc3d9d85f2bf56798e) using its README, docs/guide.md, LICENSE, package.json and app/main.js. The guide describes Windows and macOS, Hindi, English and Hinglish, Windows wake detection, launching apps, targeted clicks, scrolling, typing, moving windows, Ctrl+Space for the bar and Escape to stop. The main process imports Electron BrowserWindow, globalShortcut and ipcMain and registers Escape during work. This is source review only. No video, reference installation or comparative physical benchmark was verified.

Keep Tauri as the native Windows host, Kotlin Compose for Android and FastAPI for account access and action authorization. Keep credentials on the server. Native permission checks and target verification must happen on the acting device. The existing Tauri window commands and browser orb do not establish OS automation, wake detection or native compact mode. The browser Escape handler does not prove a system-wide stop. No reference runtime, code, assets, models or extra dependencies were incorporated.

The reference MIT license credits Copyright (c) 2026 Aryabandhu and Yashu Developer (Jiwa) and Copyright (c) 2026 Saad Kamal and Opensky contributors. Preserve the full [license](https://github.com/AryaBandhu/jiwa/blob/ce31c17e8b9f8cadfa18e2dc3d9d85f2bf56798e/LICENSE) if substantial material is reused in future. Review third-party assets independently.

## Evidence and limits

- BX-001 through BX-003 cover ancestry, historical CI and the retained contract. The baseline native outputs remain at 925eeb4. Run python scripts/check_expansion.py with the 8000, 6000 and 700 files in that order.
- BX-017 and AT-272 cover R123.04. All four declared versions from 0.1.0 through 0.4.0 paired. Older 0.0.1, future 9.9.9, blank, combined and duplicate declarations were rejected. Incompatible requests cannot create notes or tasks. WebSocket rejection uses 4426. Omitted headers remain accepted for the historical native builds. This is protocol compatibility, never authorization.
- BX-086 covers R35.01 and R140.04 in part. Chromium demonstrated tester code generation, redemption through the API, replay denial and code hiding. The backend also rejected an inactive issuer and closed a revoked task subscription before sending the next event. Idle sockets recheck on the next heartbeat within 20 seconds. Android redemption and upgrade messaging require native testing.
- BX-024 and R128.08 remain partial. Chromium synthetic microphone tracks ended after delayed permission completion for Stop, page hide, mute and unmount. This test does not exercise Windows lock, Android suspension or hardware.
- Backend pytest passed 116 cases with one Starlette deprecation warning. Ruff and desktop npm run build passed. The local offline TLS rehearsal repeated restart and encrypted restore in a disposable container. See staging/PLAN.md and staging/DEVICES.md for the approval gate and physical steps.

Run node voice_lifecycle.mjs from desktop with Chromium. For pairing_lifecycle.mjs use a disposable local engine at 127.0.0.1 port 8420, the built web client at 127.0.0.1 port 8080 and a synthetic tester account with its key supplied via VAYU_TESTER_KEY. Do not use an owner credential in this test.
