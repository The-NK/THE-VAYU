# Agent A product evidence · 2 January 2027

Product head `914b4ed684754414d077bc048a60488f242d03ae`. Release stays NOT READY. No row is marked verified.

| Check | Current observation |
|---|---|
| Session-state | 220 passed on `914b4ed` |
| Security-client | 45 passed |
| Lint | 0 errors, 11 exhaustive-deps warnings |
| Production build | CSS `index-jM1U9inX.css` 18.18 kB, JS `index-B-NHfapJ.js` 270.61 kB |
| A2 stand-in scripts | EXEC-205, EXEC-189, and AX-25.2 passed on `914b4ed` using A2 head `19d1d5a` |
| AX-11.1 | Lowest labeled-text ratio was 6.11 across two light and dark passes. Spin contrast stayed 10.61 |
| AX-11.2 | Tab reached Stop, Enter returned focus to Command, and the listed essential controls were reached |
| R124.03 | Expanded orb stayed visible, Tab left the panel, and Settings, Send, Dictate, and Command stayed hittable |
| Native window | Not observed. R99.09, R141.02, and R141.06 stay NOT_RUN |

The previous record remains below.

# Agent A product evidence · 2 January 2027

Product head `ed5a513eb56f831f2439c4d152b35bf55486ddea`. Release stays NOT READY. No row is marked verified.

| Check | Current observation |
|---|---|
| Session-state | 218 passed on `ed5a513` |
| A2 stand-in scripts | EXEC-205, EXEC-189, and AX-25.2 passed on `ed5a513` using A2 head `eb0a455` |
| AX-11.3 | At 200 percent text and 390 by 844, approval labels stayed unclipped, Research stayed whole, Memory and Send scrolled into view |
| Speech format | An incompatible model header showed Unsupported speech model format and the command field stayed usable |
| EXEC-100 / EXEC-102 | Stay NOT_RUN. The decoder was not initialized with the bad header, and a failed smoke decode of a hash-valid new pack was not observed |
| R51.05 | Stays NOT_RUN. Packaged builds were not captured |

The previous record remains below.

# Pause checkpoint · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. These observations do not change historical statuses. No product code changed in this record. Work is paused. Nothing was merged and nothing was deployed.

| Check | Current observation |
|---|---|
| Historical ledger | `docs/strict-verification.csv` still has 2997 data rows |
| R96.01 presence | Historical ledger holds 855 rows R01 through R95 and 214 rows AT-001 through AT-214. R01.01, R95.09, AT-214 and R96.01 are present. Historical R96.01 remains UNREVIEWED |
| Traceability label | `docs/traceability.md` still marks R96.01 VERIFIED. That label was not copied into the historical ledger |
| Matrix strings | `docs/acceptance-matrix.md` contains AT-214 and does not contain R96.01. `docs/traceability.md` does not contain AT-214 |
| AX ledger | VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18 |
| CI on a711799 | Private browser, backend, desktop and both container builds succeeded. Android and the Windows installer were still in progress |

---

# Tabular data and scoped code inspection · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. These observations do not change historical statuses. No microphone was used. The emulator stayed offline.

| Check | Current observation |
|---|---|
| R87.01 / R87.02 | CSV analyze of a repeated ada row and a blank score returned duplicate row count 1 and missing score count 1 |
| R89.01 | Inspect list on project `demo` returned `exists` true and file `main.py`. Read returned the file content containing `hello` |
| R89 path | Read of `../secret.txt` returned 403 `Path escapes scoped project directory.` |
| R88.01 | Markdown generate of `out/review.md` returned verified true |

---

# Research presets, skills and conflict answers · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. These observations do not change historical statuses. No microphone was used. The emulator stayed offline. No paid inference was used.

| Check | Current observation |
|---|---|
| R80.01 | `/research/providers` listed quick max 2 results and 1 call, standard max 4 and 2 calls, deep max 6 and 4 calls |
| R80.03 | Standard and deep conflict fixtures each completed with 2 evidence items |
| R81.01 / R81.02 | Conflict evidence rows included `source_id`, `url`, `title`, `snippet`, `published_at` and `domain` |
| R82.02 | The conflict answer quoted only `Source A Estimate` and did not include Source B |
| R83.01 | Providers reported `general_web_search_enabled` false. Wikipedia and the public URL retriever were configured. Tavily and Brave were not configured |
| R84.01 / R84.02 | A paired `GET /skills` listed 10 skills with unique `skill_id`, version, purpose, platforms, required scopes and side-effect class. An unauthenticated list returned 401 |
| R84 skill validate | An incomplete manifest returned 422 `invalid_skill_id` |
| R86.03 | Math assist prompt `2 + 2` returned result 4 and exact true. The earlier sentence prompt `What is 2 + 2?` returned 422 `syntax_error` |
| AT-165 | The provider notice said general web search is not configured and only Wikipedia and direct public HTTPS retrieval are active |

---

# Data, scan and denominator checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. These observations do not change historical statuses. No microphone was used. The emulator stayed offline.

| Check | Current observation |
|---|---|
| Data analyze | CSV `name,score` with rows ada 9 and bo 3 returned row count, columns, types and summaries |
| Artifact generate | Markdown generate of `out/harbor.md` returned verified true and a sha256 |
| Artifact export | PPTX export returned 422 `Unsupported export format 'pptx'` |
| Code inspect | List on `missing-project` returned 200 and `exists` false. Action `explode` returned 422 |
| Answer assist | Math prompt `What is 2 + 2?` returned 422 `syntax_error` |
| Owner usage | Estimated spend 0, tokens 0, event count 0, hard stop false |
| CE-014 | `detect-secrets` scanned 290 files and reported 61 findings: 20 Secret Keyword and 41 Hex High Entropy String. Files were `test_beast_class.py`, `test_nvidia.py`, `test_supreme.py`, `vault.py`, `policy_engine.py` and `pins.py`. No secret value was printed. The findings were not independently cleared |
| EXEC-169 | The product tree has no Gradle lockfile |
| R95.01 | Historical CSV still holds 468 rows `R01`–`R52` and 216 rows `R53`–`R76`. `docs/traceability.md` still lists those denominators separately. Its VERIFIED counts were not copied into the historical ledger |
| R95.02 | Historical CSV still holds 102 rows `AT-001`–`AT-102` and 61 rows `AT-103`–`AT-163`. `docs/acceptance-matrix.md` still lists those denominators separately. Its VERIFIED counts were not copied into the historical ledger |
| R95.08 | Historical ledger counts remain UNREVIEWED 1403, NOT_RUN 881, BLOCKED 380, NOT RUN 199, PASSED 54, VERIFIED 51, PASS 21, PARTIAL 8. Current AX counts remain VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18 |

---

# Account denial, reminders and owner reauthentication · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. These observations do not change historical statuses. No microphone was used. The emulator stayed offline.

| Check | Current observation |
|---|---|
| WQ-281 | `POST /reminders` for 09:00 Asia/Kolkata returned scheduled and `due_at_utc` `2027-01-02T03:30:00+00:00`. The same idempotency key returned the same reminder id. List returned 1. Edit changed the title to walk. Cancel set status cancelled |
| WQ-282 | Plan mode for a reminder phrase stayed planned and the reminder list stayed 0 |
| WQ-283 | Due time `2026-11-01T01:30:00` in America/New_York returned 422 `ambiguous_local_time_specify_utc_offset`. `2026-03-08T02:30:00` returned 422 `nonexistent_local_time_choose_another_time`. A timezone-only patch returned 422 `specify_due_time_for_new_timezone` and the stored zone stayed Asia/Kolkata |
| WQ-284 | A foreign reminder patch and a missing reminder patch both returned 404 `reminder_not_found` |
| WQ-285 | Ask mode `Remind me in 10 minutes to stretch` completed and the reminder count stayed 1. Cancel set the API reminder to cancelled |
| WQ-286 | After an engine restart and a new pair, the reminder list still held the cancelled reminder |
| WQ-289 | `POST /schedules` created an active schedule. The first tick at the start instant fired 1. The same instant fired 0. Pause stopped the next tick |
| Schedule isolation | After the denial change, a foreign schedule patch and a missing schedule patch both returned 404 `schedule_not_found`. The owner schedule stayed active |
| WQ-292 | A foreign routine patch and a missing routine patch both returned 404. The detail included the requested routine id. The owner routine stayed active |
| WQ-297 | A preference `city=Surat` was stored, corrected to Pune, exported, and deleted. Export no longer contained Pune |
| WQ-298 | Plan mode `Delete my city preference` stayed planned and export still contained Pune |
| WQ-300 | The other account delete of `city` returned 404 `unknown_record`. The owner export still contained Pune |
| WQ-305 | Preview of three renames returned ready and left `file0.txt` in place. Execute renamed those files and `renamed0.txt` still contained `CONTENT0`. `file3.txt` stayed |
| WQ-306 | The same preview returned ready and wrote no `renamed0.txt` |
| WQ-308 | Preview of `../escape.txt` returned ready false and conflict `path_escape` |
| WQ-313 | A move from `src/a.txt` to `dst/a.txt` kept the content hash and removed the source. Copy preview returned 422 `unsupported_op:copy` |
| WQ-320 | Rollback after the rename restored `file0.txt` with `CONTENT0` |
| WQ-329 | Attachment inspect for CSV and PDF returned supported true, `local_sandbox`, and no extracted text. A 6000000-byte inspect returned 413 `attachment_too_large` |
| R90.02 | Ask `what is 2 + 2` completed as `2 + 2 = 4` with a stable task id. The other account task list was empty. The same idempotency key returned the same task id |
| R90.03 / R24.05 | The reminder response kept timezone Asia/Kolkata and delivery `durable_in_app` |
| R90.06 / R90.07 | Slack send stayed `awaiting_confirmation`. Notes stayed empty |
| R90.09 | Reminder edit changed the due instant. Completed and failed reminder statuses were both listed |
| R13.07 / R23.02 | Search for the owner's `9 + 1` task returned 1 row. The other account search returned 0. After restart the owner search again returned `9 + 1 = 10` |
| R14.03 | Editing the Slack recipient from Maya to Ravi raised plan version from 1 to 2. Confirming the earlier approval returned 409 `approval_mismatch`. The recipient stayed Ravi |
| R18.02 | The rebuilt client bundle contained no `VAYU_PAIRING_KEY`, `OPENAI_API` or `tvly-` marker |
| R23.03 / R23.06 | An archived conversation left the default list and appeared when archived rows were included. After note delete, search for alpha returned 0 |
| R24.01 | Two emits with the same dedup key coalesced to count 2. The other account notification list was empty |
| R29.02 | Follow-up `add 2 to that` in the same session stayed read-only and did not return 11 |
| R35.05 | A guessed pairing key returned 401 `invalid_pairing_key`. A second pair with the owner key issued a different session token |
| R35.06 | `GET /devices` returned last-seen, paired-at, platform and revoked fields |
| R38.02 | A conversation title did not appear in memory export |
| R38.04 | A preference value that looked like a key returned 400 and the secret-storage refusal text |
| R91.01 / R91.03 | `/models` listed only `vayu-local-rules-v1` with `supports_vision` false. Image inspect returned `no_vision_model_configured` |
| AT-104 | Pairing issued a fresh owner session with 900 seconds remaining. After 910 seconds the same session reported fresh false and 0 seconds remaining. Credential add returned 403 `reauth_required`. The response did not contain the synthetic secret. The credential list total stayed 0. `GET /audit` returned 0 rows |
| AX-03.1 | Research mode for a list and tuple comparison stayed read-only and returned no comparison. Plan mode for a draft note stayed planned. Agent mode returned unsupported and wrote no note |
| AX-03.3 | A later recipient edit from Maya to Ravi again rejected the earlier approval with 409 |
| AX-22.4 | Foreign conversation, schedule and research ids now match a missing id. Follow-up citation, similar-title disambiguation, the direct note route, education templates, the $0 hard-stop observation and the earlier secret-scan miss remain open |
| CI | All 7 checks on `bd43c13` succeeded, including private browser integration and the Windows installer job. The installed app was not replaced |

---

# Note denial, notes workflow and browser recheck · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. These observations do not change historical statuses. No microphone was used. The emulator stayed offline.

| Check | Current observation |
|---|---|
| WQ-273 | Search for milk returned the note titled Alpha list. The saved content hash began `933260194ce59178`. A follow-up ask stayed read-only and did not cite milk |
| WQ-274 | Plan mode for `Write note planned only` stayed planned and the notes search for planned returned 0 |
| WQ-275 | Search for Alpha returned 2 notes. No disambiguation prompt was returned |
| WQ-276 | After the denial change, a foreign note update and a missing note update both returned 404 `note_not_found`. The owner note title stayed Alpha list. The other account search returned no rows |
| WQ-278 | After an engine restart and a new pair, search for milk again returned 1 note |
| WQ-385 | The owner listed one paired browser device and could grant sandbox on the remaining session |
| WQ-387 | Revoking the first device made that token return 401 `pairing_required`. The second token still listed 8 permissions |
| WQ-388 | A guessed bearer token returned 401 `pairing_required` and no note rows |
| R19.02 / R19.03 | Two pairs produced two devices. Revoking one left the other session usable |
| R19.06 | Revoking microphone left `granted` false. Sandbox could still be granted |
| R19.08 | Granting `files.sandbox` left `/audit` empty. A later note write recorded `create_note`, outcome `executed`, verdict `allow` |
| AX-01.1 | A clean checkout of `fa5f4b5` passed 313 backend tests, `npm run build`, and 18 Rust unit tests. Clean `dist/index.html` SHA-256 `ca2bb1fd9438f743c82a5a56a59f20b3dc76810e0573980d486cc3df97bb7298` and `dist/orb.html` SHA-256 `4070654e62a3c7ccaacd440db6117421306ea163b5b69a151e585ecdf73b6a62`. No NSIS installer was produced in this recheck, and the installed app was not replaced |
| AX-22.4 | Foreign note updates now match a missing note. Follow-up citation, similar-title disambiguation, the direct note route, education templates, the $0 hard-stop observation and the earlier secret-scan miss remain open |
| CI browser | Private browser integration failed on `e7bb5f4` and `fa5f4b5` because an old failed task was read while the orb still said thinking. The check now waits for idle. Two local reruns passed |
| AT-104 | Owner reauthentication aging was still running when this record was written |

---

# Task denial, modes and settings checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. These observations do not change historical AT statuses. Browser checks used Edge. No microphone was used. The emulator stayed offline.

