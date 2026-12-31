# Agent A · Native product

Private checkpoint on the isolated Agent A branch. The central AX ledger and historical ledgers were not changed. Release stays **NOT READY**.

## Snapshot

- Branch: `cursor/native-a-a11y-3c3f`
- Parent Agent A head: `4b458602cf602110efeb434aeb7ed0cbe46b52da` on `cursor/native-product-agent-a-3c3f`
- Common baseline: `caf5fb63cc7f546c77072e76631d86d7ad40d736` on `cursor/native-desktop-control-31a3`, targeting `vayu/private-voice` at `6ca196ed583eddee9a299c8ea0ffe3032bd6d433`
- Previous tested product revision: `96237e214068cb4c6ec0c55a8c4e58e420a79f12`
- Tested product revision for this slice: `09142c6fde5cccbab7b7572a4133c37e998d5442`
- Earlier keyboard and palette repair: `1792d79d74a2ceb9f547eb76d520da2b0f7230e5`
- Earlier text-scale and keyboard repair: `5cb3579c9b575bd62ad996657e7f6d3a4c013faa`
- This slice: desktop accessibility and floating-control UI in the browser. Native live window tests were not run.
- Runner: Windows Server 2022 VM, Edge as the Playwright browser, stand-in engine and Tauri bridge. No NVDA, no TalkBack.
- Installed app: not replaced.
- Untouched: Agent B branch, `docs/ax-current.csv`, historical ledgers, installed binary, merge, deploy, publish

## First work · J01 and J04

Baseline reproduction on this candidate, before the repair: `live_15_undo_keeps_a_window_moved_away_and_back` failed because Undo reported `Put Vayu Fixture back where it was.` after the fixture was moved away and exactly back. `live_6_study_layout_keeps_typing_and_undoes_only_its_own_moves` failed at the same ownership check. Geometry alone could not see that later revision.

Repair in `desktop/src-tauri/src/control/layout.rs`:

- A dedicated WinEvent thread pumps messages so out-of-context move events are delivered without a host `watch()` call.
- Only windows Vayu has placed are watched.
- Undo waits briefly for late move events, then keeps a window whose later revision is recorded even if the visible rectangle matches the earlier receipt.
- Own `SetWindowPos` events are ignored by generation time.

Regression: `live_15` moves the fixture away and back without a manual `watch()` call. `live_14` covers a closed target and a same-title replacement.

## Observed this run

Product repair `5cb3579c9b575bd62ad996657e7f6d3a4c013faa` was tested from this branch. These are browser and harness observations. They do not close installed AX-10 or AX-11 rows.

| Check | Result |
| --- | --- |
| `npm run build` | typecheck and Vite build passed |
| `desktop/session_state.mjs` with Edge | 17 cases passed |
| Idle dashboard 390×844 after stand-in pairing | Send fully in view at 44×44. No horizontal overflow. Approve, Cancel, Stop and Undo absent because no review was active. |
| Review dashboard 390×844, long Telugu and Hindi summary, 100% text | Approve plan and Cancel started below the viewport at y 1238. After scroll both were fully in view at 44 px height. No horizontal overflow. |
| Review dashboard 390×844, 130% text, en-XA, before repair | `data-text-scale` was 130, but body stayed 16 px and Approve plan stayed 14 px. |
| Review dashboard 390×844, 130% text, after repair | Body 20.8 px. Approve plan and Cancel 18.2 px and 46 px high. Both started below the viewport and were fully in view after scroll. No horizontal overflow. Keyboard focus on Approve plan showed a 3 px solid outline. |
| Stop and Undo at 390×844 and 130% after repair | Both started below the viewport and were fully in view after scroll. Font 18.2 px. |
| Browser floating orb, before repair | Enter did not expand the orb. Click did. Escape after click restored focus to the orb. |
| Browser floating orb, after repair | Enter expanded the panel and moved focus to the command draft. Escape collapsed it and restored focus to the orb. Status text was Idle. |
| Native `orb.html` at 340×372, stand-in bridge | Compact labels Idle, Listening, Thinking, Waiting for approval, Applying, Interrupted, Stopped, Offline and Failed were present after waiting for the view update. |
| Native orb review at 340×372 and 130%, long labels | Waiting for approval was visible. Approve, Cancel, Speak and Swap sides were 44 px high and fully in view. Approve wrapped onto a second footer row. |
| Native orb choice, long Telugu and Hindi labels, 130% | Labels were not clipped. The Hindi choice started below the visible ask area and was fully in view after scroll. Cancel stayed in view. |
| Native orb Stop and Undo at 130% | Both 44 px high and fully in view. |
| Native orb non-editable review, after repair | Focus moved to Approve. Escape from an editable review restored focus to the orb button. |
| NVDA / TalkBack | Not run. |

