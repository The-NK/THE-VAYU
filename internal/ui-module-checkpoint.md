# UI module checkpoint

Agent A worker for premium floating UI and accessibility.
Worktree: `C:\agent\worktrees\a-ui-be14`
Branch: `cursor/premium-ui-a11y-be14`
Reset base: `5f1245a462b1083eedc16fc39dc54fc7745e8c94` (`origin/cursor/native-product-agent-a-be14`)
Previous snap commits: `d0f2170bd132313ea38c43c9b111b13af59790c6`, `60f607d8ba8533b01116908fbc3527434cba45d6`
Persistence commit: `701654c4648342bf16d73fbfb677ec8886453315`

## Already completed (do not redo)

- Pairing-field focus after a failed pair
- Command palette keyboard order and Tab trap
- Compact orb mode buttons
- Narrow-layout control visibility
- 320px Assistant intercept: narrow nav inset and nav stacking above the orb
- In-page orb drag snap and Left/Right snap setting

## Backlog

1. **P0 Snap-edge persistence.** Done. `orbSnapEdge` now stays in the settings object `App.updateSettings` / placement save writes. Drag snap, settings-edge change, and resize re-dock update edge and position together. The localStorage microtask side write is gone.
2. **P1 Browser persistence check.** Done. `desktop/orb_snap_persist.mjs` snaps left, switches theme, reloads, and asserts the left edge and position survive.
3. **P2 Remaining polish.** Display copy is only partly localized. Native Windows orb window was not retested. Screen reader output was not observed.

## Persistence defect

Commit: `701654c4648342bf16d73fbfb677ec8886453315`

Observation on the worktree client at `http://127.0.0.1:1420` before this fix:

- Drag snap stored `orbSnapEdge: left` and `orbPosition.x: 16`.
- Switching theme then wrote the previous React edge back: stored edge became `right` while the orb stayed at `x: 16`.
- Reload kept `orbSnapEdge: right` and `orbPosition.x: 16`.

Cause: `onPositionChange` saved `{ ...settings, orbPosition }` with the previous `orbSnapEdge`. `persistSnapEdge` then wrote the new edge in a microtask. A later settings save from React state restored the previous edge. `FloatingOrb` also read the edge from `loadSettings()`. `SettingsCenter` copied a stored edge into state only on mount.

## Fix

- `FloatingOrb` receives `snapEdge` from app settings and reports position plus edge through `onPlacementChange`.
- `App.tsx` saves `{ ...prev, orbPosition, orbSnapEdge }` together.
- Drag snap, settings-edge change, and resize re-dock update that same object.
- The localStorage side write and the SettingsCenter mount reconcile were removed.

After the fix, the same probe kept `orbSnapEdge: left` and `orbPosition.x: 16` after the theme change and after reload.

## Tests

Failed reruns recorded on this pass: none.

- `npm run typecheck`: passed.
- `desktop/orb_snap_persist.mjs` with Edge against `http://127.0.0.1:1420`: `Orb snap persistence PASSED`.
- `desktop/diamond_e2e.mjs` with Edge against `http://127.0.0.1:1420`: passed, including AT-014 and the orb drag assertion.
- `desktop/session_state.mjs` with Edge: 17 passed. The existing 5000 ms timeout was not raised.

## Remaining defects

- Display copy is only partly localized.
- Native Windows orb window was not retested in this pass.
- Screen reader output was not observed.
- Keyboard reopen of a hidden orb still depends on the existing show-orb control.

## Resume action

On `cursor/premium-ui-a11y-be14` in `C:\agent\worktrees\a-ui-be14`, serve the desktop source, then rerun `desktop/orb_snap_persist.mjs`, `desktop/diamond_e2e.mjs`, and `desktop/session_state.mjs` with Edge. Do not push unless the coordinator asks.
