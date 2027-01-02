# UI module checkpoint

Agent A worker for premium floating UI and accessibility.
Worktree: `C:\agent\worktrees\a-ui-be14`
Branch: `cursor/premium-ui-a11y-be14`
Inspected head: `96935c53b78ef74c109ba0f08666436acff491aa`

## Already completed (do not redo)

- Pairing-field focus after a failed pair
- Command palette keyboard order and Tab trap
- Compact orb mode buttons
- Narrow-layout control visibility
- 320px Assistant intercept: narrow nav inset and nav stacking above the orb
- In-page orb drag snap and Left/Right snap setting
- Snap-edge persistence in the app settings object
- Hinglish Voice settings pack check through `engineSpeechCode`
- Native orb arrow-key placement through `orb_nudge`
- Native orb collapsed listening Stop
- Native orb Escape and pointer cancel through `orb_drag_cancel`
- Existing display-catalog strings for Settings, reset, approve, voice controls, and the idle prompt
- Native orb listening Stop cancels capture
- Inspector task dump hidden with private previews
- U1: settings headings and primary navigation labels follow the display catalog
- U2: test-used settings field labels, header status, Single-owner session, and Go to Assistant follow the display catalog
- U3: High contrast, RTL layout, Output device, TTS voice, Playback speed, Local TTS voice, and the remaining command-palette Go to labels follow the display catalog
- U4: Default agent mode, Microphone test, Show floating voice orb, Accessibility high contrast, and Accessibility theme mode follow the display catalog
- U5: Test mic, Testing…, Settings mic meter, Default mode, Accessibility density, Accessibility text scale, and Accessibility reduced motion follow the display catalog
- U6: Settings sections, Show floating orb, Orb snap edge, Always on top, Telemetry opt-out, Keep drafts on error, Snap edge, and Always on top follow the display catalog
- U7: remaining SettingsCenter headings and actions follow the display catalog
- U8: remaining SettingsCenter help text, option names, pairing actions, Pairing key, Connecting…, the unsaved-key note, Speech language, and the palette Show floating orb and Hide floating orb labels follow the display catalog
- U9: remaining palette and field labels, including Skip onboarding, Test microphone, Filter commands, Preference name, and Preference value, follow the display catalog
- U10: remaining header and palette labels, including Switch theme, Open command palette, Toggle floating orb, Refresh, Disconnect, and the remaining palette mode labels, follow the display catalog

## This package

U11: move the remaining composer and history labels into the display catalog: Agent mode, Live microphone activity, Command, New topic, Hide private previews, Filter tasks by status, Search history, and Clear history. English labels stay the same.

## Product change

- `desktop/src/i18n.ts` now holds those eight labels.
- English catalog values stay the same: `Agent mode`, `Live microphone activity`, `Command`, `New topic`, `Hide private previews`, `Filter tasks by status`, `Search history`, and `Clear history`.
- `App.tsx` uses the catalog for those composer and history labels. The New topic button text and the unmasked Hide private previews button text also use the catalog.
- `session_state.mjs` still queries `Hide private previews` while the display locale is English. That English name did not change, so the suite was not edited.
- `diamond_e2e.mjs` still queries `Clear history`, `Agent mode`, and `Command` while the display locale is English. Those English names did not change, so diamond was not edited.
- `voice_gates.mjs` still queries `Live microphone activity` and `Command` while the display locale is English. After ar-XA it now queries the catalog group name `وضع الوكيل`.
- ar-XA strings are layout-test catalog text, not verified translations.
- Diamond was not run in this pass.
- Native orb chrome stays English, including the native orb `Command` field.

## Inspection

Inspected head `96935c53b78ef74c109ba0f08666436acff491aa`.