## Defects reproduced and repaired

1. Text scale 130% did not change body or button type size, because `--text-scale` was set on a descendant of `body` and buttons used a fixed 14 px size.
2. The in-page floating orb ignored keyboard Enter and Space, because expand ran only on pointer-up.
3. A non-editable floating review opened without moving focus into the dialog.
4. Floating-control buttons were 32 px high, header icon buttons were 30 px wide, and long choice labels were clipped when the ask list shrank them.

The dashboard review, Stop and Undo controls still start below a 390×844 fold when the task card is long. Scrolling brought each measured control fully into view. That is a browser layout observation, not an installed AX-11.3 pass.

## Follow-up · high contrast, motion, keyboard, and other client surfaces

These observations used Edge, the stand-in engine, and a stand-in Tauri bridge on product revision `1792d79d74a2ceb9f547eb76d520da2b0f7230e5`, except the before-repair rows, which were taken on `aaea363f1aecdd6f5cf31aa1bb44b4ac57bec476`. They do not close AX-11.

| Check | Result |
| --- | --- |
| Pairing, light, normal contrast | Pairing key contrast 14.39. Keyboard focus on Pairing key and Connect showed a 3 px solid outline. Tab order from Pairing key: Connect, Switch theme, page body, Pairing key. |
| Pairing, light, high contrast | `data-contrast` high. Ink `#081211`, accent `#07473b`. Connect contrast 10.64. |
| Dashboard review, light, normal | Approve plan contrast 6.59. Focus outline 3 px solid. Floating view `highContrast` false. |
| Dashboard review, light, high | Tokens ink `#081211`, accent `#07473b`. Approve plan contrast 10.64. Floating view `highContrast` true. |
| Dashboard review, dark, normal | Approve plan contrast 10.5. Floating view `highContrast` false, `dark` true. |
| Dashboard review, dark, high | Tokens ink `#ffffff`, accent `#8cf5d7`. Approve plan contrast 14.33. Floating view `highContrast` true. |
| Settings Appearance | High contrast checkbox, reached by Tab, showed a 3 px outline. Space set `data-contrast` high. Reduced motion set `data-reduced-motion` true and button transition to none. After repair the checkbox was 24×24. |
| Settings Accessibility | Reduced-motion checkbox set `data-reduced-motion` true and button transition to none. Before repair the shortcut list omitted the command palette. After repair it listed Ctrl / ⌘ Shift P. |
| OS `prefers-reduced-motion: reduce` with no saved settings | `data-reduced-motion` true. Button transition none. This is a browser media query, not a Windows system text-size check. |
| Browser orb executing | Default spinner animation `vayu-spin`. With reduced motion, animation none and transform none. The status label stayed Applying. |
| Native `orb.html` thinking, compact | Default spinner animation `orb-spin`. With reduced motion, animation none and transform none. Label stayed Thinking. |
| Native orb review contrast | Dark normal Approve 10.61. Dark high 14.33. Light normal 7.16. Light high 10.64. `highContrast` set `data-contrast`. Focus outline 2 px solid. |
| Native orb unpaired | Accessible name `Vayu, Not paired. Open the floating control.` |
| Native orb Enter | Panel opened and focus moved to Command, with a 2 px outline. Open Vayu and Collapse were 44×44. |
| Native editable review Tab | Cancel, Swap sides, Speak, Approve, then the orb button. Focus outlines stayed 2 px solid on those controls. |
| Dashboard keyboard | From Command, Tab reached Stop and Approve plan. Both showed a 3 px solid outline. Dark Stop contrast 10.5. Escape during review left Approve plan on screen. |
| Browser orb Enter, after a paint wait | Focus moved to Floating command draft with a 3 px outline. Tab then reached Voice and Hide orb. |
| Browser orb panel at 390×844 and 130%, before repair | Ask, Plan, Agent and Research were 34 px high and in view. |
| Browser orb panel at 390×844 and 130%, after repair | Those mode buttons were 44 px high and in view. No horizontal overflow. |
| Command palette, before repair | Ctrl+K focused Command and did not open the palette. Ctrl+Shift+P opened it and focused Filter commands. No launcher button was present. Tab left the dialog after Switch to dark theme. Escape closed it and restored Command. Escape during a review left Approve plan on screen. |
| Command palette, after repair | Header launcher Open command palette was 44×44. Ctrl+Shift+P still opened the dialog and focused Filter commands. Tab wrapped from Switch to dark theme to Filter commands. Shift+Tab from the filter moved to Switch to dark theme. Escape closed the dialog. At 390×844 the header buttons stayed 44×44 and in view, with no horizontal overflow. |
| `npm run build` | typecheck and Vite build passed |
| `desktop/session_state.mjs` with Edge | 17 cases passed |
| NVDA / TalkBack / installed native window / system text size | Not run. |

