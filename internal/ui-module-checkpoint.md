# UI module checkpoint

Agent A worker for premium floating UI and accessibility.
Worktree: `C:\agent\worktrees\a-ui-be14`
Branch: `cursor/premium-ui-a11y-be14`
Inspected head: `76c5c6e1a34adab1d186e7b162ffe6e0893626d8`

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

## This package

U9: move the remaining palette and field labels into the display catalog: Switch to Ask mode (read-only), Start new topic, Switch to light theme, Switch to dark theme, Open an app on your PC, Preference name, Preference value, Filter commands, onboarding Test microphone, and Skip onboarding. English labels stay the same.

## Product change

- `desktop/src/i18n.ts` now holds those ten labels.
- English catalog values stay the same: `Switch to Ask mode (read-only)`, `Start new topic`, `Switch to light theme`, `Switch to dark theme`, `Open an app on your PC`, `Preference name`, `Preference value`, `Filter commands`, `Test microphone`, and `Skip onboarding`.
- `App.tsx` uses the catalog for the preference-field aria-labels, the named palette labels, and the skip-onboarding focus query.
- `OnboardingCard.tsx` uses the catalog for Skip onboarding and Test microphone.
- `CommandPalette.tsx` uses the catalog for Filter commands.
- `session_state.mjs`, `voice_gates.mjs`, and `diamond_e2e.mjs` were left unchanged because the English names they query did not change.
- ar-XA strings are layout-test catalog text, not verified translations.
- Diamond was not run in this pass.
- Native orb chrome stays English.

## Inspection

Inspected head `76c5c6e1a34adab1d186e7b162ffe6e0893626d8`.

- The ten named palette and field labels were still hardcoded English in `App.tsx`, `OnboardingCard.tsx`, and `CommandPalette.tsx`.
- `session_state.mjs` queries `Skip onboarding` only while the display locale is English. The English name did not change, so the suite was not edited.
- `voice_gates.mjs` does not query the U9 names.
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
- Other command-palette labels such as Switch to Plan mode, Switch to Agent mode, and Switch to Research mode
- Command palette chrome such as Command palette, Close command palette, Palette commands, and the filter placeholder
- Preference field placeholders `Name` and `Value`
- Remaining onboarding copy, including the visible `Skip` button text, `Listening…`, step headings, Back, Next, and Finish
- Task card actions other than Approve plan
- Native orb chrome: Speak, Finish, Stop, Collapse, Open Vayu, Mic on
- In-page orb panel labels and state labels other than the catalogued Listening and Speaking phases
- Credential label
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