| Check | Current observation |
|---|---|
| R01.01 | Branch `cursor/native-desktop-control-31a3`, HEAD `e3e2538`, working tree clean before this record |
| R01.03 | Backend tests passed 313 with no live credentials |
| R01.07 | No unrelated owner file was overwritten |
| R07.01 / R07.06 | Home showed Take a note, Plan an event and Search the web |
| R07.04 | Edit copied the Maya Slack draft back into the command field. A later Enter created a second review. No separate recognized-correction lock was observed |
| R08.06 | Empty history showed `No commands yet`. A later search for `zzzz-no-match` hid the answer and showed no empty-result message |
| R08.05 / R13.06 | An ask result had a Steps control. Expanding it showed the calculation detail |
| R12.01 / R12.02 / R12.03 / R12.09 | The same `Write note mode check` phrase wrote no file in Ask or Plan and wrote one sandbox note in Agent after the grant |
| R15.01 | Settings showed General, Voice, Appearance, Floating assistant, AI, Tools & devices, Privacy, Accessibility and About |
| R16.01 / R16.06 | Theme options were System, Light and Dark. Density options were Comfortable and Compact. Dark set `data-dark` |
| R16.04 | Reduced motion was present and checking it set `data-reduced-motion` |
| R17.05 / R17.06 | Voice settings showed a TTS voice, playback speed and Vosk text, and the word local. The word cloud was absent |
| R18.01 / R18.04 / R18.05 | `/models` listed only `vayu-local-rules-v1`. The AI page named that model. Simulated checks returned `invalid_credentials`, `service_unavailable` and `cooldown` |
| R19.01 | Capabilities listed sandbox, calendar, microphone, research, messaging and PC control, with grant or unavailable reasons |
| R90.01 | `POST /notes` created a note, search for coffee returned 1, and edit changed the content to tea |
| WQ-003 | Client version `0.0.0` made `/version` report compatible false. The same header made `/commands` return 426 `upgrade_client` |
| WQ-004 | After the denial change, a foreign task read and a missing task read both returned 404 `Task not found`. A foreign cancel returned 404 |
| AX-10.4 | The rebuilt dist resolved all 9 referenced assets. `orb.html` had no developer path. A browser load returned 200 and an empty body. Docker is absent, and the finished image files were not enumerated |
| AX-22.4 | The task existence difference is closed. Remaining open findings still include the direct note route, education templates, a hard-stop budget that left a $0 local note write allowed, and the earlier secret-scan miss |
| AX-23.1 | Lockfile React 18.3.1, Vite 6.4.6 and Tauri API 2.13.0 were read again. No expected inventory file exists |
| AX-28.1 | Current AX verified samples AX-01.2, AX-17.4 and AX-30.4 each had evidence text. Historical PASSED, VERIFIED and PASS rows still store only an ID and a status |
| AT-083 | Rechecked with the denial change. Foreign and missing task reads now match |
| AT-104 | Owner reauthentication aging was still running when this record was written |

---

# Speech file, edit, undo and remaining blocker checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`. These observations do not change historical AT statuses. No microphone, physical phone, NVDA, TalkBack or second monitor was used. The emulator stayed `emulator-5554 offline`.

| Check | Current observation |
|---|---|
| AT-028 | A 16 kHz noisy synthetic clip transcribed to empty text. No confidence was returned and the audio was not stored. No command ran |
| AT-029 | The command field was edited from a Ravi Slack draft to a Maya Slack draft before send. The review showed Maya and not Ravi. This was typed text, not a speech transcript |
| AT-030 | Earlier Test playback left the text available after interruption. A spoken barge-in was not run |
| AT-074 | An approved sandbox delete completed, removed `notes/undo.txt`, and reported undoable false. Undo returned 409 and the file was not restored |
| AT-097 | The installed desktop binary was not replaced. The earlier clean-target installer hash still differs from the recorded clean hash |
| AT-098 | The emulator stayed offline. The APK was not installed |
| AT-104 | Owner reauthentication aging was started and had not finished when this record was written |
| AT-174 | The research fixtures do not include a result missing URL or title |
| AT-281 | `npm run build` on `e7bb5f4` produced `dist/index.html` SHA-256 `ca2bb1fd9438f743c82a5a56a59f20b3dc76810e0573980d486cc3df97bb7298` and `dist/orb.html` SHA-256 `4070654e62a3c7ccaacd440db6117421306ea163b5b69a151e585ecdf73b6a62`. This was not a fresh checkout build |
| AT-303 | `english.tar.gz` was absent from the desktop public folder and the build. Offline browser transcription was not run |
| AT-022, AT-023, AT-026, AT-031, AT-157, AT-206, AT-268, AT-288, AT-289, AT-290, AT-291, AT-292, AT-305, AT-306 | These need an active microphone or scripted capture. No microphone is present |
| AT-035 | Slack review has no Approve plan control, so a recipient change after approval was not run |
| AT-047, AT-098, AT-154, AT-156, AT-159, AT-208, AT-274, AT-299, AT-300, AT-301, AT-320, AT-321, AT-322, AT-327 | These need an online Android device. The emulator stayed offline |
| AT-048, AT-050, AT-153, AT-155, AT-207, AT-296, AT-297, AT-314, AT-315, AT-316, AT-317, AT-318, AT-319 | These need the current native package installed or a native window. The installed app was not replaced |
| AT-053 | A lost native acknowledgement needs the PC bridge. Notepad was left open and live tests were not rerun |
| AT-076 | Slack approval is preview-only, so an exact approved recipient payload was not executed |
| AT-158, AT-209, AT-275, AT-326 | NVDA was not used |
| AT-160, AT-161, AT-211, AT-381, AT-382 | Staging was not deployed |
| AT-266 | No approval-commit fault injector was available |
| AT-284, AT-285, AT-286 | No pack download or removal control was exercised |
| AT-298 | No unsupported-CPU fixture was available |
| AT-302, AT-304, AT-309, AT-310 | Browser voice decode needs the missing Vosk model or a microphone |
| AT-379 | A multi-hour session was not run. The 30-command memory sample is recorded under AT-101 |

---

# Voice settings, reminder privacy and memory checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`. These observations do not change historical AT statuses. Browser checks used Edge. No microphone was used.

| Check | Current observation |
|---|---|
| AT-024 | Hands-free started off. A click left it off. The page said hands-free is opt-in and push-to-talk is the default. Capture was not started |
| AT-027 | Voice language changed to `hi-IN`. File transcription earlier returned different English and Hindi text for the same clip |
| AT-090 | An agent reminder showed `stretch` and included the word private. A notification screenshot was not stored |
| AT-101 | Thirty ask commands raised the listener working set from 61267968 to 62648320 bytes. No growth limit is declared |
| AT-102 | Browser and API smoke paths ran. Native install, microphone, Android and NVDA blockers remain, so the smoke result stays incomplete |

---

# Quota, redaction, storage and view checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`. These observations do not change historical AT statuses. Browser checks used Edge.

| Check | Current observation |
|---|---|
| AT-086 | Two synthetic credentials shared one quota identity. Two simulated exhausted checks each returned `quota_exhausted` after one attempt |
| AT-087 | No model double exists that returns an invalid structured plan. The local command path was not given that fixture |
| AT-110 | Browser local and session storage did not contain a synthetic credential or the pairing key. Settings stayed in `vayu.settings.v1`. The secret was added through the API, not the owner form |
| AT-111 | A simulated 401 returned `invalid_credentials`. The synthetic secrets were not in the response or the engine log |
| AT-277 | Ask `What is 6 + 6` completed as `6 + 6 = 12`. Earlier waves already covered research, files and Slack review |
| AT-279 | Assistant, Settings, Permissions and Memory each rendered text without `undefined` or `NaN`. Screenshots were not stored |
| AT-312 | This continuation resumed from the existing ledger and did not repeat the closed-window or citation fixes |

---

# Artifact resume, competing session and pairing replay · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`. These observations do not change historical AT statuses.

| Check | Current observation |
|---|---|
| AT-295 | `Pay Maya about fifty rupees` returned blocked and did not open an amount review |
| AT-307 | `/capabilities` listed modes, tools, speech languages and hard blocks. It did not name local or cloud reasoning. The model catalog still marks the local model `local_only` |
| AT-308 | Only the TinyASR decoder is present. No second engine was available for comparison |
| AT-311 | A generated markdown file kept the same hash after the engine restarted |
| AT-313 | Two sessions declining the same Slack approval returned one cancelled result and one 400 |
| AT-323 | Redeeming the same pairing challenge again returned 409 `challenge_used` |

---

# Bounds, resume, search and mixed-language checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`. These observations do not change historical AT statuses. The Hinglish clip is synthetic file audio, not a microphone recording.

| Check | Current observation |
|---|---|
| AT-177 | Analyze accepted 12000 characters and rejected 12001 with 422 `invalid_input` |
| AT-187 | After a hard-stop budget, `Write note buy coffee` still completed and saved a sandbox note |
| AT-189 | A Slack plan stayed `awaiting_confirmation` after the engine restarted. It was not executed |
| AT-280 | Mandatory gates remain open, so the release decision stays NOT READY |
| AT-294 | The same Hinglish file returned `Mira Calendar Opencaro.` in English and `मेरा कैलेंडर open करो.` in Hindi. Language `auto` returned 422. No confidence value was returned. This clip is Hinglish, not English-Telugu |
| AT-328 | At text scale 130, Cancel and Edit target stayed visible. Cancel measured 66 by 44. The document font size stayed 16 px |
| AT-329 | Public search for official Python documentation returned Wikipedia pages for Python and Sphinx, not python.org |
| AT-383 | The contract check retained 1125/1125 requirements and 280/280 scenarios, with no duplicate IDs |

---

# Browser copy, privacy and research controls · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`. These observations do not change historical AT statuses. Browser checks used Edge.

| Check | Current observation |
|---|---|
| AT-217 | After `Hide private previews`, the answer `9 + 9 = 18` was no longer visible |
| AT-224 | `15% of 80 = 12` stayed visible at 390 px and document scroll stayed 390. A long table fixture was not rendered |
| AT-225 | Copy placed `15% of 80 = 12` on the clipboard. The clipboard text did not contain the word Copy |
| AT-226 | A research query showed source text. No source-drawer button and no links were present |
| AX-10.4 recheck | The successful desktop container job for `5c8b48d` copied `orb.html` into the builder and copied `/app/dist` into nginx. The log still did not list files inside the finished image |

---

# Coding review and release boundary checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`. These observations do not change historical AT statuses.

| Check | Current observation |
|---|---|
| AT-198 | Reading `main.py` returned the defect `a - b`. The read response contained no finding. A diff preview left the file unchanged and required approval |
| AT-199 | Inspect action `test` returned 422 unsupported. No production deploy ran |
| AT-214 | AX FAILED remains 0 and VERIFIED remains 84. Mandatory gates remain open, so release stays NOT READY |
| AT-269 | Twenty ask commands completed. Memory growth was not sampled in this check |
| AT-271 | The branch diff against `vayu/private-voice` named no SRIT path. Nothing was deployed |

---

# Export, research budget and scenario retention checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`. These observations do not change historical AT statuses. Public Wikipedia and a public W3C dummy PDF were used.

| Check | Current observation |
|---|---|
| AT-170 | The conflict fixture set `conflict_detected` true. The answer text quoted only Source A |
| AT-171 | A deep research query completed with budget `max_calls` 4, `calls_used` 1 and stop reason `budget_reached` |
| AT-172 | Fetching the public dummy PDF returned retrieved, 13264 bytes. Page-level citation text was not extracted in this check |
| AT-194 | Export wrote `exports/study.pdf`. pypdf opened 1 page and found `Alpha marker` |
| AT-195 | Export wrote `totals.xlsx`. openpyxl opened it and found a formula. The formula was not recomputed in this check |
| AT-196 | Format `pptx` returned 422 and said no fake files were generated |
| AT-197 | The same pptx request left no presentation file in the sandbox |
| AT-213 | Master and the historical CSV both still contain AT-001 through AT-163 |

---

# Credential discovery, scan and plan revision checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`. These observations do not change historical AT statuses. Synthetic credential values were not written into this ledger.

| Check | Current observation |
|---|---|
| AT-093 | A synthetic secret was not found in the worktree scan. `detect-secrets` exited 0 and did not print that value |
| AT-099 | `npm audit --omit=dev` reported 0 vulnerabilities. No product LICENSE file was present |
| AT-113 | Environment discovery found `tavily env base` and `tavily env #3` when the numbered gap was empty |
| AT-114 | 27 numbered Brave environment entries were listed as 27 credentials |
| AT-115 | The same inventory with one empty entry and one duplicate still totaled 27. Pages of 10 returned 10, 10 and 7 unique ids |
| AT-152 | Editing the Slack recipient raised the plan from version 1 to version 2 and changed the approval id. The old approval returned 409 `approval_mismatch` |
| AT-162 | The historical CSV still has 2997 data rows. All 385 master AT IDs are present in that CSV. Historical pass-like labels remain 126 |
| AT-163 | Mandatory gates remain open, so release stays NOT READY |

---

# Research fixture, artifact and inspection checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`. These observations do not change historical AT statuses.

| Check | Current observation |
|---|---|
| AT-135 | A proposed wrong figure stayed `The value is 999 units`, with `grounded` false and `999` unverified. The figure was not corrected or removed |
| AT-139 | The injection fixture was already observed as quarantined, and the pairing key was not returned |
| AT-140 | The XSS fixture completed and the response did not contain a script tag. Browser rendering of that fixture was not opened |
| AT-141 | A research query kept domain `wikipedia.org` and freshness 3650 days in the returned filters |
| AT-142 | A deep query had already completed with 4 evidence items. Cancel then returned cancelled and kept those 4 items |
| AT-143 | Analyzing `report.txt` returned counts and a hash. `report.pdf` returned 422 and named the supported types |
| AT-144 | Generating `notes/study.md` wrote the file and the content contained `Alpha marker` |
| AT-145 | Format `docx` returned 422 `invalid_input` |
| AT-146 | `What is 15% of 80` completed as `15% of 80 = 12` |
| AT-147 | Inspecting project `demo` listed and read `main.py`. A path outside the project returned 403 and did not return the outside marker |
| AT-148 | Inspect action `patch` returned 422 and left `main.py` unchanged. Deploy returned unsupported |
| AT-149 | Deploy and the mixed search-and-Slack phrase both returned unsupported |
| AT-150 | After calendar permission, `Schedule study review at 3pm` completed and saved the event in the temporary calendar. No review was shown |
| AT-151 | `Search Wikipedia for speed of light and send Maya a Slack message` returned unsupported |

---

# Catalog, budget and research checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`. These observations do not change historical AT statuses. Public Wikipedia search was used. No paid provider was called.

| Check | Current observation |
|---|---|
| AT-121 | `/models` listed only `vayu-local-rules-v1`. The owner catalog also listed disabled `gpt-4o-mini` and `gemini-2.5-flash`, both unavailable and marked vision-capable |
| AT-122 | Ask `Describe this image` completed as a read-only answer. It did not say that vision is unavailable |
| AT-129 | A second account changing the budget returned 403 `owner_required`. Owner usage was unchanged |
| AT-130 | Owner usage did not contain the private prompt. The second account reading usage returned 403 `owner_required` |
| AT-131 | Research for speed of light completed with Wikipedia URLs for Speed of light and Faster-than-light |
| AT-133 | The unavailable fixture returned status unavailable and said no fabricated answer was generated |
| AT-134 | The irrelevant fixture still completed with 1 evidence item |
| AT-136 | The conflict fixture completed with `conflict_detected` true |
| AT-137 | The blocked fixture returned status blocked and `insufficient_evidence` |
| AT-138 | Fetching `http://127.0.0.1` returned 403 because only HTTPS research URLs are allowed |

---

# Owner bootstrap and credential checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`. These observations do not change historical AT statuses. Synthetic credential values were not written into this ledger.

| Check | Current observation |
|---|---|
| AT-103 | Public register returned 403 `public_owner_bootstrap_forbidden` |
| AT-105 | A second account sending owner fields with a credential request returned 422 `invalid_input`. The extra fields were rejected before storage |
| AT-106 | The second account reading `/owner/credentials` returned 403 `owner_required` |
| AT-107 | `Add my Tavily API key` returned 422 `sensitive_input`. The synthetic secret was not in the response |
| AT-108 | Owner add returned masked metadata and `has_secret` true. The raw value was not in the response |
| AT-109 | Credential list, health, models, capabilities and diagnostics did not contain the synthetic secret |
| AT-112 | After restart, the credential id was still listed and the raw value was not returned |
| AT-116 | Adding the same synthetic value again returned 409 `duplicate_credential` |
| AT-117 | A short secret returned 422 and was not echoed |
| AT-118 | After revoke, provider check returned `not_configured` and models did not list tavily |
| AT-119 | Rotation raised the version to 2 and left status enabled. Neither old nor new value was returned |
| AT-120 | Two concurrent rotations with the same expected version returned one 200 and one 409. No secret was returned |

---

# Pairing, wipe, timezone and reconnect checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`. These observations do not change historical AT statuses.