## Follow-up defects reproduced and repaired

1. Tab left the command palette after the last enabled action, even though the dialog is marked modal.
2. The Accessibility shortcut list and the header had no way to discover the command palette, which opens with Ctrl+Shift+P.
3. In-page floating mode buttons were 34 px high.
4. Settings checkboxes were 22×22.

Dashboard selects observed in this run included Speech language at 31 px high and Theme mode, Density, and Text scale at 37 px high. Those sizes were recorded and not changed in this follow-up.

## Follow-up · pairing Tab stop, select height, and remaining client checks

These observations used Edge, the stand-in engine, and a stand-in Tauri bridge. The pairing and select decisions were taken on `e49bb63c2a9a8a26b9004fd41a9619b166d42763`. Later repairs were retested on product revision `09142c6fde5cccbab7b7572a4133c37e998d5442`. They do not close AX-11.

### Requirement decisions

| Item | Requirement check | Decision |
| --- | --- | --- |
| Pairing Tab order included the page body between Switch theme and Pairing key | R21.02 asks for predictable traversal and visible focus. AT-012 asks for a visible focus order and no trap. Reproduced: from Pairing key, Tab reached Connect, Switch theme, `BODY` (`tabIndex -1`, no outline), then Pairing key. A two-button fixture page in the same Edge and Playwright setup also landed on `BODY` between Beta and Alpha on wrap. The pairing controls themselves kept a 3 px outline. | Recorded as the same wrap stop seen on the fixture page. Pairing Tab order was left unchanged. |
| Dashboard selects stayed 31 to 37 px high | R98.02 asks for comfortable mobile touch targets and does not set a numeric height. AX-11.3 historical evidence measured review action buttons at 44 px, not selects. Product CSS `min-height: 44px` applies to `button` and `a`, not `select`. Rechecked at 390×844 and 130%: Speech language 31 px, Filter tasks 41 px, settings selects 43 px, vault selects 47 px. Closed select text was not clipped. | Recorded. Selects were left unchanged. |

### Other defects reproduced and repaired

1. Invalid pairing disabled Connect and dropped keyboard focus onto the page body. After repair, focus returned to Pairing key with a 3 px outline.
2. Successful pairing left focus on the page body. After repair, keyboard pairing focused Command, or Skip onboarding when that card was shown. Both showed a 3 px outline.
3. Closing onboarding with Skip or Finish left focus on the page body. After repair, both moved focus to Command with a 3 px outline.
4. At widths up to 960 px, `nav button { width: 100% }` made each primary tab as wide as the strip. At 320×720 only Assistant was in view. Settings search was 22 px wide, and each settings section button was about 298 px wide. After repair, five primary tabs were in view at 320; Settings scrolled into view, kept a 3 px outline, and opened. Settings search was 266 px wide. Section buttons kept their own widths.
5. The TTS voice select was 502 px wide at 390×844 and 130%, with the right edge past the viewport. After repair it was 304 px wide and fully in view.
6. At 320×720, en-XA and 130% text, the pairing key was 45 px wide and a 17-character value was clipped. After repair the key was 224 px wide, the value was not clipped, and Connect stayed in view with a 3 px outline.

### Observed after those repairs

