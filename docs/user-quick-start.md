# Vayu quick start

This guide is for the Windows app and the Android app. The browser page at `http://127.0.0.1:1420` is a development client. It is not the installed Windows or Android app.

Release stays **NOT READY**. Do not replace an already installed app to try this branch.

## Install, uninstall, and permissions

The Windows package is named Vayu, version 0.4.0, identifier `com.vayu.desktop`. The desktop bundle targets are MSI and NSIS for Windows, plus DMG, DEB, and AppImage. This branch has Windows checks. macOS and Linux packages were not tested here.

An earlier recovery install on this machine wrote `vayu-desktop.exe` under the current user's local Vayu folder. Uninstall from Windows installed-apps settings, or with the uninstaller that came with that package. This continuation did not reinstall or uninstall that app, and it did not replace an already installed copy.

Windows permissions stay off until you grant them. Microphone capture starts only when you dictate or test the microphone. PC control stays off until you turn it on. The tray, always-on-top control, and system shortcuts need the Windows app. The browser page cannot grant those.

The Android app asks for internet, microphone, notifications, a foreground service, and an optional overlay. Grant only what you use. Overlay access is optional. This guide does not claim a phone install.

## Device requirements

The Android build sets `minSdk` 26 and `targetSdk` 35. That means Android 8.0 or later. The manifest asks for internet, microphone, notifications, a foreground service, and an optional overlay. On-device speech recognition in this app starts only on Android 12 or later, and only when the device offers it. Otherwise the phone keeps text input. These lines come from the current Gradle and manifest files. This guide does not claim a phone install.

## Before you start

1. Start the engine on the computer that will hold your data. Keep the pairing key in the environment. Do not paste it into chat, screenshots, or notes.
2. Open Vayu and pair with that key. On a phone, use the HTTPS pairing link and the one-time code shown by the computer. The phone must show the same address before you enter the code.
3. Open **Permissions**. Fresh stores start with every grant off. Turn on only the tools you want.
4. Open **Settings**. General holds display language and speech language. Those two choices are separate.

## Ask, Plan, and Agent

- **Ask** answers only. It does not run a side effect.
- **Plan** proposes steps and does not execute them. **Run in Agent mode** is required before a proposed plan runs.
- **Agent** can run policy-gated actions. A confirmation shows the action, target, payload, and consequence. **Approve plan** stays unavailable until you choose it. An expired or changed plan cannot reuse the old approval.
- **Stop** cancels the current request. Leaving Assistant stops microphone capture.

Type a command and press Enter to send. Shift+Enter inserts a new line. A recognized voice draft stays unsent until you send it.

## Microphone

Wake listening stays off. **Dictate** and **Test mic** start capture only when you ask. The text is a draft. If the microphone is unavailable, muted, or not permitted, Vayu says so and typed commands still work. This guide does not claim a measured microphone signal on a physical device.

## Floating control

The in-page orb and the native always-on-top control are different. Always on top, the tray, and system-wide shortcuts need the Windows app. The browser page cannot prove those windows. On a narrow window, the six main destinations stay reachable.

## Privacy, memory, and history

- Pairing creates a session for that account. Disconnect ends it.
- Memory can be turned off. Export and wipe are in **Privacy**.
- Clearing history removes saved tasks for the signed-in account.
- A paired phone or PC can be revoked from **Tools & devices**. After revoke, that device must pair again.
- Owner AI Vault is owner-only. A user account does not get a credential form. Secrets are write-only. The page shows a masked hint, not the raw key.

## What this build does not claim

- The native tray, native orb window, physical microphone, phone pairing completion, lock screen, and screen reader were not observed on the current rebuild.
- The Android APK from this branch was not installed over an existing app.
- Research cancel needs the engine to return a research id while the request is still running.
- A command cannot carry an attachment. File inspection receives the name, type, and size only.
- English is the checked display language. Telugu has a complete display catalog that has not had a native-speaker readability review. en-XA and ar-XA are layout tests.

## Current browser screenshots

These files show the development client at `http://127.0.0.1:1420` paired to the local engine. They are not screenshots of the installed Windows or Android app.

- `docs/screens/desktop.png`
- `docs/screens/mobile.png`
- `docs/screens/settings.png`
- `docs/screens/settings-ai.png`
- `docs/screens/owner-vault.png`
- `docs/screens/research.png`
- `docs/screens/command-palette.png`
- `docs/screens/scale-200.png`
- `docs/screens/scale-200-composer.png`

The two scale captures are the browser stand-in at 200 percent text and a 390 pixel width. They are not the installed app.

## If something fails

- If the engine is offline, the draft stays in the command box when draft retention is on.
- If a read fails, Vayu shows the failure and a retry. A failed Agent action is not retried with one click.
- If a device or permission list fails, the failure stays visible.
- If a provider is limited, cooling down, or not configured, AI settings show that state. Vayu does not invent a quota.
- If pairing fails, the previous session stays signed in.

Tested desktop client for the earlier guide: `df464054d6836ecc3e4c5a64d447f00c323204a0`. The install note uses the current `tauri.conf.json` and Android manifest. It does not claim a new install of this branch.