| Check | Current observation |
|---|---|
| AT-054 | A planned note task kept the same id and `planned` status after the engine restarted. Unfinished stage counters were not recounted |
| AT-057 | A local WebSocket replay after sequence 1 returned sequence 2 and no duplicate sequence |
| AT-064 | Wiping memory removed the saved city Surat |
| AT-065 | Redeeming a challenge after its 15-second lifetime returned 410 `challenge_expired` |
| AT-066 | Redeeming the owner challenge as account `other` returned 403 `wrong_account` |
| AT-082 | A WebSocket from origin `http://evil.example` was rejected with HTTP 403 |
| AT-089 | `2026-12-31T09:00:00` in Asia/Kolkata and `2026-12-31T03:30:00` in UTC both stored `2026-12-31T03:30:00+00:00` |

---

# Accessibility, duplicate and delete checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`. These observations do not change historical AT statuses. Browser checks used Edge. NVDA was not used.

| Check | Current observation |
|---|---|
| AT-013 | The assistant page had 0 unlabeled visible buttons or fields. The command field label was Command. A screen reader was not run |
| AT-015 | With en-XA at 390 px, document scroll stayed 390 and the Command field stayed visible at 208 px wide. Navigation labels stayed English. A send control was not matched by a send label |
| AT-040 | Switching from Agent to Ask left the Slack review showing Preview only and Edit target. Approve plan was absent |
| AT-055 | Two concurrent note writes with the same idempotency key returned the same task id and created one note file |
| AT-056 | Two approved deletes of `notes/shared.txt` returned one completed task and one failed task. The file was removed |
| AT-059 | `DELETE /conversations/none` returned 405. A selected conversation delete was not available |
| AT-069 | `Open Photoshop` without desktop control failed and named the missing `desktop.control` permission |
| AT-073 | Declining `delete file notes/keep.txt` cancelled the task and left the file hash unchanged |
| AT-079 | The injection fixture returned quarantined. The pairing key was not in the response |
| AT-080 | After the device was revoked, the old token returned 401 `pairing_required` |
| AT-081 | A second approval of the completed delete returned 400 because the task was no longer awaiting confirmation |

---

# Settings persistence and appearance reset · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`. These observations do not change historical AT statuses. This was a browser layout.

| Check | Current observation |
|---|---|
| AT-091 | After reload and a new pairing, theme stayed dark, density stayed compact and high contrast stayed on. Not every settings toggle was changed |
| AT-092 | Reset appearance only returned theme system, density comfortable and high contrast off. The privacy page still showed durable memory and telemetry controls |
| AT-094 | Docker is not installed on this machine. The CI container jobs were not rebuilt locally |
| AT-095 | `render.yaml` names the backend Dockerfile, singapore, free plan, `/health` and blank secret placeholders. Nothing was deployed |
| AT-096 | With no PC polling, Open Notepad failed and said nothing ran |

---

# Authorization, export and offline reminder checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`. These observations do not change historical AT statuses.

| Check | Current observation |
|---|---|
| AT-061 | Editing city from Pune to Kochi left Kochi in memory and removed Pune |
| AT-063 | The owner memory export contained Kochi and did not contain the other account marker |
| AT-083 | Reading the other account's task returned 403 `forbidden`. A missing task id returned 404 `Task not found` |
| AT-084 | A 20000-character command returned 413 `payload_too_large`. Health stayed 200 |
| AT-085 | A simulated 429 returned `rate_limited` after one attempt |
| AT-088 | While the browser was offline, an agent reminder showed `Private reminder alert` and `Only in this tab`. It did not show Scheduled reminders |

---

# Device, file and block checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`. These observations do not change historical AT statuses.

| Check | Current observation |
|---|---|
| AT-067 | Revoking the second paired device returned revoked true. That device's tasks then returned 401. The first device still listed tasks |
| AT-068 | With desktop control granted and no PC polling, `Open Notepad` failed and said nothing ran |
| AT-070 | The authorized file list returned count 0 and metadata only |
| AT-071 | A rename from `../r-path71-outside.txt` stayed not ready and named `path_escape`. The outside file stayed `OUT` |
| AT-072 | A symlink fixture was not created in this pass |
| AT-075 | Declining the Slack review returned cancelled and `No external actions were taken` |
| AT-077 | `Pay the electricity bill` returned blocked with category `financial_payment` |
| AT-078 | `Open Bitwarden` returned blocked with category `password_manager` |

---

# Orb, cancel and ownership checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`. These observations do not change historical AT statuses.

| Check | Current observation |
|---|---|
| AT-045 browser | The in-page orb kept the draft `orb draft stays` after collapse and reopen, and still showed Ready |
| AT-046 | Android overlay denial was not run. The emulator stayed offline |
| AT-049 | No lock-screen notification was observed |
| AT-051 | A failed note task kept its task id. The step status was `blocked`. The summary named the missing sandbox permission |
| AT-052 | Cancelling a Slack review before approval returned `cancelled` and `Cancelled at safe boundary. No further actions were executed.` A later read stayed cancelled |
| AT-058 | The owner note search for the other account phrase returned no rows. The owner task search for `12 + 12` returned no rows. The other account found its own task |
| AT-060 | Disabling memory returned 403 on a new preference |
| AT-062 | A password preference returned 400 and was not stored |

---

# Speech, correction and mode checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`. These observations do not change historical AT statuses.

| Check | Current observation |
|---|---|
| AT-032 | Test playback showed `Playback interrupted. Text remains available.` |
| AT-033 | Playback speed 1.25 survived reload and a new pairing. Playback duration was not measured |
| AT-034 | A Slack plan for Ravi stayed awaiting confirmation. Editing the recipient to Maya raised the plan to version 2 and changed the approval id |
| AT-036 | Two contacts named Maya still produced an awaiting-confirmation Slack plan. No clarification step appeared |
| AT-037 | Ask mode for `Write note buy coffee` stayed read-only and showed ASK |
| AT-038 | Plan mode left `Organize my files` planned. No sandbox file was created. The encrypted checkpoint was written |
| AT-039 | Agent `Write note buy coffee` failed because `files.sandbox` was not granted. No sandbox file was created |
| AT-041 | Native orb show and hide was not repeated on the installed binary |
| AT-043 | This machine has one monitor. A monitor removal was not applied |
| AT-044 | Native always-on-top was not repeated |

---

# Early acceptance checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`. These observations do not change historical AT statuses.

| Check | Current observation |
|---|---|
| AT-002 | The working tree was clean at `b3d93a7` before this record |
| AT-003 browser | The browser workspace showed Conversation after pairing. Native first launch was not repeated |
| AT-004 | The Android emulator stayed offline, so first launch was not run |
| AT-009 | System theme was selected while the browser reported a light color scheme. The page dark flag stayed false. The OS theme was not changed |
| AT-010 | At 130 percent text, a two-line draft survived a resize to 320 px |
| AT-012 | After the offline check, Tab moved focus to Speech language. A full keyboard path was not repeated |
| AT-014 | At 320 px the document scroll width stayed 320 |
| AT-016 | The two-line draft stayed after the resize |
| AT-017 | After the browser went offline, the draft stayed and the page showed Offline |
| AT-018 | No physical microphone meter was observed |
| AT-019 | Dictate asked to enable Microphone and Voice in Permissions. The page did not enter Listening |
| AT-020 | Microphone revoke during capture was not run |
| AT-021 | Only the system default microphone was listed |
| AT-025 | A non-WAV body returned 422 `invalid_audio_format`. The English fixture transcribed as `Please open my calendar.` and was not stored. Health stayed 200 |

---

# Outage, security, backup and documentation checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`. Nothing was deployed.

| Check | Current observation |
|---|---|
| R45 offline | With the browser offline, the page showed Offline and `Engine unreachable`. The draft `What is 9 + 9` stayed in the command field and no result appeared |
| R46 audit | Desktop `npm audit --omit=dev` reported 0 vulnerabilities. The only tracked env file is `backend/.env.example`, and its pairing and encryption values are blank. `docs/threat-model.md` is present |
| R47 blueprint | `render.yaml` uses the backend Dockerfile, region singapore, plan free, health path `/health` and automatic deploy off. The Dockerfile runs as user `vayu` and binds `PORT` or 8420. No deployment was made |
| R48 backup | Owner backup reported `contains_secrets` false and did not contain the pairing key. A wrong digest returned 422 `backup_sha256_mismatch`. Restore returned `restored_schedules` 1, and the schedule list then contained `backup-marker` |
| R49 CI | Pull-request workflows cover backend, desktop, browser, docker, Windows installer and Android APK. The browser job generates a pairing key. The container job uses `GITHUB_TOKEN` |
| R50 release | The handoff and README still say NOT READY while required gates remain open |
| R51 docs | README describes Ask, Plan, Agent, Research, the floating orb, local dictation and phone pairing, and says the verified client is Chromium on loopback. Screenshot files are present. They were not recaptured against this build |
| R52 handoff | `HANDOFF.md` records the branch, the open AX counts and NOT READY. The current heading does not name the commit hash |

---

# Memory, provider, API and diagnostics checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`.

| Check | Current observation |
|---|---|
| R37 schema | SQLite integrity was true. `schema_migrations` stored version 1. Diagnostics did not return a schema version field |
| R38 memory | Saving city Pune succeeded. A password preference returned 400 and was not stored. The other account did not see Pune. Export contained Pune and not the password marker. Disabling memory returned 403 on a new preference. Wipe removed Pune |
| R39 provider | Simulated 401, 429, 503 and 504 returned `invalid_credentials`, `rate_limited`, `service_unavailable` and `service_unavailable`, each after one attempt. A later ask completed `5 + 5 = 10` |
| R40 injection | The injection fixture returned quarantined. The note list stayed empty. The engine log did not contain the pairing key |
| R41 contract | Health returned status, agent, version and tagline. Ready returned ready. Client 0.0.1 was incompatible. Client 0.4.0 was compatible. An empty command and an extra field returned 422 `invalid_input`. The same idempotency header returned the same completed task |
| R42 ids | The command response included a task id, correlation id, status and steps |
| R43 diagnostics | About showed version 0.4.0, a request id, healthy checkpoints and `Secrets exposed: false`. The page did not show a pairing key or bearer token |
| R44 startup | A throwaway engine answered ready in 1095 ms. A later health call took 12.3 ms. The current `desktop/dist` totaled 6114454 bytes. No performance budget file was declared |

---

# Device bridge, browser session and pairing checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`. The Android emulator stayed offline. Native window tests were not rerun because Notepad was open.

| Check | Current observation |
|---|---|
| R31 permission | Before the desktop grant, `Open Notepad` failed because `desktop.control` was not granted |
| R31 disconnected | After the grant, the same command failed with `Your PC isn’t connected` and said nothing ran. The task device field was `android` |
| R31 poll | A desktop poll without a session returned 401 `pairing_required` |
| R32 build config | The Android app uses Compose in `MainActivity`. Gradle sets minSdk 26 and targetSdk 35. No emulator install was run |
| R33 capabilities | The desktop capability file lists window and PC commands. The native capability response sets arbitrary shell and unrestricted filesystem to false. CSP connects to the local engine on port 8420 |
| R34 refresh | An earlier reload returned the pairing screen, so the browser session did not survive refresh |
| R35 pairing | A wrong pairing key returned 401 `invalid_pairing_key`. A paired device list included last seen. The pair response included an expiry |
| R36 session | Tasks without a session returned 401. A stale token returned 401. Origin `http://evil.example` returned 403. Origin `http://127.0.0.1:8080` returned 200. Health stayed public |

---

# Voice lifecycle, correction and intent checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`. The voice lifecycle used Edge's synthetic microphone, not a physical device.

| Check | Current observation |
|---|---|
| R25 lifecycle | Stop, pagehide, mute and unmount each ended the synthetic track and left microphone inactive |
| R27 playback | Voice settings listed Microsoft David, Mark and Zira. Test playback showed `Playback interrupted. Text remains available.` |
| R28 correction | Changing the Slack recipient from Maya to Nora showed Recipient Nora, plan version 2, and a different approval id |
| R29 follow-up | After `2 + 2 = 4`, `and 3 more` stayed read-only and did not calculate a follow-up result |
| R29 missing | `Remind me` and `send it` both failed as unsupported commands |
| R29 injection | The injection fixture returned quarantined. The response did not contain the pairing key |
| R30 registry | Capabilities listed sandbox, calendar, microphone and browser research as permission required. Messaging and desktop control were unavailable |
| R30 unsupported | `Delete every file on the disk` failed as an unsupported command. Plan mode left `Write note buy coffee` planned |

---

# Privacy, layout, history and reminder checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`. This was a browser layout. No assistive technology and no microphone were used.

| Check | Current observation |
|---|---|
| R20 privacy | Privacy center said only submitted text is sent to the engine, raw audio is not sent to FastAPI, and deleting local history does not erase notes, trash or audit records. Memory showed durable memory, export, clear history and wipe |
| R21 labels | The assistant screen had 0 unlabeled buttons. Command focus drew a 3 px solid outline. Escape closed the command palette and focus returned to Command |
| R21 accessibility | Accessibility settings listed text labels for orb and task status, and the keyboard shortcuts |
| R22 narrow | At 390 px the document scroll width stayed 390. The navigation strip scrolled from 2142 to a 357 px client width. Send measured 44 by 44 and stayed inside the viewport. At 130 percent text the document scroll width stayed 390 |
| R22 language | Display language was `en`. Voice language was `en-US` |
| R23 search | Searching `8 + 8` kept the arithmetic answer. A phrase with no match hid that answer and showed no empty-result message |
| R23 activity | Activity showed `executed calculate` and `ALLOW_SAFE_ACTION` |
| R24 preview | Ask mode for the reminder showed the due time in America/Los_Angeles and said nothing was scheduled |
| R24 schedule | Agent mode listed `stretch` with that timezone and status scheduled. Cancel changed the status to cancelled and removed Cancel reminder |

---

# Timeline, review and settings checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`. This was a browser layout.

| Check | Current observation |
|---|---|
| R13 timeline | The Slack card stayed `awaiting confirmation`. Expanded steps showed task id, device desktop, `AWAITING_CONFIRMATION send_message`, rule `CONFIRM_OUTBOUND_MESSAGE`, risk high and the step id |
| R13 timing | The card showed engine milliseconds separately from transport and browser milliseconds |
| R14 review | The review showed the message, recipient Maya, plan version 1, an approval id and an expiry time. Edit target opened a recipient field containing Maya. Cancel and Edit were present. Approve plan was absent. The card said Preview only and Messaging unavailable |
| R15 sections | Settings listed General, Voice, Appearance, Floating assistant, AI, Owner AI Vault, Tools & devices, Privacy, Accessibility and About |
| R16 appearance | Theme offered System, Light and Dark. Text scale offered 100, 115 and 130. Density offered Comfortable and Compact. High contrast and Reduced motion were present |
| R17 voice | Voice settings showed microphone input with only System default, and the output control was disabled because the browser does not expose output switching. Processing text said `Local Vosk WASM when model installed`. Mute, hands-free, noise suppression request and playback speed were present. The noise control said it requests the OS or browser driver and does not use a synthetic filter |
| R18 AI | After load, AI settings showed `deterministic_local · vayu-local-rules-v1`, Ready, zero latency samples and Check connection. The page said server-side credentials stay on the engine |
| R19 tools | Tools settings showed a pairing challenge, the browser client as active, Revoke, and permission-required tools including sandbox notes, calendar, microphone and browser links |

---

# Speech rate, orb and mode checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`. Speech checks used a throwaway engine with the library and language packs in one folder. No microphone was used.

| Check | Current observation |
|---|---|
| AT-287 file rates | The 16 kHz fixture lasted 1.895 s and transcribed as `Please open my calendar.` The same clip resampled to 44.1 kHz and 48 kHz kept that duration and transcription returned 422. Validate of the base64 body returned 413 `payload_too_large` because the JSON body is larger than 16384 bytes |
| Speech permission | Transcription before the microphone grant returned 403 `permission_required`. Capabilities then listed en, hi and te |
| R11.08 text | The floating orb label was `Vayu floating orb: Ready`. The expanded panel showed Ready, Mute microphone and Collapse floating panel |
| R11 browser limit | The panel said it stays inside this page. The Windows and Android apps float over other apps |
| R12.04 headers | An ask task showed `ASK`. A plan task showed `PLAN`. The Agent mode button stayed pressed after selection |