| Check | Result |
| --- | --- |
| Pairing Tab wrap, after the decision | Same body stop as the fixture page. Connect, Switch theme, and Pairing key still showed a 3 px outline. |
| Dashboard selects at 390×844 and 130% | Speech language 31 px. Filter tasks 41 px. Neither closed control clipped its text. |
| Dashboard mode buttons at 390×844 and 130% | Ask, Plan, Agent, and Research stayed 36 px high. R98.02 sets no numeric height, so they were left unchanged. |
| Playback speed at 390×844 and 130% | Range height 16 px. No owned numeric bar. Left unchanged. |
| Permissions shortcut selects | `open_key` labelled Open the floating control. `stop_key` labelled Stop and turn off. Height 43 px at 390×844 and 130%. |
| Inspector, Activity, Memory, Settings sections | No unlabeled button, link, input, select, or textarea by the accessible-name check. Settings sections included General, Voice, Appearance, Floating assistant, AI, Owner AI Vault, Tools & devices, Privacy, Accessibility, and About. |
| Dashboard Tab from Command | Next 12 stops were Open command palette, Toggle floating orb, Switch theme, Ask, Plan, Agent, Research, Speech language, New topic, Hide private previews, Filter tasks by status, and Search history. Each showed a 3 px outline. |
| Command palette Escape | Focus returned to Command. |
| Compact density | Appearance Density set `data-density` compact. |
| 320×720 English 100% | Document overflow-x false. Pairing key and Connect in view. |
| 320×720 and 390×844, en-XA, 130% | Pairing title used the long-string copy. Mode labels wrapped. Send stayed 44×44 and in view. Document overflow-x false. |
| Native `orb.html` Stop and Undo at 340×372, 130%, high contrast | Both 44 px high and fully in view. Focus outline 2 px solid. `data-contrast` high. This is the orb page in Edge, not an installed native window. |
| `npm run build` | typecheck and Vite build passed |
| `desktop/session_state.mjs` with Edge | 17 cases passed |
| NVDA / TalkBack / installed native window / system text size | Not run. |

At that earlier follow-up, AX-11.1 through AX-11.4 stayed `NOT_RUN`. Release stays **NOT READY**.

## Follow-up · AX-11.3 bounds, AX-11.2 keyboard, AX-10.4 package, R98.02 adjacency

These observations used headless Edge, the stand-in engine, and a stand-in Tauri bridge on product revision `09142c6fde5cccbab7b7572a4133c37e998d5442`. Headless mode was used because live fixture windows were already running on this VM. They do not close installed AX-10 or AX-11 rows.

### AX-11.3 browser bounds

Every measured approval, dismissal, and emergency control used 130% text and long Telugu and Hindi labels. A control that started below the fold was scrolled into view before the final bounds were recorded.

| Surface | Result |
| --- | --- |
| Dashboard review at 390×844 | Approve plan started at y 1584. After scroll it was fully in view at 135×46. Cancel was 78×46 and fully in view. |
| Dashboard review at 320×720 | Approve plan and Cancel were fully in view after scroll, both 46 px high. |
| Message review | Edit target and Cancel were fully in view at 390 and 320. At 320, Cancel wrapped under Edit target. |
| Window choice | Telugu and Hindi choice buttons wrapped and were not clipped. At 390 they were 288×103. At 320 they were 218×159 and 218×131. Cancel stayed 46 px high and fully in view. |
| Layout review | Approve plan, Swap sides, and Cancel were fully in view at 390 and 320. |
| Plan review | Run in Agent mode and Cancel were fully in view at 390 and 320. |
| Executing task | Stop started below the fold at y 1123 on 390 and y 1185 on 320. After scroll it was fully in view at 92×46. |
| Completed task | Undo and Put windows back were fully in view at 390 and 320, both 46 px high. |
| Due reminder | Dismiss was fully in view at 86×46 on 390 and 320. |
| Activity | Undo was fully in view at 71×48 on 390 and 320. |
| In-page floating panel at 390×844 | Send 44×44, Voice 98×46, Hide orb 96×46, all fully in view. |
| Native `orb.html` at 340×372 | Approve 90×44, Cancel 75×44, Speak 92×44, Swap sides 44×44. Approve sat on a second footer row. Telugu and Hindi choices were 306×92 and fully in view after the second choice was scrolled. Stop 81×44 and Undo 88×44 were fully in view. This is the orb page in Edge, not an installed window. |

No measured approval, dismissal, or emergency control stayed clipped or outside the viewport after scroll. Document overflow-x stayed false on the dashboard passes.

### AX-11.2 keyboard

| Check | Result |
| --- | --- |
| Review | From Command, Tab reached Approve plan in 11 steps. The outline was 3 px solid. Escape left focus on Approve plan and left the review on screen. |
| Stop | From Command, Tab reached Stop in 11 steps. Enter sent Stop. Focus returned to Command with a 3 px outline, and Stop disappeared. |
| Essential walk | A 40-step Tab walk from the page start reached Assistant, Inspector, Activity, Memory, Permissions, Settings, Ask, Plan, Agent, Research, and Dictate. |
| Command palette | Ctrl+Shift+P focused Filter commands. Escape returned focus to Command with a 3 px outline. |
| Native orb Escape | Escape collapsed the executing panel and left focus on the orb button with a 2 px outline. |

