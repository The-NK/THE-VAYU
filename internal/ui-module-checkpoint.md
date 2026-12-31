# UI module checkpoint

Agent A worker for premium floating UI and accessibility.
Worktree: `C:\agent\worktrees\a-ui-be14`
Branch: `cursor/premium-ui-a11y-be14`
Recovery head at reset: `6be924fdbd330987e616842808b9b04af9763725`
Hinglish settings commit: `95ac4a6593988cbc2d5f1e80e79feb62db42f62a`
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
- Native orb arrow-key placement invoke and collapsed listening Stop

## Backlog

1. **P0 Snap-edge persistence.** Done.
2. **P1 Browser persistence check.** Done. `desktop/orb_snap_persist.mjs`.
3. **P0 Hinglish Voice settings pack check.** Done. Commit `95ac4a6593988cbc2d5f1e80e79feb62db42f62a`.
4. **P0 Native orb keyboard placement (R138.06).** UI handler done. Native command is not on this branch yet.
5. **P0 Native orb listening Stop (R138.08 / AT-306 / EXEC-168).** Collapsed Stop is visible in the orb UI. No microphone evidence is claimed.
6. **P0 Native orb drag cancel (R138.06).** Missing native cancel contract on this branch.
7. **P2 Remaining polish.** Display copy is only partly localized. Native Windows orb window was not retested. Screen reader output was not observed.

## Hinglish settings defect

Confirmed on recovery head `6be924f` against the worktree client at `http://127.0.0.1:1420`.

- Hindi (`hi-IN`) Processing line: `By your paired Vayu engine. Recordings are not stored or sent to a speech provider.`
- Hinglish Processing line before the fix: `The speech model for this language is not installed. Type a command.`

Cause: the Voice settings line used `engineLanguages.includes(speechLang.split("-")[0])`. For `speechLang === "hinglish"` that checks `"hinglish"`. Dictation maps Hinglish to the `hi` engine pack through `engineSpeechCode` in `desktop/src/voice.ts`.

## Hinglish fix

- `SettingsCenter` now uses `engineLanguages.includes(engineSpeechCode(speechLang))`, the same pack helper dictation uses.
- `desktop/hinglish_settings.mjs` is a rerunnable browser check. It pairs, selects Hindi then Hinglish, and asserts the Hinglish line does not report the pack missing when the Hindi pack is installed.

After the fix, the same probe kept the Hinglish Processing line on the paired-engine message.

## Native orb defects

Confirmed on this branch by reading `desktop/src/orb.tsx`:

- The native orb had no arrow-key placement. The in-page `FloatingOrb` already moves 16 px, or 32 px with Shift.
- While listening, Finish existed only inside the open panel. Collapsing the panel hid it.
- The collapsed native window is 72 by 72 px, so the Stop control is laid out inside that window.
- `set_orb_position` exists for the main window. The orb capability cannot call it.
- No narrow move command and no drag-cancel command are present on this branch. The Windows worker checkpoint does not document a cancel invoke.

## Native orb UI fix

- Collapsed arrow keys call `invoke("orb_nudge", { dx, dy })`. `dx` is positive to the right. `dy` is positive down. Steps match the in-page orb: 16, or 32 with Shift.
- While `view.micActive` is true and the panel is collapsed, a visible Stop button stays on the orb and sends `{ type: "stop" }`. The open panel still has Finish.
- A passive `orb-view` update does not change focus. The existing focus move still runs only when the panel opens or closes, or when an approval or choice appears.
- No extra capability was granted. `desktop/src-tauri/**` was not edited.

### Expected native move command

The Windows worker still needs to add this command on the native side and grant it to the orb window only:

- Command: `orb_nudge`
- Arguments: `{ dx: number, dy: number }`
- Behavior: move the collapsed orb by those CSS pixels, then clamp and snap onto a current work area. Ignore the call while the panel is expanded.
- Permission name expected by Tauri: `allow-orb-nudge` on `desktop/src-tauri/capabilities/orb.json`

Until that command and grant exist, the native window will reject the invoke. The UI catches that rejection so the floating control stays usable.

### Missing drag-cancel contract

No cancel invoke is documented or present. Escape still collapses an open panel. Pointer-up and lost capture still finish a drag with `orb_drag` and `done: true`. A cancel command, if the Windows worker adds one, should restore the orb to the place where the drag started and should not be treated as a completed snap.

## Tests

Hinglish pass, failed reruns: none.

- `npm run typecheck`: passed.
- `desktop/hinglish_settings.mjs` with Edge against `http://127.0.0.1:1420`: `Hinglish settings pack check PASSED`.
- `desktop/diamond_e2e.mjs` with Edge against `http://127.0.0.1:1420`: `Diamond Elite E2E suite PASSED (0 page errors, 0 axe violations)`.
- Screenshot files `docs/screens/desktop-dark-orb.png` and `docs/screens/settings.png` changed by the diamond run were reverted and are not part of either commit.

Native orb pass:

- `npm run typecheck`: passed.
- `desktop/session_state.mjs` with Edge: 18 passed. The existing 5000 ms timeout was not raised. The new stand-in case covers arrow-key `orb_nudge` arguments, collapsed Stop while listening, no focus steal on a later status update, and Stop remaining after collapse.
- Failed reruns recorded: first `session_state.mjs` run failed because port 5173 was held by `security_native.mjs`. Second run failed because the new case used a non-exact Collapse locator. Third run passed.
- Native Windows orb window, microphone capture, and a real drag cancel were not observed. No microphone evidence is claimed.

## Remaining defects

- `orb_nudge` is not implemented or granted on this branch.
- Native drag cancel has no command contract on this branch.
- Display copy is only partly localized.
- Native Windows orb window was not retested in this pass.
- Screen reader output was not observed.
- Keyboard reopen of a hidden orb still depends on the existing show-orb control.

## Resume action

On `cursor/premium-ui-a11y-be14` in `C:\agent\worktrees\a-ui-be14`, rerun `npm run typecheck` and `desktop/session_state.mjs` with Edge. After the Windows worker lands `orb_nudge`, grant `allow-orb-nudge` to the orb window and retest arrow-key placement on the native orb. Do not push unless the coordinator asks.