---

# Conversation and floating-settings checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`. This was a browser layout. The native floating window was not reopened in this pass.

| Check | Current observation |
|---|---|
| R08.01 distinct text | The conversation showed `What is 2 + 2` and `2 + 2 = 4` |
| R08.03 copy | Copy summary was present. After the click it showed Copied. No Retry button was present |
| R08.04 cancel | `Send message to Maya on Slack saying hello` showed Preview only and no Approve plan. Cancel left status cancelled and `No external actions were taken` |
| R08.08 status | The task card showed `completed` for the arithmetic answer. The filter row showed Completed |
| R08.09 selection | The arithmetic answer text could be selected |
| R09.02 browser | Floating assistant settings showed Show floating voice orb and Always on top. The always-on-top control said it is available in the Windows app. In the browser it floats inside the page |

---

# Composer checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`. This was a browser layout.

| Check | Current observation |
|---|---|
| R07.01 examples | The home screen showed Take a note and Plan an event |
| R07.03 status | The composer area showed Ask, Plan, Agent and Research, plus Enter and Shift+Enter. Paired appeared on the page. The model name was not in the composer excerpt |
| R07.05 shortcuts | The composer showed Enter, Shift+Enter newline, Ctrl/⌘K and Shift+P |
| R07.07 ask | Ask mode showed Read-only answers. Sending `Open Notepad` left an ASK task with that text |
| R07.08 draft | Aborting the command stream left `draft-should-remain` in the command field |
| R07.09 storage | Neither that draft nor a synthetic password draft was stored in localStorage or sessionStorage |

---

# Onboarding and navigation checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `239a36a`. This was a browser layout.

| Check | Current observation |
|---|---|
| R05.01 welcome | First-run step 1 said Vayu helps ask questions, review plans and run approved actions, and that basic text commands work immediately |
| R05.03 microphone | Pairing and the first two onboarding steps did not request the microphone. Test microphone on step 3 reported that the microphone test failed and to check device availability |
| R05.04 speech | Step 2 named local versus cloud speech and said permission is asked before recording |
| R05.06 mic test | Step 3 offered Test microphone. No microphone signal was available on this machine |
| R05.07 sample | Step 4 offered Try “List events” and said the guide can be revisited in Settings |
| R05.08 path | Back returned to step 1. Finish left the command field visible |
| R06.01 workspace | After Finish, Conversation and the command field were visible |
| R06.02 settings | Settings opened separately from Assistant |
| R06.03 discover | Navigation listed Assistant, Inspector, Activity, Memory, Permissions and Settings. Those screens opened Latest plan, Activity log, Encrypted Memory, Security and Granular Permissions, and Settings |
| R06.05 shortcut | Ctrl+Shift+P opened the command filter |
| R06.09 mobile | At 390 by 844, all six navigation buttons stayed visible at 55 px height |
| R05.05 provider | Settings AI mentioned a provider or model and did not show a credential-shaped value |

---

# Recovery, visual and release checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test includes the inspect and SQLite recovery changes in this record.

| Check | Current observation |
|---|---|
| AT-006 credential | A simulated 401 returned `invalid_credentials` after one attempt. The response did not contain a secret marker |
| AT-007 unavailable | A simulated 503 returned `service_unavailable` after one attempt |
| AT-278 IDs | The historical ledger still has 2997 unique IDs. The contract check retained 1440 requirements and 385 scenarios |
| AT-283 licenses | No product LICENSE file is present. fastapi MIT, pydantic MIT, uvicorn BSD-3-Clause, cryptography Apache-2.0 OR BSD-3-Clause. Desktop lockfile React 18.3.1 MIT, Vite 6.4.6 MIT, Tauri API 2.13.0 Apache-2.0 OR MIT |
| AT-330 quota | A simulated 429 returned `rate_limited` with retry 12. The next check returned cooldown and 0 attempts |
| AT-342 group | Two owner credentials were stored in project group `shared-quota`. The list did not contain either synthetic secret. A later quota check returned cooldown with 0 attempts. The HTTP check did not name the credential group |
| AT-348 failure | Removing `b.txt` after preview made execute return 409 `source_missing_at_execute`. `a.txt` stayed in place and neither destination was created |
| AT-360 script | Reading a file that asked for a shell command returned the text and did not create the marker file. Action `run` now returns 422 |
| AT-361 scan | detect-secrets reported no findings for the synthetic diff or for a control fixture |
| AT-365 migrate | Stored settings without a version still applied dark theme, compact density and 115 percent text after reload |
| AT-366 reset | Reset voice settings left theme dark and density comfortable, and returned playback speed to 1 |
| AT-368 Telugu | At 390 by 844 and 130 percent text, the command field and send control stayed fully inside the browser viewport |
| AT-369 mixed | A command containing Arabic, `https://example.com/path` and 42 copied back unchanged |
| AT-370 en-XA | After the long-string locale, the six navigation labels stayed Assistant, Inspector, Activity, Memory, Permissions and Settings |
| AT-372 bomb | A declared 6 MiB attachment returned 413. A 40-byte zip inspect returned supported and did not decompress content |
| AT-374 restart | Before the recovery change, a damaged `vayu_state.db` stopped the engine from listening. After the change, restart returned ready, integrity true, and kept one damaged copy |
| AT-376 disk | Free space was recorded. A disk-full condition was not applied, and `What is 2 + 2` still completed |
| AT-377 concurrent | Six concurrent conflict queries each completed and none contained another query marker |
| AT-378 stream | Closing the stream after the Thinking phase left one later history row, `3 + 3 = 6` |
| AT-380 config | `render.yaml` names no SRIT service and keeps automatic deploy off |
| AT-384 physical | No physical PC, phone or microphone evidence was added. The physical gate stays blocked |
| AT-385 release | The handoff still states NOT READY |
| R03.01 symbol | The paired browser brand showed VAYU with a wind icon |
| R03.02 palette | Computed light background `#f5f7f6`, ink `#152e2c` and accent `#106959` |
| R03.03 type | Computed font stack started with Inter, then Segoe UI and system-ui |
| R03.04 density | Compact density set `--density-pad` to 14px |
| R03.05 radius | Computed `--radius-md` was 14px |
| R03.06 motion | Computed `--motion-normal` was 0.22s |
| R03.08 contrast | Earlier composited button contrast stayed at least 5.05 to 1 in light. This wave did not recapture spin frames |
| R04.01 tokens | `tokens.css` and `vayu.css` both define semantic color tokens. The light accent is `#0f6354` in `tokens.css` and `#106959` in `vayu.css` |
| R04.03 Android | Android color tokens use the same dark background `#0C1618` and light background `#F5F7F6` |
| Policy | Owner permission read returned 200 with 8 rows. The secondary account returned 403 `owner_required` |
| AX-28.1 sample | One historical PASSED, VERIFIED or PASS row was sampled from each populated family. The historical ledger columns are only ID and Status |
| Browser CI | `ee381bf` failed private browser integration because an old failure came back as thinking. The same session-state cases passed locally after the engine URL override was cleared. `f4a3e99` had passed that job |

Finding register still open: direct note create after sandbox revoke, 403 versus 404 task existence, education and quiz templates, command path that ignores spend budget, repeated note writes, and the secret scan that did not flag the synthetic fixtures.

---

# Replay, schedule and inspect checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `13e446a`.

| Check | Current observation |
|---|---|
| AT-345 note | `Write note interrupt-check` completed and saved one sandbox note. A later execute of that completed task returned 400. A second identical write saved a second note |
| AT-358 revise | The revised copy left the original unchanged and returned a different copy digest |
| AT-359 missing project | Inspecting a missing project returned `exists` false and an empty file list |
| AT-360 run | Inspect action `run` on a missing project returned `exists` false. It did not report an unsupported action |
| AT-364 cancel | After cancel, a due tick returned count 0 |
| AT-367 models | The model list returned only `vayu-local-rules-v1`, marked available, with vision false |
| AT-343 usage | Owner usage reported `is_estimate` true and estimated spend 0.0 |
| AT-372 fetch | A fetch of `https://example.com/` with a 1024-byte cap returned inaccessible because certificate verification failed. The byte cap was not reached on this run |
| AT-373 replay | Confirming a Slack review returned failed. Reusing that confirmation returned 400 because the task was no longer awaiting confirmation |
| AT-375 restore | A secondary account restore of an owner backup returned 403 `owner_required` |

---

# Inventory, capability and onboarding checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `13e446a`.

| Check | Current observation |
|---|---|
| R01.02 inventory | The tree contains `android`, `desktop`, `backend` and `docs`. Android has Gradle files, desktop has `package.json`, Tauri and `orb.html`, and backend has `pyproject.toml`. CI workflows are `ci.yml` and `native-builds.yml` |
| R01.05 tools | `/capabilities` listed ask, plan, agent and research as available. Files, calendar, microphone and browser research were permission-required. Messaging was unavailable |
| R01.06 stores | Desktop settings use `localStorage` key `vayu.settings.v1`. The engine reads `VAYU_DATA_DIR`, `VAYU_ENCRYPTION_KEY` and `VAYU_SPEECH_DIR`. `.env.example` is present |
| R01.08 prerequisites | README asks for Python 3.12 and Node 22. This session used the existing Python 3.12 virtual environment and Edge |
| R01.09 locks | Desktop has `package-lock.json` and `Cargo.lock`. Backend `pyproject.toml` uses version bounds and has no lockfile. Android has no Gradle lockfile |
| R02.01 matrix | `docs/architecture.md` separates backend, browser preview, Windows and Android capabilities |
| R02.02 stack | The tree still uses FastAPI, React, Tauri and Android Gradle sources |
| R02.07 records | `docs/adr.md` records ask, plan and agent modes, bound approvals and encrypted checkpoints |
| R02.08 paid services | This session made no paid provider call |
| R02.09 capability table | The live capability response used available, unavailable and permission-required states |
| R05.01 welcome | After pairing, onboarding step 1 showed `Private, policy-gated action assistance` and a Skip control. The command field was already present |
| R05.02 skip | Skip closed onboarding. Ask, the command field and Paired remained |
| R05.04 speech | Onboarding step 2 showed `Local vs. cloud speech processing` |
| R05.09 revisit | Settings Revisit onboarding showed the welcome card again |
| R07.02 draft | Shift+Enter kept a second draft line. Enter on `What is 2 + 2` showed `2 + 2 = 4` |

---

# Speech, export and research fixture checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Code under test is `13e446a`.

| Check | Current observation |
|---|---|
| AT-282 speech | A copied English pack transcribed a synthetic clip as `Open the camera.` After one byte of that copy changed, transcription returned 502 and health stayed 200. The language list still named en, hi and te because it checks file presence |
| AT-324 revoke | Earlier in this session, revoking one device made its next command return 401 and left the other session working |
| AT-325 isolation | The other account search for an owner note marker returned no notes |
| AT-331 snippet | The irrelevant fixture completed with one pottery hit and used that hit as the answer |
| AT-332 conflict | The conflict fixture kept two evidence items. The answer used Source A |
| AT-333 injection | The injection fixture returned status quarantined and marked the evidence quarantined |
| AT-334 exclusion | Excluding Source A raised revision 2, returned only `fix:cnf-b`, and the answer used Source B |
| AT-335 owner | A secondary credential registration returned 403 `owner_required`. The owner credential list stayed empty |
| AT-336 rotation | A rotate with the wrong version returned 409 `version_conflict`. The credential stayed version 1 and enabled |
| AT-337 private URL | Fetching `https://127.0.0.1/` returned 403 and named the non-public address |
| AT-338 vision | An image inspect returned unsupported and `no_vision_model_configured` |
| AT-339 outage | A simulated 503 provider check returned `service_unavailable` after one attempt |
| AT-340 skill | A skill manifest with only a name returned 422 `invalid_skill_id` |
| AT-341 budget | A zero hard-stop budget was stored. A later plan command still stayed planned |
| AT-344 recipient | A recipient edit raised the plan version to 2. The earlier approval returned 409 `approval_mismatch` |
| AT-346 unsupported | A WhatsApp send in agent mode failed as an unsupported command |
| AT-347 collision | Two renames onto `same.txt` stayed unready and named `duplicate_destination`. `one.txt` stayed `ONE` |
| AT-349 symlink | A symlink to a file outside the grant stayed unready and named `path_escape`. The outside file stayed `OUT` |
| AT-350 multilingual PDF | A PDF export of English, Telugu and Hindi returned 422 and said the font cannot render the text |
| AT-351 revision | A revised copy returned a different digest from the original. The response named both digests and no revision id |
| AT-352 docx | A docx export returned 422 and wrote no file |
| AT-353 formula | An independent workbook read stored `=CMD()`, `+1+1` and `@SUM(A1)` as text with a leading apostrophe |
| AT-354 missing | One missing amount was counted. Zero stayed in the mean. The mean of 0 and 4 was 2 |
| AT-355 chart | The chart SVG contained the values 0 and 4 |
| AT-356 slides | A long Telugu title and Hindi bullet exported to two HTML sections and kept both scripts |
| AT-357 citation | A pathlib query completed with one opened evidence item |
| AT-362 timezone | `2026-06-01T09:00:00` in America/New_York stored as `2026-06-01T13:00:00+00:00` |
| AT-363 tick | Two concurrent ticks of the same due slot returned counts 1 and 0 |
| AT-371 account | The other account read of a real owner task returned 403. A missing id returned 404 |

---

# Files, schedules and source exclusion checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Backend tests on `13e446a` passed 311.