### AX-10.4 package observation

These are local observations on product revision `09142c6fde5cccbab7b7572a4133c37e998d5442`. They are supporting evidence only. The parallel ledger row is `BLOCKED` because Docker is absent and the clean container build cannot be created on this VM.

`desktop/dist` and `desktop/node_modules/.vite` were removed. `npm run build` then passed from that empty frontend cache. The rebuilt `desktop/dist` contained:

| File | SHA-256 |
| --- | --- |
| `orb.html` | `cecf755536476b2f37eb180a9a9a7cb1d8117b0537490ecdd404ccadb7610782` |
| `index.html` | `b6ef682399839b0eb27569aa9a834094149f01ae894409c502cfc2c890aca8ee` |
| `favicon.svg` | `004655bff4cb2b99f556ebcb829c7a1f9cc15ac702d3ff5efa0a582c45834e99` |
| `capture.js` | `99eebfff24b415f67d8200e528c807d835492ae8faaa6ab29a29bb1435dace1e` |
| `assets/orb-Hi3M6XXp.js` | `b2fc980dd931252cfb9c3a15802beac57e6e115c524c0b053042751622878c33` |
| `assets/orb-D9Z4qYRn.css` | `e4191a75259755675f74fb365952f9f74a86dc749a01cf53dadcf1fe70fc393c` |
| `assets/tokens-BchPIEXb.js` | `0c21176c542a23885d3479f8ae79086e521b465148bd06dc2c96f9955d67b41a` |
| `assets/tokens-BAP3hE5-.css` | `bd02a242e9a322435292631660f36f56af07bf48e81258827915140c6ecc09eb` |
| `assets/index-CHaJSMZ5.js` | `2fc1b5db9f6cd1d2f6752b490a7515b973d319c2521cbcc1c9712bc54c3a3512` |
| `assets/index-DBN77Yey.css` | `4bb7186868f2164bf8990621a044b3cd67fb6d57d2eeb3edb346b364977e0739` |
| `assets/local-DkN1GL-I.js` | `3835bbcefbbe8dc4c544f175eb19ff8841bace9114ac675f3036b059a6a72e9f` |

Built `orb.html` referenced `/assets/orb-Hi3M6XXp.js`, `/assets/tokens-BchPIEXb.js`, `/assets/tokens-BAP3hE5-.css`, and `/assets/orb-D9Z4qYRn.css`. No `C:\agent`, `file:///`, or `/src/` developer path was present in the rebuilt dist files.

Headless Edge loaded that `orb.html` from a local server that served only the rebuilt dist directory. The page and those four referenced assets each returned 200. No request left that local origin. The rendered `#root` contained the idle orb button labeled `Vayu, Not paired. Open the floating control.` Visible body text was empty because that button is an SVG. The same load reported `TypeError: Cannot read properties of undefined (reading 'transformCallback')` because the Tauri bridge is absent outside the native host. This is a built-file load, not an installed-window load.

The worktree had no `@tauri-apps/cli`, and `desktop/package-lock.json` does not list that package. No extra CLI was installed. An isolated `cargo build --release --locked --features tauri/custom-protocol` wrote `desktop/src-tauri/target/release/vayu-desktop.exe` (SHA-256 `96409547f60c99b00d4579ceba0f9650b9fd0c3e3a3f192fb7aa077e1880f0e2`, 12,040,704 bytes). No MSI, NSIS, or `bundle` directory was produced. The exe was not launched, installed, or used to replace Vayu.

That custom-protocol build wrote 11 brotli files under `tauri-codegen-assets`. Nine decoded files matched the rebuilt dist hashes for the scripts, styles, `capture.js`, and `favicon.svg`. The two HTML files were rewritten by Tauri and still referenced the same `/assets/` paths and `/favicon.svg`. All 11 compressed files were present inside the exe. The decoded packaged `orb.html` had no developer filesystem path. The exe still contained the config string `http://localhost:1420/../dist`.

Docker is not installed on this Windows VM. The desktop container image was not built, and files inside a finished container were not enumerated. AX-10.4 is `BLOCKED` for that missing container build.

### R98.02 adjacent controls

