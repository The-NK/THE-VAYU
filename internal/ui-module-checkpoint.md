# UI module checkpoint

Agent A worker for premium floating UI and accessibility.
Worktree: `C:\agent\worktrees\a-ui-be14`
Branch: `cursor/premium-ui-a11y-be14`
Recovery head at reset: `9dffc11a631fd7efd2fec3cf5999cda58e4c99ea`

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
- Existing display-catalog strings for Settings, reset, and approve

## This package

P0: native orb Stop must cancel listening the same way the in-page orb does.
Follow-up: mask the Inspector JSON dump when private previews are hidden or presentation mode is on.

## Native orb Stop defect

Confirmed by source inspection on recovery head `9dffc11`.

- Collapsed native orb Stop sends `{ type: "stop" }`.
- `App.tsx` mapped that action while `voice.phase === "Listening"` to `voice.end.current()`, which finishes capture and starts Understanding.
- The in-page `FloatingOrb` Stop calls `voice.stop()`, which cancels capture.

A local probe of the old mapping recorded recognition calls `["stop", "abort"]`. `voice.end` stops recognition. `voice.stop` aborts it.

## Fix

While `voice.phase === "Listening"` or `voice.micActive` is true, native orb `stop` calls `voice.stop()`.

Listening and a running task can overlap, because dictation can start while an earlier task is still executing. In that overlap, Stop cancels listening only and does not cancel the running task.

When listening is not the active capture, Stop still calls `cancel()` and cancels the focused task only when `focus.kind === "running"`.

The Inspector `tasks[0]` JSON dump is replaced with `Private previews hidden.` when `maskPrivate` is true. No native-window or real presentation-mode observation is claimed.

## Tests

The old-mapping probe failed as required: recognition calls were `["stop", "abort"]`. That probe was not committed.

- `npm run typecheck`: passed.
- `desktop/session_state.mjs` with Edge: 21 passed. The existing 5000 ms timeout was not raised. New cases cover listening Stop aborting recognition, listening Stop leaving a running task alone, and Inspector hiding the task dump after Hide private previews.
- `desktop/diamond_e2e.mjs` with Edge against `http://127.0.0.1:1420`: `Diamond Elite E2E suite PASSED (0 page errors, 0 axe violations)`.
- Screenshot files `docs/screens/desktop-dark-orb.png` and `docs/screens/settings.png` changed by the diamond run were reverted and are not part of this commit.
- `desktop/orb_listen_stop.mjs` and `desktop/ui-repro.local.mjs` were not committed.

Failed reruns recorded on this pass: none after the product fix.

## Remaining defects

- Display copy is only partly localized.
- Native Windows orb window was not retested in this pass.
- Screen reader output was not observed.
- Real presentation-mode Inspector masking was not observed.
- Release stays NOT READY.

## Resume action

On `cursor/premium-ui-a11y-be14` in `C:\agent\worktrees\a-ui-be14`, rerun `npm run typecheck` and `desktop/session_state.mjs` with Edge. Do not push unless the coordinator asks.
