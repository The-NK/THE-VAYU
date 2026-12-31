# UI module checkpoint

Agent A worker for premium floating UI and accessibility.
Worktree: `C:\agent\worktrees\a-ui-be14`
Branch: `cursor/premium-ui-a11y-be14`
Base: `15545af3e2d6541476aa8da484b68fcda4d6efb8`
Product commit: `2283e1c0954fc2b260bc429c01f208d84c5fd9f5`

## Already completed (do not redo)

- Pairing-field focus after a failed pair
- Command palette keyboard order and Tab trap
- Compact orb mode buttons
- Narrow-layout control visibility

## Prioritized backlog

1. **P0 320px Assistant intercept.** Done. Coordinator rerun of `desktop/diamond_e2e.mjs` against `http://127.0.0.1:1420` failed at the 320px Assistant click because the collapsed orb intercepted pointer events. The same intercept reproduced on this worktree client. The orb now stays below the narrow nav, and the nav stacks above the orb.
2. **P0 Keyboard reachability.** Done for the in-page orb: Escape from any panel control, Tab trap, arrow-key move, focus return. Arrow-key move still works after the 320px clamp.
3. **P0 Session isolation in owned UI.** Disconnect already unmounts settings, palette, and the orb. `session_state.mjs` passed. Remaining session wipe lives in `App.tsx`.
4. **P1 Reduced motion, contrast, text scale.** Headings, settings nav, and other leftover px sizes now follow `--text-scale`. Accessibility exposes theme, density, scale, contrast, and motion. Appearance reset restores the OS reduced-motion preference.
5. **P1 Responsive layouts.** Expanded orb no longer covers Settings controls at 1400px or 320px. Narrow settings sections scroll in one row. Main content can scroll clear of the expanded panel.
6. **P2 Remaining polish.** `orbSnapEdge` is stored and unused. Most product strings remain outside `i18n.ts`. Settings section list has no arrow-key helper.

## Coordinator 320px failure

Observation from the coordinator: `desktop/diamond_e2e.mjs` against the worktree client at `http://127.0.0.1:1420` with Edge failed at the 320px Assistant click. Earlier diamond steps, including settings and en-XA axe checks, passed. Playwright timed out after 15000ms on `getByRole('button', { name: 'Assistant', exact: true })`. The intercepting node was `div.orb-root[data-orb-tone="idle"][data-expanded="false"]`.

Reproduction on this worktree client:

- Fresh diamond-path geometry at 320px kept Assistant at `{x:16,y:6}` and the dragged orb at the bottom or off-screen, so that click succeeded.
- The coordinator error reproduced when the collapsed orb occupied the 320px nav band. Saved position `{x:16,y:16}` left the 52px orb at `{x:16,y:16}`. The Assistant center hit the orb SVG. Playwright reported the same intercept: `div.orb-root ... data-expanded="false"` subtree intercepts pointer events.
- Cause: at `max-width: 960px`, `aside` used `z-index: 2` while `.orb-root` used `z-index: 50`, and clamp allowed the orb to `y: 16`, which covers the Assistant button.

## Defects fixed

- Expanded floating panel was a dialog without a Tab trap. Tab left the panel and entered the workspace.
- Escape collapsed the panel only from the draft field. Escape from a mode button left the panel open.
- Collapsed orb could be moved only by pointer. Arrow keys now move it.
- Expanded orb covered Settings controls: Reduced motion at 1400px, and Appearance / Accessibility controls at 320px.
- Text scale 130% enlarged body text while `h2` stayed 22px and settings nav stayed 13px.
- Accessibility settings omitted theme, density, text scale, and high contrast.
- Appearance reset forced reduced motion off even when the OS asked for reduced motion.
- Mic meters lacked meter semantics.
- Collapsed orb could cover the 320px Assistant button. Narrow clamp now keeps the orb below the sticky nav, and the nav `z-index` is 60 so Assistant stays clickable.

## Tests

Failed reruns recorded on this pass:

- Before the nav-band fix, `desktop/diamond_e2e.mjs` against `http://127.0.0.1:1420` passed seven consecutive runs through AT-014, then loop 8 timed out waiting for Settings after reload. That failure was the engine session limit, not the 320px click.
- Worktree probe with the collapsed orb at `{x:16,y:16}` and viewport 320x640: Assistant click timed out with the collapsed-orb intercept.

After the fix:

- Worktree probe at 320x640 with saved orb `{x:16,y:16}`: orb rendered at `{x:16,y:76}`, Assistant hit target was the nav button, click succeeded. ArrowDown moved the orb from `y:76` to `y:92`. Escape collapsed the panel.
- `desktop/diamond_e2e.mjs` with Edge against `http://127.0.0.1:1420`: three consecutive passes, including `OK AT-014 320px narrow layout zero overflow & axe clean`.
- `desktop/session_state.mjs` with Edge: 17 passed.
- `npm run typecheck`: passed.

## Coordinator integration items

- `App.tsx` disables primary navigation while a request is busy. That is outside this worker's owned paths.
- `App.tsx` still owns post-pair focus, Ctrl+K, and session reset.

## Remaining defects

- `orbSnapEdge` is unused; the in-page orb clamps and does not snap.
- Display copy is only partly localized.
- Native Windows orb window was not retested in this pass.
- Screen reader output was not observed.

## Coordinator verification

- Diamond with Edge against the worktree client `http://127.0.0.1:1420` passed, including AT-014.
- After integration, diamond against the rebuilt client `http://127.0.0.1:8080` passed, including AT-014.
- Independent 320px probe: saved orb `{x:16,y:16}` rendered at `{x:16,y:76}`, and the Assistant click hit the nav button.
- `session_state.mjs` first rerun failed the first case on a 5 second navigation timeout. The following rerun passed 17.
- `voice_gates.mjs` after integration passed 42. Wake stayed off.

## Resume action

On `cursor/native-product-agent-a-be14`, the next UI defect is the unused `orbSnapEdge`. Do not push unless the coordinator asks.