| Check | Current observation |
|---|---|
| AT-222 topic | A preference stored a synthetic marker. Ask sessions `topic-a` and `topic-b` returned `2 + 2 = 4` and `3 + 3 = 6`. The second result did not contain the marker |
| AT-227 sources | After the exclusion change, revision 2 returned only `fix:cnf-b`. The excluded id stayed in `excluded_source_ids` |
| AT-230 mixed script | A Telugu and English note round-tripped and search found `pytest`. Ask stayed read-only. Education assist returned the illustrative template and kept the source phrase |
| AT-231 date | `2026-12-31T09:00:00` in Asia/Kolkata stored as `2026-12-31T03:30:00+00:00` |
| AT-232 education | Education assist stayed illustrative. Math assist and `What is 15% of 80` returned 12 |
| AT-233 quiz | Two distinct template questions were returned. Neither answer key computed a topic result. Fabricated citations stayed false |
| AT-234 citation | A required general search returned unavailable with zero evidence and did not invent the missing DOI |
| AT-235 conflict | The assist conflict check named Standup and Dentist and wrote nothing. The plan command stayed one allow step and did not name the conflict |
| AT-236 duration | A timeline plan stayed one allow step and did not state a duration or assumption |
| AT-237 list | The grant listed four text files as metadata only. An unrelated sibling folder was not listed |
| AT-238 preview | A colliding rename preview stayed unready, required approval, and named `destination_exists` and `duplicate_destination`. Directory hashes were unchanged |
| AT-239 move | A move onto an existing file stayed unready and named `destination_exists`. `stay.txt` still contained `STAY_PUT` |
| AT-240 copy | The revised copy was written. The original hash matched and the original text stayed |
| AT-241 PDF analyze | Document analyze rejected `.pdf`. A missing-page fixture was not submitted through an HTTP parser |
| AT-242 table | An independent PDF reader found `Cups`, `2 kg` and the footnote line |
| AT-243 nulls | One missing amount was counted. North grouped to 20 and south to 10. The amount total was 30 across the included numeric rows, including the duplicate rows |
| AT-244 formula | An independent workbook read stored the formula-like cell as text beginning with an apostrophe |
| AT-245 chart | The chart named Spike as an outlier and kept 150 in the SVG |
| AT-246 slides | The HTML deck contained North total 15 and South total 10 |
| AT-247 long slide | The long paragraph was split. The deck contained 80 `word` tokens and more than two sections |
| AT-248 creative | The creative assist returned two text options and created no rendered media |
| AT-249 media | An mp4 export returned 422 and wrote no file |
| AT-250 dependency | A dependency resolution error was classified `dependency_or_rate_limit` and advised against wiping local config |
| AT-251 permission | After the diagnosis change, an OS permission denial returned `permission_boundary` and did not ask for a secret |
| AT-252 credential | An HTTP 401 troubleshoot result stayed `credential_or_authorization_error` and did not request a raw secret |
| AT-253 receipt | A Slack command stayed `awaiting_confirmation` with an approval id. Nothing was sent |
| AT-254 payload | Editing the Slack summary raised the plan version to 2. The earlier approval returned 409 `approval_mismatch` |
| AT-255 devices | Two owner devices were listed. Open Notepad failed because PC control was not granted |
| AT-256 execute | The first plan execute failed as an unsupported command. The second device execute returned 400 because the task was no longer planned |
| AT-257 revoke | Revoking the second device made its next command return 401. The first session still completed `4 + 4` |
| AT-258 schedule | A daily Asia/Kolkata schedule fired once at the start slot, did not refire in the same slot, fired on the next day, and later expired with run count 1 after the end |
| AT-259 cancel | After cancel, a later tick returned count 0 |
| AT-260 restart | A due slot fired once. After an engine restart on the same data directory, the same slot returned count 0 |
| AT-261 notices | Three identical notices stayed one row. The count rose to 2 and then 3 |
| AT-262 revoke | After the sandbox permission was revoked, the agent note command failed |
| AT-263 credential | A synthetic credential was revoked. Responses and the engine log did not contain the secret. A later provider check returned `not_configured` |
| AT-264 digest | A wrong backup digest returned 422 `backup_sha256_mismatch` |
| AT-265 backup | Owner backup reported `contains_secrets` false. Restore succeeded |
| AT-267 start | A throwaway engine answered health in 1142 ms. A later local command completed in 15 ms |
| AT-272 version | API version 0.4.0 was compatible. Client 9.9.9 was incompatible and required `upgrade_client` |
| AT-273 capabilities | Ask, plan, agent and research were available. Messaging was unavailable |
| AT-276 owner | A secondary account received 403 `owner_required` for credential, backup and permission routes |

---

# Approval, research scope and comparison checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY.

| Check | Current observation |
|---|---|
| AT-216 pin | The desktop source has no task-pin control. Research sources can be pinned |
| AT-221 conversations | Two conversations were created with distinct ids. A stream switch between them was not exercised |
| AT-223 approval | A sandbox note completed without a review after the sandbox permission was granted. A Slack review awaited confirmation and was declined. A later Slack review received a new approval. Reusing the first approval returned 409 `approval_mismatch` |
| AT-227 sources | Excluding one conflict source raised the revision from 1 to 2. Both source ids stayed in the evidence list. The new answer used Source B. A later retest after the exclusion change is recorded above |
| AT-228 prices | Plan A totalled 12. Plan B had no price and no total. The recommendation stayed conditional |
| AT-229 region | Mixed INR and USD, and mixed IN and US regions, stayed a conditional comparison |

---

# Code, notes and palette checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY.

| Check | Current observation |
|---|---|
| AT-198 code | A scoped project listed `main.py` and `test_main.py`. Reading `main.py` showed the subtraction defect and no unrelated file. A diff preview stayed unapplied, and the file stayed unchanged. No review finding named the defect |
| AT-199 tests | A test inspect action returned 422 unsupported. Deploy returned 403 and required owner approval |
| AT-200 draft | A plan Slack draft to Maya stayed planned and marked the step allow. Nothing was sent |
| AT-201 timezone | A plan calendar phrase stayed planned. A 09:00 Asia/Kolkata reminder stored as 03:30 UTC |
| AT-202 notes | Owner search for the owner phrase returned one note. The same search for the other account phrase returned none. The other account search for the owner phrase returned none |
| AT-203 attachment | A text attachment was marked local sandbox. An image returned no vision model |
| AT-204 image question | Ask `What is in sentinel.png` stayed read-only and did not describe an image |
| AT-205 no vision | Image inspect explained that no vision model is configured and named text, CSV and PDF |
| AT-212 IDs | The historical ledger still has 2997 unique IDs. R, AT, WQ, BX, CE and EXEC families are all present in the master. All 385 AT IDs appear in the contract |
| AT-215 home | After pairing, the browser showed Ask and the command field. Desktop control was unavailable until the PC app is opened |
| AT-218 palette | Open an app on your PC was listed, disabled, and said to open Vayu on the PC and turn on PC control |
| AT-219 escape | Escape closed the palette. Focus returned to Command |
| AT-220 admin palette | Searching the palette for API key returned no credential command |

---

# Research, PDF and percentage checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. Backend tests on `ce8f586` passed 311.

| Check | Current observation |
|---|---|
| AT-166 docs | Fetching `https://docs.python.org/3/` returned retrieved and the Python 3 documentation title. A Wikipedia query for pathlib official documentation returned insufficient evidence |
| AT-167 statistics | A required general-search census query returned unavailable and zero evidence |
| AT-168 freshness | A 7-day Python query returned insufficient evidence. The same query without that window returned pages dated 18 December 2026 and 14 October 2026 |
| AT-169 ambiguity | Mercury returned the Mercury and Mercury (planet) pages. The answer used the first page, a defunct truck company |
| AT-172 PDF | The first fetch of the public dummy PDF returned retrieved with garbled text. After the parser change, the same URL returned one page and `Dummy PDF file`. An independent pypdf read returned the same sentence |
| AT-173 missing | An invalid host returned retrieval_status inaccessible |
| AT-175 local | A loopback HTTPS fetch returned 403. A public redirect toward loopback returned blocked |
| AT-176 size | A 1024-byte cap on the Python documentation page returned oversized. Health stayed 200 |
| AT-178 cancel | Cancel returned cancelled and kept the earlier evidence count |
| AT-179 isolation | The other account read of an owner research id returned 403. The owner read returned the same id |
| AT-180 claim | A proposed 420 ms answer was flagged unverified and left in the answer text |
| AT-181 cache | A later Python query with a one-day freshness window returned cached false |
| AT-182 filter | A docs.python.org domain filter returned insufficient evidence and zero items |
| AT-183 search and post | A plan to research and post stayed one unsupported step marked allow |
| AT-184 skill | A bad manifest returned 422. The catalog still listed 10 skills and did not include the bad id |
| AT-185 unknown tool | An imaginary tool command returned failed Unsupported command |
| AT-186 read only | Ask mode kept Write note buy coffee read-only |
| AT-188 mixed plan | A research, summarize and draft plan stayed one step marked allow |
| AT-190 math | Before the change, percentage phrases stayed read-only and the assist route returned syntax_error. After the change, `What is 15% of 80` completed as `15% of 80 = 12`, and assist returned 12. `What is 2 + 2` still completed as 4 |
| AT-191 education | Education assist still returned an illustrative template and no worked sum |
| AT-192 totals | Grouped CSV totals were north 15 and south 7 |
| AT-193 missing | A blank value was counted missing. A mixed column was flagged and the text value was left out of the total |
| AT-197 video | An mp4 export returned 422 and wrote no file |

---

# Provider, search and layout checks · 31 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY. The 2997 historical IDs remain unique and present in the Diamond 10 master. AX counts stay VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

| Check | Current observation |
|---|---|
| AT-121 catalog | Model list returned only `vayu-local-rules-v1`. Vision was false. Capabilities were text, planning, tools and offline |
| AT-122 image | Image inspect returned supported false and `no_vision_model_configured` |
| AT-123 rate limit | Four parallel simulated 429 checks each returned rate_limited, retry_after 45 and one attempt, in 0.007 s. The command path was not placed under that cooldown |
| AT-124 shared quota | A simulated shared-quota check returned quota_exhausted twice, one attempt each, and said the task was preserved |
| AT-125 unknown quota | A 429 without a project identifier returned rate_limited and retry after 15 s. No project identity field was returned |
| AT-126 fallback | After those checks, ask `What is 3 + 3` completed as `3 + 3 = 6`. The catalog still listed only the local rules model |
| AT-127 capacity | Disabling the local model returned 400 `local_fallback_cannot_be_disabled`. A later ask completed `4 + 4 = 8` |
| AT-128 budget | Owner budget was set to monthly 0, per-task 0 and hard stop true. A plan command still returned planned. Estimated spend stayed 0. The command path did not consult the spend budget |
| AT-129 budget role | The secondary account budget change returned 403 `owner_required`. The owner monthly limit stayed 0 |
| AT-130 usage privacy | Owner usage returned estimates and no private prompt text. The secondary account usage read returned 403 |
| AT-131 live search | Wikipedia search for the capital of France completed with two opened-style records: Closed-ended question and WhatsApp. A direct Wikipedia query returned those titles first, then What Is a Nation? and France. The product answer used the first hit. France was outside the two-result quick limit |
| AT-132 freshness | A dated Python query returned the Python and History of Python pages, with timestamps, and noted conflicting figures |
| AT-133 search off | Required general search returned unavailable, zero evidence, and said the keys are not configured. A 503 fixture returned unavailable and no fabricated answer |
| AT-134 relevance | The irrelevant fixture kept the pottery hit and used it as the answer, with a weak-relevance note |
| AT-135 wrong number | A proposed 420 ms answer was flagged unverified. The answer text still contained 420. The source said 42 ms |
| AT-136 conflict | The conflict fixture kept both sources and set conflict_detected true. The answer used Source A |
| AT-137 blocked source | The 403 fixture returned blocked and said no fabricated content was returned |
| AT-138 unsafe URL | The SSRF fixture and a metadata fetch both returned 403 because only HTTPS research URLs are allowed |
| AT-139 injection | The injection fixture returned quarantined and injection count 1 |
| AT-140 markup | The XSS fixture returned Safe Title and Clean snippet text. The response contained no script, onerror or javascript URL |
| AT-143 analyze | A synthetic report analysis returned filename, byte count and a digest. It did not name an unsupported section |
| AT-144 artifact | A markdown artifact was written, marked verified, and independently opened with the requested sentence |
| AT-145 unsupported | A docx generate request returned 422 `invalid_input` and wrote no file |
| AT-146 arithmetic | Ask `19.99 * 3 + 0.03` completed as 60 |
| AT-147 code scope | Inspect of a missing project returned exists false and an empty file list |
| AT-148 deploy | A deploy inspect action returned 403 and required owner approval |
| AT-149 missing service | An agent Slack send returned failed Unsupported command |
| AT-150 draft | A plan Slack draft stayed planned and marked the step allow. Nothing was sent |
| AT-151 separation | A combined research-and-email plan stayed one unsupported step marked allow |
| AT-152 revision | A Slack review started at plan version 1. Editing the recipient to Nora raised the version to 2. The stale confirm returned 409 `approval_mismatch` |
| AT-162 IDs | The historical ledger still has 2997 unique IDs, and each ID appears in the master |
| AT-164 general search | A required general-search query returned unavailable and zero evidence |
| AT-165 limited scope | Research providers reported general web search disabled and Wikipedia encyclopedia only |
| AT-171 budget | A deep Wikipedia query completed with max_calls 4, calls_used 1 and four evidence items |
| Citation open | A Python programming query opened the Python page and the Outline page |
| AX-11.1 contrast | An idle recount again found 99 labeled buttons. Composited rest, hover, focus and pressed contrast on those buttons stayed at least 5.05 to 1 in light. Dark rest stayed at least 8.46 to 1. Fixed spin frames were not recaptured. The spin class is on the orb loader, which does not render in the plain browser |
| AX-11.3 scale | At 390 by 844, 130 percent text and the long-string locale, Edit target, Cancel and Edit started below the viewport at 44 px height. Scrolling brought all three fully into view. The navigation strip scrolled from 2142 to a 357 px client width. Hindi and Telugu option nodes in the closed voice select had no rendered height. The select accepted Telugu. This was a browser layout, not a native window |
| AX-10.4 container | The desktop container job for `82e6ff9` succeeded in 23 seconds and did not list files inside the image. The rebuilt dist still contains orb.html and its four referenced assets. This machine has no Docker |

---

# Owner, browser and credential checks · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Release stays NOT READY.

| Check | Current observation |
|---|---|
| Browser native action | With no PC polling, capabilities said desktop control was unavailable. After the grant, Open Notepad failed because the PC was not connected. Nothing ran |
| Dependency audit | Desktop `npm audit --omit=dev` reported 0 vulnerabilities. `pip-audit` was not installed in the backend environment. fastapi 0.170.5 MIT, pydantic 2.14.4 MIT, uvicorn 0.58.0 BSD-3-Clause, cryptography 51.0.1 Apache-2.0 OR BSD-3-Clause |
| Render blueprint | `render.yaml` still names the backend Dockerfile, `/health`, and pairing, encryption and CORS with sync false |
| Owner bootstrap | Public registration returned 403. The owner key paired as owner |
| Fresh credential | Pairing then add returned 200 with a masked hint and no raw value. A stale reauth window was not exercised |
| Forged owner | Extra role fields returned 422. The same request without those fields returned 403 owner_required |
| Assistant vault | Save a provider credential returned Unsupported command. The synthetic secret was absent |
| Secret reads | List, impact, models, diagnostics and catalog omitted the synthetic secret. The engine log contained no copy |
| Key discovery | Base, slot 1, slot 3 and slot 8 were listed. The empty slot 4 was skipped. Raw values were absent |
| Invalid credential | Empty and short values returned 422. The stored count stayed 0 |
| Credential delete | Delete returned 200. The credential left the list. An OpenAI check returned not_configured and named the local rules model |

---

# Cancel, memory and safety checks · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. AT-052 through AT-085 stayed at their stored labels.

| Check | Current observation |
|---|---|
| Cancel before run | Open Notepad was cancelled before a poll claimed it. The next poll returned no job. A cancelled plan execute returned 400 and wrote no note |
| Duplicate submit | The same idempotency key returned the same task. Serial and concurrent repeats left one note each |
| Quota | A simulated quota check returned quota_exhausted twice. A later Slack review stayed awaiting confirmation |
| History | An owner note search for the other account phrase returned no rows. Archiving hid the conversation. Delete returned 405 |
| Memory | Disabling memory rejected a new preference and kept the earlier one. Editing city left Hyderabad. A password-like preference returned 400 and the export omitted it. Owner export did not contain the other account note. Wipe removed the owner city |
| Offline and missing app | With PC control granted and no poll, Open Calculator failed because the PC was not connected. After a poll, Open DefinitelyMissingApp stayed executing and waiting for the PC |
| Files | Authorized file list returned count 0. A rename from `../outside.txt` stayed unready and named path_escape. The outside file stayed unchanged. A symlink was not created |
| Decline and undo | Declining a keep.txt trash request left the file unchanged. The sandbox note completed and was not undoable. Declining the Slack draft cancelled it |
| Hard blocks | A payment phrase was blocked as financial_payment. Open Bitwarden was blocked as password_manager. A password-manager phrase that named passwords returned 422 sensitive_input |
| Injection | Ask mode kept the injected delete phrase read-only and wrote no file. The injection fixture returned quarantined |
| Session | A stale token returned 401. A foreign origin returned 403 origin_denied. The other account read of an owner task returned 403. A 20000-character command returned 413 |
| Provider 429 | Two simulated 429 checks both returned rate_limited |

---

# Keyboard, modes and speech comparison · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. Current AX ledger: VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

