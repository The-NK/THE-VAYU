# Architecture and feature inventory

## Request path

React keeps the editable draft, session token and tab reminders in memory. Only submitting a draft sends text to FastAPI. Local reminders and external-link previews bypass the engine. An explicit link click shares the query with the named site. These actions never enter engine history or its audit. The microphone visualization samples the live MediaStream through Web Audio. The static contour illustration carries no voice data.

For US English with the model installed, an AudioWorklet passes 16 kHz mono blocks to a Vosk WebAssembly worker. The acoustic model can stay warm for two minutes. Capture stops on completion, Escape, navigation, tab hiding or the recording deadline. Other locales try browser-local recognition before asking permission for provider processing. The recognition service may use a separate microphone stream. Noise suppression, automatic gain and echo cancellation are device requests. An adaptive RMS threshold and silence window supplement provider endpoint detection. Playback uses installed local speech synthesis voices only. The Python transcript adapter handles text fixtures, with no backend audio recognition.

The API authenticates the owner session before routing. POST /commands/stream sends newline-delimited phase, step result and final task records. POST /commands returns a single JSON task. Deterministic normalization and planning precede policy checks across every step. Hard blocks stop the whole plan. Confirmation pauses the plan until an explicit decision. Scoped adapters check grants during execution. A failure skips later steps. Cancellation can stop remaining steps and cannot retract an action already running. Review history after any interruption. No LLM interprets retrieved content. No client supplies executable code, arbitrary tool parameters or host paths.

## Capabilities

| Surface | Available behavior | Boundary |
|---|---|---|
| Assistant | Editable interim text, language picker, pause/resume playback, interruption, keyboard shortcuts, themes, reduced motion, history and search | English command grammar. No open-ended conversation, translation, wake word or automatic background listening |
| Notes | Write a unique Markdown note, soft-delete a sandbox file after approval, undo if safe | Files live on the engine. No general filesystem access or automatic file organization |
| Calendar | Schedule, list and undo temporary events | Time is a label. No calendar provider, invitations or durable scheduling |
| Reminders | In-tab alert for seconds, minutes or hours up to one day. Dismiss to cancel | No system notifications. Closing or refreshing the tab loses alerts. Browser throttling can delay them |
| Search and apps | Preview DuckDuckGo queries and fixed Maps, YouTube or Calendar links. Open by clicking | Server checks supplied URLs against an allowlist without fetching. No browser automation or verification of a destination |
| Context | Up to five steps separated by “then”, note references, messaging follow-ups, corrections such as “Call Ravi… wait, no, Maya instead” | The corrected call is unsupported. Messages are preview only. No SMS, Slack, WhatsApp or Telegram delivery |
| Inspector and activity | Latest structured task, policy outcomes, redacted audit, scoped reversal | Audit is append-only application data, without tamper evidence. Undo closures expire on restart or eviction |
| Memory | Store, edit and delete preferences. View and delete contacts/projects. API upserts and export. Wipe all memory and routines | Preferences are records. No universal application of preferences. Optional pattern learning stores repeated commands encrypted. Disable future collection via Permissions and wipe to remove old counts |
| Routines | Create and delete via API. Inspect and toggle saved status | No scheduler executes routines |
| Android source | HTTPS pairing, local safety check, on-device speech on supported API 31+ devices, transcript editing, explicit device calendar launch prompt | Requires OS permissions and an installed calendar handler. No remote launch or accessibility automation. App unverified |
| Tauri source | Local React shell with Rust target/path preflight, orb bounds clamping | No arbitrary shell/FS execution. Full native Windows/Linux runtime build unverified on this host |

### Cross-platform capability matrix

| Capability | Browser preview | Windows / Tauri (source) | Android (source) |
|---|---|---|---|
| Text chat & Ask / Plan / Agent modes | Available (paired) | Available (paired) | Available (paired HTTPS) |
| Local English dictation (Vosk WASM) | Available (after `prepare-speech.sh`) | Available (WebView pending verify) | Unavailable (uses Android API 31+ on-device recognizer) |
| Browser/OS Speech Recognition fallback | Permission-required (consent prompt if remote) | Permission-required | Permission-required (`RECORD_AUDIO`, on-device API 31+) |
| Live mic level meter & device switching | Permission-required (`getUserMedia` / `enumerateDevices`) | Permission-required | Permission-required (`onRmsChanged`) |
| Local TTS playback & rate control | Available (installed local voices) | Available (OS voices) | Available (offline local TTS voices) |
| In-page / in-app floating voice orb | Available (draggable, edge-snapping, viewport-clamped) | Available | Available |
| System-wide always-on-top floating overlay | Unavailable (requires Tauri/Android native) | Source implemented (`window.rs`, unverified on Windows) | Permission-required (`SYSTEM_ALERT_WINDOW`, `VayuFloatingOrbService`, unverified on device) |
| Sandbox notes, read/list/delete/undo | Available (requires `files.sandbox` grant) | Available (same backend) | Available (same backend) |
| Durable reminders & calendar (UTC + timezone) | Available (requires `calendar.events` grant) | Available | Available + explicit device Calendar intent launch |
| Native app launching / OS automation | Unavailable (honest limitation shown) | Unavailable (constrained allowlist check only) | Permission-required (explicit Calendar intent only; protected apps hard-blocked) |
| Outbound SMS / WhatsApp / Slack / Email | Unavailable (preview & approval only) | Unavailable (preview & approval only) | Unavailable (preview & approval only) |
| Payments / banking / password managers / 2FA | Hard-blocked | Hard-blocked | Hard-blocked |
| Pairing challenges & device revocation | Available | Available | Available |
| Encrypted memory, opt-out, export, wipe | Available | Available | Available |
| WebSocket task stream & cursor resume | Available | Available | Available (REST baseline; WS upgrade deferred) |
| System lock-screen notifications | Unavailable (in-tab only) | Deferred (OS toast unverified) | Source implemented (`VISIBILITY_PRIVATE`, unverified on device) |

## Trust and recovery

Each deployment has one owner. The pairing key exchanges for an in-memory bearer valid for one hour. DELETE /pairing revokes that session. Sixteen simultaneous sessions, twenty pairing requests and 240 private requests per minute are process-wide bounds. Health is public. Use exact CORS origins and HTTPS off loopback. No cookie authentication. A hostile client with an owner token can change grants. Device labels and conversation IDs are context, never identity.

One process serializes state mutations. Clients should reuse Idempotency-Key for the same submission only. The most recent 1,024 keys and up to 200 tasks live in RAM. Clearing history drops context and pending plans. Replay protection cannot survive restarts. Confirmations are single-use. Safe reads retry once on connection failure. Writes require user review on uncertain outcomes. File undo checks for conflicts. Neither file writes nor audit appends form a distributed transaction.

Memory uses a Fernet-encrypted file replaced atomically. Back up the data and key before upgrading. The legacy loader preserves grants, clears plaintext pattern counts and migrates the file. Earlier audit files can contain unredacted text. Review and secure old volumes before reuse. Current audit writes retain action types, outcomes, rule IDs, timestamps and reversal identifiers. Keep access logs off, protect monitoring exports and never rely on regex secret detection as a data-loss prevention system.
