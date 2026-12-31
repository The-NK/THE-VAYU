# UI module checkpoint

Agent A worker for premium floating UI and accessibility.
Worktree: `C:\agent\worktrees\a-ui-be14`
Branch: `cursor/premium-ui-a11y-be14`
Recovery head at reset: `6be924fdbd330987e616842808b9b04af9763725`
Previous snap commits: `d0f2170bd132313ea38c43c9b111b13af59790c6`, `60f607d8ba8533b01116908fbc3527434cba45d6`
Persistence commit: `701654c4648342bf16d73fbfb677ec8886453315`

## Already completed (do not redo)

- Pairing-field focus after a failed pair
- Command palette keyboard order and Tab trap
- Compact orb mode buttons
- Narrow-layout control visibility
- 320px Assistant intercept: narrow nav inset and nav stacking above the orb
- In-page orb drag snap and Left/Right snap setting
- Snap-edge persistence in the app settings object
- Hinglish Voice settings pack check through `engineSpeechCode`

## Backlog

1. **P0 Snap-edge persistence.** Done. `orbSnapEdge` now stays in the settings object `App.updateSettings` / placement save writes. Drag snap, settings-edge change, and resize re-dock update edge and position together. The localStorage microtask side write is gone.
2. **P1 Browser persistence check.** Done. `desktop/orb_snap_persist.mjs` snaps left, switches theme, reloads, and asserts the left edge and position survive.
3. **P0 Hinglish Voice settings pack check.** Done on recovery head `6be924f`. `SettingsCenter` now asks `engineSpeechCode(speechLang)` instead of `speechLang.split("-")[0]`.
4. **P2 Remaining polish.** Display copy is only partly localized. Native Windows orb window was not retested. Screen reader output was not observed.

## Hinglish settings defect

Confirmed on recovery head `6be924f` against the worktree client at `http://127.0.0.1:1420`.

- Hindi (`hi-IN`) Processing line: `By your paired Vayu engine. Recordings are not stored or sent to a speech provider.`
- Hinglish Processing line before the fix: `The speech model for this language is not installed. Type a command.`

Cause: the Voice settings line used `engineLanguages.includes(speechLang.split("-")[0])`. For `speechLang === "hinglish"` that checks `"hinglish"`. Dictation maps Hinglish to the `hi` engine pack through `engineSpeechCode` in `desktop/src/voice.ts`.

## Fix

- `SettingsCenter` now uses `engineLanguages.includes(engineSpeechCode(speechLang))`, the same pack helper dictation uses.
- `desktop/hinglish_settings.mjs` is a rerunnable browser check. It pairs, selects Hindi then Hinglish, and asserts the Hinglish line does not report the pack missing when the Hindi pack is installed.

After the fix, the same probe kept the Hinglish Processing line on the paired-engine message.

## Tests

Failed reruns recorded on this pass: none.

- `npm run typecheck`: passed.
- `desktop/hinglish_settings.mjs` with Edge against `http://127.0.0.1:1420`: `Hinglish settings pack check PASSED`.
- `desktop/diamond_e2e.mjs` with Edge against `http://127.0.0.1:1420`: `Diamond Elite E2E suite PASSED (0 page errors, 0 axe violations)`.
- Screenshot files `docs/screens/desktop-dark-orb.png` and `docs/screens/settings.png` changed by the diamond run were reverted and are not part of this commit.

## Remaining defects

- Display copy is only partly localized.
- Native Windows orb window was not retested in this pass.
- Screen reader output was not observed.
- Keyboard reopen of a hidden orb still depends on the existing show-orb control.

## Resume action

On `cursor/premium-ui-a11y-be14` in `C:\agent\worktrees\a-ui-be14`, serve the desktop source, then rerun `desktop/hinglish_settings.mjs` with Edge. Do not push unless the coordinator asks.