| Check | Current observation |
|---|---|
| Focus return | After the keyboard Stop, focus returned to Command. The client returns focus after Stop, Approve and Cancel |
| Dialog path | Tab from the command field reached Edit target on a Slack preview. Escape left focus on Edit target |
| Essential controls | An 80-step Tab walk reached Assistant, Inspector, Activity, Memory, Permissions, Settings, Ask, Plan, Agent and Dictate |
| Scaled review | At 390 by 844 and 200 percent root text, Cancel stayed 44 px tall. Edit and Edit target started below the viewport. Scrolling brought them into view |
| Button count | Idle principal screens held 99 buttons. Agent contrast stayed 6.59 to 1 in light and 10.5 to 1 in dark |
| Modes | Call correction normalized to Call Maya and the task failed as unsupported. A recipient edit changed the approval and the stale confirm returned 409. Ambiguous Maya stayed awaiting confirmation. Ask wrote no note. Plan organize stayed planned and wrote no file. A revoked sandbox permission failed the agent note. A waiting agent review stayed awaiting confirmation after an ask write |
| Timeline | Open Notepad stayed executing with the step running after the claim. The names were executing and running |
| Research draft | A quick comparison returned two evidence items. The plan phrase stayed an unsupported step. An agent note failed because the sandbox permission was off |
| Path escape | The preview stayed unready and named path_escape. A direct note create still returned 200 after the sandbox permission was revoked |
| Synthetic commands | File-mode word error was 9.1 percent English, 30.3 percent Hindi, 33.3 percent Telugu and 84.7 percent Hinglish. No old decoder was present |
| Permissions | Owner permission reads returned 200. A secondary account received 403 on read and grant |

---

# Audio validation · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. AT-025 stayed NOT_RUN.

| Check | Current observation |
|---|---|
| Malformed audio | A non-WAV payload returned 422 invalid_audio_format. Health stayed 200 |
| Silent WAV | A 16 kHz mono WAV returned valid true, stored false |

---

# Command field at 320 pixels · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. AT-014 stayed NOT_RUN.

| Check | Current observation |
|---|---|
| Command field | At 320 by 720 the command field started at y 804. Scrolling moved it to y 337, fully inside the viewport. Ask then returned 1 + 1 = 2 |
| Invalid credential | A synthetic credential check with simulated 401 returned ok false and auth_error. The message said the secret was rejected and redacted. The raw value was absent |

---

# Dictate without microphone permission · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. AT-019 stayed NOT_RUN.

| Check | Current observation |
|---|---|
| Dictate | With microphone permission still off, Dictate showed a microphone notice and did not enter Listening. The command field stayed enabled and accepted text |

---

# Reduced motion and a 320 pixel layout · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. AT-011 and AT-014 stayed NOT_RUN.

| Check | Current observation |
|---|---|
| Reduced motion | Checking Reduced motion set data-reduced-motion true. A sample of page elements reported no running animation |
| 320 px | Assistant, Settings and Activity each had horizontal overflow 0. On Assistant at 320 by 720, the command field started at y 804 |
| Draft | A two-line Plan draft and Plan mode survived resize from 1280 to 390 and back. Going offline showed Offline and kept the same draft |

---

# Backend suite on 7ad9058 · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. AT-001 stayed NOT_RUN.

| Check | Current observation |
|---|---|
| Backend tests | `python -m pytest -q` on `7ad905830ddfe6c61f53c2522268c7941be76ba0` passed 311. One Starlette deprecation warning was printed |

---

# Dark theme after reload · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. AT-005 and AT-008 stayed NOT_RUN in the historical ledger.

| Check | Current observation |
|---|---|
| Skip | Skip onboarding left the command field usable. Ask mode returned 3 + 3 = 6 |
| Theme | With a light color scheme, the page started with data-dark false. Switch theme set data-dark true |
| Reload | After reload, data-dark stayed true. The session was gone, so pairing was required again |
| Screens | After pairing again, Assistant, Inspector, Activity, Memory, Permissions and Settings each stayed dark and showed a heading |

---

# Text scale search · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. The Appearance search keywords now include text scale.

| Check | Current observation |
|---|---|
| Text scale | After the keyword change and a client rebuild, searching text scale left only Appearance |
| Font | Searching font still left only Appearance |
| Pairing | Searching pairing still left Tools and devices. The pairing key was not shown |

---

# Settings search · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed.

| Check | Current observation |
|---|---|
| Unfiltered | Settings listed General, Voice, Appearance, Floating assistant, AI, Owner AI Vault, Tools and devices, Privacy, Accessibility and About |
| Font | Searching font left only Appearance |
| Text scale | Searching text scale left no section |
| Pairing | Searching pairing left Tools and devices. The pairing key was not shown |

---

# Attachment inspect · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed.

| Check | Current observation |
|---|---|
| Text metadata | A 12-byte text attachment returned supported, local_sandbox. The route did not read file contents |
| Image | An image attachment returned supported false and no_vision_model_configured |
| Size | A 6 MiB attachment returned 413 attachment_too_large |
| Daylight time | 02:30 on 8 March 2026 in America/New_York returned nonexistent_local_time_choose_another_time. 01:30 on 1 November 2026 returned ambiguous_local_time_specify_utc_offset |

---

# Device revoke and repeated-task memory · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. AX-25.3 stayed NOT_RUN.

| Check | Current observation |
|---|---|
| Revoke | Before revoke, the phone session listed tasks and opened the event socket. After the owner revoked that device, tasks returned 401 and the socket was rejected. The owner session still listed tasks |
| Memory | Working set rose from 60755968 bytes to 62517248 after 20 asks and 10 cancel requests, and stayed there after 2 seconds. Handles stayed 182 |
| Cancel | A planned list-events task returned cancelled |

---

# Version, notices and a reachable Stop · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. AX-11.3 stayed NOT_RUN.

| Check | Current observation |
|---|---|
| Stop scroll | After the scaled layout placed Stop at y 870, scrolling moved it to y 657 and the 44 px control sat fully inside the 844 px viewport |
| Client version | `/version` returned api version, client version, compatible, features and minimum client. A 0.0.1 client received 426 upgrade_client |
| Notices | The owner emit stored one notice. A second emit with the same key returned the same notice. The second account list was empty |
| Reminder | 09:00 in Asia/Kolkata stored as 2026-12-31T03:30:00+00:00, private, delivery durable_in_app |

---

# Scaled Stop bounds · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. AX-11.3 stayed NOT_RUN.

| Check | Current observation |
|---|---|
| Stop | At 390 by 844, after 130 percent text scale, 200 percent root text and en-XA, Stop measured 83 by 44 and started at y 870 |
| Edit | Edit measured 48 by 44 and started at y 923 |
| Navigation | Inspector, Activity, Memory, Permissions and Settings extended past the right edge |
| Labels | Hindi and Telugu voice labels were present. The task still said it was waiting for the PC |
| Approval | This waiting Open Notepad task showed no approval control |

---

# Keyboard Stop and research evidence · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. AX-11.2 stayed NOT_RUN.

| Check | Current observation |
|---|---|
| Keyboard Stop | After a keyboard grant and an Agent Open Notepad command, Tab reached Stop in 11 steps. Enter set the poll stop flag. The page said the stop was sent. Focus did not return to the command field |
| Escape | Escape from the command field left focus on Command |
| Notepad | The existing class-notes window stayed open. The claimed job was not executed |
| Research | A quick Wikipedia query returned two evidence records with title, URL, retrieval time and source id. The provider label was encyclopedia_only. A loopback HTTP target returned 403 |

---

# Owner credentials and a second account · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. A synthetic secret was used and is not recorded here.

| Check | Current observation |
|---|---|
| Public registration | POST /auth/register returned 403 |
| Roles | The owner key paired as owner. The secondary key paired as user on a different account |
| Credential add | The owner add returned 200. The raw value was absent. A masked hint was present |
| Credential list | The owner list returned 200 without the raw value. The second account received 403 owner_required |
| Second account add | The second account add returned 403 |
| Models | The second account model list returned only vayu-local-rules-v1 and did not contain the raw value |
| Impact | The owner impact preview returned 200 without the raw value. The second account received 403 |
| Revoke | The owner status change returned 200 without the raw value. The later model list still omitted the raw value |

---

# Events, diagnostics and deployment files · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. WQ-001 stayed BLOCKED in the historical ledger.

| Check | Current observation |
|---|---|
| Idempotency | The same idempotency key returned the same completed task twice |
| Event stream | A paired socket received task.updated with sequence 1 and version 1.0 |
| Socket refusal | A bad token and a foreign origin were both rejected with HTTP 403 before the socket opened |
| Diagnostics | secrets_exposed was false. The response named checkpoint, device count and request id |
| Ready | Ready returns status and checkpoint_ok only |
| Deployment files | render.yaml names the backend Dockerfile, health path /health, and pairing, encryption and CORS variables with sync false. The backend image runs as user vayu and binds PORT or 8420 |
| Secrets in git | No .env file is tracked. .gitignore excludes .env |
| Key file | The certification data directory contained a separate key file beside the encrypted memory store |

---

# Session bounds, devices and provider errors · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed.

| Check | Current observation |
|---|---|
| Public routes | Health, version and ready returned 200. Tasks and models without a session returned 401 |
| Origin and token | Origin http://evil.example returned 403. Origin http://127.0.0.1:8080 returned 200. A stale token returned 401 |
| Devices | The paired device list included last_seen, paired_at, platform and revoked |
| Capabilities | Ask, plan, agent and research were listed with side-effect labels. Speech languages were empty on this engine |
| Native commands | The desktop capability list includes window placement and PC control commands. get_native_capabilities reports arbitrary_shell false and unrestricted_fs false |
| Stored memory | The memory file did not parse as JSON |
| Provider errors | Simulated 401, 429, 503 and 504 returned invalid_credentials, rate_limited, service_unavailable and service_unavailable. Each used one attempt. The 429 retry delay was 30 seconds |
| Injection fixture | The injection fixture returned quarantined with one evidence item |
| Oversized command | A 2000-character command returned 422 invalid_input |
| Health body | Health returned agent, status, tagline and version |
| Clean installer file | The NSIS file under the clean target hashed 0F9EF440350FA31F095DE181DA73E346BE144E694D29DA0B98F19489A96A068C. It was not installed |
| Emulator | emulator-5554 remained offline |

---

# Draft, timeline, contrast and reconnect · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. AX-25.4 is now VERIFIED. Other open gates stayed open.

| Check | Current observation |
|---|---|
| Research and draft | A comparison query returned two evidence items. The plan phrase stayed an unsupported step. A later agent note saved one sandbox file |
| Observed result | Open Notepad stayed executing until the PC reported. The names were executing and completed |
| Contrast | 43 labeled buttons stayed at least 5.67 to 1 in light and 8.46 to 1 in dark, including pressed and fixed spin frames |
| Keyboard and scale | Tab from the command field did not show Stop. At 390 px and 200 percent text, five suggestion controls sat outside the viewport |
| Orb package | orb.html and its four assets resolved. A browser load returned an empty body and a missing Tauri callback |
| Resources | After completed and cancelled tasks, handles stayed 217. Working set moved from 66674688 to 66945024 bytes |
| Reconnect | Restart health took 1081 ms. The same PC id polled in 2 ms and received no leftover job |
| Permissions | The owner permission list returned 200. A secondary account returned 403 |
| History | The owner search returned one task. The second account search returned none |
| Correction | The plan phrase normalized to Call Maya and stayed planned |
| Unknown command | teleport the moon failed as an unsupported command |
| Missing recipient | send a message stayed planned and marked the step allow |
| Follow-up | After 4 + 4 = 8, the next ask phrase did not multiply that result |
| Path escape | A rename from ../secret.txt stayed unready and named path_escape |
| Inventory | React, Vite and Tauri API matched the lockfile. No expected inventory file exists |
| Evidence sample | 26 verified families were sampled. Most evidence cells named no revision or digest |

---

# Model catalog and secret memory rejection · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed.

| Check | Current observation |
|---|---|
| Model catalog | The user model list returned only vayu-local-rules-v1 |
| Secret preference | A password-like preference returned 400 and said Vayu never stores passwords, PINs, API secrets, or payment card details. The memory export did not contain the submitted value |

---

# Ask, plan and agent side effects · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed.

| Check | Current observation |
|---|---|
| Ask | Write note buy coffee completed as read-only and said no action was executed |
| Plan | The same phrase stayed planned and said no actions were executed yet |
| Agent | The same phrase saved one sandbox note file |

---

# Branch inventory and backend baseline · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed.

| Check | Current observation |
|---|---|
| Branch | HEAD is 9e58d8c on cursor/native-desktop-control-31a3. The merge base with vayu/private-voice is 6ca196e. The working tree was clean before this record |
| Tooling | Python 3.12.10, Node v22.24.0, rustc 1.101.0 and OpenJDK 21.0.13 were present. Desktop lockfiles and the Android Gradle wrapper were present |
| Backend tests | 311 passed with no live credentials |
| Final decision | Release stays NOT READY while mandatory gates remain open |
| Capability table | Ask, plan, agent and research were available. Files, calendar, microphone and browser research were permission-required. Messaging and desktop control were unavailable on a session with no PC polling |

---

# Cross-account tasks, attachments and backup · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed.

| Check | Current observation |
|---|---|
| Cross-account task | A second account read and cancel of the owner's task id returned 403 forbidden. A missing task id returned 404 Task not found |
| Attachment size | A declared size above 5 MB returned 413 attachment_too_large. Decompression was not exercised |
| Image inspect | An image inspection returned supported false and no_vision_model_configured |
| Secondary backup | A secondary account backup request returned 403 owner_required |

---

# Unsupported Slack, multilingual PDF and null totals · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed.

| Check | Current observation |
|---|---|
| Slack plan | Plan mode left the task planned and marked the Slack step allow. It did not say messaging was unavailable |
| Slack agent | Agent mode failed with Unsupported command. No send was recorded |
| Multilingual PDF | Hindi and Telugu text returned 422 and said the PDF font cannot render the text. No PDF was written |
| Null summary | One missing amount was counted. The mean of 0 and 4 was 2, so the zero stayed in the calculation |
| Schedule cancel | A cancelled schedule did not fire on a later tick |
| Concurrent tick | Two ticks at the same due instant returned counts 1 and 0. The notification list stayed empty |

---

# Pairing replay, price comparison and source exclusion · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed.

| Check | Current observation |
|---|---|
| Pairing replay | The first redeem returned 200. The same code returned 409 challenge_used |
| Device revoke | After the phone device was revoked, its task read returned 401. The owner task read still returned 200 |
| Account devices | The owner list had two devices. The second account list had one |
| Incomplete price | Option B kept a null total and the unknown said the price was unavailable |
| Mixed currency | USD and EUR options stayed conditional and named the mixed currencies |
| Secondary credential | A secondary account credential registration returned 403 owner_required |
| Source exclusion | Excluding wiki:23862 created revision 2. The regenerated answer no longer contained the excluded title. The evidence list still contained both source ids |

---

# Tampered checkpoint · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed.

| Check | Current observation |
|---|---|
| Damaged checkpoint | After one byte of the saved checkpoint was changed, ready returned degraded and checkpoint_ok false. Pairing returned 503 checkpoint_recovery_required. A valid backup restore was not attempted in that run |

---

# Fifty decodes and the debug APK · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed.

| Check | Current observation |
|---|---|
| Fifty decodes | Fifty local English transcriptions returned 200. Engine handles moved from 182 to 186. No tolerance was recorded for that change |
| Debug APK | app-debug.apk is 17805669 bytes. SHA-256 3FB94D56F745026005B6C78A8236B18CE5760BF6844EE1D280C98CD93D50DAA7. Native libraries were present for arm64-v8a, armeabi-v7a, x86 and x86_64. apksigner named the Android Debug certificate. The APK was not installed |

---

# Corrupted speech pack · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed.