Adjacent dashboard controls were checked at 390×844 and 130% text. Twenty neighboring button or link pairs were compared. None of those boxes overlapped. Measured gaps included 0 px between primary tabs, 2 px between Ask, Plan, Agent, and Research, 4 px between header icon buttons, and 8 px between idea buttons. A point in the gap between header icons, mode buttons, or idea buttons hit the parent surface, not the neighboring control. R98.02 does not state a 44 px height. Product CSS sets `button` and `a` to `min-height: 44px` and `min-width: 44px`. The only dashboard buttons under that size were Ask, Plan, Agent, and Research at 77×36, matching the more specific `.mode-switch button { min-height: 36px }` rule. Those mode buttons were left unchanged.

### Contrast recheck on this product revision

| Surface | Light normal | Light high | Dark normal | Dark high |
| --- | --- | --- | --- | --- |
| Connect | 6.59 | 10.64 | 10.5 | 14.33 |
| Pairing key | 14.39 | 19.01 | 15.07 | 18.63 |
| Approve plan | 6.59 | 10.64 | 10.5 | 14.33 |
| Cancel | 5.98 | 9.65 | 8.84 | 10.6 |

### Still not run

- AX-10.1, AX-10.2, and AX-10.3 need the installed Windows app or a display change. The installed app was not replaced. A second monitor was not available.
- AX-10.4 is `BLOCKED`. Docker is absent, so the clean container build and finished-image enumeration did not run. The local dist, offline `orb.html` load, and isolated Tauri exe observations above are supporting evidence only.
- AX-11.4 needs NVDA or TalkBack. NVDA was not installed.
- Browser bounds recorded above do not close AX-11.3.
- `desktop/session_state.mjs` with Edge: 17 cases passed.

## Follow-up · AX-11 rendered contrast, keyboard, and scaled bounds

These observations used headless Edge, the stand-in engine, and a stand-in Tauri bridge on product revision `09142c6fde5cccbab7b7572a4133c37e998d5442`. No product file was changed. No owned contrast, keyboard, or clipping defect was reproduced. Release stays **NOT READY**.

Environment recheck before the ledger update:

- Docker was not on PATH, and Docker Desktop paths were absent. AX-10.4 stays `BLOCKED`.
- NVDA was not installed and no NVDA process was running. TalkBack is not available on this Windows VM. Narrator.exe is present and was not used as NVDA evidence.
- Installed Vayu was not found under Program Files, LocalAppData, uninstall keys, or the Start Menu. No Vayu process was running. The installed app was not installed or replaced.
- One display was present: `DISPLAY2` 1024×768, work area 1024×728.
- System text size was not changed. `LogPixels` was 96. `HKCU\Software\Microsoft\Accessibility` had no `TextScaleFactor`.

### AX-11.1 rendered contrast

The rendered app was measured at rest, hover, focus, and pressed for labeled buttons, links, inputs, selects, and textareas. Themes were light, dark, system-light, system-dark, and each with high contrast. A second light-normal pass matched the first. No measured control was below 4.5:1. axe reported no violations.

| Theme | Rest minimum | Hover minimum | Focus minimum | Pressed minimum |
| --- | --- | --- | --- | --- |
| Light normal | 5.46 speech-language select | 5.05 Ask | 5.46 speech-language select | 5.46 speech-language select |
| Light high | 6.21 waiting orb | 6.21 waiting orb | 6.21 waiting orb | 6.21 waiting orb |
| Dark normal | 8.46 Assistant | 6.99 Ask | 8.46 Assistant | 8.46 Assistant |
| Dark high | 10.15 Assistant | 10.15 Assistant | 10.15 Assistant | 10.15 Assistant |
| System light | 5.46 speech-language select | 5.05 Ask | 5.46 speech-language select | 5.46 speech-language select |
| System dark | 8.46 Assistant | 6.99 Ask | 8.46 Assistant | 8.46 Assistant |
| System light high | 6.21 waiting orb | 6.21 waiting orb | 6.21 waiting orb | 6.21 waiting orb |
| System dark high | 10.15 Assistant | 10.15 Assistant | 10.15 Assistant | 10.15 Assistant |

Native `orb.html` review minima were 10.61 Approve in dark normal, 13.03 waiting orb in dark high, and 6.21 waiting orb in light normal and light high.

Spin frames used `document.getAnimations()` pause and `currentTime` at 0, 275, 550, and 825 ms. A later hold check kept `currentTime` 275 and the same transform after 400 ms. Dashboard orb label contrast stayed 6.59. Native `orb.html` Applying label contrast stayed 10.61. Transforms changed at each frame. The unmodified run is retained for Agent C as `ax11-complete.json`, SHA-256 `c4303cd791264f7f6e1436eae1140f14a7188abb4d32f307bfa9c00334472bdf`.

