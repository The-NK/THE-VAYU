# UI module checkpoint

Agent A worker for premium floating UI and accessibility.
Worktree: `C:\agent\worktrees\a-ui-be14`
Branch: `cursor/premium-ui-a11y-be14`
Inspected head: `1ccbe2dbd6cbdf7215c13d19cb7d310327a384b3`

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

## This package

U6: move Settings sections, Show floating orb, Orb snap edge, Always on top, Telemetry opt-out, and Keep drafts on error into the display catalog, including the visible Snap edge and Always on top headings. English labels stay the same.

## Product change

- `desktop/src/i18n.ts` now holds Settings sections, Show floating orb, Orb snap edge, Snap edge, Always on top, Telemetry opt-out, and Keep drafts on error.
- English catalog values stay `Settings sections`, `Show floating orb`, `Orb snap edge`, `Snap edge`, `Always on top`, `Telemetry opt-out`, and `Keep drafts on error`.
- `SettingsCenter` uses those catalog values for the named accessible names and the visible Snap edge and Always on top headings.
- en-XA and ar-XA catalog text were added. `ar-XA` strings are layout-test catalog text, not verified translations.
- No current `.mjs` test queries those accessible names, so `session_state.mjs` and `diamond_e2e.mjs` were left unchanged.
- Diamond was not run in this pass.
- `App.tsx` was not edited. The command-palette Show floating orb label stays in that file.

## Inspection

Inspected head `1ccbe2dbd6cbdf7215c13d19cb7d310327a384b3`.

- Settings sections, Show floating orb, Orb snap edge, Snap edge, Always on top, Telemetry opt-out, and Keep drafts on error were still hardcoded English in `SettingsCenter`.
- No current desktop `.mjs` test queries those accessible names.
- No genuine keyboard, contrast, motion, scale, or narrow-layout defect was confirmed in this pass, so no layout repair was made.
- Native orb chrome was not edited. No native-window observation is claimed.

## Tests

- `npm run typecheck`: passed.
- `desktop/session_state.mjs` with Edge: 22 passed. The existing 5000 ms timeout was not raised. The first case did not hit that timeout.
- Port 5173 was free before session-state.
- Diamond was not run.
- Voice gates were not run.

## Remaining English copy

Still English, and not moved in this pass:

- Settings help text, option names, pairing and diagnostics body copy, and visible privacy headings Opt out of optional telemetry and Keep unsent draft on error
- Other command-palette labels such as Switch to Ask mode, Start new topic, and Show floating orb in `App.tsx`
- Pairing placeholder, Connecting…, and onboarding copy, including Test microphone
- Task card actions other than Approve plan
- Native orb chrome: Speak, Finish, Stop, Collapse, Open Vayu, Mic on
- In-page orb panel labels and state labels other than the catalogued Listening and Speaking phases
- Composer Speech language, Preference name, Preference value, Credential label, and Filter commands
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