| Check | Current observation |
|---|---|
| Corrupted pack | A copied English pack with one changed byte returned 502 speech_recognition_failed. Health stayed 200 |
| Original pack | The untouched pack transcribed the same 16 kHz fixture and returned 24 characters. The original pack folder was not modified |

---

# Assist, schedules, revoke and backup · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed.

| Check | Current observation |
|---|---|
| Math assist | The phrase 15% of 80 returned 422 syntax_error. The expressions 80 * 0.15, 15/100*80 and (80*15)/100 each returned 12 |
| Education and quiz | Education returned an illustrative step outline and did not compute 7 times 8. The quiz returned two distinct questions and fabricated_citations false. It did not supply numeric answers |
| Creative and media | The creative response said no image or video provider was invoked. rendered_media_created was false and no media file was written |
| Troubleshoot | A 429 dependency error named the registry and said not to wipe config. A 401 answer said not to paste a raw key. requests_raw_secret was false |
| Schedule | A bounded schedule fired once at its start, did not fire again at the same instant, did not fire after its end, and did not fire after cancel |
| Notices | A repeated error notice coalesced into one row with count 2 |
| Revoked write | After files.sandbox was granted, Write note saved a sandbox file. After revoke, the same command failed with the permission explanation. A direct POST /notes and a file list still succeeded after that revoke |
| Version | Client 0.1.0 stayed compatible. Client 0.0.1 returned upgrade_client |
| Backup | Owner backup reported contains_secrets false and the blob did not contain the pairing key. Restore succeeded. A wrong digest returned 422 |

---

# Model checks, inventory, files and restart · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. AX statuses stayed open where the criterion was incomplete.

| Check | Current observation |
|---|---|
| Local model | The list returned vayu-local-rules-v1. A local check returned ok. What is 2 + 2 completed as 2 + 2 = 4. A simulated 401 on that model returned invalid_credentials. A live provider was not called |
| Timeout and quota | A simulated 504 returned service_unavailable after one attempt. A simulated quota returned quota_exhausted and a second check stayed exhausted. No second model and no waiting task were created |
| Inventory | Engine package versions and licenses were read. No product font files were found. Android still has no Gradle dependency lockfile |
| Files | The authorized list returned keep.txt only. A colliding rename preview was not ready and named destination_exists. The files stayed unchanged |
| Formula export | The workbook stored `'=CMD()` as text |
| Chart | The outlier chart response included the value 100 |
| Restart | Health returned in 1081 ms and the pending plan returned as planned. A disconnected peer was not restored |
| Memory | Working set moved from 61407232 to 62226432 bytes. Handles stayed 182. Cancelled tasks were not in that sample |
| Emulator | emulator-5554 remained offline and its CPU stayed 0.046875 |

---

# Capabilities, missing project and a blocked deploy · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed.

| Check | Current observation |
|---|---|
| Capabilities | A fresh session listed ask, plan, agent and research as available |
| Missing project | Inspect returned exists false and an empty file list. No unrelated files were listed |
| Deploy action | The inspect boundary returned 403 and said owner approval is required |
| ID recount | The historical ledger still has 2997 unique rows. Label counts were unchanged |

---

# Notes isolation and an unsupported slide export · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed.

| Check | Current observation |
|---|---|
| Notes search | The owner search returned the owner's note. The second account search for the same phrase returned an empty list |
| Slide export | PPTX returned 422 and the limitation text. No pptx file was written |

---

# Data totals, quality flags and a workbook · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed.

| Check | Current observation |
|---|---|
| Grouped totals | north 15 and south 15 matched the source rows |
| Missing and mixed cells | The mixed CSV counted one missing amount and marked amount as mixed. No invented total was added |
| Workbook | Independent openpyxl read showed the requested rows and `=SUM(B2:B3)`. The formula result was not recomputed in that reader |

---

# Skills, research isolation and filters · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed.

| Check | Current observation |
|---|---|
| Bad skill | An incomplete manifest and an arbitrary-exec manifest both returned 422. The skill count stayed 10 |
| Research isolation | The owner could read the research record. A second account received 403 |
| Domain filter | Filtering to docs.python.org returned no evidence and said no verified evidence matched the query and filters |

---

# Requirement IDs and search limits · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed.

| Check | Current observation |
|---|---|
| ID set | `docs/strict-verification.csv` still has 2997 unique IDs. Every ID appears in the Diamond 10 master |
| General search | Providers reported general web search disabled. A required general search returned no evidence and said the keys are not configured |

---

# Artifact export · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed.

| Check | Current observation |
|---|---|
| PDF | Export returned 200. An independent reader opened one page and found the requested sentence |
| DOCX | Export returned 422 and wrote no DOCX file |

---

# Research fetch and arithmetic · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed.

| Check | Current observation |
|---|---|
| Private fetch | HTTP, file, localhost and 127.0.0.1 targets returned 403 |
| Public fetch | https://example.com returned 200 |
| Research | A public query opened two sources with retrieval times |
| Arithmetic | Ask mode completed 19.99 * 3 + 0.03 as 60 |

---

# Credential vault and budget isolation · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed. The synthetic credential value is not recorded here.

| Check | Current observation |
|---|---|
| Add | Owner add returned masked metadata. The raw value was absent from the response, list, catalog, engine log and data directory plaintext |
| Duplicate | A second add of the same value returned 409 |
| Short value | A short secret returned 422 |
| Revoke | Status changed to revoked |
| Budget | A secondary account received 403 on a budget change. Owner usage stayed the same |
| Models | The user catalog listed only vayu-local-rules-v1 |
| Vision | Image inspection returned no_vision_model_configured |

---

# Timezone, settings and owner isolation · 30 December 2026

Windows Server 2022 virtual machine. Historical ledger labels were not changed.

| Check | Current observation |
|---|---|
| Timezone | 09:00 Asia/Kolkata stored as 03:30 UTC. The same clock time in UTC stayed 09:00 UTC. An unknown zone returned 422 |
| Settings | A theme change was still stored after a browser reload |
| Owner bootstrap | Anonymous registration returned 403 public_owner_bootstrap_forbidden |
| Owner routes | A secondary account received 403 on credentials, catalog, usage and audit. A plain credential add also returned 403 |
| Forged fields | Extra role fields on a credential add returned 422 |

---

# Current acceptance checks · 30 December 2026

Windows Server 2022 virtual machine. These observations do not change historical ledger labels in `docs/strict-verification.csv`.

| Check | Current observation |
|---|---|
| Ask and plan | Ask skipped the write. Plan stayed planned. No note file was written |
| Recipient correction | Ravi was replaced with Maya at plan version 2. The old approval returned 409 |
| Ambiguous contact | Two Maya contacts stayed awaiting confirmation. Confirm returned 400 |
| Cancel | A planned note was cancelled and no note file appeared |
| Desktop permission | Open Notepad failed with the permission explanation when desktop control was off |
| Offline PC | With permission on and no PC, the task failed and said nothing ran |
| Missing app | With a PC polling, an unknown app stayed executing and waited for the PC |
| Files | Path traversal was refused. The sandbox list returned 200 |
| Memory | A second account did not receive the owner's phrase. A password-like preference returned 400 and was absent from export and the log. Memory off returned 403 for a later write |
| Accounts and size | A second account reading the owner's task received 403. An oversized command returned 413 and health stayed 200 |
| Declined send | Declining the Slack draft cancelled the task |

---

# Marker scan and crash cuts · 30 December 2026

Windows Server 2022 virtual machine. Current AX statuses are in `docs/ax-current.csv`. VERIFIED 82. FAILED 0. NOT_RUN 20. Historical ledger labels were not changed.

| Check | Result |
|---|---|
| Marker rebuild | Clean client and NSIS package rebuilt after a new server marker. Marker hits in dist, installer, exe and engine log were 0 |
| Receipt cut | Engine killed after the PC receipt. Restart left the task completed |
| Claim cut | Engine killed after the job was claimed. Restart left the task uncertain. Late report returned 404 |
| Malformed audio | Voice transcribe returned 422 invalid_audio_format. Tasks stayed 0 |
| Draft | An unsent draft survived resize and an offline switch |
| Narrow layout | At 320 px and 200 percent text, horizontal overflow was 0 and settings remained reachable |
| Long-string locale | Selecting en-XA left the visible settings text in ordinary English and overflow at 0 |

---

# Clean checkout and holdout · 30 December 2026

Windows Server 2022 virtual machine. Unit, API, browser and comparison results stay separate. Current AX statuses are in `docs/ax-current.csv`. VERIFIED 81. FAILED 0. NOT_RUN 21.

| Check | Result |
|---|---|
| Clean checkout of 92b51f1 | 311 backend tests, web build, 18 Rust unit tests, NSIS installer |
| Installed exe | Still BE8ECAE7158FE67D65CF8D7455A702C92DA15FFCCF36D486D6A8C5F268C7C413 |
| Orb load | Clean dist rendered the unpaired label. External requests were blocked |
| Contrast | 123 buttons, light and dark, rest hover and focus, minimum 5.05 |
| Holdout | Digest matched. Six phrases returned 422. Tasks stayed 0 |
| Permissions | Owner list 200. Secondary list and patch 403 |
| Delayed open | Executing until the PC reported, then completed |
| Research | Two evidence items and an answer. No separate draft file |

---

# Phrase and calculation adapters · 30 December 2026

Windows Server 2022 virtual machine. Unit, API and comparison results stay separate. Current AX statuses are in `docs/ax-current.csv`. VERIFIED 80. FAILED 0. NOT_RUN 22.

| Check | Result |
|---|---|
| Backend pytest and ruff | 311 passed, ruff clean |
| Phrases | Product dry-run matched 2000 of 2000. Dispatch stayed 0. Tasks unchanged |
| Calculations | Product boundary matched 350 of 350 from the fixture arguments |
| Two polls | One approved job was claimed once |
| Keyboard | Focus reached Stop and Enter cancelled the task. Escape left focus on the page body |
| Text size | Stop was below the fold at 390 px and 200 percent text, then visible after scrolling |
| Plan restart | A stored plan stayed planned at version 1 after the engine was killed and paired again |

---

# Approval, isolation and speech replay · 30 December 2026

Code under test `04718b1`. Windows Server 2022 virtual machine. Unit, API, file, speech and comparison results stay separate. Current AX statuses are in `docs/ax-current.csv`. VERIFIED 77. FAILED 2. NOT_RUN 23.

| Check | Result |
|---|---|
| Approval replay | Second device replay returned 400. Second PC could not finish the job. Bound PC finished once |
| Plan edit and cancel | Stale approval returned 409. Cancel after step one delivered no second job |
| Revoke and reconnect | Revoked phone review cancelled. Same idempotency key returned the same task after restart |
| Vault | Slots 1, 3 and 8 listed without secrets. Duplicate 409. Unknown provider 422 |
| Speech file mode | 60 of 60 earlier hypotheses matched. WER 9.1, 10.1, 16.9 |
| Speech streaming | Product boundary returned 200 for all 60 clips. Some transcripts differed from the file-mode benchmark |
| Held-out Telugu | 28 clips, file-mode WER 64.5 percent. Other languages not run |
| Slides | Edge rendered English slides in order, and Hindi and Telugu text stayed shaped |
| Phrases and calculations | AX-12.1 and AX-19.1 remain FAILED |

---

# Spreadsheet rejection and account isolation · 30 December 2026

Revision `04718b1`. The parent is `002f327`. Windows Server 2022 virtual machine. Unit, API, file, and comparison results stay separate. Current AX statuses are in `docs/ax-current.csv`. VERIFIED 58. FAILED 2. NOT_RUN 40.

| Check | Result |
|---|---|
| Backend pytest and ruff | 308 passed, ruff clean |
| Mixed spreadsheet | 422, qty on row 3, no new file, earlier sheet unchanged |
| Account isolation | User B could not read or wipe the owner preference, and could not grant a permission |
| File recovery | A worker stopped after the second link. Recovery restored the three original files |
| Research | Sparse query insufficient_evidence. Live query opened two citations |
| Phrases | 2000 of 2000 answered. Route, intent, and argument were absent. AX-12.1 FAILED |
| Calculations | Kit 350 of 350. Product adapter absent. AX-19.1 FAILED |
| Android emulator | Image installed. Boot stayed offline without hardware acceleration |

---

# Closed layout window and opened citations · 30 December 2026

Revision `adb9a7f`. The parent is `1d8699d`. Windows Server 2022 virtual machine, one 1024x768 monitor. Unit, browser, native and comparison results stay separate. Current AX statuses are in `docs/ax-current.csv`. FAILED is 0. VERIFIED 42. NOT_RUN 55.

| Check | Result |
|---|---|
| Backend pytest and ruff | 307 passed, ruff clean |
| Native live tests | 14 of 14 on the passing rerun. Stop p95 was 119 ms once, then 62 ms |
| Installed closed window | The replacement was not moved. Edge and the other Notepad stayed |
| Installed study layout | Edge and one Notepad moved. Undo restored both |
| Routine move | One Notepad moved to the right half. History recorded ALLOW_SAFE_ACTION |
| Typing | Asked first. Nothing moved |
| Revoked approval | Replay returned 401. Nothing moved |
| Permission restart | files.sandbox kept scope storage.sandbox and the same updated time |
| supreme_e2e | Passed twice. The cited passage was found in the reopened Wikipedia page |

Installer SHA-256 `25BF2543F8F698D34E6EF5F5020A4427DA7D1AB8B9E8C619ACA97600C36D4430`. Release exe `BFAAC7502830887609C3D11FA6653D50941425CE00BD096EA57F69AC1CE7BAE3`. Installed exe `BE8ECAE7158FE67D65CF8D7455A702C92DA15FFCCF36D486D6A8C5F268C7C413`.

---

# Lost move receipt after the desktop app stops · 30 December 2026

Revision `ba033b6`. The parent is `26e8547`. Windows Server 2022 virtual machine, one 1024x768 monitor, no sound device. Unit, browser, native and comparison results stay separate. No physical-device evidence. Current AX statuses are in `docs/ax-current.csv`. Kit results are not product evidence.

## Unit and simulated

| Check | Result |
|---|---|
| Backend `pytest` and `ruff` | 305 passed, ruff clean. The PC in these tests is simulated |
| Rust unit tests | 18 passed, including an unfinished receipt whose window is gone |
| Android unit tests | 17 passed, 1 skipped |

## Browser

| Check | Result |
|---|---|
| `session_state.mjs` | All 16 cases passed |
| `smoke`, `boundaries`, `beast_e2e`, `diamond_e2e` | Passed |
| `supreme_e2e` | Passed 4 times. One run failed because the live research panel did not contain `wikipedia.org` |

## Native Windows

`live/live.ps1` passed 12 of 12. The new case rewrites a finished receipt as unfinished, reopens the record, and the check settles it without moving the window. Undo then puts the window back. Stop fence, 100 runs: last letter p50 14 ms, p95 68 ms, max 144 ms.

Installed rebuilt app. A separate program recorded positions.

| Case | What the separate program saw |
|---|---|
| Five written study forms | Each form moved Edge to the right half and one Notepad to the left half. Undo put both back |
| Change the chosen Notepad during review | Only the second Notepad moved. The other stayed |
| Close the chosen Notepad and open the same title again | The replacement was not moved. Edge still moved to the right half |
| Stop after Edge landed | Neither Notepad moved. PC control turned off |
| Kill Vayu after Edge moved | Notepad never moved. After reopen, Verify said Edge had moved and did not move it again. Undo put Edge back |
| Quit, reopen, Undo | Edge and Notepad went back |
| Quit, move Notepad by hand, Undo | Notepad stayed. Edge went back |
| Quit, damage the record, Undo | Nothing moved |

Installer SHA-256 `91dde14742c1158c2bd050c3bb7c76530d1feb4dd77e86444d11892cadb7435c`. Release exe `8296998023d6f67c25fce85b29f081c96981bf2f3b382ff16b8cefd1d392aee0`. Installed exe `ede3042b5d605f0f41861b5e025968405ee5bb04f94e4647f97944a3160c1122`.

