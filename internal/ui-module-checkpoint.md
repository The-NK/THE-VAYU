# UI module checkpoint

Agent A worker for premium floating UI and accessibility.
Worktree: `C:\agent\worktrees\a-ui-be14`
Branch: `cursor/premium-ui-a11y-be14`
Inspected head: `1bca8c15a74346fe3652fd2bdb55bb1b7dec1372`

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

## This package

U8: move the remaining SettingsCenter help text, option names, and pairing actions into the display catalog, plus App.tsx Pairing key, Connecting…, the unsaved-key note, composer Speech language, and the palette Show floating orb and Hide floating orb labels. English labels stay the same, including Pairing key.

## Product change

- `desktop/src/i18n.ts` now holds the remaining SettingsCenter help text, option names, pairing actions, notices, and diagnostics labels, plus Pairing key, Connecting…, the unsaved-key note, Speech language, and Hide floating orb.
- English catalog values stay the same, including `Pairing key`, `Speech language`, `Connecting…`, `Check connection`, `Create pairing challenge`, `Single-use challenge code`, `Status`, `Secrets exposed`, `Test playback`, `Show floating orb`, and `Hide floating orb`.
- `SettingsCenter.tsx` and `App.tsx` use those catalog values.
- `voice_gates.mjs` still queries `Speech language` while the display locale is English. After en-XA it queries `[Spèèch làngüàgè]`. After ar-XA it queries `لغة الكلام`.
- `session_state.mjs` and `diamond_e2e.mjs` were left unchanged because the English names they query did not change.
- ar-XA strings are layout-test catalog text, not verified translations.
- Diamond was not run in this pass.
- Native orb chrome stays English.

## Inspection

Inspected head `1bca8c15a74346fe3652fd2bdb55bb1b7dec1372`.

- SettingsCenter help text, option names, and pairing actions were still hardcoded English.
- App.tsx Pairing key, Connecting…, the unsaved-key note, Speech language, Show floating orb, and Hide floating orb were still hardcoded English.
- `voice_gates.mjs` queries Speech language after the display locale changes.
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
- Other command-palette labels such as Switch to Ask mode and Start new topic
- Pairing restore copy and onboarding copy, including Test microphone
- Task card actions other than Approve plan
- Native orb chrome: Speak, Finish, Stop, Collapse, Open Vayu, Mic on
- In-page orb panel labels and state labels other than the catalogued Listening and Speaking phases
- Preference name, Preference value, Credential label, and Filter commands
- Voice-owned copy such as Microphone test failed, which stays in `desktop/src/voice.ts`

## Remaining blockers

- Display copy is only partly localized.
- Native Windows orb window was not retested in this pass.
- Screen reader output was not observed.
- Diamond still needs the coordinator rebuild of the 8080 client.
- Hardware blockers recorded in the backlog were not re-probed.
- Release stays NOT READY.
- No ledger row was marked verified.

## Resume action

On `cursor/premium-ui-a11y-be14` in `C:\agent\worktrees\a-ui-be14`, rerun `npm run typecheck` and `desktop/session_state.mjs` with Edge. Do not push unless the coordinator asks.