- The eight named composer and history labels were still hardcoded English in `App.tsx`.
- `session_state.mjs` queries `Hide private previews` and `Command` only while the display locale is English.
- `voice_gates.mjs` queries `Live microphone activity` and `Command` while the display locale is English. It queries `Agent mode` after the display locale changes to ar-XA, so that query was updated.
- `diamond_e2e.mjs` queries `Clear history`, `Agent mode`, and `Command` only while the display locale is English.
- No genuine keyboard, contrast, motion, scale, or narrow-layout defect was confirmed in this pass, so no layout repair was made.
- Native orb chrome was not edited. No native-window observation is claimed.

## Tests

- `npm run typecheck`: passed.
- `desktop/session_state.mjs` with Edge: 22 passed. The existing 5000 ms timeout was not raised. The first case did not hit that timeout.
- Port 5173 was free before session-state.
- Diamond was not run.
- Voice gates were not run.
- `pairing_lifecycle.mjs` stayed unrun because `VAYU_TESTER_KEY` is unset.

## Remaining English copy

Still English, and not moved in this pass:

- Settings search keywords, the spoken sample `Vayu voice playback check.`, and technical latency labels `p50` and `p95`
- Engine-supplied device names, capability labels, and provider check messages
- Command palette chrome such as Command palette, Close command palette, Palette commands, and the filter placeholder
- Header titles such as `Command palette (Ctrl+Shift+P)`
- The disconnect confirmation `Disconnect and dismiss tab reminders?`
- Preference field placeholders `Name` and `Value`
- Task card actions other than Approve plan, including Run in Agent mode
- Mode notices such as `Agent mode: policy-gated execution.`
- In-page orb panel labels and state labels other than the catalogued Listening and Speaking phases
- Credential label
- Voice-owned copy such as Microphone test failed, which stays in `desktop/src/voice.ts`

## Remaining blockers

- Display copy is only partly localized.
- Native Windows orb window was not retested in this pass.
- Screen reader output was not observed.
- Diamond passed on the rebuilt 8080 client after U13 and U14.
- Hardware blockers recorded in the backlog were not re-probed.
- Release stays NOT READY.
- No ledger row was marked verified.

## Resume action

On `cursor/premium-ui-a11y-be14` in `C:\agent\worktrees\a-ui-be14`, rerun `npm run typecheck` and `desktop/session_state.mjs` with Edge. Do not push unless the coordinator asks.

Coordinator continuation: U12 `1b57cc82bc7e5d6f734bc30c7f7a5c06fd9063a0` moved remaining composer and history labels. U13 `432bd734464ae3e7471192bd40dc88dd6a3e20f6` moved remaining onboarding copy. U14 `15d816a869fde44995334676292ccb8dc48c1bb6` moved native orb chrome labels. Session-state passed 22. Diamond passed on the rebuilt 8080 client.

Accelerator `e566dc823bc2f648a99d701b1283d70a18440a93`: task-card actions, in-page and native orb state labels, palette chrome, and App notices follow the display catalog. Stop stays available while a request is in flight. Session-state passed 26. Diamond passed on the rebuilt 8080 client, bundle `index-D_Nx33wc.js`. No row is marked verified.

Accelerator `8135a00` and `3cb1ab9b3b6979429d6812240166cd6cebd91a79`: memory, permission, PC-control, phone-pairing, owner-vault, reminder, idea, and mode-help labels follow the display catalog. Session-state passed 27 after one first-case 5000 ms timeout. The timeout was not raised. Diamond passed on the rebuilt 8080 client, bundle `index-CU_yeMhi.js`.

U20 `375fd4e4a3bb1e15f9f843106c0503bb23882402`: tray labels and the PC-permission notice follow the display locale. English labels stay the same. Typecheck passed. Session-state passed 32. Security-native passed 5. The native tray was not observed. No row is marked verified.

U21 `4b7f010bd3fe763723f4bf5cf4026dae99dc08fe`: the settings playback sample follows the display locale. English stays `Vayu voice playback check.` Typecheck passed. Session-state passed 32. No row is marked verified.