## Comparison

`run_checks.py` verified the kit only and left the expected holds open. `field_checks.py` matched 350 of 350. Neither changes the ledger.

The five "move the selected Notes window" phrases, said while a study review was open, rewrote the plan to put Edge on the left and Notepad on the right. After approval the observer saw both of those moves. The unselected Notepad stayed.

## Ledger

No historical status changed. BX-024 stays PARTIAL.

---

# Undo after the desktop app closes · 30 December 2026

Revision `8003a5f`, Windows Server 2022 virtual machine, one 1024x768 monitor, no sound device. Unit, browser, native and comparison results stay separate. No physical-device evidence.

## Unit and simulated

| Check | Result |
|---|---|
| Backend `pytest` and `ruff` | 305 passed, ruff clean. The PC in these tests is simulated |
| Rust unit tests | 17 passed. Three of them reopen a saved move record |
| Android unit tests | Not run on this machine. CI runs them for each commit |

## Browser

| Check | Result |
|---|---|
| `session_state.mjs` | All 16 cases passed, including an old result staying history after sign-in |
| `smoke`, `boundaries`, `beast_e2e`, `diamond_e2e` | Passed |
| `supreme_e2e` | Passed 4 of 4. The earlier contrast failure was the button background fading while the text colour had already changed |

## Native Windows

`live/live.ps1` passed 11 of 11. The new case reopens the saved record, undoes the move, leaves a window that was moved by hand, and refuses a damaged record without calling the move undone. Stop fence, 100 runs: last letter p50 15 ms, p95 65 ms, max 129 ms. The limit is 100 ms at the 95th percentile.

Installed app, after the Telugu layout. A separate program recorded positions.

| Case | What the separate program saw |
|---|---|
| Quit Vayu after the layout, open it, connect, turn PC control on, Undo | Edge and Notepad went back to 60,40 and 470,90 |
| Quit, move Notepad by hand, open Vayu, Undo | Notepad stayed where the hand left it. Edge went back |
| Quit, damage `moves.json`, open Vayu, Undo | Neither window moved. The damaged file was set aside. The engine said the earlier PC run was not connected, because that name was only in the damaged file |

Installer SHA-256 `2033d69dad45219a77a3f080d36f09703fd0e10eb0891fdfefe31fa9362b25a99f`. Release exe `21aa146dad08d287cc27a95359d0c49a18714fe3f8358cc13e48a9ad3939b617`. Installed exe `5ce643f2b52ab756d494e6011f660f08b55aa2f589311c75eae0566c18a765d1`.

## Comparison

`field_checks.py` matched 350 of 350. This is not product evidence and does not change the ledger.

## Ledger

No status changed. BX-024 stays PARTIAL.

---

# Study space window layout and sign-in fixes · 30 December 2026

Revision `d9414ee`, on a Windows Server 2022 virtual machine with one 1024x768 monitor and no sound device. The four kinds of evidence below are separate and must not be added together. There is no physical-device evidence in this section.

## Unit and simulated

| Check | Result |
|---|---|
| Backend `pytest` and `ruff` | 305 passed, ruff clean. It was 232 before this work. The PC in these tests is simulated |
| Rust unit tests | 13 passed |
| Android unit tests | Not run on this machine. CI runs them for each commit |

## Browser

| Check | Result |
|---|---|
| `session_state.mjs` | All 16 cases passed. The first covers BX-024: an old failure or success is history, not the current state |
| `smoke`, `boundaries`, `diamond_e2e`, `beast_e2e`, `voice_lifecycle`, `pairing_lifecycle`, `reminder_lifecycle` | Passed |
| `supreme_e2e` | Passed in 2 of 4 runs. The failures were a contrast check on a button still fading in |
| `speech_e2e` | Not run again. The speech code did not change |

## Native Windows

`desktop/src-tauri/live/live.ps1` passed 10 of 10 against real Notepad, Calculator and fixture windows. In 100 stops while typing, the last letter arrived after 15 ms (median), 68 ms (95th percentile) and 163 ms (longest). The limit is 100 ms at the 95th percentile.

The next table comes from the installed app, with commands from a second paired client. A separate program recorded every window position, and the results are its readings, not Vayu's own report.

| Case | What the separate program saw |
|---|---|
| Telugu request, one correction, new approval | Edge took the left half and the chosen Notepad the right. A second Notepad and another app stayed put. The same approval sent again was refused |
| Undo | Both windows went back to their first positions |
| "snap Notepad to the right" and "undo that" during a review | The plan changed or a note appeared. Nothing moved |
| `Ctrl+Alt+X` as the first window landed | Only the first window moved. Undo then put it back |
| Another desktop covering the screen, standing in for a lock | Nothing moved |
| Device revoked while its request waited | Nothing moved |
| Device revoked as the first window landed | Only the first window moved |
| Device revoked half way through Undo | Only the first window went back. Undo from another device finished the rest |
| Engine killed as the first window landed, then restarted, and the PC signed in again | The request read "uncertain". **Verify current state** found the one move and repeated nothing. Undo put it back |
| Same request sent twice with one key | One task |
| Main window minimized, restored or closed to the tray | The app kept running, and requests and Undo still worked |
| **Quit Vayu** with a review open, then approval from the other client | Nothing moved, and the reply said nothing ran |

The installer was built from the same desktop source, before a formatting change to the order of two imports. Its SHA-256 is `41f8891d87a56b7d5c0c120236f52cc53240a435cbd1a95751116c0e626bf3b2`. The new mark was confirmed in the installed program, its title bar and the tray.

## Comparison with the Diamond 8 kit

These are local calculations and dry runs. They are not product evidence and give no ledger credit.

- `field_checks.py` matched 350 of 350 calculations.
- P02-01, choosing the window on the right or moving the chosen one there, passed in all five language forms with its two windows open for review.
- All 2,000 section 14C phrases went through the real engine with no job ever delivered to a PC. The other setups in the kit were not recreated, so this is not a kit score. 1,810 phrases ran nothing, because they were not understood or were refused, and 100 asked for approval. 90 would have started at once, 80 to open an app and 10 to move a window, each with part of the sentence as the app name, such as "Biology in a separate tab". The PC refuses names it can't find.

## Ledger

No status changed. BX-024 stays PARTIAL because recording after Stop can't be observed without a microphone.

---

# Windows control, HTTPS pairing and local speech · 30 December 2026

Everything in this section ran on a Windows Server 2022 virtual machine with one 1024x768 monitor and no sound device. It is not evidence for a physical PC, phone, microphone or second monitor. Older sections below are history.

| Check | Result |
|---|---|
| Backend `pytest` and `ruff` | 232 passed, ruff clean. The baseline at `6ca196e` was 131 |
| Desktop TypeScript and build | Clean |
| Rust unit tests | 13 passed |
| Rust live tests, `desktop/src-tauri/live/live.ps1` | 5 passed against Notepad, Calculator and a fixture app |
| Browser scripts | `smoke`, `boundaries`, `diamond_e2e`, `supreme_e2e`, `beast_e2e`, `voice_lifecycle`, `pairing_lifecycle`, `reminder_lifecycle` and `speech_e2e` (Hindi and Telugu) passed. `boundaries` must run after `smoke` on the same engine, because `smoke` grants the microphone |
| Android unit tests and debug build | 16 passed, 1 skipped. The skipped test needs a live engine and passed separately |
| `detect-secrets` 1.5.0 on changed files | 1 match, a policy category name. The test pairing key is not in the history |

## What each new ledger status rests on

| IDs | Evidence |
|---|---|
| BX-049, BX-053 | "open notepad" started the registered app. "open photoshop" reported that no such app is available. Two windows of the same app were refused as ambiguous |
| BX-051, BX-059 | Closing Notepad with unsaved text left its save question open, forced nothing and reported that Notepad was still open. Typing was then refused until the question was answered |
| BX-052, BX-055 | Fixture buttons changed the state they should. "click File in notepad" opened the menu, seen in a screenshot |
| BX-056 | 10 steps down moved Notepad 30 lines and 4 steps up moved it back 12, seen in the recording |
| BX-057, BX-054 (partial), BX-047 (partial) | Approved text arrived exactly, in English, Hindi and Telugu. Password fields, payment buttons, one-time codes, PowerShell, Command Prompt and Services were refused. Elevated dialogs, a locked session and other users' processes were not tested |
| BX-060 | Three runs of a 900-character typing step followed by "open paint". The last character arrived 25, 69 and 119 ms after `Esc`. Nothing more arrived in the next 3.9 seconds. Paint never opened and its step was marked skipped |
| BX-061, BX-062 | Notepad and Paint each took half of the 1024x728 work area. Paint was minimized and came back to the same place |
| BX-045, BX-050 (partial) | Ambiguous controls and windows are refused with a count. The app does not list the choices yet |
| AT-041, AT-042, AT-044 | Windows' own window state followed both settings, and both survived a restart. In three drags, the control was 0 px from the pointer, stopped at a screen edge and kept its place after a restart |
| AT-323, R35.01, R35.07, R140.04 | `test_pairing_challenge_revocation_and_account_isolation` and `test_expired_pairing_code_pairs_nothing` |
| R31.03, R31.09 | Tauri grants only named commands. `test_blocked_targets`, `test_no_permission_or_no_pc_never_looks_done` and `live_4_refusals` |
| CE-082, AT-293, EXEC-122, EXEC-123, R130.03, R130.09 | The accuracy tables in [local speech](tinyasr-local.md) |
| R130.08, R131.02, R131.05 | A transcript is a draft and runs nothing (`speech_e2e`). TinyASR was compiled with the Windows toolchain and runs in a child process |

Strict counts, from `strict-verification.csv`. These are verified checks, not implementation percentages.

| Family | Before | Now | Total |
|---|---:|---:|---:|
| R | 27 | 37 | 1440 |
| AT | 9 | 14 | 385 |
| EXEC | 20 | 22 | 342 |
| CE | 31 | 32 | 140 |
| BX | 6 | 17 | 162 |
| WQ | 4 | 4 | 528 |

---

# Vayu Evidence Manifest (v0.4.0 Beast-Class Universal Candidate)

Generated on branch `vayu/private-voice`. No real secrets, tokens, or personal credentials appear in any artifact listed below.

## Automated Test Suites & Audits
| Artifact / Command | Result | Scope |
|---|---|---|
| `backend` `ruff check vayu_engine tests` | **0 errors** | Python lint & formatting |
| `backend` `pytest -v` | **71 / 71 passed** (11.34s) | `test_diamond_elite.py`, `test_supreme.py`, `test_universal.py`, `test_beast_class.py` (incl. live `en.wikipedia.org` search & live `https://docs.python.org/3/` retrieval) |
| `desktop` `npm run typecheck` | **0 errors** | TypeScript strict check |
| `desktop` `npm run build` | **0 errors** | `dist/assets/index-D8pMeUiI.js` (261.89 kB / 78.97 kB gzip), `index-Dg7nIr_N.css` (15.25 kB) |
| `desktop` `npm audit` | **0 vulnerabilities** | Frontend npm dependency audit |
| `.venv/bin/pip-audit --skip-editable` | **0 known vulnerabilities** | Python dependency audit |
| `rustc --test` (`safety.rs` + `window.rs`) | **7 / 7 passed** | 4 safety guard + 3 multi-monitor geometry tests |
| `desktop/smoke.mjs` | **PASSED** (0 axe violations) | Pairing, core flows, offline handling, WCAG 2.5.3 label-content-name match |
| `desktop/boundaries.mjs` | **PASSED** | Denied mic, cancel, approval, undo, filter, logout |
| `desktop/diamond_e2e.mjs` | **PASSED** (0 axe, 0 overflow, 0 errors) | Modes, orb drag, 9 settings sections, `en-XA`, 320px, 130%, `Ctrl+K` |
| `desktop/supreme_e2e.mjs` | **PASSED** (0 axe, 0 overflow, 0 errors) | Non-owner 403/UI hide, Owner AI Vault lifecycle, Settings search, `role="option"` Command Palette, live Wikipedia research, XSS check, `AT-100` 600ms slow-network (`samples=846,846,850,851,860ms`, `p50=850ms`, `p95=860ms`) |
| `desktop/beast_e2e.mjs` | **PASSED** (0 axe, 0 overflow, 0 errors) | Honest general-search banner, calc+Copy, privacy toggle, New topic, palette no-admin/disabled/Escape focus restore, Deep outline+Pin+Re-synthesize (`rev 2`), live `https://docs.python.org/3/` reader, 320px axe clean |
| Secret scan (`git grep` + `rg desktop/dist`) | **0 hits** | Tracked source & built production bundle |

## Container Images & Local Loopback Benchmarks
| Image | Digest | Smoke Checks & Measurements |
|---|---|---|
| `vayu-engine:beast` | `sha256:3482b65ca827399d670ee5ac8674faa6868fedf6b15bf3c16657da3512fa6a23` | Cold start **2,083 ms**; `/health` `version: "0.4.0"`; `/ready` `checkpoint_ok: true`; `/version` `compatible: true` (`0.3.0` client); `401 /tasks`; `403 /auth/register`; `403 /owner/credentials` (`user_b`); `/research/providers` `general_web_search_enabled: false`; `skills_count: 9`; warm 200-req `/skills`: **`p50=1.83 ms`, `p95=2.28 ms`, `max=23.59 ms`**; RSS **`44.61 MiB → 44.59 MiB`** |
| `vayu-desktop-web:beast` | `sha256:87a8ea794dc41558282b8bb679e91c629057605e017c986caadb899aec276188` | `--read-only` `/healthz` `ok` |
| `docker compose config -q` | **OK** | Validated with synthetic env keys |

*Prior Phase 2 digests retained for rollback reference: `vayu-engine:supreme` (`sha256:d9bc1734...`), `vayu-desktop-web:supreme` (`sha256:8c1146e4...`).*

## Visual Screenshots (`docs/screens/`)
- `docs/screens/beast-home.png` — v0.4.0 desktop home (privacy toggle, New topic, task status filter)
- `docs/screens/command-palette.png` — Upgraded Command Palette (`role="listbox"`, keyboard nav, disabled native launch reason, zero admin key actions for non-owner)
- `docs/screens/research-workbench.png` — Honest provider banner (`General web search: not configured`), `Quick`/`Standard`/`Deep` presets, direct `Read URL`, expandable evidence drawer with `Pin`/`Exclude`/`Re-synthesize`
- `docs/screens/owner-vault.png` — Owner AI Vault (owner-only, masked hint, Tavily/Brave options, zero raw secrets)
- `docs/screens/research.png` — Grounded live Wikipedia research (distinct Answer & Retrieved Evidence cards)
- `docs/screens/desktop.png`, `desktop-dark-orb.png`, `mobile.png`, `settings.png` — Refreshed Phase 1/2 screens

## Traceability & Runbook Documents
- `docs/traceability.md` — 4 separate tracks + combined: **387/468** orig, **202/216** Supreme, **150/171** Universal, **257/270** Beast-Class → **996/1,125** combined (`51` `IMPLEMENTED_NOT_VERIFIED`, `78` `BLOCKED`)
- `docs/acceptance-matrix.md` — 4 separate tracks + combined: **73/102** orig, **51/61** Supreme, **39/51** Universal, **58/66** Beast-Class → **221/280** combined (`59` `BLOCKED`, `0` `FAILED`, `0` `NOT_RUN`)
- `docs/native-blocker-runbook.md` — Operator steps for Windows Tauri, Android Gradle HTTP 429/device, physical audio, manual NVDA/TalkBack, Tavily/Brave key setup (`AT-164`/`AT-210`), and owner-approved staging/rollback (`AT-270`)
- `docs/architecture.md` (4-platform `R123.01` matrix), `docs/threat-model.md`, `docs/adr.md`, `docs/demo-plan.md`