The parallel AX-11.1 row is `IMPLEMENTED_NOT_VERIFIED`. Agent C has not independently rechecked it.

### AX-11.2 keyboard session

No pointing device was used after the session started.

| Step | Result |
| --- | --- |
| Pair | Tab reached Pairing key. Typed the key. Tab reached Connect. Enter paired. Focus moved to Skip onboarding with a 3 px outline. |
| Composer | Enter skipped onboarding. Focus moved to Command with a 3 px outline. Typed `open notepad` and pressed Enter. |
| Review | Focus was the page body. Tab reached Approve plan in 11 steps: Speech language, Take a note, Plan an event, Remind me, Search the web, New topic, Hide private previews, Filter tasks by status, Search history, Clear history, Approve plan. The review box has no dialog role. |
| Escape during review | Focus stayed on Approve plan. The review stayed on screen. |
| Stop | Enter on Approve plan showed Stop. Tab from Command reached Stop in the same 11-step path. Enter cancelled the task. Stop disappeared. Focus returned to Command with a 3 px outline. Calls included `POST /tasks/kb/confirm` and `POST /tasks/kb/cancel`. |
| Floating dialog | Tab reached the floating orb. Enter opened `Vayu floating assistant` and focused Floating command draft. Escape closed the dialog and returned focus to the orb with a 3 px outline. |
| Command palette | Ctrl+Shift+P opened Command palette and focused Filter commands. Escape closed it. Focus returned to the orb, which had opened the palette. |
| Native `orb.html` dialog | Enter opened the executing dialog and focused Command. Tab reached Speak, then Stop. Escape closed the dialog and returned focus to the orb with a 2 px outline. This is the orb page in Edge, not an installed window. |

The parallel AX-11.2 row is `IMPLEMENTED_NOT_VERIFIED`. Joint J22 was not run.

### AX-11.3 scale, viewport, and labels

System text size could not be treated as increased. Product text scale 130%, widths 390×844 and 320×720, and long Telugu and Hindi labels were still measured. A control was scrolled into view before its final bounds were recorded.

| Control | 390×844 | 320×720 |
| --- | --- | --- |
| Telugu choice | 288×74, fully in view, not clipped | 218×103, fully in view, not clipped |
| Hindi choice | 287×46, fully in view, not clipped | 218×74, fully in view, not clipped |
| Choice Cancel | 78×46, fully in view | 78×46, fully in view |
| Approve plan | 135×46, fully in view | 135×46, fully in view |
| Review Cancel | 78×46, fully in view | 78×46, fully in view |
| Stop | 92×46, fully in view | 92×46, fully in view |
| Dismiss | 86×46, fully in view | 86×46, fully in view |
| Cancel reminder | 159×46, fully in view | 159×46, fully in view |

Document overflow-x stayed false. Native `orb.html` at 340×372 and 130% kept Approve 90×44, Cancel 75×44, Speak 92×44, Swap sides 44×44, Telugu 306×67, Hindi 306×44, choice Cancel 75×44, and Stop 81×44 fully in view and not clipped. Those are Edge bounds, not scaled native layouts. AX-11.3 stays `BLOCKED` because system text size was not increased and a scaled native layout was not opened.

### Still blocked or unverified

- AX-10.1, AX-10.2, and AX-10.3 are `BLOCKED` for the missing installed app, and AX-10.2 also lacks a display change.
- AX-10.4 stays `BLOCKED` because Docker is absent.
- AX-11.4 is `BLOCKED` because NVDA and TalkBack are unavailable.
- `desktop/session_state.mjs` with Edge: 17 cases passed.

## Checkpoint · AX-08.3 / J04

| Record | Observed value or stable reference |
| --- | --- |
| Exact canonical ID and duty | AX-08.3 lead A; J04 |
| Initial symptom and working control | After away-and-back, Undo restored the fixture. Untouched Undo still put a window back in `live_6` and `live_10`. |
| Source and test locations | `desktop/src-tauri/src/control/layout.rs`, `live_15`, `live_6` |
| Affected interfaces and counterpart owner | Native receipt ownership. Agent B service policy unchanged. |
| Steps and independent expected outcome | Place a disposable window, move it away and exactly back, request Undo. The later revision stays. |
| Actual observation and effect counts | `live_15` kept the placed rectangle. `live_6` kept Notepad and restored only the untouched fixture. |
| Evidence class and redacted artifact reference | LIVE harness on disposable windows. Not an installed-app observation. |
| Candidate revision and configuration | `96237e214068cb4c6ec0c55a8c4e58e420a79f12`, interactive desktop, fixture `Vayu Fixture` |
| Finding, severity and affected scope | Ownership miss on this candidate before repair. Installed binary was not retested. |
| Repair revision and independent retest | Repaired in `96237e2`. Agent C has not independently observed this checkpoint. |
| Unresolved dependency and next executable action | Repeat J04 on the installed candidate only after an authorized install. Do not replace the installed app from this branch. |
| Safe pause and rollback boundary | Revert `96237e2` on this branch. Installed app unchanged. |

## Checkpoint · AX-06.2 / J01 / BX-048

| Record | Observed value or stable reference |
| --- | --- |
| Exact canonical ID and duty | AX-06.2 lead A; BX-048 lead A; J01 |
| Initial symptom and working control | Historical installed check remains history until shown applicable. |
| Source and test locations | `live_14_a_replaced_window_does_not_take_the_old_layout` |
| Affected interfaces and counterpart owner | Native window identity. B owns planner schema. |
| Steps and independent expected outcome | Close the chosen fixture after review, open a same-title replacement, apply the old token. Neither remaining original nor replacement moves. |
| Actual observation and effect counts | Place failed with `The windows may have changed since you reviewed them. Ask again.` Both remaining rectangles were unchanged. |
| Evidence class and redacted artifact reference | LIVE harness. Installed Telugu Study space case was not rerun. |
| Candidate revision and configuration | `96237e214068cb4c6ec0c55a8c4e58e420a79f12` |
| Finding, severity and affected scope | Harness refusal held. Installed case remains open. |
| Repair revision and independent retest | No new product change was required for this harness case. C has not retested. |
| Unresolved dependency and next executable action | Installed two-Notes Telugu reproduction on a clean profile, after authorization. |
| Safe pause and rollback boundary | Installed app unchanged. |

## Other observed client work

- Desktop orb states now use the text labels Idle, Waiting for approval, Applying, Interrupted, Stopped and Failed. A live uncertain result maps to Interrupted. Browser observation only.
- Android `VoiceCaptureGate` ignores a cancelled capture generation. `CommandScreen` shows Listening, Thinking, Waiting for approval, Applying, Stopped, Failed, Interrupted, Offline and Idle. Unit tests passed. No device UI was observed.
- BX-024 stays PARTIAL. This machine has no microphone. Installed hide, minimize, restore, stop, exit and sign-in were not rerun.

## Reconciliation

Parallel ledger `docs/parallel/native-ledger.csv` still has 2,339 assignment rows. Rows not listed below remain `NOT_RUN`. No parallel row is `VERIFIED`.

- IMPLEMENTED_NOT_VERIFIED: AX-06.2, AX-08.2, AX-08.3, AX-09.1, AX-11.1, AX-11.2, BX-047, BX-048, BX-050, BX-066
- BLOCKED: BX-024, AX-10.1, AX-10.2, AX-10.3, AX-10.4, AX-11.3, AX-11.4, AX-27.1
- Central `docs/ax-current.csv` unchanged: VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18
- Installed, physical, second-monitor, NVDA, TalkBack, microphone, emulator and pairing checks remain open
- Joint client/service runs with Agent B were not started
- Release recommendation: **NOT READY**

## Next independent action

Agent C can inspect `09142c6fde5cccbab7b7572a4133c37e998d5442`, `1792d79d74a2ceb9f547eb76d520da2b0f7230e5`, `5cb3579c9b575bd62ad996657e7f6d3a4c013faa`, and the earlier product commit `96237e214068cb4c6ec0c55a8c4e58e420a79f12`. Recheck the rendered AX-11.1 contrast run and the AX-11.2 keyboard session. Installed AX-10, scaled native AX-11.3, and NVDA or TalkBack AX-11.4 remain blocked. Do not treat the browser bounds above as installed evidence.

## Interface proposal

No shared service contract change. Native move receipts remain on the Windows client. Agent B keeps common authorization and planner schemas. A stale or replaced window still fails closed and asks for a new review. The floating view gained optional `textScale` and `highContrast` fields for the native orb window only. Browser observation confirmed that `highContrast` reached the native `orb.html` view and changed Approve contrast.
