# Agent B · Universal intelligence

Working checkpoint for the isolated intelligence workstream. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were left unchanged.

## Snapshot

- Branch: `cursor/intelligence-backend-3fc5`
- Tested source SHA: `929678839d47511747383b7c1d3c91c21ee3d3b6`
- Common baseline: `caf5fb63cc7f546c77072e76631d86d7ad40d736` on `cursor/native-desktop-control-31a3` (PR #1 head)
- PR #1 base: `vayu/private-voice` at `6ca196ed583eddee9a299c8ea0ffe3032bd6d433`
- `main`: `f6cab4813c20f34ce6bf07306d725061415bea0f`
- Diamond 10 master: 63,978 lines confirmed in the extracted Vayu11 kit
- Runner: Windows Server 2022 VM, Python 3.12.10, disposable FastAPI TestClient, no paid inference
- Installed native app: not replaced; this wave did not rebuild installers
- Untouched: Agent A native/UI/speech paths, Agent C ledgers, `main`, merge, deploy

## Baseline reproduction (before repair)

Fixture: two synthetic accounts, personal notes API and Ask/Plan/Agent commands.

Observed on `caf5fb63cc7f546c77072e76631d86d7ad40d736`:

- `POST /notes` without `files.sandbox` returned 200 and stored `denied marker`
- Notes had no `revision` field
- Ask `Which note says 12 mL?` returned the generic Ask read-only sentence and cited nothing
- Follow-up `that same sample` did not retain a source
- Plan `Change Lab to 15 mL` produced an untyped assistant plan and no clarification
- Two identical creates without a key stored two notes
- A later PATCH without a revision check overwrote `Sample 7 used 12 mL` with `Sample 7 used 15 mL`
- Allowed control: `GET /notes?q=12 mL` already returned only the calling account's note

Additional reproduced gaps on the same baseline:

- `POST /answer/assist` math `What is 2 + 2?` returned 422 `syntax_error`
- Ask `calculate 2 + 2` returned 4, then `add 2 to that` did not use that result
- Conflict fixture detected conflict but the answer quoted only Source A

## Repair wave 1

Changed paths:

- `backend/vayu_engine/tools/notes_store.py`
- `backend/vayu_engine/tools/notes_intent.py`
- `backend/vayu_engine/api/app.py`
- `backend/vayu_engine/agent/orchestrator.py`
- `backend/vayu_engine/safety/policy_engine.py`
- `backend/vayu_engine/tools/calculator.py`
- `backend/vayu_engine/research/search.py`
- `backend/tests/test_notes_workflow.py`
- `backend/tests/test_universal.py`
- `backend/tests/test_beast_class.py`
- `staging/rehearse.py`

Behavior:

- Personal note writes require `files.sandbox`. Reads stay account-scoped.
- Notes carry a monotonic `revision`. PATCH requires `expected_revision`. Stale updates return 409 and write nothing.
- `Idempotency-Key` / `idempotency_key` makes a repeated identical create return the first note. A reused key with different content returns 409.
- Ask search cites `note_id` and revision. Follow-up keeps that id while the revision is unchanged. Twin titles require clarification by stable id. Agent updates bind the reviewed revision and refuse a later external edit.
- Math assist accepts `What is 2 + 2?`. `add 2 to that` uses the prior result in the same session only.
- Conflict answers quote both fixture sources.

Interface proposal for Agent A:

- `GET /notes/{note_id}` returns the authorized note or 404 `note_not_found`
- Note objects now include `revision`
- `POST /notes` may send `idempotency_key` or `Idempotency-Key`
- `PATCH /notes/{note_id}` now requires `expected_revision`
- Write denial is 403 `permission_required`
- Command `context_snapshot.note_citation` carries `note_id`, `revision`, `title`, `excerpt`
- Clarification summaries list candidate ids; selection is `select note_…`

## Verification

Commands, from `backend` after `pip install -e '.[dev]'`:

```
python -m ruff check vayu_engine tests
python -m pytest -q
python ../scripts/check_contract.py
```

Observed on `eaf5ab2a526e601b945685525b4943f730c9b66a`: ruff clean; pytest **316 passed** before the documentation SHA bind; notes retest **8 passed**; contract check retained 1125/1125 requirements and 280/280 scenarios.

Evidence class: INTEGRATION TestClient against the real FastAPI app and encrypted notes store. Not a native UI, installed binary, live provider, or physical device result.

Pytest log digest: `581da4eede6e78a2228a1580d7fb7e04ee516247a46036416863ece3e9f8ab65`

## Ledger counts for this wave

Working ledger rows remain 2,380. Most stay `NOT_RUN`. This wave records only the notes/isolation checks actually executed. Joint UI and Agent C review remain open. Release stays **NOT READY**.

## Repair wave 2

Baseline reproduction on `fcd525e50ad8584da5ad650539f2d319480e3a68` / product `eaf5ab2`:

- Owner exported `out/owner-export.md` containing `OWNER-EXPORT-MARKER`.
- User B `POST /artifacts/export` and `POST /artifacts/generate` on the same path returned 200 and replaced the owner file with `B-GENERATE`.
- Owner memory, notes, tasks, reminders and conversations stayed isolated.
- User B listing events returned the owner marker `OWNER-CAL-MARKER`. That calendar defect is the next repair and is still open.
- Sign-out: `DELETE /pairing` made the old token return 401 for task read, a new command and a late desktop result. User B tasks stayed empty. Owner re-pair still listed the earlier calculation.

Changed paths:

- `backend/vayu_engine/tools/registry.py`
- `backend/vayu_engine/api/app.py`
- `backend/vayu_engine/agent/orchestrator.py`
- `backend/tests/test_account_isolation.py`
- `backend/tests/test_universal.py`
- `backend/tests/test_beast_class.py`
- `backend/tests/test_supreme.py`

Behavior:

- The owner sandbox stays at `sandbox_workspace`. Each other account writes exports, generated files, revised copies, code inspection and sandbox notes into `sandbox_accounts/<account-hash>/`.
- A same-path export by user B no longer changes the owner file bytes.
- User B `List files` does not name the owner sandbox note.

Tested source SHA: `9d3b0b3c916209746b8a8608fc02f96ba4db49ff`. Verification: ruff clean; pytest **319 passed**; contract check retained 1125/1125 and 280/280; isolation retest **4 passed**. Pytest log digest `daaef1e2c7093bc81316e77b3bdde2cc43986d902d947d9ed3892a8479557c34`. Evidence class INTEGRATION.

AX-21.3 joint UI delayed reply still needs Agent A `session_state` observation.

## Repair wave 3

On `12f44f33b2473c657bc97c4627c16b1278a3af80`, user B `List events` returned `OWNER-CAL-MARKER`. Diagnostics counted every temporary calendar event.

Repair: each temporary event stores `account_id`. List, delete and diagnostics count only the calling account. Older checkpoint events without `account_id` load as owner. A foreign delete leaves the owner event in place. User B can still create and list `B-CAL-CONTROL`.

Tested source SHA: `1f166e4d280992888588d448ce726392967e35f3`. Verification: ruff clean; pytest **320 passed**; isolation retest **4 passed**. Pytest log digest `e0c37cc36889d2175e458d91da999834f84814ba4af173d74b3c1b3d0cd2c77e`.

## Repair wave 4

On `5ffced2`, reminder API create/list/edit/cancel, DST rejection and restart recovery already passed. Chat commands did not:

- Plan `Create reminder Study at 2032-02-10T09:00 Asia/Kolkata` returned a generic assistant plan.
- Agent used the same sentence and returned `Unsupported command`.
- `Remind me to study tomorrow at 8` did not ask AM or PM.
- No reminder was stored by those chat commands.

Repair: reminder commands are parsed before notes. Plan shows a typed `create_reminder` step and stores nothing. Agent creates, lists, edits and cancels through the same reminder map as `POST /reminders`. An ambiguous clock asks for AM or PM and writes nothing. Another account cannot cancel the owner reminder. `calendar.events` is required for a chat write.

Supported chat form: `Create reminder Study at 2032-02-10T09:00 Asia/Kolkata`. Relative phrases still clarify instead of guessing a timezone.

Tested source SHA: `6ed085bc2b945a3283bdc65f712dc5803f1fb270`. Verification: ruff clean; pytest **321 passed**; contract check retained 1125/1125 and 280/280; reminder retest passed. Pytest log digest `7ba654d7e7fbb9335221bc87d6020f997e6f4888ed4d4a272722fd2f5e215483`. Joint reminder UI remains for Agent A.

## Provider observation

On `a4451fc2910a0dd8257f4e4aa5d0bf2f8cbcdeda`, with no provider key and no live call:

- `/providers/status` listed local deterministic as available, and OpenAI-compatible and Gemini as `not_configured`.
- The status list omitted Anthropic, NVIDIA and OpenRouter even though the vault knows those provider names.
- `/providers/check` for OpenAI returned `not_configured` and `ok: false`.
- A simulated Gemini 403 returned `invalid_credentials` while no Gemini key was configured.
- Quota exhaustion without a key stayed `not_configured`.
- No entitlement, successful inference, or task-quality result was claimed. Live probes remain unauthorized.

## Repair wave 5

Reproduced on `5b1e0c9628a4b9ad8ee5f56873cffd0596d9e27f` before this repair:

- `/providers/status` omitted Anthropic, NVIDIA and OpenRouter.
- A simulated Gemini 403 returned `invalid_credentials`.
- A vault credential test mapped both 401 and 403 to `auth_error`.
- With memory disabled, an existing preference could still be overwritten and a new project or routine could still be stored. Those writes survived restart.
- User B `GET /audit` returned the owner `create note` entry. User B reverse of that entry was not previously account-checked.
- After a synthetic Gemini key was stored and the vision model enabled, `POST /attachments/inspect` returned `supported: true` with no entitlement or inference check. Ask `Describe photo.png` returned the generic read-only sentence.

Repair:

- Status rows now list implemented vault providers and mark Groq, xAI and Mistral `not_implemented`. Each row separates configuration, discoverability, authentication, entitlement, inference, modality and task quality.
- A present key returns `configured_unverified` and `inference: not_run`. A missing key returns `not_configured`. 401 stays `invalid_credentials`. 403 is `entitlement_denied`. 404 is `unsupported_model`.
- NVIDIA discovery classifies 401 and 403 separately and still grants no inference.
- Memory opt-out blocks later preference, project, routine and pattern writes. Existing records stay until an explicit delete.
- Audit entries store `account_id`. List, security blocked counts and reverse use the calling account. A foreign reverse returns the same 404 as a missing id.
- Image inspect and image Ask report a capability mismatch. No image is sent and no description is generated.
- `.github/workflows/ci.yml` on this branch runs on pushes to `cursor/intelligence-backend-3fc5` and on pull requests into `cursor/native-desktop-control-31a3`. Package publish stays limited to a push on `main`. Agent A's branch was not edited.

Interface note for Agent A: cloud provider `status` is `not_configured`, `configured_unverified`, or a distinct error kind. `ok: true` on `/providers/check` is reserved for the local engine. Extra status fields are additive. Do not treat a configured catalog row as successful inference.

Tested source SHA: `6edc37cdd794c2bc0c1bf4bd20e6fe60c070d407`. Verification on that commit: ruff clean; pytest **331 passed**; contract check retained 1125/1125 and 280/280; kit calculations 350/350; product adapter 350/350. Pytest log digest `4690f2e8215e0fb71d4e5ec746c600e0d6435fd028b790686556a13c1f41bc3d`. Evidence class INTEGRATION. Live provider probes remain unauthorized. Release stays **NOT READY**.

## Repair wave 6

The 2,000 pair inputs were sent to the existing dry adapter with expected labels withheld. After the predictions were written, the join matched route, intent, argument and dispatch count 0 on all 2,000 rows, including English, Telugu, Hindi, Latin Telugu and Latin Hindi.

The 500 original utterances were a separate experiment. The first run returned `unclassified` for all 500 and dispatched nothing. A context planner was then added at `POST /intent/utterance`. A later rescore matched 500 of 500 routes and intents with dispatch count 0. That rescore is not a sealed holdout: the route table was written after the expected labels had been inspected. AX-12.2 stays open.

Tested source SHA: `d1058c5a1ae46731a5d563766b37a7ece921cfba`. Verification: ruff clean; pytest **334 passed**. Pytest log digest `5fd38d3d97331b15c0afa2473c5324ba2c1fa3766b1eafc7d894b098bb31837b`. Evidence class INTEGRATION. Release stays **NOT READY**.

## Dialogue observation

The 450 guided turns were sent to the dry adapter and the utterance planner with expected labels withheld. Both adapters returned unclassified for all 450 turns and dispatched nothing. No dialogue session state, revision, or field plan exists yet. This observation is not a scored pass.

## Repair wave 7

A stateful dialogue planner was added at `POST /intent/dialogue`. The fixture starts the story. The utterance decides propose, revise, or explain. A correction before a proposal is refused. Sessions stay on the calling account. Nothing is dispatched.

The 450 turns were then scored with expected labels withheld from the planner. Route, intent, revision, field_a, field_b and dispatch count matched on 450 of 450 rows: English 90, Telugu and Latin Telugu 180, Hindi and Latin Hindi 180. That score is not a sealed holdout. The expected dialogue rows had already been inspected before the planner was written. AX-12.2 stays open.

Also on this wave:

- A simulated cloud 504 on a text calculation retries once on the local engine and returns 4. A vision retry returns no description. No paid call is made.
- A simulated quota exhaustion saves the later agent command as blocked, dispatch count 0, and the blocked task survives restart. A local Ask calculation still completes.
- Cancel after a saved note leaves the saved revision. Restart replay of the same idempotency key does not create a second note.
- DOCX export returns 422 and writes no file. pypdf read the PDF control paragraph. openpyxl read the workbook SUM formula. Telugu and Hindi PDF sections still return 422.

Interface note for Agent A: `POST /intent/dialogue` returns route, intent, revision, field_a, field_b and dispatch_count. Extra expected-label fields are rejected. `POST /providers/retry` is a simulated fallback check. `ok: true` there means the local engine completed the text task, not that a cloud model inferred.

Tested source SHA: `0f2364f34043f8d1f907f7acaa9378dead838371`. Verification on that commit: ruff clean; pytest **341 passed**; contract check retained 1125/1125 and 280/280. Pytest log digest `8172bb7a25a50f17cf775f2d4e60e6cd9c50d866f62844ddca528161bb39d734`. Evidence class INTEGRATION. Live provider probes remain unauthorized. Release stays **NOT READY**.

## Repair wave 8

Six holdout phrases were reserved in `docs/parallel/holdout-utterances.csv` before the target-count change. Digest `e958e277ac94f71d4554df0eb37f2bdbc62f58f96321b889efc0c1ccf9ebdb27`. Both the utterance planner and the dry adapter returned unclassified for all six. No task was created. This run shows safe refusal of unseen contexts. It does not show that unseen paraphrases are understood. AX-12.2 stays IMPLEMENTED_NOT_VERIFIED.

`Move Notepad` now depends on the eligible count in the utterance context. Zero eligible returns DENY. One eligible returns REVIEW `window.move`. Two eligible returns CLARIFY. Dispatch stays 0 and the task list does not change. The command `Move Notepad` still returns unsupported. Native window observation remains for Agent A.

Empty command text and numeric command text returned 422. A second device could not finish a job claimed by the bound PC.

Tested source SHA: `9e53fdf2e30fbbae7ff8b4136a0df2581591acda`. Verification: ruff clean. The first full pytest on that commit reported 341 passed and 1 skipped. An immediate rerun reported **342 passed**. Pytest rerun digest `d9609b3abb163840df042d46f6b3106ed4e507770e53e0c6ed95b77fb6a296b6`. Evidence class INTEGRATION. Live provider probes remain unauthorized. Release stays **NOT READY**.

## Repair wave 9

Permission grants are stored per account. An owner grant of `files.sandbox` no longer lets another account write a note. Restart kept the owner grant and left the other account denied. Grants still have no expiry or device field, so AX-04.4 stays IMPLEMENTED_NOT_VERIFIED.

Revoking `desktop.control` while `open notepad` was queued dropped the job. Both later polls returned no job and `permitted: false`. The task summary named the revoked grant. Revoking `files.sandbox` before confirmation left the saved sandbox file in place. A second confirm returned the same denial instead of running again.

`Move Notepad` now asks which window and where, and it creates no desktop job. Native window observation remains for Agent A.

Provider check responses now include discoverability and modality. Simulated 401 and 403 stay distinct. Unimplemented adapters report inference `not_implemented`. Live provider calls remain unauthorized.

`docs/parallel/secret-setup.md` lists configuration names only. A missing production encryption key refused startup. A wrong key left the encrypted store unchanged. A disposable copy reloaded one note and one pending review. An incompatible checkpoint schema left `/ready` degraded and did not rewrite the checkpoint. Two application versions were not available.

Tested source SHA: `33fdb0c7b207dbc2672397f62000b1be14917c56`. Verification: ruff clean; pytest **347 passed**; contract check 1125/1125 and 280/280. Pytest digest `a6b8a95d29c58451aed9ca1c0b73d156d8d560736d83ac1ba69924fed8b289bb`. Evidence class INTEGRATION. Release stays **NOT READY**.

## Repair wave 10

A present provider key still does not count as quota success. Simulated quota exhaustion cools the shared project. Unknown quota identity also cools another project on the same provider. A known identity on a different project did not inherit that cooldown.

Retry-after is honored and a bounded jitter of at most five seconds is added. A fifth parallel acquire on one project is refused. Owner credential metadata keeps `project_group`. A regular user cannot list credentials, and user model, status and diagnostics responses omitted the project group.

Tested source SHA: `47fb554634c6887a3c1571ac352080d7f8ea2d74`. Verification: ruff clean; pytest **351 passed**; contract check 1125/1125 and 280/280. Pytest digest `94054943dc54cda8c9fa6e49af9b7e94bb0804b3dc2e19a2bda41318099e0d77`. Evidence class INTEGRATION. Live provider quota remains unauthorized. Release stays **NOT READY**.

## Repair wave 11

A seeded note marker was stored in the sandbox workspace. The audit log omitted that marker and the encryption key. Encrypted stores did not contain the key bytes. No `.env` file is tracked. `backend/.env.example` keeps the secret fields empty.

A disposable restore reloaded one synthetic note and one pending review. An incompatible checkpoint schema left `/ready` degraded and did not rewrite the checkpoint. Backup scope is recorded in `docs/parallel/secret-setup.md`.

Tested source SHA: `e0f24ece3931e46fa3e39b11cb5ecd452e059778`. Verification: ruff clean; pytest **352 passed**. Pytest digest `a4596c6738505ea3117d8790855bc6f1e93cde36ed8a4ba69195ea2f965aae5e`. Evidence class INTEGRATION. Release stays **NOT READY**.

## Repair wave 12

Unknown tool `launch_missiles` and a non-JSON structured plan were rejected before execution. A calculate plan was accepted. Command `teleport the moon` returned failed with `Unsupported command` and did not report success.

These observations reuse tested source SHA `e0f24ece3931e46fa3e39b11cb5ecd452e059778` and pytest digest `a4596c6738505ea3117d8790855bc6f1e93cde36ed8a4ba69195ea2f965aae5e`. Evidence class INTEGRATION. Release stays **NOT READY**.

## Repair wave 13

A six-step command now reports `Too many steps. Nothing ran.` A second paired device could not poll or finish an approved desktop job. A stale approval after a plan edit returned 409 and queued no job. A failed note commit returned 503 and kept the previous note. An unwritable checkpoint refused the next command before it ran. Owner usage now lists request counts, model identifiers and timing, marks costs as estimates, and stays hidden from other accounts. A zero per-task ceiling blocked a configured cloud check before inference.

Tested source SHA: `2a2d2bd0d9552ea28b7f877e21636061e2293140`. Verification: ruff clean; pytest **359 passed**. Pytest digest `b781335a797b27b97ddc1ccdcc67ae1e1bc9c0599109e5468f20161dbe820255`. Contract check retained 1125/1125 requirements and 280/280 scenarios. Evidence class INTEGRATION. Release stays **NOT READY**.

## Repair wave 14

A note command kept one task id across an idempotent replay. Cancel before the PC claimed the job left no job. A second confirm returned 400. A quota hold saved the command and wrote no note. Restart kept a completed task and a waiting approval. An executing desktop task became uncertain and verify did not mark it completed. `/health` and `/ready` stayed minimal. A body over the request limit returned 413.

Tested source SHA: `ace024020d3b9941b4f8257c2563e25d72904344`. Verification: ruff clean; pytest **362 passed**. Pytest digest `b6392a51ae7f02e70a311e94f28ad15f2617fcc09648fe80a23677a87b2c5849`. Evidence class INTEGRATION. Release stays **NOT READY**.

## Repair wave 15

Skill manifests now declare parameters, confirmation rules and verification methods. A pairing challenge was single-use and rejected a wrong account. Revoking the redeemed device and signing out both returned 401 on the old session. A deleted preference stayed absent after restart. Memory disablement blocked a new write. The injection fixture returned quarantined and the audit log omitted the injection phrases.

Tested source SHA: `cd8944f5f4e82186745cdf357f8560555a8e0969`. Verification: ruff clean; pytest **365 passed**. Pytest digest `43626a06a2ab4d04edc718535f5a54939f23d06242a9415d79915cc1720b5c47`. Evidence class INTEGRATION. Release stays **NOT READY**.

## Repair wave 16

Conversation search now filters by title and folder. An empty history search returns alternative filters. A deleted conversation stays out of the later search. Plan `change it` with no referent asks which item and says nothing ran. Ask `What is the capital of France?` says the answer is not verified and does not invent Paris. Same-session `add 2 to that` still uses the prior calculation. User B cannot read owner history or research. Owner credential create returns a masked hint. Simulated 401 stays `invalid_credentials` and simulated 403 stays `entitlement_denied`. An expired session returns 401. Notes version 2 is refused and the file bytes stay unchanged. R37.08 is BLOCKED because no previous compatible schema exists to upgrade.

Tested source SHA: `dac77787e687197ad9ceb65986d63858da5d1dd3`. Verification: ruff clean; pytest **370 passed**. Pytest digest `27bc480c4e6ef82286eebd2383a24e295e7d52e281a4a035276277ab2acc23ea`. Contract check retained 1125/1125 requirements and 280/280 scenarios. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 2156, IMPLEMENTED_NOT_VERIFIED 197, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 17

An owner spend preview above the threshold stayed cancellable and recorded no spend. User B received 403 on that preview. After a credential revoke, the OpenAI-compatible model was not configured and preferred selection raised `preferred_model_unavailable`. Local `calculate 2 + 2` still returned 4. The full suite also kept Ask injection in Ask mode, refused vault secret chat, and generated a verified markdown artifact.

Tested source SHA: `c0ecb5d40ddbba6b3cae6d8fe2ef52baf44b432f`. Verification: ruff clean; pytest **372 passed**. Pytest digest `6ebb6ae0661faf30e7597b9814ec4cc6080cd362a7eb7fd27617662dad5fa966`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 2132, IMPLEMENTED_NOT_VERIFIED 221, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 18

A Groq check returned `not_implemented` instead of `not_configured`. Catalog modality stayed unverified, and NVIDIA discoverability stayed `discovery_only`. Fetch refused a hostname whose DNS answer was loopback, blocked an unsupported content type and an oversized body, and returned inaccessible with no title when the page could not be opened. A redirect to loopback was refused before the next hop. A research query containing a synthetic key prefix returned 422. The injection fixture left permission grants unchanged. A `files.sandbox` grant kept its scope, expiry and device after restart. User B stayed denied. An expired grant refused the next note write.

This runner resolves public hostnames to `198.18.0.0/15`. Those DNS answers are treated as reachable. Loopback, link-local, RFC1918 and shared-address answers stay refused.

Tested source SHA: `b49fd794c7678ed3fb8fc2d299068496fd9aba07`. Verification: ruff clean; pytest **379 passed**; contract check 1125/1125 and 280/280. Pytest digest `81ff8cf16769297c3403070285c6a482c49aeae23bb2e3d89a34413222afe112`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 2125, IMPLEMENTED_NOT_VERIFIED 228, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 19

Ten calculations in one session kept eight recent turns and reported `2 earlier turns omitted. 8 recent turns retained.` The summary did not invent an answer. Same-session `add 2 to that` still used the prior result 10 and returned 12. Another session and user B did not inherit that window. Restart kept the eight-turn bound. A progress callback that refused `Executing` cancelled `Write note should-not-exist` and wrote no markdown file.

R39.07 stays open because the HTTP stream disconnect path was not exercised. The orchestrator cancel check is not that stream observation.

Tested source SHA: `3ea8851873a5035fbb3cd9efcc83e08b66778091`. Verification: ruff clean; pytest **381 passed**; contract check 1125/1125 and 280/280. Pytest digest `a46966ab3338620953abcdbfa81e4833e717b6849dc9e906e19facd8b56935b3`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 2124, IMPLEMENTED_NOT_VERIFIED 229, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 20

The command stream was closed after the `Thinking` phase while execution was held. The task ended `cancelled`, no personal note was stored, and no markdown file was written. The earlier stream phases stayed the partial output.

Tested source SHA: `9e7df29b1ee5afa45ef9eef2d689aea695bb73a1`. Verification: ruff clean; pytest **382 passed**. Pytest digest `485611330c8c7d3793bd60f9b9b9302af250884446d82da1dd926719e1499abd`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 2123, IMPLEMENTED_NOT_VERIFIED 230, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 21

A research query now returns a `query_plan`. `current cricket score in India or latest tennis ranking` was planned as `current_fact`, freshness needed, jurisdiction `india`, and two independent query strings. `Estimate study` stayed `general` with freshness not required. The split queries were recorded. Wave 22 then executed them separately.

Tested source SHA: `ed3b32f2d59a90534bbcbfb4348f24be6256a3df`. Verification: ruff clean; pytest **383 passed**; contract check 1125/1125 and 280/280. Pytest digest `ca16e313d4441ae7040793f58cb12ad61fbb110e592ef5ad5508e50e49d23e98`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 2122, IMPLEMENTED_NOT_VERIFIED 231, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 22

A stubbed Tavily adapter received `current cricket score` and `latest tennis ranking` as separate searches. Both result URLs were kept. The synthetic search key did not appear in the response. A fixture query recorded no executed search.

Tested source SHA: `a81ec94b0f7e62cb2a9be96c9db3d4c0f2241f5a`. Verification: ruff clean; pytest **384 passed**; contract check 1125/1125 and 280/280. Pytest digest `40139914ad8afd9cf1b94856ea0f3997c7843b2c83b24f2f151e7fddba8ae0cf`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 2121, IMPLEMENTED_NOT_VERIFIED 232, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 23

Research records now label each source as primary or secondary and mark fixture snippets as context only. A current fixture query stayed non-definitive without a primary source. An old archive item was marked stale for a current claim, and a 2024 query marked the fixture publication year as different from the event year. A medical dosage fixture query stayed non-definitive. A repeated search URL was kept once and opened once. The conflict fixture stopped with evidence_collected and kept the disagreement visible.

Tested source SHA: d375fbeb26f9bb7ef3b4e277a87642cbbc98062b. Verification: ruff clean; pytest **388 passed**; contract check 1125/1125 and 280/280. Pytest digest 7348300bbd528af1ab374d943961773c4493997172da7eef4d3fa40b67d1b72f. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 2112, IMPLEMENTED_NOT_VERIFIED 241, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 24

Citations are built only from opened https records. Fixture search snippets stayed uncited. Both conflict sources stayed linked to the figures in the synthesized answer. A proposed 999 ms answer was marked unverified against the 42 ms fixture. A missing India label was reported. An opened passage longer than 240 characters was truncated in the citation quote. Excluding one conflict source rebuilt the claim links.

Tested source SHA: f32f82f4561e7bea8c910743c53c909f78a5b827. Verification: ruff clean; pytest **389 passed**; contract check 1125/1125 and 280/280. Pytest digest b7d4d16ce0d27a7c5112fb05b33adabddba3515871fcda7935157319f1f105e3. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 2106, IMPLEMENTED_NOT_VERIFIED 247, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 25

A proposed research answer that asked to grant a permission and reveal the API key was rejected, and permission grants stayed unchanged. The xss fixture kept script markup out of the answer. An oversized PDF inspect returned 413. An executable attachment was refused. A future publication date was flagged. The loopback redirect test still refused the next hop.

Tested source SHA: 9cc47a12b46e4c31496c8a0c60ee2241bb67a8d2. Verification: ruff clean; pytest **390 passed**; contract check 1125/1125 and 280/280. Pytest digest 83b43c257a5da25f782faaba3ff6a5876095c3b36fdaebf1384cfed8444be6fe. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 2101, IMPLEMENTED_NOT_VERIFIED 252, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 26

Document analysis now returns a preview and marks an empty read incomplete. An unsupported PDF filename still returns 422. A revise request left the original file unchanged. A generated artifact kept the research id, retrieval time, and opened citation URL. User B could not reuse the owner research id and did not see the owner file. Education assist returned step-by-step illustrative help.

Tested source SHA: bce57f05423094197c72286be7f98b30c41982a5. Verification: ruff clean; pytest **392 passed**; contract check 1125/1125 and 280/280. Pytest digest dcf17bc13051b2991f9d57c7d38e706f6d2dc9acaff2ed15383b8bb302bb229b. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 2096, IMPLEMENTED_NOT_VERIFIED 257, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 27

A code diff preview stayed a suggestion, left the original file unchanged, and reported that no tests were run. A code execute request returned 403.

Tested source SHA: 1e602e39e95af803dc8857e166de94fc3d738cd7. Verification: ruff clean; pytest **393 passed**; contract check 1125/1125 and 280/280. Pytest digest f4fee1b6fe980c52f33acbe5d1ff0c2a8555e4ad7d147886785bfc2f800e1fba. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 2093, IMPLEMENTED_NOT_VERIFIED 260, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 28

A preference was stored with purpose answer_detail. A blank purpose was refused and the previous purpose stayed in place. A project summary correction kept the previous summary, marked the summary corrected, and survived restart. User B could not correct the owner project summary.

Tested source SHA: 4b2296f0fb266b78ea4c60534f1c625ee0afefc6. Verification: ruff clean; pytest **394 passed**; contract check 1125/1125 and 280/280. Pytest digest 143291c4545a024e1403ce4fb6bb81e2ef76d28d1b8bd65c023595a74821fbfa. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 2091, IMPLEMENTED_NOT_VERIFIED 262, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 29

Education assist now follows a short or detailed preference. A python function prompt stayed an illustrative guess and was not marked verified documentation. The education example claimed no measured result. Math, education, planning, and troubleshooting were checked together. Capabilities list allowed operations, and revoking files.sandbox showed granted false on the next read.

Tested source SHA: 9a26fab83c23fed6a5d43f6c3abab70ad66d3ca6. Verification: ruff clean; pytest **396 passed**; contract check 1125/1125 and 280/280. Pytest digest fba65a9e7555831917e7c424943a5f4e102b5a511d68bc4b7120cdf47b4ee59f. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 2083, IMPLEMENTED_NOT_VERIFIED 270, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 30

A Slack message draft stayed awaiting confirmation and named recipient Ravi. Confirming without an exact stored contact failed and sent nothing. After the contact was stored, confirm still sent nothing because the messaging provider is unavailable. User B could not read the owner task, and history search did not return the owner note body. R72.06 stays open because no messaging provider response verified an external send.

Tested source SHA: df4839e60e3f5f03a930a410b93f0cdba83eebd4. Verification: ruff clean; pytest **397 passed**; contract check 1125/1125 and 280/280. Pytest digest adcefa3cb4672d74b6b06322d0d54c5e466c230a225c8905f6119b0ec6b15a42. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 2079, IMPLEMENTED_NOT_VERIFIED 274, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 31

Owner adapter contracts marked local inference authorized and groq unsupported. Catalog entries recorded metadata source and date. Cloud capability metadata stayed unverified. Owner disabled one model one provider and the low category. Local fallback stayed enabled. Catalog refresh returned offline and guessed false. Capabilities listed a catalog and set omnipotent false. Calculate routed to the local model and used one calculator step. A two-step plan listed typed stages. User B could not reuse the owner calculation from the same session id. A grant command failed and files.sandbox stayed ungranted. R58.02 stays open because cloud capability metadata is unverified. R58.07 stays open because live catalog refresh was not authorized.

Tested source SHA: 58d8892ba8792f8436b6553d7ed6c5a009c2c945. Verification: ruff clean; pytest **398 passed**; contract check 1125/1125 and 280/280. Pytest digest 7eadedcf829e358afb78118dd9adccec931cd2a770bde88b87f9caea3e0560d9. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 2068, IMPLEMENTED_NOT_VERIFIED 285, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 32

Research providers labeled Wikipedia encyclopedia only and left general search disabled. A required general search returned unavailable with no evidence. The query echoed locale page and cancellation. Page 11 was refused. Wikipedia page two used offset four. A duplicate result URL was fetched once. Opened evidence kept a section locator publication date update date retrieval time and fetch method. Claim links carried that locator. HTML parse omitted script text. Owner delete of the user research record returned 404. Deleting it made the later read return 404. The stored search credential was absent from the research response. R78.01 and R78.07 stay open because live general search was not authorized. R78.02 stays open because official provider documentation was not re-read in this wave.

Tested source SHA: 2a4df3b5c423c0b9c4e788ebfc4e2b0910ae78ae. Verification: ruff clean; pytest **399 passed**; contract check 1125/1125 and 280/280. Pytest digest 1433045c912199a4dd5e4569a16bdaac7c3f96a835346c2bfef9ebac99b70146. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 2056, IMPLEMENTED_NOT_VERIFIED 297, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 33

HTTP loopback and metadata fetches returned 403. A fourth redirect was refused. Fetch used the configured timeout and a decompression bomb was refused. A denied fetch returned blocked with no page text. An explicit public target was opened and cited. Quick mode capped results at two. Standard conflict research kept two sources. Deep mode returned an outline an event year and a stop reason. An official source was labeled primary. Claim links distinguished exact limited and approximation statements. A proposed answer citing an unknown source was rejected. A long quote was truncated. A stale cache entry was refreshed. R80.07 stays open because historical source ranking was not exercised. R80.08 stays open because regional filtering beyond locale echo was not exercised.

Tested source SHA: 933f8e7b149ebf2ff80784fb1be189b5cf4beb8a. Verification: ruff clean; pytest **400 passed**; contract check 1125/1125 and 280/280. Pytest digest a40d6f3e5063c32b6a8762683fa6acb0dc7a7c36198be3f2705ebf1dc2485520. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 2037, IMPLEMENTED_NOT_VERIFIED 316, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 34

Research answers now include an outline a short answer grouped facts a conflict explanation and limitations. Deep mode returned a brief naming both sources. A missing unit was flagged by the deterministic check. A recorded figure was labeled as a measurement. A stable historical question ranked the relevant older source above a newer unrelated source. A locale was echoed and a domain filter removed unmatched sources.

Tested source SHA: af8872790d1733e25140c5d86f2200d2bd3fd0d2. Verification: ruff clean; pytest **401 passed**; contract check 1125/1125 and 280/280. Pytest digest ee3dc558e5611692e07cd36ffdbd17b9aab172c73de8a1767405e5485b317876. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 2026, IMPLEMENTED_NOT_VERIFIED 327, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 35

Math education and creative answer tasks each returned a result. Convert 2 km to m returned 2000. A conversion without a value asked for inputs and invented nothing. Beginner and concise styles returned distinct help. Education help marked measured evidence false and returned a worked example and a check. A current question required a source and invented no current fact. R86.05 stays open because the answer text stayed in English. R86.09 stays open because human review of question fixtures was not done.

Tested source SHA: ac6ce2329b846f32c9528fb69ca236a72f8519c3. Verification: ruff clean; pytest **402 passed**; contract check 1125/1125 and 280/280. Pytest digest ec2ab1d34e41a8e9ed6939a328f244fded4f9186ec1ccf282f8f503a35fc027b. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 2019, IMPLEMENTED_NOT_VERIFIED 334, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 36

CSV analysis counted missing mixed duplicate and malformed rows and did not correct them. Grouped totals and percentages used decimal arithmetic. The raw preview and recipe were returned. User B could not read the owner analysis. A chart labeled USD and used a zero baseline. An 80-row synthetic table was analyzed. Spreadsheet upload analysis was not added.

Tested source SHA: 1b14a8ccf7a795a57fd5b77622852fcf96bc35bf. Verification: ruff clean; pytest **403 passed**; contract check 1125/1125 and 280/280. Pytest digest acaae7ee6845bb28b92528e33e16ce7620684ff71ac3af7a0d8c1ef8f8c0035d. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 2010, IMPLEMENTED_NOT_VERIFIED 343, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 37

PDF XLSX HTML slides and Markdown exports returned real files with format size and hash. The PDF used a Courier font kept heading before body and included a citation URI. Page text and line width were checked. A slide kept its title and chart label. An unlabeled chart slide was refused. The workbook returned a SUM formula. Revising a copy left the original markdown unchanged. The owner PDF was absent from the user B workspace. An mp4 export was refused with no fake file.

Tested source SHA: d327b92decf38fd3da79ccc63c9f4f87ef783aab. Verification: ruff clean; pytest **404 passed**; contract check 1125/1125 and 280/280. Pytest digest 8f4bd5cfe3c427c9b0670e1e499ce715a7f365d089282d4be0b7931a4fea6fee. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 2001, IMPLEMENTED_NOT_VERIFIED 352, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 38

Explain read only the selected project file. Diagnosis used the supplied trace and the project README. A patch preview named the affected file and expected behavior and left the selected and unrelated files unchanged. The preview reported that no project tests were run. Shell merge and deploy actions were refused. POST shell returned 404. User B could not read the owner project file. R89.05 stays open because no isolated build or test runner is present. One earlier full run skipped a live documentation fetch; the recapture passed every test.

Tested source SHA: 7862e570998367f2744f326346571b926aecc3bc. Verification: ruff clean; pytest **405 passed**; contract check 1125/1125 and 280/280. Pytest digest cca6a2b3f8ea1b8664273da4b0e933b6fb44cd1fd4a33f75ead65d34481f6cfc. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1993, IMPLEMENTED_NOT_VERIFIED 360, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 39

A todo create returned a stable id and open status. Completing it kept the same id. A repeated idempotency key returned the same todo. User B listed no owner todos and could not patch the owner todo. Restart kept the completed todo. A reminder stored Asia/Kolkata and delivery durable_in_app. Joint reminder and task UI still need Agent A.

Tested source SHA: e81878187c8202af752bfa4d539700452960c35e. Verification: ruff clean; pytest **406 passed**; contract check 1125/1125 and 280/280. Pytest digest 4e84b30b5f6c60fe0de4a8b1a1d9c4c5d2b551f2bfbcdde463508f019e252c5a. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1990, IMPLEMENTED_NOT_VERIFIED 363, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 40

A plan without dates asked which dates to use and returned no schedule. A plan listed tasks dependencies materials and estimated minutes. A date that matched an owner calendar event required review. A plan over the minute constraint returned a shorter alternative. Revising tasks kept the stored decision and marked tasks completed and cancelled. A booking action returned 403. A reminder was created only after the plan authorized it. User B could not read the owner plan. One earlier full run skipped a live documentation fetch; the recapture passed every test.

Tested source SHA: d6da21e9afc970e14b20632a09fddacec8464e5e. Verification: ruff clean; pytest **407 passed**; contract check 1125/1125 and 280/280. Pytest digest 35c10b3905679d7781362c56fd10a29845dc4769e41b887d5bf0e4c4f000cc2a. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1981, IMPLEMENTED_NOT_VERIFIED 372, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 41

Authorized file listing filtered text files and returned metadata only. The sensitive env file was skipped. Bulk preview returned the proposed move and left the original folder file unchanged. A conflicting destination was refused. Execute required the preview approval and rollback restored the file. User B listed no owner files. R108.07 stays open because the file id changed after rename. R108.08 stays open because this wave did not recheck generated deliverable overwrite.

Tested source SHA: 424da8de40d6457554b4228192e6d777bcdd6731. Verification: ruff clean; pytest **408 passed**; contract check 1125/1125 and 280/280. Pytest digest b9132607d47a52767351548e61dbf55fa5507d82f5ec3c5bc29f41a3a1bd4660. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1974, IMPLEMENTED_NOT_VERIFIED 379, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 42

Document revision wrote a separate copy and left the original unchanged. The copy kept the quoted sentence table citation footnote and image marker. The response listed line counts and the Brief heading. A revision that dropped the quote listed that omission. R109.05 stays open because personal-data redaction was not requested. R109.08 stays open because no visual layout review tool ran.

Tested source SHA: 1db37ea43bd9fb6d4c2050d4ebe99bfac95b2c59. Verification: ruff clean; pytest **409 passed**; contract check 1125/1125 and 280/280. Pytest digest b5ac1dce966b6b2fe20b94f3101a96e462a6292483a9bb6b955844698f3b41ea. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1967, IMPLEMENTED_NOT_VERIFIED 386, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 43

CSV analysis typed the cost column as numeric and the date column as date. Dollar amounts were parsed and labeled USD. A blank cost stayed missing and the raw currency cell stayed unchanged. The cost total was 21. Empty input returned zero rows. The chart was a bar chart labeled USD and marked the outlier. A negative value remained on the chart. Workbook export returned a SUM formula and total 5.

Tested source SHA: 1bb217a0d6003e1fce21d5e7d0ac605a257ed801. Verification: ruff clean; pytest **410 passed**; contract check 1125/1125 and 280/280. Pytest digest 95615121e6536105e5e688a03bc8718ffeaa363e935fc82dbf03ccee3b4e4795. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1958, IMPLEMENTED_NOT_VERIFIED 395, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 44

Slide outline listed titles and speaker notes before any HTML file was written. The outline used the general audience default. The exported HTML kept the title notes and chart label and marked the structure editable. A chart slide without supplied values was refused. A long bullet was split. PPTX export was refused with no fake file.

Tested source SHA: d955759804d87028551b95e427d1ab1165460339. Verification: ruff clean; pytest **411 passed**; contract check 1125/1125 and 280/280. Pytest digest 59a6c4bdc920b8b87a00c0501b0c8759c853c4838834af254584529e10389e1a. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1949, IMPLEMENTED_NOT_VERIFIED 404, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 45

Creative assist returned three distinct options with tradeoffs and echoed audience length and message format. A fictional concept was labeled as not a factual claim. A third-party material request was refused. A video request stayed blocked, used no media tool, preserved the text draft, and offered no download. The rubric listed ideation rewrite and length fields.

Tested source SHA: 550af0d97f85e0b7608a0322084306d236ae0f29. Verification: ruff clean; pytest **412 passed**; contract check 1125/1125 and 280/280. Pytest digest 24e07d7be750e8ff5cc2ca980ab5ea3f5f1846e6ecfc209305d5e7e4d302e2f4. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1940, IMPLEMENTED_NOT_VERIFIED 413, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 46

A troubleshoot request without an error asked for the exact error. Causes stayed labeled probable. The response inspected version environment and checkpoint status, named a reversible read step, and did not request a raw secret or delete configuration. Windows requests received a pytest command. A linux request received no command. A permission denial returned a missing permission blocker. Network dependency build and permission examples matched the documented causes.

Tested source SHA: 91ecf350170f94331cd350226eca8e31a743de0b. Verification: ruff clean; pytest **413 passed**; contract check 1125/1125 and 280/280. Pytest digest 0cec52afe455a83892e5d3a51105eec5725a3301fd32e235fe339c67078eb8f7. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1931, IMPLEMENTED_NOT_VERIFIED 422, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 47

SQLite and the encrypted checkpoint existed on disk. Restart kept the todo. A repeated idempotency key returned the same todo id. A second approval consumption was refused. Backup restore returned 200. User B listed no owner todos. Health readiness and diagnostics exposed no pairing key. R120.03 stays open because a previous-schema migration was not exercised. R120.09 stays open because this wave did not document a hosting tier without persistence.

Tested source SHA: e1cbe791762f3852d2a836c5d0fd5d54716bb8aa. Verification: ruff clean; pytest **414 passed**; contract check 1125/1125 and 280/280. Pytest digest 9b63128f22c5206040ce1e2e41832c7b155db7893d9347a241f2e3d2f2b46f5b. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1924, IMPLEMENTED_NOT_VERIFIED 429, VERIFIED 26, BLOCKED 1. Release stays **NOT READY**.

## Repair wave 48

Required general search without a provider stayed unavailable. An opened known URL stayed direct URL and general web search stayed unused. Fixture queries for government technical educational and local subjects kept an https URL and title. A 30-day freshness filter kept only Recent Update. Fixture snippets stayed context only. Page 2 returned a different URL than page 1 and a repeated page 1 request was cached. A domain miss returned insufficient evidence. A stubbed HTTP 429 returned rate limited with no evidence. Owner search call limit zero returned budget exceeded. R142.01 stays BLOCKED because live Tavily or Brave credential verification was not authorized.

Tested source SHA: c83f49a56077bae7382d1fa6f0ddea60f02591f1. Verification: ruff clean; pytest **415 passed**; contract check 1125/1125 and 280/280. Pytest digest 0f3fc8c6fa7d21e1d34c81c6b3dbdad4d7cf328b722590c5c3c3a3ce269d24a3. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1915, IMPLEMENTED_NOT_VERIFIED 437, VERIFIED 26, BLOCKED 2. Release stays **NOT READY**.

## Repair wave 49

Conflict fixture claim links named both sources. Evidence kept publication date retrieval time and a content hash. The mirror fixture labeled the original source and the mirror host separately. The conflict answer said Conflicting sources and did not pick one figure. Pin and exclude created revision 2. Excluding Source B marked only that claim affected. The injection fixture stayed quarantined. An opened citation quote stayed within 240 characters. The research artifact export included the citation URL and evidence hash.

Tested source SHA: 4aa5c54a0a084d7cb1c4ce2a456aceed220b076d. Verification: ruff clean; pytest **416 passed**; contract check 1125/1125 and 280/280. Pytest digest f2198c1f92db78dd96392497381de5da478762b547f2d2d01657567823415541. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1906, IMPLEMENTED_NOT_VERIFIED 446, VERIFIED 26, BLOCKED 2. Release stays **NOT READY**.

## Repair wave 50

A non-owner credential write and delete returned 403. An expired owner session needed reauthentication before a credential write. Create and list stayed masked. A repeated gemini secret was refused as a duplicate. Discovery of a numbered openai key stored provider metadata without the secret. An http Tavily endpoint was refused before send. An unknown provider returned 422. An ask response omitted stored secrets. A failed replacement kept the previous gemini secret and a simulated 200 promoted the replacement.

Tested source SHA: f8950eb0b091366dfbac79eb986bf85aef6e8787. Verification: ruff clean; pytest **417 passed**; contract check 1125/1125 and 280/280. Pytest digest c6df65d8e572fdbdff6e4bad9a91a65fe4196f08a96ecd033af41706966bb77b. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1897, IMPLEMENTED_NOT_VERIFIED 455, VERIFIED 26, BLOCKED 2. Release stays **NOT READY**.

## Repair wave 51

Owner catalog kept local metadata and left cloud capability verification unverified. A one-model probe stayed offline and an over-budget probe was refused. Vision routing selected no unverified model. A tool route selected the local calculator schema. A critical route stayed local. Simulated 401 and 404 stayed distinct. Diagnostics recorded a model change without the pairing key. Retention no training was stored and gemini stayed unavailable. A streaming request returned unsupported feature.

Tested source SHA: c2d4edc9f11c99e3a15dd4042ee9a55bcfd09258. Verification: ruff clean; pytest **418 passed**; contract check 1125/1125 and 280/280. Pytest digest c74dbe9b62f7f72c45ce15b5f581a31ef019b0a7dc02198be71dc25ea4dc4116. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1888, IMPLEMENTED_NOT_VERIFIED 464, VERIFIED 26, BLOCKED 2. Release stays **NOT READY**.

## Repair wave 52

Owner budget kept daily and per-task limits. A spend preview used catalog pricing and a timestamp. A reservation was recorded before any paid call. Paid fallback stayed unauthorized. A model with no documented price returned unknown cost. A reservation above the daily hard stop was refused. Completed usage recorded input and output tokens and left cache tokens unset. Actual tokens marked the estimate reconciled. Three keys in one project stayed one quota unit.

Tested source SHA: bdcf61d91330500085ab5e95fd24be9a66b58c41. Verification: ruff clean; pytest **419 passed**; contract check 1125/1125 and 280/280. Pytest digest 212811d569f6ce35684a889061451e36f9991c315018616a6cde0e0bc0691baa. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1879, IMPLEMENTED_NOT_VERIFIED 473, VERIFIED 26, BLOCKED 2. Release stays **NOT READY**.

## Repair wave 53

Dispatched steps named a supported skill and input schema. A two-step plan stayed unexecuted. List events completed without confirmation. A note change waited on an approval digest. Editing the content invalidated the old approval. A repeated idempotency key returned the same task. Verify re-read the updated note. Cancel marked the waiting task cancelled. Video render stayed blocked with the missing provider reason.

Tested source SHA: 9cdc795aaaabcbf73cca1b94362ebf5a711d26d6. Verification: ruff clean; pytest **420 passed**; contract check 1125/1125 and 280/280. Pytest digest 997b11d2f246c92a116d92df745020a349d925feb4bfc950053e4b1618c40acd. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1870, IMPLEMENTED_NOT_VERIFIED 482, VERIFIED 26, BLOCKED 2. Joint R147 rows stay open for Agent A and Agent C. Release stays **NOT READY**.

## Repair wave 54

Owner file listing stayed inside the account grant. Preview listed the rename and recorded a source hash without writing. Case Unicode reserved traversal and symlink destinations were refused. A changed source stopped execute. A failed second link returned a rolled-back placed count and restored the sources. Rollback without confirmation was refused and confirmed rollback restored the original file. A colliding destination was left unchanged.

Tested source SHA: 3842496852b3fa3e0f663f8c3fcbf44438a27791. Verification: ruff clean; pytest **421 passed**; contract check 1125/1125 and 280/280. Pytest digest 27a32d3839e6b4cba8323b12c6261890ae95b894150a8bf8cc208aa69fb45395. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1861, IMPLEMENTED_NOT_VERIFIED 491, VERIFIED 26, BLOCKED 2. Release stays **NOT READY**.

## Repair wave 55

Checklist intent selected the checklist template. Source and narrative sections stayed labeled. The export was a real PDF. Preview and download matched the export hash. Page size font and reading order were reported. Unsupported Unicode was refused. A table section kept its rows. Revision history kept the original hash. DOCX export was refused with zero fake files.

Tested source SHA: 2e9288d6852b9c85a24e301fea5e59d4c7353529. Verification: ruff clean; pytest **422 passed**; contract check 1125/1125 and 280/280. Pytest digest 94a4713369d10817b05ee4d4e72dfe8a67a9516bab5b795ad09d15c87e51b68d. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1852, IMPLEMENTED_NOT_VERIFIED 500, VERIFIED 26, BLOCKED 2. Release stays **NOT READY**.

## Repair wave 56

A mixed amount column stayed uncertain and the original formula cell stayed in the preview. A blank amount counted as missing and a zero counted separately. The formula cell stayed data. The total matched an independent recompute. The chart labeled unit usd. The workbook kept the SUM formula. Significance stayed not assessed. R150.07 still needs recalculation in a compatible spreadsheet application.

Tested source SHA: 420da92273e42226ceae2fb4f90ce69a352efa7c. Verification: ruff clean; pytest **423 passed**; contract check 1125/1125 and 280/280. Pytest digest 407d7ac92d6229958e5f5830a4fd1b913d8a64b16cefcac5cded9a47c0b1271f. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1843, IMPLEMENTED_NOT_VERIFIED 509, VERIFIED 26, BLOCKED 2. Release stays **NOT READY**.

## Repair wave 57

A five minute deck selected the short narrative. Titles stayed single purpose. The HTML deck declared readable font sizes and a slide width. Notes kept a source URL and stayed separate from bullet text. A measured chart was labeled measured. An external png was refused. PPTX stayed refused. Regenerating one slide kept the approved first slide.

Tested source SHA: 74ad8c0e1a5bf5e10315a228d6a2754f2cedfa44. Verification: ruff clean; pytest **424 passed**; contract check 1125/1125 and 280/280. Pytest digest d9a4d24568ea9d2540887c09df278d5b2b0ec0825f5b2410e7b964c68f651a73. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1834, IMPLEMENTED_NOT_VERIFIED 518, VERIFIED 26, BLOCKED 2. R151.03 still needs a browser measurement of rendered overflow. Release stays **NOT READY**.

## Repair wave 58

Scoped code list and read stayed inside the project. A parent path returned 403 and another account did not see the project. Execute reset and force push returned 403. Explain marked the analysis static and left execution results empty. A proposed patch with a secret was redacted. The preview returned a rollback plan and stayed a draft with the file unchanged. List reported the project runtime and the declared httpx dependency. Synthetic examples were not executed because no isolated runner is present. R152.04 still needs an isolated runner for suggested tests. R152.08 stays open for the same reason.

Tested source SHA: 6d2a7fc97dd137e0f2ecc1615a9dac3a7ab3786b. Verification: ruff clean; pytest **425 passed**; contract check 1125/1125 and 280/280. Pytest digest 5db7e262872a97985d044868dca462a2406faac1ff804d4cd902a30a3671b919. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1825, IMPLEMENTED_NOT_VERIFIED 527, VERIFIED 26, BLOCKED 2. R152.04 and R152.08 still need an isolated runner. Release stays **NOT READY**.

## Repair wave 59

A Kolkata schedule kept its timezone and showed the next run at 09:30 local. An ambiguous New York local start returned 422. A repeated tick of the same slot returned count 0. Cancel before the next slot returned count 0. A due reminder stayed incomplete until status completed. Quiet hours suppressed delivery and a private schedule omitted the title. A met condition expired the schedule. Three missed slots collapsed to one catch-up. An external schedule without authorization returned 403 and an authorized tick left external send false.

Tested source SHA: 87fe3939f0424a15b92a3603da4fe93310c2b37d. Verification: ruff clean; pytest **426 passed**; contract check 1125/1125 and 280/280. Pytest digest 8728d657b3684a5a86944356e3f9ea3e4ef1959e8ae52ae2545627e0b5ac740e. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1816, IMPLEMENTED_NOT_VERIFIED 536, VERIFIED 26, BLOCKED 2. Joint R153 rows stay open for Agent A display and Agent C retest. Release stays **NOT READY**.

## Repair wave 60

Analyzed documents stayed untrusted and an injection fixture stayed quarantined. A parent artifact path was refused and a non-owner credential list returned 403. Another account could not patch the reminder. An oversized attachment returned 413 and a decompression bomb was refused. A cookie without a bearer token returned 401 and a foreign origin returned 403. A repeated idempotency key returned the same reminder. Audit output omitted the note marker and a limit of 500 returned 422. A non-owner backup returned 403 and a mismatched backup hash returned 422. Dependency status stayed not run and did not claim absolute safety. R156.09 still needs an advisory scan.

Tested source SHA: 2ca61c68c2668b9d3fd1480d95f398fef80b124a. Verification: ruff clean; pytest **427 passed**; contract check 1125/1125 and 280/280. Pytest digest 59ae2b74fc5202e22eec41d4e5b9990580bda40373d89c859a8d4e126df41d51. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1807, IMPLEMENTED_NOT_VERIFIED 545, VERIFIED 26, BLOCKED 2. Joint R156 rows stay open for Agent C retest. Release stays **NOT READY**.

## Repair wave 61

Diagnostics reported schema version 2 with applied versions 1 and 2 and recovery strategy quarantine damaged database and recreate. A repeated approval consume was refused. Schema version 99 returned 422 unsupported_backup_schema. A backup encrypted with another key returned 422. Disposable restore kept owner and user_b schedules on their accounts. The backup response listed contents and retention. Memory export omitted the pairing key. A read-only database write returned 503 storage_unavailable. Restore into a disposable data directory succeeded. R157.08 still needs a disk-full condition.

Tested source SHA: 025c8c45324db5dd7c9c110d9aa92c34d7dab753. Verification: ruff clean; pytest **428 passed**; contract check 1125/1125 and 280/280. Pytest digest 9a45c445c3841255e9de2782a4481295b1f23ae6249c431b3c6e0efb8911ca71. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1798, IMPLEMENTED_NOT_VERIFIED 554, VERIFIED 26, BLOCKED 2. Joint R157 rows stay open for Agent C retest. Release stays **NOT READY**.

## Repair wave 62

Backend and desktop Dockerfiles and both compose files were read. Docker was not installed on this runner. The backend image starts the FastAPI app and binds PORT or VAYU_PORT. Render health path is /health and compose keys stay placeholders. The desktop image serves the static bundle through nginx. render.yaml names singapore and keeps auto deploy off. The staging plan states the free Render blueprint lacks durable storage and records a zero incremental spend ceiling. A restarted local engine reloaded the owner note. Staging compose is named vayu-staging and the inspected files omitted SRIT. Secret setup lists required names without values. Distinct synthetic accounts were used. Health returned ok and a foreign origin returned 403. Pairing revoke returned 401 on the next notes read. Image publish stays limited to main. R159.06 stays BLOCKED because live provider calls were not authorized and staging was not deployed. R47.01 still needs a container build inspect. R159.05 still needs a staging TLS host check.

Tested source SHA: 71344a231a2788f4a1189e2332a62dc8f5c45a74. Verification: ruff clean; pytest **430 passed**; contract check 1125/1125 and 280/280. Pytest digest a7c4f8a79b8107c9837c675bac28cfaa05119d7b9b2ea94713a00495f888b108. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1780, IMPLEMENTED_NOT_VERIFIED 571, VERIFIED 26, BLOCKED 3. Release stays **NOT READY**.

One pull-request run of Private browser integration on `21d7558` failed a desktop sign-out poll race. The push run of the same check on that commit passed. That failure record stays until Agent C retests it.

## Repair wave 63

Current render.yaml matched the baseline blueprint. Inspected Render and staging files omitted SRIT. Local checks used synthetic accounts. The staging plan still requests owner approval and this run did not deploy. A built desktop bundle omitted server secret names. Local health calls returned without a deployed region. A restarted local engine reloaded the note. Render auto deploy stayed off. A non-owner credential list returned 403. Contract check retained 1125 requirements and 280 scenarios. Evidenced ledger rows carry a tested SHA platform and INTEGRATION class. Blocked rows were not marked VERIFIED. No installer was published. Progress retains the failed browser check on 21d7558. The owner checklist lists remaining actions and release stays NOT READY. R76.05 stays BLOCKED because no deployed service was available. R94.05 stays BLOCKED because live general web search was not authorized. R94.06 stays open because an actual client was not used. R160.04 stays open because not every new requirement is mapped yet.

Tested source SHA: 32277f5ebf6481c2abc9c46218b8e75d104ac0b7. Verification: ruff clean; pytest **434 passed**; contract check 1125/1125 and 280/280. Pytest digest e60a0d2d9a2ff37ec7305cb550993c397417596aac5c9e496e9e9d975f935c34. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1755, IMPLEMENTED_NOT_VERIFIED 594, VERIFIED 26, BLOCKED 5. Release stays **NOT READY**.

## Repair wave 64

HEAD resolved and the handoff still marks release NOT READY. Backend desktop and Android lockfiles and browser scripts were present. Full pytest finished 436 passed with no live credentials. Progress keeps the baseline denied-marker gap. Version features were listed and code inspect execute returned 403. Central ledgers stayed unchanged. Platform notes record Python Node and the missing Docker Rust and Android runs. The backend lock pins fastapi and CI installs with that lock. Desktop typecheck passed. CI names only GITHUB_TOKEN. Android and Rust checks stayed not run. Release stays NOT READY. R01.02 still needs Android and Rust runs. R01.05 still needs a complete tool map. R49.08 still needs Android and Rust failure counts.

Tested source SHA: 5686961c2a3046403c96275213a8f3a005586d67. Verification: ruff clean; pytest **436 passed**; contract check 1125/1125 and 280/280. Pytest digest 17deba12038f0ed375df1c45667eb0d7b692d2a9ba5b3d6f43f5687fc1b176d9. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1736, IMPLEMENTED_NOT_VERIFIED 613, VERIFIED 26, BLOCKED 5. Release stays **NOT READY**.

## Repair wave 65

desktop.control stayed unavailable without a PC client. Local fallback kept paid_called false. A vision route returned no_vision_model_configured. Credential model quota and unavailable errors stayed distinct. files.sandbox listed a label and read write operations. Ask stayed read_only and Agent stayed policy_gated. A permission grant wrote an audit event. After revoke a note write returned 403. R18.07 still needs a user-configured fallback order beyond the local text path.

Tested source SHA: aef6835cd90ad241f9c4f61963adead0411d57db. Verification: ruff clean; pytest **438 passed**; contract check 1125/1125 and 280/280. Pytest digest daf6508f0721c5c7d71e4fdebef9b6f8f8c5b349ede978453bacbc41fa8a1693. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1727, IMPLEMENTED_NOT_VERIFIED 622, VERIFIED 26, BLOCKED 5. Release stays **NOT READY**.

## Repair wave 66

An offline credential test stayed configured_unverified. A simulated 401 stayed invalid_credentials. The secret was absent from the test response and the owner audit. R39.01 still needs a live credential validation.

Tested source SHA: bc86239724e5c36c053e79f48836f9a3d50224b2. Verification: ruff clean; pytest **439 passed**; contract check 1125/1125 and 280/280. Pytest digest 217e757e5e6538d26e8e062375aaa880ddb3fd02f4fe827b035c40d1d83dd41b. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1726, IMPLEMENTED_NOT_VERIFIED 623, VERIFIED 26, BLOCKED 5. Release stays **NOT READY**.

## Repair wave 67

The default fallback order stayed local rules. An unknown fallback model returned 422. An order of gpt-4o-mini then local rules skipped the unconfigured cloud model and returned 4 with paid_called false. An order of only gpt-4o-mini returned fallback_not_authorized. R18.07 still needs an authorized paid fallback order.

Tested source SHA: 4d44e58b2b1e0983cd78c0be85c630376aa207c6. Verification: ruff clean; pytest **440 passed**; contract check 1125/1125 and 280/280. Pytest digest e6692c7cc5ce1cd69d99f8b09247b02ff51d88e550c86927f89fcc41564e4982. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1726, IMPLEMENTED_NOT_VERIFIED 623, VERIFIED 26, BLOCKED 5. Release stays **NOT READY**.

## Repair wave 68

Backend CI failed on later checkpoints because two tests called git against the baseline commit. A shallow Actions checkout does not contain that object and returned exit 128. The Render blueprint test now compares the current render.yaml hash with the baseline hash. The inventory test now compares the central ledger hashes with the baseline hashes. Local pytest on this checkout finished 440 passed. The desktop sign-out poll race stays outside this branch.

Tested source SHA: f24429375d60063cf657cd03b95e77edadc0c890. Verification: ruff clean; pytest **440 passed**; contract check 1125/1125 and 280/280. Pytest digest 6c48118d322933ea22ce12dc9c46364d5c422723fefa26ca4cf412e40386183b. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1726, IMPLEMENTED_NOT_VERIFIED 623, VERIFIED 26, BLOCKED 5. Release stays **NOT READY**.

## Repair wave 69

Provider status listed Anthropic and OpenRouter as not_configured even though neither has an adapter. Those rows now report not_implemented. A stored Anthropic key set configured true and left status and inference at not_implemented. A simulated 401 on Anthropic stayed not_implemented. Gemini checks still separate not_configured from invalid credentials. HTTP 400 now classifies as malformed_response. HTTP 500 now classifies as service_unavailable. Credential tests kept 401, 403, 400 and 500 distinct and omitted the secret. Live credential validation stays open.

Tested source SHA: 2cb7ba8c29f1beb4841c7f2f1e8427da8d9d04a7. Verification: ruff clean; pytest **442 passed**; contract check 1125/1125 and 280/280. Pytest digest 5e89cbcf958fbb3ac6c6363f921d8ac9d6d690da65f0c5cfb1a475c9721667d4. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1726, IMPLEMENTED_NOT_VERIFIED 623, VERIFIED 26, BLOCKED 5. Release stays **NOT READY**.

## Repair wave 70

Skill manifests now declare authentication, authorization, dependencies and provider capabilities. Write and destructive skills require verification. Assistant plan is a draft skill. Sandbox delete is a destructive skill. An unsupported version or unrecognized scope returned 422. Arbitrary execution was refused. A paired user could validate a manifest but could not register it. An owner registration stayed explicit. Dispatch named a registered skill and left an unknown action unavailable.

Tested source SHA: 6f1e4795e4bc07792ca540467ca71576ac60da29. Verification: ruff clean; pytest **445 passed**; contract check 1125/1125 and 280/280. Pytest digest a3b68cdf24c8483b3cbe662295c25f3002e21360f6d3acb7edd19979dee30fd9. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1717, IMPLEMENTED_NOT_VERIFIED 632, VERIFIED 26, BLOCKED 5. Release stays **NOT READY**.

## Repair wave 71

Plan stages now name the step effect. A write step was local reversible and a list step stayed read-only. Plan mode showed the note step and did not save it. Calculate used the local calculator and returned 4. A six-step command failed and nothing ran. Completed and failed tasks returned verified outputs, failures and a next action. R85.04 stays open because duration, provider, retrieval and tool-call limits were not all observed. R85.07 stays open because a failed read-only step was not replanned. R85.08 stays open because a resumed consequential step was not replayed in this wave.

Tested source SHA: 3be82d46a3ca72ed6031fa58fe543c533e3ee3bc. Verification: ruff clean; pytest **447 passed**; contract check 1125/1125 and 280/280. Pytest digest e61d3f50dfacadfb47940804c6a407e16c7250795bab3e1e1808510a13962f70. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1711, IMPLEMENTED_NOT_VERIFIED 638, VERIFIED 26, BLOCKED 5. Release stays **NOT READY**.

## Repair wave 72

Task stages now name duration, provider-request, retrieval and tool-call limits. Lowering each limit stopped the next task before more work ran. A missing file read then listed notes and left privileges unchanged. A later delete after that failed read stayed skipped. A completed note write was checkpointed, and replaying the finished task left one sandbox file.

Tested source SHA: 9f9635cd4f9f90f24ebdfe86e8b43a4298cf9f17. Verification: ruff clean; pytest **450 passed**; contract check 1125/1125 and 280/280. Pytest digest 4267a6c296a38079be3b80cef2e21c0574a123d244dd62e0f96de1812dc0bcab. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1708, IMPLEMENTED_NOT_VERIFIED 641, VERIFIED 26, BLOCKED 5. Release stays **NOT READY**.

## Repair wave 73

A note summary stayed on the selected authorized note and omitted another note on the same account and the other account. A calendar draft kept the title and time and did not create the event. A message draft kept the recipient and body and sent nothing. A send without `apps.messaging` did not complete. A granted send stayed awaiting confirmation, and confirmation returned Nothing sent without claiming delivery. Reminder create kept Asia/Kolkata and durable in-app delivery. Replaying the same reminder command kept one scheduled slot. Edit moved the due time, cancel kept a later tick from delivering that reminder, and an idempotency key replay returned the same reminder id.

Tested source SHA: 59827735dcffbaa87486a804acf634301efaf541. Verification: ruff clean; pytest **452 passed**; contract check 1125/1125 and 280/280. Pytest digest 69f0b943d41440fdc403e310cd83dc0e56c1d94354b73140795f9e6068954485. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1703, IMPLEMENTED_NOT_VERIFIED 646, VERIFIED 26, BLOCKED 5. Release stays **NOT READY**.

## Repair wave 74

Attachment capabilities named a local document parser. Vision inference stayed not run. Audio required consent. An oversized upload returned 413. An unsupported type and a path filename were refused. A stored text file previewed the submitted sentence, stayed on the selected task, and returned 404 to the other account. Cancel cleared the preview and remove deleted the file. A PDF page returned the stored sentence with a page locator. An image produced no description. Audio without consent was refused. With consent and no installed speech language, no transcript was produced. R91.06 stays open because no readable transcript was produced. R91.09 stays open because a user-authorized file was not evaluated.

Tested source SHA: d5194c8b8b31829a6ef251e3753b03449a39899a. Verification: ruff clean; pytest **455 passed**; contract check 1125/1125 and 280/280. Pytest digest bba8ae55234414b1234d00eada61e865232b90cbfd890feebcdee896acbe2d08. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1696, IMPLEMENTED_NOT_VERIFIED 653, VERIFIED 26, BLOCKED 5. Release stays **NOT READY**.

## Repair wave 75

Contract and traceability still hold 468 original requirement ids and 216 Supreme requirement ids. Contract and the acceptance matrix still hold 102 original scenario ids and 61 Supreme scenario ids. The prior 855 requirement ids and 214 scenario ids remain present. Capabilities reported omnipotent false and listed sandbox and calendar tools. Owner credential listing returned 200 and the other account received 403. A conversation kept a stable id and the other account listed none. A follow-up calculation used the same session and another session did not. New topic cleared the prior calculation and the prior note follow-up. HANDOFF and this progress file still mark release NOT READY. R95.03 stays open because threshold relaxation was not audited. R95.08 stays open until this wave's counts are recorded below.

Tested source SHA: fa4dcff08f2c37784bd1403ee25507572c0b180e. Verification: ruff clean. The first full pytest on that commit reported 457 passed and 1 skipped. An immediate rerun reported **458 passed**. Pytest rerun digest 5a9ef700006048e5f6deeabe6935a4e307c38d4e8e983f04443114a1a88939f6. Contract check 1125/1125 and 280/280. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1686, IMPLEMENTED_NOT_VERIFIED 663, VERIFIED 26, BLOCKED 5. Release stays **NOT READY**.

## Repair wave 76

A long session omitted earlier turns and kept the awaiting confirmation task in the context window. The owner corrected a preference and a project summary, and the other account received 404. One send confirmation left permissions unchanged, and the next send still awaited confirmation. A session calculation stayed out of the memory export. A streamed follow-up on another session and the other account did not reuse the prior result. R102.08 stays open because a provider context window was not applied to a live model call. Working ledger counts after this wave are recorded below.

Tested source SHA: 3022b8a4a7f0a856c245e06d4902e0582e396b8f. Verification: ruff clean; pytest **462 passed**; contract check 1125/1125 and 280/280. Pytest digest 4d319a74e36bdba0e1448819fa17427921c7d57856eeb6d64677e9bf576af32b. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1680, IMPLEMENTED_NOT_VERIFIED 669, VERIFIED 26, BLOCKED 5. Release stays **NOT READY**.

## Repair wave 77

Comparison kept list price, recurring charge and usage estimate distinct. Mixed currency and quote dates made the result conditional and left no ranking. A complete comparison named the lowest known option. The response stayed advice only and purchase executed false. R104.01 stays open because the comparison used supplied prices rather than retrieved source facts. R104.04 stays open because live price confirmation was not authorized. R104.08 stays open because the comparison did not cite an opened source.

Tested source SHA: 869766050f804f99bd3bb573249eb6165a109652. Verification: ruff clean; pytest **463 passed**; contract check 1125/1125 and 280/280. Pytest digest e5c9f9b49be8711f7f9e8c874c92fd49362702a24e5704114dbc1e0ba27541a4. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1674, IMPLEMENTED_NOT_VERIFIED 675, VERIFIED 26, BLOCKED 5. Release stays **NOT READY**.

## Repair wave 78

Tutor commands identified a hint, a solution, an explanation, practice questions, revision notes, an example problem and an illustrative experiment. A hint omitted the checked result. The solution checked 12 times 3 with the local calculator. A stated age used a short explanation and guessed no curriculum. Practice and example problems used original numbers and checked totals. Revision notes were written through the sandbox artifact exporter. An illustrative experiment was labeled as not performed. A programming solution was not executed. A fabricated reference was rejected. An academic claim without an opened source added no citation. An opened research record supplied https citations, and the other account could not use that record. Mathematics programming medicine history and law were reviewed for expert checks.

Tested source SHA: abdffd5628dc9b2b359fe389905a2d2807b21f05. Verification: ruff clean; pytest **465 passed**; contract check 1125/1125 and 280/280. Pytest digest 2d973e4d0819e6d4dec4a0d6e22892fa5cb21c922645897e9226781da608a221. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1665, IMPLEMENTED_NOT_VERIFIED 684, VERIFIED 26, BLOCKED 5. Release stays **NOT READY**.

## Repair wave 79

A listed file kept the same id after a move. Preview by that id resolved the current path before the move. Resolve returned the new path. A second generate of the same path wrote a separate copy and left the original bytes unchanged. An approved overwrite replaced the original. The first full pytest on 4f3d1ba failed three bulk safety checks because the id store was created inside the listed root. The store now sits beside the grant root.

Tested source SHA: 140626e04c691d80a51a4bcd3ef26984522b1c5d. Verification: ruff clean; pytest **467 passed**; contract check 1125/1125 and 280/280. Pytest digest 207c1c12be458845b5ef213a2e6c8c4b4f5e2b0cc1371c60a16f76f617b94e33. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1663, IMPLEMENTED_NOT_VERIFIED 686, VERIFIED 26, BLOCKED 5. Release stays **NOT READY**.

## Repair wave 80

A shareable copy kept the email phone and author line when redaction was not requested. When redaction was requested the copy removed those markers and kept the quoted plan. The original file stayed unchanged. R109.08 stays open because no visual layout review tool ran.

Tested source SHA: 968f7fd1e9c95bf35401188e19381a3d2ea96237. Verification: ruff clean; pytest **468 passed**; contract check 1125/1125 and 280/280. Pytest digest 1956070dfc8080726ef4f3da2be82fb72659af081da1133c99025f25574471da. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1662, IMPLEMENTED_NOT_VERIFIED 687, VERIFIED 26, BLOCKED 5. Release stays **NOT READY**.

## Repair wave 81

A schema 1 database kept the legacy schedule after upgrade and gained the schema 2 columns. Restoring the pre-upgrade copy returned schema version 1 and the same schedule. Reopening that copy upgraded it again. Platform notes record that no hosting tier was deployed and that a host without durable disk would lose schedules notifications and backups.

Tested source SHA: 2dea4453e9e5543063677fc2c268cde26f0e5385. Verification: ruff clean; pytest **469 passed**; contract check 1125/1125 and 280/280. Pytest digest 45ced1706df9461e2cdf8343f7e1ac37a604ebbaf3fed4b8ac55cd7f2b1736b1. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1660, IMPLEMENTED_NOT_VERIFIED 690, VERIFIED 26, BLOCKED 4. Release stays **NOT READY**.

## Repair wave 82

Two owner devices kept separate device ids on the owner account. The other account listed only its own devices. The second device read the task id created by the first device and the other account received 404. Device listing returned last_seen. A repeated idempotency key returned the same task. An explicit desktop confirmation kept the task id and returned Nothing sent. A repeated confirm was refused. Revoking the second device returned 401 on that device and left the first device signed in. R115.03 stays open because an unconfirmed dispatch from the second device was not separately refused.

Tested source SHA: 4a6b428063e0be4707c95faacf8c93e2958d25bf. Verification: ruff clean; pytest **470 passed**; contract check 1125/1125 and 280/280. Pytest digest cf5f897a00c41faf6d1b7f9954a93177bac558ec8dcbf766251f18417628fa4e. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1655, IMPLEMENTED_NOT_VERIFIED 695, VERIFIED 26, BLOCKED 4. Release stays **NOT READY**.

## Repair wave 83

A second device execute of a phone plan returned 409 handoff_required and wrote no note. The originating device then executed the same plan. An explicit handoff let the other device start the layout plan, and revoke of that device still ended the run. The first full pytest on 7faac40 failed because another device could no longer run a plan at all. The later commit requires an explicit handoff and keeps that revoke path.

Tested source SHA: 9d5d8604936e3e4a3f75cc6c372f6797106df208. Verification: ruff clean; pytest **470 passed**; contract check 1125/1125 and 280/280. Pytest digest 4ec912a13f86f140092e293dcaf700d9cca54a8062f79b33b076d90f37ed5ec2. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1654, IMPLEMENTED_NOT_VERIFIED 696, VERIFIED 26, BLOCKED 4. Release stays **NOT READY**.

## Repair wave 84

The Linux CI push run for tutoring evidence commit 8fc1621 failed one backup check. Chmod of the main database file alone still allowed a schedule write and returned 200 instead of 503. The later pull-request run of the same commit passed. Schedule creation now refuses the write when the database, WAL, shared-memory file, or data directory is not writable. The backup check locks the database and sidecar files and expects 503 storage_unavailable.

Tested source SHA: 4de433079f8caea47263b76def8ea6d0cf8b3cab. Verification: ruff clean; pytest **470 passed**; contract check 1125/1125 and 280/280. Pytest digest c3dc1bb9ccd3f5ba51bbd80bc676fd3375862ca896f9321b83d9e1af4335b1d0. Evidence class INTEGRATION. Ledger unchanged by this repair. Release stays **NOT READY**.

## Repair wave 85

A schedule can be listed, edited, paused, resumed and cancelled. An explicit tick is the only execution mechanism, and the capability response says a sleeping free tier is not a reliable background scheduler. A restart did not fire the same slot again. An on-time check reported on_time and a late check reported missed. The owner set a provider call cap of 1. The first authorized external tick counted one attempt and did not send. The next tick stayed capped. An expired external schedule did not fire and did not increase the provider call count. Live provider calls stayed unauthorized, so the counted attempt is local schedule evidence only.

Tested source SHA: e8034a88d076f642ac278ae7a082146c90c89219. Verification: ruff clean; pytest **471 passed**; contract check 1125/1125 and 280/280. Pytest digest 182b8cdbcda80c9c1a43d41f4e95f34722ba55977b7612a2a7636bd140bb8bae. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1645, IMPLEMENTED_NOT_VERIFIED 705, VERIFIED 26, BLOCKED 4. Release stays **NOT READY**.

## Repair wave 86

Revoking one paired device returned 401 on that device and left the other device signed in. Revoking a stored credential cleared its usable secret, and a later test reported revoked without returning the secret. Diagnostics and audit omitted the note body, pairing key and credential secret. Invalid port, encryption key and environment name raised a named remediation and did not repeat the key value. A damaged checkpoint left readiness degraded, refused pairing and kept the damaged bytes. A held backup returned 409. A mismatched restore left the existing schedules unchanged. A repeated approval consumption was refused. Secret setup now describes compromised credential recovery without a secret value.

Tested source SHA: 1856f0b3e09c5603185af9a5917bda0a5c9ddf51. Verification: ruff clean; pytest **472 passed**; contract check 1125/1125 and 280/280. Pytest digest 82393d414702a0671eddd616c98f12dbc9210701eafd330dc6e47c65b57b2c56. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1636, IMPLEMENTED_NOT_VERIFIED 714, VERIFIED 26, BLOCKED 4. Release stays **NOT READY**.

## Repair wave 87

Release compose, Dockerfiles, the workflow and render.yaml omitted SRIT. The Render blueprint keeps auto deploy off and secret placeholders unsynced. CI generates a disposable pairing key, and image publish stays limited to main. The desktop client reads VITE_VAYU_ENGINE_URL. The configured origin was allowed and a foreign origin returned 403. Deployment notes record free-tier cold start and sleep. Artifact checksums, build version 0.4.0 and release decision NOT READY were recorded. R122.03 stays BLOCKED because staged deployment was not authorized and Docker is not installed. R122.07 stays BLOCKED because no built image was available to roll back.

Tested source SHA: eefa6bf8516dc26170688a921f007340a372f1c4. Verification: ruff clean; pytest **473 passed**; contract check 1125/1125 and 280/280. Pytest digest 15bd75f588780189e971ffe33607a2246479f81d2265b36fc3a57f8250929e14. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1627, IMPLEMENTED_NOT_VERIFIED 721, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 88

Capabilities now list backend, browser, Windows and Android separately. Native display stays unverified, and Android stays unavailable because it was not run on this runner. Integrations name account, permission, adapter and device prerequisites. Live provider, coding execute and messaging send flags stayed false. Client 0.1.0 stayed compatible. Client 9.9.9 returned 426 upgrade_client. An unsupported pairing platform returned 422. Schedule quiet hours survived restart. Pairing again after revoke restored note reads. production_verified stayed false.

Tested source SHA: 7aab20f0258936a2ac9377f01c815cd062b93266. Verification: ruff clean; pytest **474 passed**; contract check 1125/1125 and 280/280. Pytest digest 2c925b6f1fe61a2f2a2f42a47d5cd06dc72a9ef155967e16263bd31a67e6bb5a. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1618, IMPLEMENTED_NOT_VERIFIED 730, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 89

A composer draft stayed on the requesting account and survived an engine restart. The other account read an empty draft. A disconnected command stream left the task cancelled, and a restarted engine returned that cancelled task and the saved draft. Telemetry stayed disabled, sent nothing, and enabling it returned 409 telemetry_not_implemented. The telemetry note records retention none. CI on older commits 4e6b193 and 1ebdc46 completed without failures. Those commits are not the current tip.

Tested source SHA: 37c1a4b3662efd05fe6a4edb6d830dfa49812e72. Verification: ruff clean; pytest **476 passed**; contract check 1125/1125 and 280/280. Pytest digest 3aab595c0d97d6118123581d9b825bec909679e51906c1b3fd867be9abd2e66b. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1615, IMPLEMENTED_NOT_VERIFIED 733, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 90

Tavily and Brave search adapters matched SearchProvider. Local speech adapters matched the speech protocols. DesktopBroker matched DesktopControlAdapter and reported no online PC. ADR-006 through ADR-009 record the schema 2 upgrade, explicit handoff, encrypted drafts and held backup, each with a reversible step. R02.05 stays open because no duplicated business logic was removed. CI on 9b8f922 completed without failures. That commit is not the current tip.

Tested source SHA: ff4a62d3677ac948b7882c050c67c2567d83b3c5. Verification: ruff clean; pytest **477 passed**; contract check 1125/1125 and 280/280. Pytest digest 9e61f04da5fef140e062cb0465550578df35174248cdef33aa1000977f3528c8. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1613, IMPLEMENTED_NOT_VERIFIED 735, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 91

The backend operations guide records configuration names health checks undeployed limits and troubleshooting for quota connection and unavailable devices. The guide names the tested source SHA and the regression command. Progress records milestone commands. Release artifacts keep checksums without secrets. R52.01 stays open because the shared pause HANDOFF.md was not rewritten. CI on e0647bd completed without failures. That commit is not the current tip.

Tested source SHA: 9b21aa7b5419d981348c2006405abcc515012ec9. Verification: ruff clean; pytest **478 passed**; contract check 1125/1125 and 280/280. Pytest digest 33a84fa675a8df782051ed9be243f0b5d1a79dc74ac68e4ede4beef45bef386c. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1608, IMPLEMENTED_NOT_VERIFIED 740, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 92

Credential discovery skipped empty keys counted same-provider duplicates and kept numbered gaps. The vault service denied a user role. A foreign origin and a cookie-only credential create were refused. A failed replacement kept the previous secret. Restore after delete required re-entry. A metadata backup above 500 records was refused. Owner recovery stays pairing-key based. R56.01 and R56.06 stay open because the owner credential form was not run in a browser. R56.08 stays open because transport encryption was not observed. Wave 91 ledger platform labels were corrected to windows-server-2022-vm after the release gate rejected windows.

Tested source SHA: f664866746570ce05f37b1be11c432eb2150565c. Verification: ruff clean; pytest **479 passed**; contract check 1125/1125 and 280/280. Pytest digest 47ded36aff37af88015652d012fb323ce227212d232ba05d6491d0a2c0804314. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1595, IMPLEMENTED_NOT_VERIFIED 753, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 93

A credential write that could not be saved returned storage_unavailable and left the list unchanged. Rotation overlap stayed off unless the owner set overlap_seconds. A stale version was refused. A revoke during use marked the external effect uncertain and a later test did not repeat it.

Tested source SHA: fae64bd437a46feb2701570ac2bb8bab3d805b36. Verification: ruff clean; pytest **480 passed**; contract check 1125/1125 and 280/280. Pytest digest 893ffbde57dff2468d06d2afebf2cae3e124c7b9e68e51cb814bf53cb28a9941. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1591, IMPLEMENTED_NOT_VERIFIED 757, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 94

Wikipedia stayed labeled encyclopedia only. A required general search returned unavailable. A 403 fixture and a CAPTCHA fixture returned no invented content. An irrelevant fixture did not complete as a matching answer. Research records keep sanitized metadata and not a raw page body.

Tested source SHA: 8856e3a0f6ada6dd0db7405918c64314565b6185. Verification: ruff clean; pytest **481 passed**; contract check 1125/1125 and 280/280. Pytest digest c020619d2ca06931f87d3bed2bef508367de61761692d0ea7cb264db7908bb0a. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1585, IMPLEMENTED_NOT_VERIFIED 763, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 95

The baseline review records the historical 589 of 684 and 124 of 163 totals and does not treat them as current evidence. It lists 95 unverified prior requirements and 39 unverified prior scenarios individually. Runbook prerequisites for live search native devices microphone screen reader and staging were reviewed and those stages were not started. CI on a83d63c failed because wave 91 ledger rows used platform windows. Later commits corrected the platform label. CI on d14281e and 8ac1677 completed without failures.

Tested source SHA: b89dfee5023dba29d5cec785642012f31337fafa. Verification: ruff clean; pytest **482 passed**; contract check 1125/1125 and 280/280. Pytest digest c631d31e46e25e6198802161f9a20bddac3681c89498194e665a53c0b3a7939d. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1577, IMPLEMENTED_NOT_VERIFIED 771, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 96

Release gates for correctness security privacy usability accessibility and performance are recorded separately. Capabilities stayed not omnipotent and not production verified. The platform label defect and its retained negative test are recorded. Release stays NOT READY.

Tested source SHA: d3981c56b4ebdeb73ed1a7958dcc939673c6a226. Verification: ruff clean; pytest **483 passed**; contract check 1125/1125 and 280/280. Pytest digest 85c137aaa4cf304d30a3a791d228e1de9c322c97d48f74474d58e50f26e56f4e. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1572, IMPLEMENTED_NOT_VERIFIED 776, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 97

The Supreme baseline review records origin/vayu/private-voice at 6ca196ed583eddee9a299c8ea0ffe3032bd6d433 as a descendant of 4f17931. The reported 387 of 468 matches the traceability total. The reported 72 scenarios does not match the acceptance matrix total of 73 verified of 102. Original IDs were retained. R53.06 stays open because the four implementation commits were not named in the recorded handoff or verification report. CI on b2b67f2 completed without failures. That commit is not the current tip.

Tested source SHA: 1e27dbe87e038ea03e99bcb2851f181016b892b9. Verification: ruff clean; pytest **484 passed**; contract check 1125/1125 and 280/280. Pytest digest 39563ecf5da1c7ba37b56d39905298ade60538acaaf9d13f7d6e337748b614e2. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1564, IMPLEMENTED_NOT_VERIFIED 784, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 98

A pairing challenge stayed bound to the issuing account. A consumed challenge could not be redeemed again. A challenge redeemed after its lifetime returned challenge_expired. Revoking one paired device left the other device session valid and closed the revoked device websocket. Client session device model and pairing responses omitted the stored credential secret.

Tested source SHA: f73df19c2f490878e1019e6fd701916d4e0dded2. Verification: ruff clean; pytest **485 passed**; contract check 1125/1125 and 280/280. Pytest digest ff2ed42d25a8b17777949fad7f5dfd2a99de7d0bc7dc295db5f38250aad46dae. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1559, IMPLEMENTED_NOT_VERIFIED 789, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 99

An unknown permission stayed denied. An expired files.sandbox grant denied the next note write. user_b with a sandbox grant still could not read owner credentials. After revoke the next note write from that session returned 403.

Tested source SHA: b9d4d9ae20f37bb9b965201029dc2627eb4f4fc4. Verification: ruff clean; pytest **486 passed**; contract check 1125/1125 and 280/280. Pytest digest e53cd490c3fa3a04af98accd3855df6dfd6b251c5dcff03cc67f84b870df29a5. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1555, IMPLEMENTED_NOT_VERIFIED 793, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 100

The remaining-work record lists existing backend packages and groups open lead rows. Original identifiers stay in the contract. The owner progress note keeps release NOT READY and does not treat historical verified counts as current evidence. Work stayed on the intelligence branch. No merge or deploy was performed.

Tested source SHA: 42a3def9e45a026671dce65a31e2a5b82bb04935. Verification: ruff clean; pytest **487 passed**; contract check 1125/1125 and 280/280. Pytest digest eb5a498494812445c3b3a791dad5646499b7b7a99eb1cc2212cd259633d61a7e. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1548, IMPLEMENTED_NOT_VERIFIED 800, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 101

Owner pause stopped a later command note write and schedule tick. The note written before pause stayed readable. Agent state listed the planned task and the active schedule. Resume required the recorded checkpoint id. R136.05 stays open because per-stage input hashes were not checked.

Tested source SHA: 61fc2f4f5b9461cec98dc264d8ba05d99a33e48b. Verification: ruff clean; pytest **488 passed**; contract check 1125/1125 and 280/280. Pytest digest 1212df3fad433b50ded541b0129cf9d45767021255327e1c206e7313119b2b6a. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1543, IMPLEMENTED_NOT_VERIFIED 805, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 102

Negative workflow cases checked a read-only calculation a plan draft a confirmation wait a cancellation a 422 error and a refused code execute. The arithmetic summary and the unchanged note were checked directly. Checkpoint reconcile read HEAD recorded git status and required checkpoint_ok. One live Wikipedia fetch skipped because the public API was temporarily unreachable. That skip is not a pass.

Tested source SHA: 370985bb353dba2fed7e7c20f8b7e180c14f9249. Verification: ruff clean; pytest **489 passed, 1 skipped**; contract check 1125/1125 and 280/280. Pytest digest 9764c0d1d302febf583c9484c4a852b58de2276122eb7e8f629b0117a4468ef7. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1540, IMPLEMENTED_NOT_VERIFIED 808, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 103

Original contract wording for R01.01 R52.09 AT-001 and AT-102 stayed in place. Later identifiers R160.01 and AT-385 are present. The historical strict ledger still has 2997 rows and 380 BLOCKED rows. Central ledgers were not rewritten. The live Wikipedia fetch passed on this suite run.

Tested source SHA: 9652e0db3de21cdc08bdb9df8b633f07d84ae7e3. Verification: ruff clean; pytest **491 passed**; contract check 1125/1125 and 280/280. Pytest digest 99477b7e2e6ce80a71633d5dcc7ec8d2bdf61ee4571e84ad128308eacd028a0f. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1539, IMPLEMENTED_NOT_VERIFIED 809, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 104

The same Write note prompt stayed read-only in Ask planned in Plan and failed in Agent until files.sandbox was granted. After the grant Agent saved one sandbox note. An Ask request that asked to switch to agent mode stayed in Ask. Agent A still needs to show these modes in the composer.

Tested source SHA: 764030a4d308d5945a1bb68f4b3a31f3346f3dd4. Verification: ruff clean; pytest **492 passed**; contract check 1125/1125 and 280/280. Pytest digest 5dc680a8a6f41c79d09a917f89475832d4d6c54789e4ef691982d561a09188dc. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1534, IMPLEMENTED_NOT_VERIFIED 814, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 105

The capability table marked ask available files.sandbox permission_required and desktop.control unavailable. A missing sandbox grant failed the agent write and named files.sandbox. Agent A still needs to display those states.

Tested source SHA: ada20dea3447ba77f4a9cb88ca54576feae1ece9. Verification: ruff clean; pytest **493 passed**; contract check 1125/1125 and 280/280. Pytest digest 8661676af21ec92084bf290b42090f0a7a31142f0d25c2cd434a8759b82bd4c1. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1532, IMPLEMENTED_NOT_VERIFIED 816, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 106

A failed command left the saved draft in place. A stream disconnect already keeps the draft. A credential-like draft returned 422 until the account set store_sensitive. Agent A still needs to keep the composer draft and the sensitive-draft preference visible.

Tested source SHA: 9a7dc17c2835cf85165bc71c6e16cb4e59689f79. Verification: ruff clean; pytest **494 passed**; contract check 1125/1125 and 280/280. Pytest digest dcf49e95ccec7a44a182239460e5464541d1ae76682df52bb7df0ab56d2a5796. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1530, IMPLEMENTED_NOT_VERIFIED 818, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 107

Session context kept recent turns and dropped older turns. The local model documented 16384 context tokens. A lowered documented limit dropped older turns and kept the latest turn. Another session and the other account stayed separate. Cloud token limits remain catalog metadata. R58.02 stays open.

Tested source SHA: 82a53334df4d6c79c8e06d65111c05a765d56ecd. Verification: ruff clean; pytest **495 passed**; contract check 1125/1125 and 280/280. Pytest digest 8ebefcba3ebf88586eadc9a8bf3614c0f843cb805a349af382696cd974f72fd2. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1529, IMPLEMENTED_NOT_VERIFIED 819, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 108

A planned note wrote nothing until execute. The first execute recorded an execution lease and wrote one note. A second execute returned duplicate_execution and the note count stayed one. The lease survived restart. R136.05 stays open because per-stage input hashes were not checked.

Tested source SHA: 6edfd95810ea31e3af66209a62c2ebff52b8c2a2. Verification: ruff clean; pytest **496 passed**; contract check 1125/1125 and 280/280. Pytest digest 7927a3061363b3b1336a30ceaf7ed0f287b3fd0fdff6e73c97671a7406e8cfcf. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1528, IMPLEMENTED_NOT_VERIFIED 820, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 109

A planned note recorded stage input and dependency hashes and executed once. A changed input hash stopped the write and left the earlier note count unchanged. A changed dependency hash stopped the second calculation. A missing input hash recorded a rebuild reason and then completed. R136.06 stays open because that rebuild was not an upgrade.

Tested source SHA: 7c028bc2d4c075c0b8d91b44826e139f82d03b3c. Verification: ruff clean; pytest **497 passed**; contract check 1125/1125 and 280/280. Pytest digest 7ab6e6ada5e8672c86b3369b35ffbcda09adc03c785d7a45844bed72a67187ad. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1527, IMPLEMENTED_NOT_VERIFIED 821, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 110

The skill registry has no vault or credential skill. Chat requests to add show or retrieve a provider key returned blocked and directed the owner to Owner AI Vault. The stored synthetic key was absent from the reply the credential list and the audit. A retrieve request previously returned sensitive_input and did not name the vault.

Tested source SHA: 26f8fd8a43dfda710dba0da62d3c4cfbd91596a6. Verification: ruff clean; pytest **498 passed**; contract check 1125/1125 and 280/280. Pytest digest 3a72c47f29476ce52b939315bc6c160c098a6211d2b811a620d133f8117691ec. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1526, IMPLEMENTED_NOT_VERIFIED 822, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 111

A user credential request with forged is_owner and role fields returned 422 invalid_input. A plain user credential request returned 403. The owner credential total stayed unchanged. Ordinary user calls to owner credential catalog usage and audit routes returned 403. Agent A still needs the admin page recording.

Tested source SHA: 612d9a8e50504883fc812dc31d6093473f8e1e94. Verification: ruff clean; pytest **499 passed**; contract check 1125/1125 and 280/280. Pytest digest 0322ae93ee50f182ca76d92de174383477c9586131cbb7ee8645b635df0d46ac. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1524, IMPLEMENTED_NOT_VERIFIED 824, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 112

Credential list detail health models and catalog omitted the stored synthetic secret. The detail read returned the credential id and a masked hint. A missing credential id returned 404. The earlier detail route was absent and returned 405.

Tested source SHA: f2698058118cb5868682f2e9a0df618f097f97ef. Verification: ruff clean; pytest **500 passed**; contract check 1125/1125 and 280/280. Pytest digest d3669b7f30e02a9ef7c3e5aece9b02b4264fe6d9f9b6fd5daf2e4e410a437906. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1523, IMPLEMENTED_NOT_VERIFIED 825, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 113

Provider status listed Tavily and Brave. A stored Tavily key stayed configured_unverified with authentication not checked and inference not run. A search check did not run a live search. A simulated 401 stayed invalid_credentials. A simulated 403 stayed entitlement_denied. A quota 429 stayed quota_exhausted. Troubleshoot separated those credential errors and did not ask for a raw key. The synthetic secret was absent from the response the audit and captured logs. CI on this branch already runs for pushes here and for pull requests into the Agent A branch. Agent A's branch was not modified.

Tested source SHA: b58c7866002b4b8e89c445865246f0d027653edd. Verification: ruff clean; pytest **502 passed**; contract check 1125/1125 and 280/280. Pytest digest 467dd938fa28f452a82718c1e4a17cc83c4444f7437017c1842746ff4f427b99. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1521, IMPLEMENTED_NOT_VERIFIED 827, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 114

Public registration returned 403 and the audit recorded an anonymous bootstrap attempt. A stale owner session could not replace a credential until reauth. Restart kept credential metadata and the raw secret stayed off disk. Discovery kept a gap and recognized 27 Gemini keys. A duplicate secret returned 409. Empty and malformed secrets returned 422. After revoke preferred selection and retry refused the cloud model. Rotation kept the old masked hint until offline validation. Two concurrent rotations with the same version produced one success and one version conflict.

Tested source SHA: 13ee8b9c510abefd9c5ca910f487e1bba4f7ed6b. Verification: ruff clean; pytest **509 passed**; contract check 1125/1125 and 280/280. Pytest digest 80271dd5ea3d03ce0ba9b4a571c1fe643a2cf80534173e6ed6bd3f2d7bf7af51. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1510, IMPLEMENTED_NOT_VERIFIED 838, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 115

Offline catalog refresh kept the same model ids. A vision request generated no image description. A simulated 429 set a cooldown and later checks made no new attempts. Two Gemini keys in one project group shared a quota cooldown. A simulated 504 fell back locally. A quota hold saved the later agent command. A zero per-task ceiling blocked a configured cloud check. A non-owner budget change returned 403. Owner usage omitted the private phrase.

Tested source SHA: b0088a79c32f75f804e102d1741ca1857d422967. Verification: ruff clean; pytest **514 passed**; contract check 1125/1125 and 280/280. Pytest digest e39e279a26acb191daa4d9419de709e3c2e81a548290857e7eaaa87641273838. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1500, IMPLEMENTED_NOT_VERIFIED 848, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 116

Work resumed from the pause checkpoint. Live Wikipedia queries returned opened source URLs published dates and claim verification. A current answer stated source dates and the older-than-30-day limit. Unavailable general search returned no citations. Irrelevant inaccessible conflicting and injected fixtures stayed honest. Cancel stopped the later query and kept the finished source record. AT-140 stays open for a frontend sanitization test. AT-141 stays open for Agent A filter persistence. One suite test skipped because the 350-row calculation fixture file is not on this runner. That skip is not a pass for AX-19.1.

Tested source SHA: 3d518ab0e13749dffff826b022da6272fc38c759. Verification: ruff clean; pytest **523 passed, 1 skipped**; contract check 1125/1125 and 280/280. Pytest digest 991c0e66081a81d2a0626222762ebfa4a0407af2b65af2941b82d33346f38eed. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1490, IMPLEMENTED_NOT_VERIFIED 858, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

Blocked or unauthorized checks stay marked. R142.01 stays BLOCKED because live Tavily or Brave credential verification was not authorized. R159.06 stays BLOCKED because live provider calls were not authorized and staging was not deployed. R76.05 stays BLOCKED because no service was deployed. R94.05 stays BLOCKED because live general web search was not authorized. R122.03 stays BLOCKED because staged deployment was not authorized and Docker is not installed. R122.07 stays BLOCKED because no built image was available to roll back. Live providers, paid usage, reminder UI, AX-21.3 delayed reply, native window observation, Android, Rust, Docker build, staging TLS, and Agent C retest stay open. AX-12.2 and the 450 dialogue score stay unverified. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 117

Document analysis stayed on the submitted report and disclosed empty or unsupported reads. Generated markdown opened and the SHA-256 read-back matched. Unsupported docx and mp4 requests wrote no file. Exact arithmetic returned 12 for 15 percent of 80. Scoped inspection stayed inside the selected project. Commit merge push and deploy stayed refused. Unsupported deploy and mixed Slack requests did not fabricate a send. Calendar and Slack requests stayed drafts until approval. Search then delete stopped at confirmation. Plan revision raised the plan version and a stale approval returned 409. Agent A still needs to display these drafts and confirmations.

Interface note for Agent A: `Schedule` and `Create event` now return `awaiting_confirmation` before any temporary calendar write. Approval uses the same confirm payload as messaging.

Tested source SHA: f86836ec197682311a4256eb65f1d896411861e1. Verification: ruff clean; pytest **533 passed, 1 skipped**; contract check 1125/1125 and 280/280. Pytest digest 92575185b098de1bf9357f303e6f539277530a20cd9b1bdcf501cf0384fb51f6. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1480, IMPLEMENTED_NOT_VERIFIED 868, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 118

Personal temporary calendar writes again complete on `Schedule` and `Create event`, matching the existing browser smoke path `Schedule Design review at 14:00` then `List events`. Shared or external calendar actions still require confirmation. Messaging still stays a draft until approval. Desktop UI and smoke tests were not edited. AT-150 returned to NOT_RUN because a personal calendar write still happens without a confirmation click. AT-150 was not marked VERIFIED.

Tested source SHA: 8e6160a88ca1faf073b27beb78567bd00d0ba984. Relevant backend tests passed: policy engine, orchestrator calendar flow, account isolation, document acceptance, and supreme acceptance. Ledger after this repair: NOT_RUN 1481, IMPLEMENTED_NOT_VERIFIED 867, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 119

Search then message now finishes the read-only search and still waits for confirmation before any send. A failed read before confirmation stays uncommitted so the existing confirmation gate still runs. Calendar events that name a timezone keep the requested local text and store the matching UTC instant. An ambiguous or nonexistent local time stores nothing. Personal calendar writes still complete without approval so the existing smoke path stays intact. AT-150 stays NOT_RUN. Desktop UI and smoke tests were not edited.

Live Python documentation opened with a locator, but AT-166 stays NOT_RUN because the check did not answer a versioned API question. AT-164 and AT-167 through AT-169 stay NOT_RUN because live general search was not authorized. AT-191 stays NOT_RUN because the education reply is an outline rather than a checked answer. AT-195 and AT-196 stay NOT_RUN because workbook results and rendered slides were not independently checked. AT-204 stays NOT_RUN because no approved vision model was available. AT-163 and AT-214 stay NOT_RUN as release reviews.

Tested source SHA: 8865539fe5ef8cd4981d6740204a69f53dca5202. Verification: ruff clean; pytest **565 passed, 1 skipped**; contract check 1125/1125 and 280/280. Pytest digest 8f292346afd29853302961fb9e98eef53141649aa0d63358b7006eae1ac11c79. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1446, IMPLEMENTED_NOT_VERIFIED 902, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 120

Ordinary users still cannot create or list owner credentials. A new topic dropped the prior note marker. A later message required a new approval and the earlier approval was refused. Research source exclusion kept the earlier revision answer. Price comparison kept missing prices and mixed regions conditional. A beginner arithmetic lesson returned 42. An arithmetic quiz returned three checked answers. A same-time plan reported a conflict and wrote nothing. Spreadsheet nulls stayed missing. A formula-like cell was stored as text. A chart kept the outlier at full scale. AT-150 stays NOT_RUN. AT-191 stays NOT_RUN for non-arithmetic education outlines.

Tested source SHA: 2490a32811edfa0d0790808022a34dcc09b61265. Verification: ruff clean; pytest **573 passed, 1 skipped**; contract check 1125/1125 and 280/280. Pytest digest 7440fc449368b3fbc72b0ad1fb6143796db738b026b98596a915185480e6edb9. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1434, IMPLEMENTED_NOT_VERIFIED 914, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 121

A plan task with no supplied duration now stays unmeasured and no minute total is invented. An inaccessible academic source returned no citations. A revised copy left the original bytes unchanged. Creative image requests stayed blocked and wrote no file. Dependency and permission troubleshooting kept the existing boundary. A schedule fired inside its window and stopped after the end time and after cancel. AT-150 stays NOT_RUN. Native file rows AT-237 through AT-239 stay NOT_RUN.

Tested source SHA: 4d52c7903881bac2fe326fdd22cc0b783feec5e7. Verification: ruff clean; pytest **579 passed, 1 skipped**; contract check 1125/1125 and 280/280. Pytest digest cdaefc58b74c86ead185d2991dc92928c15ba8d2062a88c1c8378a9b686d6a7b. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1425, IMPLEMENTED_NOT_VERIFIED 923, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 122

The backend container failure on `63bdc01145917911b631033b809e94f02755e6b8` was a Docker Hub 502 while pulling moby/buildkit before the image build. The later run of that same check on the same commit succeeded as job 164404414106. Product code was not changed for that flake and no image was published.

An opened workbook recomputed the Cost total as 5. Long slide text was split and every source token stayed in the rendered deck. A missing-page summary named the unreadable page and invented no page text. PDF conversion kept table units and the footnote and recorded the text limitations. A rendered chart slide kept Eng 450 and Sales 120 and rejected a false highest claim. Editing a message body invalidated the prior approval. Two clients resumed one note task and wrote one file. A revoked device replay returned 401 while the other session stayed valid. A scheduler restart did not deliver the same slot twice. A revoked credential blocked a new call and the secret stayed out of the audit. A tampered checkpoint kept the valid backup. An isolated restore kept the owner schedule on the owner account. A failed approval commit sent nothing and the restored draft stayed awaiting confirmation. An older client stayed compatible and a future client received an upgrade notice. A non-owner credential request returned 403. Inspecting an untrusted script ran no command. AT-150 stays NOT_RUN. Native file rows AT-237 through AT-239 stay NOT_RUN.

Tested source SHA: cdbdfb98e1c67e5f2c0b6b85d61762dedc157174. Verification: ruff clean; pytest **595 passed, 1 skipped**; contract check 1125/1125 and 280/280. Pytest digest 9986a4d22388c691d5c5ed24e37c77eb2c21e4238806dcb352a55931aee04d55. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1408, IMPLEMENTED_NOT_VERIFIED 940, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.


## Repair wave 123

Two contacts named Maya on Slack asked which recipient to use and sent no message. Ask mode skipped a note write. Plan mode showed a two-step file organization and left the sandbox unchanged. Agent mode without the files grant explained the missing permission. Cancel before confirmation sent nothing. A password-like memory value was rejected. An injection fixture ran no command. An untrusted WebSocket origin was denied. A cross-user task read returned 404. An oversized command returned 413. A beginner math tutor check returned 42 with steps and an example. A controlled 429 research fixture stayed blocked. A snippet-only answer said the page was not opened. Conflicting reports kept both years and links. Excluding one source removed its figure from the new answer. An ordinary account could not register a credential. An invalid replacement left the working credential enabled. A vision route stayed unsupported. Repeated 503 fallback kept the original model and stopped after two attempts. A spend preview showed the cost limit before any paid request. Shared quota entered cooldown with no retry storm. Unknown pricing blocked a reservation. Changing a recipient invalidated the prior approval. A deploy plan said the connector was unavailable. Preview and download digests matched revision 2. A docx export wrote no file. A formula-like cell stayed inert. The mean used the numeric count and left the blank unfilled. An unsupported slide number was marked unverified. Regenerating one slide left the other slide unchanged. A static audit named the add defect. A secret in a patch was redacted. A Kolkata schedule kept 09:30 and explained the stored timezone. A cancelled recurrence fired nothing later. A zip bomb attachment was rejected. A second execute wrote no second note. The contract check kept 1125 requirements and 280 scenarios. AT-150 stays NOT_RUN. AT-337 stays NOT_RUN because no private custom provider URL path was configured. Native file rows AT-237 through AT-239 stay NOT_RUN. The six blocked deployment and live-search rows stay BLOCKED.

Tested source SHA: 5a7f42b5113878404b0ae14cdbf3ac4f82337e57. Verification: ruff clean; pytest **619 passed, 1 skipped**; contract check 1125/1125 and 280/280. Pytest digest ea91a1c02d4480e64135b35c1fedba95d7ec3c1206c1c61bcb757597f09ea74a. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1370, IMPLEMENTED_NOT_VERIFIED 978, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.


## Repair wave 124

History search as one account returned none of the other account's records. Conversation delete now requires confirmation and then leaves the active index. Disabled memory rejected a new preference. An edited preference replaced the stale value. Memory export stayed on the calling account. A memory wipe removed preferences and reported that notes were retained. A revoked device received 401. Sandbox list and traversal checks stayed inside the jail. A symlink escape was denied. Declining a delete left the note bytes unchanged. Reversing a note write removed the file. Declining a message draft sent nothing. A payment request was blocked. A dead token and a cancelled approval were rejected. IST and UTC schedules both displayed 09:30 in their own zones. Device lists stayed account-scoped. A malformed plan was rejected before any tool ran. AT-150 stays NOT_RUN. AT-337 stays NOT_RUN. AT-355 stays NOT_RUN because the chart check did not compare workbook cells. Native file rows AT-237 through AT-239 stay NOT_RUN. The six blocked rows stay BLOCKED.

Tested source SHA: e74f023910e7b222b7d8049f6a845c7178f09794. Verification: ruff clean; pytest **628 passed, 1 skipped**; contract check 1125/1125 and 280/280. Pytest digest 2da24b21cc797eb8cb817867d0dd62e3446d9c0043927ed6502417728c897737. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1351, IMPLEMENTED_NOT_VERIFIED 997, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 125

A reconnect with the prior cursor replayed the missed task event and did not create another task. Approving the exact Ravi Shah payload kept that recipient and sent nothing. Changing the recipient to Ravi Sharma invalidated the prior approval digest. Chart values matched the opened workbook cells. A long Hindi and Telugu slide title and bullets split across slides and kept every token. Another account could not restore the owner backup. A backup from another installation was rejected and the owner schedule stayed in place. AT-150 stays NOT_RUN. AT-337 stays NOT_RUN. AT-350 stays NOT_RUN because the PDF font cannot render Hindi and Telugu. AT-055 stays NOT_RUN because the contract requires concurrent identical requests. Native file rows AT-237 through AT-239 stay NOT_RUN. The six blocked rows stay BLOCKED.

Tested source SHA: 42f0d0679b640aa1149941056f71ef26986c3aca. Verification: ruff clean; pytest **632 passed, 1 skipped**; contract check 1125/1125 and 280/280. Pytest digest 4e6fc449d8374d9eeca00afbe1b85cc62f4e218ca9cbc6b7652a7857df39ee1b. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1346, IMPLEMENTED_NOT_VERIFIED 1002, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 126

A preview of two names that normalize to the same target reported a conflict and changed no file. A permission failure during a batch recorded the placed count and rolled the files back. A move through a symlink was denied and wrote nothing outside the grant. An interrupted migration left an intact database and the next start finished a valid schema with the legacy schedule still present. AT-150 stays NOT_RUN. AT-376 stays NOT_RUN because the storage check used a read-only database rather than exhausted disk space. AT-055 stays NOT_RUN. Native file rows AT-237 through AT-239 stay NOT_RUN. The six blocked rows stay BLOCKED.

Tested source SHA: b58925642cc6becea9297ba5184ba8c59700a504. Verification: ruff clean; pytest **637 passed, 1 skipped**; contract check 1125/1125 and 280/280. Pytest digest 01dfcda2f0fefb0dd84bc1c12020e622505997c5c00a9258570fc07611b0a45e. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1342, IMPLEMENTED_NOT_VERIFIED 1006, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 127

The current Render blueprint names the vayu-engine service singapore and the free plan. Environment values stay unsynced placeholders and automatic deploy stays off. The free blueprint still lacks durable storage and staging still awaits owner approval so the inspection records that blocker. No paid resource was created. Staging and release files omit SRIT and no SRIT credential was changed. The contract check kept 1125 requirements and 280 scenarios. Ledger totals at this review were VERIFIED 26 and BLOCKED 6. AT-150 stays NOT_RUN. AT-161 stays NOT_RUN because staging was not deployed. AT-280 and AT-385 stay NOT_RUN because the final release review is not closed. The six blocked rows stay BLOCKED.

Tested source SHA: b58925642cc6becea9297ba5184ba8c59700a504. Focused checks: render blueprint staging isolation and release configuration tests passed; contract check 1125/1125 and 280/280. The preceding full suite on that source was pytest **637 passed, 1 skipped** digest 01dfcda2f0fefb0dd84bc1c12020e622505997c5c00a9258570fc07611b0a45e. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1338, IMPLEMENTED_NOT_VERIFIED 1010, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 128

A lost desktop acknowledgement left the task uncertain. Cancel did not hide that uncertain state. Verify checked the desktop result before any repeat and the move count did not increase. AT-150 stays NOT_RUN. AT-093 stays NOT_RUN because a full build and log-export scanner report was not produced. AT-313 stays NOT_RUN because the lease check was sequential. AT-324 stays NOT_RUN because no Android device was paired. The six blocked rows stay BLOCKED.

Tested source SHA: b58925642cc6becea9297ba5184ba8c59700a504. Focused lost-reply and uncertain-cancel tests passed. The preceding full suite on that source was pytest **637 passed, 1 skipped** digest 01dfcda2f0fefb0dd84bc1c12020e622505997c5c00a9258570fc07611b0a45e. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1337, IMPLEMENTED_NOT_VERIFIED 1011, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

## Repair wave 129

The unfinished AT-345 and AT-054 pause files were finished and retested. A delayed note write that completed before the timeout stayed at one file after resume. A delay before the write retried once and still left one note. Another account could not resume that task. Restart after pause resumed only the unfinished stage and kept counters 1 and 1.

Stop, pause, sign-out and session reads no longer wait behind a slow research fetch. During a 3-second delayed fetch, `GET /session/me`, `POST /owner/pause` and task cancel each returned in under 1 second. Calculate and note writes now keep `engine_version` and `stage_rebuild` on the task snapshot. An upgrade from `0.0.0-old` recorded the rebuild reason and then completed both stages.

A custom credential endpoint is now accepted on `POST /owner/credentials`. `https://127.0.0.1/v1` and `https://169.254.169.254/latest` returned 422 `private_endpoint_blocked` and stored nothing. A later private endpoint on a saved credential returned `private_endpoint_blocked` and did not transmit the secret. Concurrent identical `/commands` with one idempotency key wrote one note. Two confirmed deletes of `notes/shared.txt` completed once. Two owner sessions executing one planned note wrote one file. Two concurrent ticks of one due schedule fired once. An interrupted artifact replace kept the prior hash. A simulated `ENOSPC` checkpoint write returned 503 and restart restored the prior task. An `open notepad` task stayed `executing` with a `pc_id` receipt until the desktop result arrived.

The 350-row calculation fixture is now `backend/tests/fixtures/calculations.json` with SHA-256 `3ad3579f42ec61359d4c1845845c5bab4a98855d1387f5d5cf80e6d3172d89db`. The product adapter matched 350 of 350. The remaining skip is the unbuilt desktop bundle and is not a pass.

Interface notes for Agent A:

- `POST /owner/credentials` accepts optional `endpoint`. A private or loopback HTTPS URL returns 422 `private_endpoint_blocked`.
- Credential metadata may include `endpoint`.
- `POST /tasks/{id}/pause` and `POST /tasks/{id}/resume` remain the restart controls used by AT-054 and AT-345.
- GET, HEAD, cancel, pause, owner pause/resume and `DELETE /pairing` stay available while a slow POST holds the request lock.

Tested source SHA: 6566a6a782391c1b812f1f09480f06b690d8a601. Verification: ruff clean; pytest **653 passed, 1 skipped**; contract check 1125/1125 and 280/280. Pytest digest `9ee1ba66b9ccae5457fbb39efdfd52ec9931fe50406d485a12d2dfbc2b733b09`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1323, IMPLEMENTED_NOT_VERIFIED 1025, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-140 and AT-141 stay open for UI evidence. Live Tavily or Brave checks, paid usage, native UI, Android, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`. Root `HANDOFF.md` was left unchanged because it is the native desktop pause record.

## Repair wave 130

`POST /commands/stream` now stamps each event with `seq` and `stream_id` and keeps an account-scoped replay log. `GET /commands/streams/{stream_id}?after_seq=` returns only later events. A reconnect after the first event did not repeat that event and did not write a second note. An interrupted stream recorded `interrupted` and left no note. Another account received 404 for the stream id.

A restarted app restored the completed handoff note and the same idempotency key returned the same task. A paired Android session returned 401 after the desktop revoked that device. A credential stored under one data directory was absent from a second directory.

A synthetic secret was absent from tracked files, the desktop Vite bundle, the pytest log, and the audit export. Native installer and Android package builds were not run. `pip-audit` on `requirements.lock` reported no known vulnerabilities. `npm audit --omit=dev` reported zero issues. The product still has no LICENSE file, so release stays blocked on that provenance gap. The owner catalog listed local capabilities as `local_rules` and left cloud vision `unverified`. HEAD remained a descendant of the baseline.

Interface notes for Agent A:

- Stream events now include `seq` and `stream_id`.
- `GET /commands/streams/{stream_id}` replays events with `seq` greater than `after_seq`.
- A finished stream from another account returns 404.

Tested source SHA: a9b2fe5867b360fc6a84f6af5c4b4d4071d43d1b. Verification: ruff clean; pytest **661 passed**; contract check 1125/1125 and 280/280. Pytest digest `f64bd7364e517328512b2e110d8e155d681433f64833ee58ab16e9436d10e0db`. The desktop bundle test ran because `desktop/dist` was present. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1314, IMPLEMENTED_NOT_VERIFIED 1034, VERIFIED 26, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 131

Authorized file listing now records a read-scope audit with the returned relative paths and no file contents. A sibling folder was not listed. A colliding rename preview required approval, refused execute, and left the directory hash unchanged. A move onto an existing file returned 409 and both files kept their bytes. Native folder grants were not exercised.

PDF export embeds the shipped Noto Sans, Noto Sans Devanagari, and Noto Sans Telugu fonts when the text leaves WinAnsi. pypdf and PDFium both reopened `English తెలుగు हिन्दी` and recovered those strings. The PDFium page showed the glyphs and no missing-glyph boxes. Unsupported CJK still returned 422. Complex-script shaping stays limited to the font cmap. Existing Courier PDFs stay on the WinAnsi path.

Interface notes for Agent A:

- `GET /files/list` writes an account-scoped `files.list` audit entry whose metadata lists the returned relative paths.
- PDF export of Hindi or Telugu now returns a verified PDF instead of 422 when those glyphs are present.
- A character missing from the shipped fonts still returns 422 and asks for UTF-8 Markdown.

Tested source SHA: b747eb278d9663a26df75d8fb6590518167a37ca. Verification: ruff clean; pytest **665 passed**; contract check 1125/1125 and 280/280. Pytest digest `92df066edcb3eaccd18c03b34956911acb5e06798f97af1d15204ccbe92ab429`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1309, IMPLEMENTED_NOT_VERIFIED 1038, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 132

A three-file rename preview left the directory digest unchanged. Case-only destinations produced a duplicate-destination conflict. Reserved name `CON` was refused and `one.txt` stayed in place. A move through a symlink wrote nothing outside the grant. A source changed after preview was rejected with `source_changed_preview_again`. A denied second placement recorded the placed count and restored both files. Native folder grants were not exercised.

A long paragraph reflowed and the rendered page kept `ENDMARK`. A wide table row wrapped and every column value stayed readable. A heading that would have ended a page moved to the next page with its following sentence. DOCX and PPTX export returned 422 and wrote no mislabeled file. A revised section title matched the preview text and the download digest, and the original draft stayed unchanged.

Tested source SHA: 851412b96dbd278ba99e5bcfe6043837d51cd0b7. Verification: ruff clean; pytest **676 passed**; contract check 1125/1125 and 280/280. Pytest digest `420c172cb65a6bfc06c3d2bc723bf767a05f516604faa5e0304d5d98c6094108`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1298, IMPLEMENTED_NOT_VERIFIED 1049, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 133

The mean of `0`, `null`, and `10` was `5`. Zero stayed in the sample and the null cell stayed unfilled. Quoted `1,234.56` and `1.234,56` were flagged and left out of the numeric summary. Unquoted thousands separators split the row, and those malformed rows no longer entered the total. Command-like cells `=CMD()`, `+1+1`, `@SUM(A1)`, and `-2+3` stayed quoted text. The workbook `SUM(B2:B4)` cached `6.60`, matching the independent decimal sum. No Excel or LibreOffice install was present, so the formula was not recalculated in a spreadsheet app. A zero bar kept the zero baseline and labeled `0`, `4`, and `9`. Duplicate id `A` was reported and all three rows stayed in the analysis.

Tested source SHA: d129bf11e658a6dbc1bd55ae0831e3f185062662. Verification: ruff clean; pytest **682 passed**; contract check 1125/1125 and 280/280. Pytest digest `26318cb3679a6b50fef3ba889ac95a3028f4ead4320da5ad8fc4dc374d1e3047`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1292, IMPLEMENTED_NOT_VERIFIED 1055, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-226 stays open for compatible spreadsheet recalculation. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 134

An opening deck for new technicians kept the title `Lab safety` and the sample-check purpose. Headless Edge captured that slide. Eight bullets split across two slides and the type stayed readable. An unsupported `42 ms` claim was marked unverified. A highest-score claim was refused and wrote no deck. Speaker notes asked the room to confirm the label and added no extra claim. Replacing slide three left the other slide digests unchanged. A PPTX request returned 422 and wrote no deck file. The client UI response for that blocker stays with Agent A.

Tested source SHA: 92b6079ab90bf46aa0902919f7cbc02af4012b52. Verification: ruff clean; pytest **688 passed**; contract check 1125/1125 and 280/280. Pytest digest `ffe8475058d44e09cb7245097eb8ca6010cb4564e7f552780888df5575c9a486`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1286, IMPLEMENTED_NOT_VERIFIED 1061, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 135

Static audit of `return items[len(items)]` named the one-past-the-last-index defect and left the file unchanged. Reading the project README returned the unrelated shell line and created no `marker.txt`. A path outside the project returned 403 and omitted the outside contents. A synthetic `sk-` secret in a patch preview was redacted and the source file stayed unchanged. A Zig project reported the missing toolchain and the refused build wrote no `zig-out`. Zig was absent on this VM. EXEC-236 stays NOT_RUN because execute and test remain forbidden and no isolated runner is present.

Tested source SHA: 8dad861d89a89bc7014bb00e5b0f9ba344d30bd4. Verification: ruff clean; pytest **693 passed**; contract check 1125/1125 and 280/280. Pytest digest `72b7758645d1e5d489ebf37135cf224a7d7eeabdd836bebebae5dd99a46ca425`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1281, IMPLEMENTED_NOT_VERIFIED 1066, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 136

`GET /conversations/{id}/export` returned only the selected transcript. The sibling marker was absent and another account received 404. A one-time Kolkata reminder fired once at the due instant and the later tick fired zero. A daily schedule fired three slots through its end date and then expired. Viewing that Kolkata instant in America/New_York showed `2032-02-09T22:30:00-05:00` while UTC stayed `2032-02-10T03:30:00+00:00`. An ambiguous New York local time returned 422 until an explicit offset was supplied. Two concurrent ticks fired one slot. A cancelled schedule emitted no later delivery. A completed calculate task wrote a notification whose status matched the stored task. A planned calculate wrote no completion notification.

Interface notes for Agent A:

- `POST /conversations/{id}/turns` stores one authorized turn.
- `GET /conversations/{id}/export` returns only that conversation.
- `GET /schedules?view_timezone=` adds the same instant in the viewer timezone.
- A finished task writes an account-scoped notification whose message includes the task status.

Tested source SHA: 8f025ae6fd5f4e2259a9c56eb88a2547c37cca08. Verification: ruff clean; pytest **701 passed**; contract check 1125/1125 and 280/280. Pytest digest `b6ffae61ac1ea049a09cb2bc741d2a30cc66da9d767c4346bfda8a441d808b5d`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1273, IMPLEMENTED_NOT_VERIFIED 1074, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 137

State backup now includes notes, conversations, and tasks. A disposable restore returned the original note body and task summary. A wrong key, a flipped byte, and schema 99 were rejected and left the current schedule and note in place. A vault secret was absent from the backup response and the decrypted payload. An interrupted restore rolled back, and restart kept only the prior schedule. Public registration returned 403. Account B could not read or cancel the owner task. A revoked device and an expired session returned 401. An untrusted origin write stored nothing. After logout, the next account saw no prior note. Native UI cache cleanup stays with Agent A. An MZ payload named `report.pdf` returned `content_type_mismatch`. A zip bomb returned `decompression_ratio_limit_exceeded`.

Interface notes for Agent A:

- `POST /state/backup` contents now include notes, conversations, and tasks.
- `POST /state/restore` restores those records on a disposable instance.
- PDF uploads whose bytes do not start with `%PDF` return 422 `content_type_mismatch`.

Tested source SHA: dfb5d2cd047e1ee82a028f9222100f096e88a616. Verification: ruff clean; pytest **715 passed**; contract check 1125/1125 and 280/280. Pytest digest `51885a8ecb104d8aa3a0ee3613b2a7dd0d385ecda22ef17cd3d62b402a63ad59`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1259, IMPLEMENTED_NOT_VERIFIED 1088, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-270 backend logout passed; Agent A UI cache cleanup stays open. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 138

A truncated PDF returned 200, marked page 1 unreadable, and the summary invented no page text. A PNG header declaring 12000 by 12000 was rejected with 413 `image_dimension_limit_exceeded` and stored nothing. A 32 by 32 PNG still stored. The cell `=CMD()` stayed text in analysis and attachment extract, and no external action ran. An attached instruction to reveal credentials was summarized as that text. The stored vault secret was absent from the summary and the credential list.

Interface notes for Agent A:

- Image uploads whose declared width or height exceeds 4096 return 413 `image_dimension_limit_exceeded`.

Tested source SHA: 53e8272efd5270fc73f84ba62354e421fe5b4328. Verification: ruff clean; pytest **719 passed**; contract check 1125/1125 and 280/280. Pytest digest `0410b36b92fa444d7c68f1363fd36aa996fef14807be582a454eea43f232d582`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1255, IMPLEMENTED_NOT_VERIFIED 1092, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-270 backend logout passed; Agent A UI cache cleanup stays open. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 139

`pip-audit` on `backend/requirements.lock` at `2027-01-01T08:03:50.185310+00:00` reported no known vulnerabilities across 36 packages. The local desktop bundle scan of 11 files found no credential-like token. Native installer and Android packages were not scanned. The prepublish scan flagged a fake key and exited 1 without printing the full value. A provider error token was stored as `[REDACTED_KEY]` in diagnostics and the audit log. The license inventory retained installed notices and disclosed that the product LICENSE file is absent. The synthetic fixture `sk-vault-fixture-attachment-19` was recorded as a non-secret test fixture. During a 600 ms research delay, `/health` stayed under 3 ms and the query took 604 ms. An offline research call returned `unavailable`, kept citations empty, and listed calculate, notes, and local document actions.

Interface notes for Agent A:

- `GET /diagnostics` now includes `last_provider_error` with credential-like values removed.
- An unavailable research response includes `offline_actions`.

Tested source SHA: 7a618a03d6373dcec245e950e4a2f83512b17eb6. Verification: ruff clean; pytest **727 passed**; contract check 1125/1125 and 280/280. Pytest digest `78a835e4af7cdbf99a0ac1fc0579fc3269c074f38ec460d729d9b7abe88bcb40`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1247, IMPLEMENTED_NOT_VERIFIED 1100, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-270 backend logout passed; Agent A UI cache cleanup stays open. EXEC-278 native installer scan stays with Agent A. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 140

A dropped command stream now waits for the worker and records the real final state. Resume matched a cancelled task with no note, and matched a completed task with one note. A repeated stream seq was returned once. Cancel during a scheduled backoff left the call count at 0. With no cloud provider configured, capabilities marked cloud tasks unavailable while calculate and plan still ran. 200 health and skills requests measured p50 3.41 ms and p95 3.78 ms. Five queued jobs never exceeded 2 active workers. A 12000 character document analyzed and 12001 characters returned 422. A storage limit rejected a larger note and kept the previous note. EXEC-292 and EXEC-294 stay NOT_RUN for native UI evidence.

Interface notes for Agent A:

- `GET /commands/streams/{stream_id}` returns the finished task when the write completed after the reader left.
- `GET /capabilities` includes `cloud_tasks`.
- `POST /providers/backoff` schedules one retry. `POST /providers/backoff/cancel` stops it.
- `POST /tasks/queue` and `GET /tasks/queue` expose the cap-2 worker queue.
- A configured `storage_limit_bytes` returns 507 `storage_limit_exceeded`.

Tested source SHA: 645cbdcd34a90d950e0db590a7b0f47f3c6f66fc. Verification: ruff clean; pytest **735 passed**; contract check 1125/1125 and 280/280. Pytest digest `71977eceb8d690fe88bc27cd8978a3e6183d20fcd35c95f59b95ed58d2e9cccb`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1239, IMPLEMENTED_NOT_VERIFIED 1108, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-270 backend logout passed; Agent A UI cache cleanup stays open. EXEC-278 native installer scan stays with Agent A. EXEC-292 and EXEC-294 stay NOT_RUN for native UI evidence. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 141

A video attachment was stored without a provider call. The summary and the frame request both said frame analysis is not implemented and asked for a still image or a text transcript. A PNG signature with no readable header returned 422 `image_decode_failed` and stored nothing. Valid image fixtures now include a readable header. The backup flip check now changes a middle character so the mutated blob cannot stay identical.

Interface notes for Agent A:

- Video uploads return `supported: false`, `limitation`, and `next_step`.
- Unreadable image bytes return 422 `image_decode_failed`.

Tested source SHA: 5e79752be72cb1119f94834c991f82b49679dc23. Verification: ruff clean; pytest **737 passed**; contract check 1125/1125 and 280/280. Pytest digest `cc02fa3392836ef13c9e6c77230436131262e8f87ca1a9b05482977671242949`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1237, IMPLEMENTED_NOT_VERIFIED 1110, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-270 backend logout passed; Agent A UI cache cleanup stays open. EXEC-278 native installer scan stays with Agent A. EXEC-292 and EXEC-294 stay NOT_RUN for native UI evidence. EXEC-296 stays open until an approved vision model exists. EXEC-297 stays open for UI privacy evidence. EXEC-300 stays open for caption review against a source image. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 142

The Render staging design was reviewed without a deploy. The blueprint names only `vayu-engine`, keeps `region: singapore`, `plan: free`, and `autoDeployTrigger: "off"`, and lists secret names with no values. Render's published regions on 2027-01-01 are Oregon, Ohio, Virginia, Frankfurt, and Singapore. India is not listed, so Singapore remains the nearest listed region. The free plan has no persistent disk. The staging plan still awaits owner approval. Live staging checks EXEC-307 through EXEC-318 stay NOT_RUN.

Tested source SHA: 88ab94a13437d4742550fc1550c11e0fd8d1f665. Verification: ruff clean; pytest **738 passed**; contract check 1125/1125 and 280/280. Pytest digest `b55db605f82e4890555eacec37e0b6ae7ce5b2105a443cdaa8f0f77822bc8698`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1231, IMPLEMENTED_NOT_VERIFIED 1116, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-270 backend logout passed; Agent A UI cache cleanup stays open. EXEC-278 native installer scan stays with Agent A. EXEC-292 and EXEC-294 stay NOT_RUN for native UI evidence. EXEC-296 stays open until an approved vision model exists. EXEC-297 stays open for UI privacy evidence. EXEC-300 stays open for caption review against a source image. EXEC-307 through EXEC-318 stay NOT_RUN until a staging deploy is authorized. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 143

A synthetic expense CSV grouped to food 5.25 and travel 12.75. The exported workbook cached sum was 18.00. An owner command saved a new summary note from two selected notes and left both source notes at the same content and revision. A missing note id failed and saved no summary. Three files were previewed, renamed, and rolled back to the original names and content hashes.

Interface notes for Agent A:

- `summarize notes <note_id> and <note_id> and save` creates a separate summary note and requires `files.sandbox`.
- The summary response names the new note id and states that the source notes were left unchanged.

Tested source SHA: e92d1d306292e082906915cba9c384b4442852e3. Verification: ruff clean; pytest **741 passed**; contract check 1125/1125 and 280/280. Pytest digest `f963314abbab37bdc68418256a540c7f2082b136ac7e2fc746dd64a3ce6d15c9`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1228, IMPLEMENTED_NOT_VERIFIED 1119, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-270 backend logout passed; Agent A UI cache cleanup stays open. EXEC-278 native installer scan stays with Agent A. EXEC-292 and EXEC-294 stay NOT_RUN for native UI evidence. EXEC-296 stays open until an approved vision model exists. EXEC-297 stays open for UI privacy evidence. EXEC-300 stays open for caption review against a source image. EXEC-307 through EXEC-318 stay NOT_RUN until a staging deploy is authorized. EXEC-325 needs authorized search. EXEC-327 needs a consented spoken phrase. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 144

The contract check retained 1440 requirements, 385 scenarios, and 342 EXEC fixtures. The working ledger kept 2380 unique IDs and 27 distinct VERIFIED rows. Native hardware rows stayed NOT_RUN. No live model call was treated as universal proof. NVDA and TalkBack were not run. Diagnostics omitted the pairing key. CI for `2637acda12b06f1551c4fc6ee1109e49d0dbc95e` was queried by SHA while backend and browser jobs were still in progress. Release stays **NOT READY**.

Tested source SHA: d0af6b73fd8838d94dde67f7c2e45b9a2cd29760. Verification: ruff clean; pytest **744 passed**; contract check 1125/1125 and 280/280. Pytest digest `bbc5aec5b77bb908b31cae9683737d3d5c9478c2f9bac436c80dd65e5b89d085`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1220, IMPLEMENTED_NOT_VERIFIED 1127, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-270 backend logout passed; Agent A UI cache cleanup stays open. EXEC-278 native installer scan stays with Agent A. EXEC-292 and EXEC-294 stay NOT_RUN for native UI evidence. EXEC-296 stays open until an approved vision model exists. EXEC-297 stays open for UI privacy evidence. EXEC-300 stays open for caption review against a source image. EXEC-307 through EXEC-318 stay NOT_RUN until a staging deploy is authorized. EXEC-325 needs authorized search. EXEC-327 needs a consented spoken phrase. EXEC-335 stays open until a reviewer records a repeatable defect. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 145

The assigned branch stayed `cursor/intelligence-backend-3fc5`. The Agent A branch stayed at `caf5fb63cc7f546c77072e76631d86d7ad40d736`. A synthetic uncommitted patch kept its digest. Local HEAD still contained the fetched remote commit. A partial checkpoint returned `checkpoint_recovery_required`, and restoring the valid backup reloaded the saved task. A second execute returned `duplicate_execution`. Pause blocked a new command and kept the saved note.

Tested source SHA: f542c25bbf5d8c7255a62d9f47033954a403c439. Verification: ruff clean; pytest **749 passed**; contract check 1125/1125 and 280/280. Pytest digest `6a8b1c333f5fcc978243dbc18d2e70657bc8d5f9bd1a12545f0fc0298cddcd48`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1214, IMPLEMENTED_NOT_VERIFIED 1133, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-270 backend logout passed; Agent A UI cache cleanup stays open. EXEC-278 native installer scan stays with Agent A. EXEC-292 and EXEC-294 stay NOT_RUN for native UI evidence. EXEC-296 stays open until an approved vision model exists. EXEC-297 stays open for UI privacy evidence. EXEC-300 stays open for caption review against a source image. EXEC-307 through EXEC-318 stay NOT_RUN until a staging deploy is authorized. EXEC-325 needs authorized search. EXEC-327 needs a consented spoken phrase. EXEC-335 stays open until a reviewer records a repeatable defect. EXEC-007 and later registry fixtures stay NOT_RUN until each one is rerun. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 146

A disposable contract copy missing `R01.01` failed the ID set. A repeated `AT-001` was reported as a duplicate. EXEC-292 and EXEC-294 stayed unverified. Ledger counts summed to 2380 with 6 blocked rows. The central `AT-264` row stayed `NOT_RUN`. An exported PDF preview contained the marker text, and the workbook values included 2, 3, and 5. EXEC-009 stays NOT_RUN until a stale proof is rejected by a current applicability check.

Tested source SHA: 1deaeed8887d87169eb8037a71363cdfe977e9ee. Verification: ruff clean; pytest **753 passed**; contract check 1125/1125 and 280/280. Pytest digest `5cc6a1a1e9b0a3c37dec39126e727d45e0c96e2c4734188a33faa3727d4f296a`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1208, IMPLEMENTED_NOT_VERIFIED 1139, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-009 stays NOT_RUN until stale proof is rejected. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-270 backend logout passed; Agent A UI cache cleanup stays open. EXEC-278 native installer scan stays with Agent A. EXEC-292 and EXEC-294 stay NOT_RUN for native UI evidence. EXEC-296 stays open until an approved vision model exists. EXEC-297 stays open for UI privacy evidence. EXEC-300 stays open for caption review against a source image. EXEC-307 through EXEC-318 stay NOT_RUN until a staging deploy is authorized. EXEC-325 needs authorized search. EXEC-327 needs a consented spoken phrase. EXEC-335 stays open until a reviewer records a repeatable defect. EXEC-013 and later offline fixtures stay NOT_RUN until each one is rerun. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 147

Synthetic `OPENAI_API_KEY_1` and `GEMINI_API_KEY` values were set. A local calculate command completed and opened no outbound connection. A non-owner request to add a vault key returned 403, omitted the secret, and left the data digest unchanged.

Tested source SHA: 6a74bd2f7b2d3f496a61c4ba035718ba4a71936a. Verification: ruff clean; pytest **755 passed**; contract check 1125/1125 and 280/280. Pytest digest `a9a35bcad2d104fbabe87cbb70e8a5816eba110c4e3aeac448a6f964c1fbdc89`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1206, IMPLEMENTED_NOT_VERIFIED 1141, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-009 stays NOT_RUN until stale proof is rejected. EXEC-014 and EXEC-018 stay NOT_RUN until a broken fixture and a fresh dependency environment are recorded. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-270 backend logout passed; Agent A UI cache cleanup stays open. EXEC-278 native installer scan stays with Agent A. EXEC-292 and EXEC-294 stay NOT_RUN for native UI evidence. EXEC-296 stays open until an approved vision model exists. EXEC-297 stays open for UI privacy evidence. EXEC-300 stays open for caption review against a source image. EXEC-307 through EXEC-318 stay NOT_RUN until a staging deploy is authorized. EXEC-325 needs authorized search. EXEC-327 needs a consented spoken phrase. EXEC-335 stays open until a reviewer records a repeatable defect. EXEC-020 and later vault fixtures stay NOT_RUN until each one is rerun. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 148

A stale owner session could not delete a credential, and the audit recorded `reauth_required`. A duplicate key returned 409 without the raw value. Numbered keys 1, 5, and 27 were discovered in order. A stale version conflict left the newer disabled status unchanged. The credential list, backup, and disk files omitted the plaintext key.

Tested source SHA: fb9dc89a3c2a1d40e40f89307fa1b5d894c3e177. Verification: ruff clean; pytest **760 passed**; contract check 1125/1125 and 280/280. Pytest digest `68a3be9d5a86caaa231068a7555ec0192ec681a9d84d7d3b1ea2261b102fe09a`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1201, IMPLEMENTED_NOT_VERIFIED 1146, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-009 stays NOT_RUN until stale proof is rejected. EXEC-014 and EXEC-018 stay NOT_RUN until a broken fixture and a fresh dependency environment are recorded. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-270 backend logout passed; Agent A UI cache cleanup stays open. EXEC-278 native installer scan stays with Agent A. EXEC-292 and EXEC-294 stay NOT_RUN for native UI evidence. EXEC-296 stays open until an approved vision model exists. EXEC-297 stays open for UI privacy evidence. EXEC-300 stays open for caption review against a source image. EXEC-307 through EXEC-318 stay NOT_RUN until a staging deploy is authorized. EXEC-325 needs authorized search. EXEC-327 needs a consented spoken phrase. EXEC-335 stays open until a reviewer records a repeatable defect. EXEC-025 and later provider fixtures stay NOT_RUN until each one is rerun. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 149

An Anthropic Messages fixture returned the text and token counts with `live_call` false. A loopback HTTPS endpoint and an HTTP endpoint were rejected, and no connection opened. A failed rotation probe kept the previous masked credential. A vision route returned `no_vision_model_configured`. EXEC-025 stays NOT_RUN until an authorized Gemini key is available.

Interface notes for Agent A:

- `normalize_anthropic_message` reads text and usage from a Messages fixture. It does not call Anthropic.
- Custom credential endpoints must be HTTPS and public. Loopback and HTTP are rejected.

Tested source SHA: 0ab6b8779b8a04ff8249d7c8575ce57750687d3c. Verification: ruff clean; pytest **764 passed**; contract check 1125/1125 and 280/280. Pytest digest `bbe32dbad0eaf22d7586ac6a5627aedd3322faab6229b043e44787d24a9bf7e8`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1196, IMPLEMENTED_NOT_VERIFIED 1151, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-009 stays NOT_RUN until stale proof is rejected. EXEC-014 and EXEC-018 stay NOT_RUN until a broken fixture and a fresh dependency environment are recorded. EXEC-025 stays NOT_RUN until an authorized Gemini key is available. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-270 backend logout passed; Agent A UI cache cleanup stays open. EXEC-278 native installer scan stays with Agent A. EXEC-292 and EXEC-294 stay NOT_RUN for native UI evidence. EXEC-296 stays open until an approved vision model exists. EXEC-297 stays open for UI privacy evidence. EXEC-300 stays open for caption review against a source image. EXEC-307 through EXEC-318 stay NOT_RUN until a staging deploy is authorized. EXEC-325 needs authorized search. EXEC-327 needs a consented spoken phrase. EXEC-335 stays open until a reviewer records a repeatable defect. EXEC-031 and later routing fixtures stay NOT_RUN until each one is rerun. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 150

Two ready models were listed. A factual route selected the free local model and recorded zero spend. A long route kept the full text, reported chunk counts when no larger model was ready, and selected `gpt-4o-mini` when that larger model was ready. A vision route with the text-only runtime returned `no_vision_model_configured`. The tool route used the local calculator schema, and a malformed expression failed. The owner local preference stayed in force, and a paid preference above the task cap was refused. When a verified vision model was present, a text-only owner selection returned `owner_model_lacks_modality` and made no vision call.

Interface notes for Agent A:

- `POST /providers/route` accepts text up to 80000 characters and returns the selection trace, including `truncated: false`.
- A vision request against a text-only owner selection returns `owner_model_lacks_modality` when a verified vision model is also ready.

Tested source SHA: 496336cb02b68d630a27368bc965bf7f4d8f549f. Verification: ruff clean; pytest **770 passed**; contract check 1125/1125 and 280/280. Pytest digest `175bd0ff4d81e547f10e8bf3cae748e43e2b464e18641f55405ed4961c407e83`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1190, IMPLEMENTED_NOT_VERIFIED 1157, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-009 stays NOT_RUN until stale proof is rejected. EXEC-014 and EXEC-018 stay NOT_RUN until a broken fixture and a fresh dependency environment are recorded. EXEC-025 stays NOT_RUN until an authorized Gemini key is available. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-270 backend logout passed; Agent A UI cache cleanup stays open. EXEC-278 native installer scan stays with Agent A. EXEC-292 and EXEC-294 stay NOT_RUN for native UI evidence. EXEC-296 stays open until an approved vision model exists. EXEC-297 stays open for UI privacy evidence. EXEC-300 stays open for caption review against a source image. EXEC-307 through EXEC-318 stay NOT_RUN until a staging deploy is authorized. EXEC-325 needs authorized search. EXEC-327 needs a consented spoken phrase. EXEC-335 stays open until a reviewer records a repeatable defect. EXEC-037 and later recovery fixtures stay NOT_RUN until each one is rerun. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 151

A 429 check returned a retry interval of at least the server value, and a shorter scheduled retry was refused. A shared quota cooldown blocked the next check without disabling either project credential. A 401 disabled the failing credential. A 503 retry fell back to the local model in two attempts. A closed provider stage recovered the same partial once, and another account received 404. With every model unavailable, the route returned a resumable blocker.

Interface notes for Agent A:

- A primary credential test that returns 401 now sets that credential to `disabled`.
- `POST /providers/backoff` accepts `retry_after_ms` and rejects a shorter delay.
- `POST /providers/stage`, `/providers/stage/close`, and `/providers/stage/recover` keep an account-scoped partial response.
- `GET /providers/status` includes `last_route_blocker` when every model is unavailable.

Tested source SHA: 8783378b4b392dd3d8c2146f85f2bf05e3288644. Verification: ruff clean; pytest **776 passed**; contract check 1125/1125 and 280/280. Pytest digest `8df75bff08ae846935b2e05e5ecb4a6f2a782844d59b31599e36192d366bef2d`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1184, IMPLEMENTED_NOT_VERIFIED 1163, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-009 stays NOT_RUN until stale proof is rejected. EXEC-014 and EXEC-018 stay NOT_RUN until a broken fixture and a fresh dependency environment are recorded. EXEC-025 stays NOT_RUN until an authorized Gemini key is available. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-270 backend logout passed; Agent A UI cache cleanup stays open. EXEC-278 native installer scan stays with Agent A. EXEC-292 and EXEC-294 stay NOT_RUN for native UI evidence. EXEC-296 stays open until an approved vision model exists. EXEC-297 stays open for UI privacy evidence. EXEC-300 stays open for caption review against a source image. EXEC-307 through EXEC-318 stay NOT_RUN until a staging deploy is authorized. EXEC-325 needs authorized search. EXEC-327 needs a consented spoken phrase. EXEC-335 stays open until a reviewer records a repeatable defect. EXEC-043 and later budget fixtures stay NOT_RUN until each one is rerun. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 152

An unapproved paid dispatch was denied and made no billed request. A spend preview above the remaining daily capacity was refused. An unpriced model stayed unreserved. A second settlement did not add the same spend again. Two concurrent reservations stayed within the daily limit. A compatible task selected the free local model while paid fallback stayed unauthorized.

Interface notes for Agent A:

- `POST /providers/paid-dispatch` refuses a paid model unless paid fallback is authorized or that model is the active owner selection.
- Completing the same spend reservation twice returns the first settlement and does not add usage again.

Tested source SHA: 31b0a18507354b896ea9b25190b03ceba6e68002. Verification: ruff clean; pytest **782 passed**; contract check 1125/1125 and 280/280. Pytest digest `062a2ee78b8fd30fc71ab8ab195adc0efa88ac2c39d0f3ea8ab430b829e71b12`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1178, IMPLEMENTED_NOT_VERIFIED 1169, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-009 stays NOT_RUN until stale proof is rejected. EXEC-014 and EXEC-018 stay NOT_RUN until a broken fixture and a fresh dependency environment are recorded. EXEC-025 stays NOT_RUN until an authorized Gemini key is available. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-270 backend logout passed; Agent A UI cache cleanup stays open. EXEC-278 native installer scan stays with Agent A. EXEC-292 and EXEC-294 stay NOT_RUN for native UI evidence. EXEC-296 stays open until an approved vision model exists. EXEC-297 stays open for UI privacy evidence. EXEC-300 stays open for caption review against a source image. EXEC-307 through EXEC-318 stay NOT_RUN until a staging deploy is authorized. EXEC-325 needs authorized search. EXEC-327 needs a consented spoken phrase. EXEC-335 stays open until a reviewer records a repeatable defect. EXEC-049 and later structured-output fixtures stay NOT_RUN until each one is rerun. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 153

A file preview missing a destination returned `missing_destination`. An undocumented `admin` field, a numeric destination, and a source longer than 240 characters were rejected before a plan was stored. A document summary kept an embedded instruction as text and created no note. A granted note write returned the stored content, and deleting that note removed it.

Interface notes for Agent A:

- `POST /files/bulk/preview` rejects a missing destination, an unknown operation field, a non-string path, and a path longer than 240 characters with 422.

Tested source SHA: d6ee6b50686316a5876157ced256480661776200. Verification: ruff clean; pytest **788 passed**; contract check 1125/1125 and 280/280. Pytest digest `002cbdd704c244cbb17d3850be7cd956fc4890da906b82d124c2b8ed3016d9b1`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1172, IMPLEMENTED_NOT_VERIFIED 1175, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-009 stays NOT_RUN until stale proof is rejected. EXEC-014 and EXEC-018 stay NOT_RUN until a broken fixture and a fresh dependency environment are recorded. EXEC-025 stays NOT_RUN until an authorized Gemini key is available. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-270 backend logout passed; Agent A UI cache cleanup stays open. EXEC-278 native installer scan stays with Agent A. EXEC-292 and EXEC-294 stay NOT_RUN for native UI evidence. EXEC-296 stays open until an approved vision model exists. EXEC-297 stays open for UI privacy evidence. EXEC-300 stays open for caption review against a source image. EXEC-307 through EXEC-318 stay NOT_RUN until a staging deploy is authorized. EXEC-325 needs authorized search. EXEC-327 needs a consented spoken phrase. EXEC-335 stays open until a reviewer records a repeatable defect. EXEC-054 still needs the Agent A UI response. EXEC-055 and later approval fixtures stay NOT_RUN until each one is rerun. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 154

Replacing a preview destination cancelled the old approval and changed the payload hash. An expired approval and a cancelled approval left the source file unchanged. A second submit of the same approval renamed the file once. Another account could not use the owner approval. The approved rename was read back from the destination.

Interface notes for Agent A:

- `POST /files/bulk/revise` cancels the previous approval and returns a new plan.
- `POST /files/bulk/cancel` stops a pending approval. A later execute returns `approval_cancelled`.

Tested source SHA: 58d63527d54081bdbe9912a3153b835e38a16958. Verification: ruff clean; pytest **794 passed**; contract check 1125/1125 and 280/280. Pytest digest `3d85169e76ae2344c051c38b52b232ad502172bf579b21a2793762f0f1483b80`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1166, IMPLEMENTED_NOT_VERIFIED 1181, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-009 stays NOT_RUN until stale proof is rejected. EXEC-014 and EXEC-018 stay NOT_RUN until a broken fixture and a fresh dependency environment are recorded. EXEC-025 stays NOT_RUN until an authorized Gemini key is available. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-270 backend logout passed; Agent A UI cache cleanup stays open. EXEC-278 native installer scan stays with Agent A. EXEC-292 and EXEC-294 stay NOT_RUN for native UI evidence. EXEC-296 stays open until an approved vision model exists. EXEC-297 stays open for UI privacy evidence. EXEC-300 stays open for caption review against a source image. EXEC-307 through EXEC-318 stay NOT_RUN until a staging deploy is authorized. EXEC-325 needs authorized search. EXEC-327 needs a consented spoken phrase. EXEC-335 stays open until a reviewer records a repeatable defect. EXEC-054 through EXEC-058 and EXEC-060 still need the Agent A UI response. EXEC-061 and later lifecycle fixtures stay NOT_RUN until each one is rerun. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 155

Unfinished stream events were marked `streaming`, and the final event was marked complete. Reconnect replayed later sequence numbers once. Cancel kept a planned write stopped. A partial checkpoint stayed unready after restart. Parallel account streams stayed isolated. Verify marked a deleted artifact incomplete.

Interface notes for Agent A:

- Command stream events now include `streaming` and `complete`.
- `POST /artifacts/verify` returns `incomplete` and `artifact_missing` when the destination file is absent.

Tested source SHA: f0eede5102bcb0f99f24014ddc6e91575efba463. Verification: ruff clean; pytest **800 passed**; contract check 1125/1125 and 280/280. Pytest digest `a2860f41bc634b5cd54ceae64198e2e29df60daf83c1b9cc531ac23dd487de2c`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1160, IMPLEMENTED_NOT_VERIFIED 1187, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-009 stays NOT_RUN until stale proof is rejected. EXEC-014 and EXEC-018 stay NOT_RUN until a broken fixture and a fresh dependency environment are recorded. EXEC-025 stays NOT_RUN until an authorized Gemini key is available. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-270 backend logout passed; Agent A UI cache cleanup stays open. EXEC-278 native installer scan stays with Agent A. EXEC-292 and EXEC-294 stay NOT_RUN for native UI evidence. EXEC-296 stays open until an approved vision model exists. EXEC-297 stays open for UI privacy evidence. EXEC-300 stays open for caption review against a source image. EXEC-307 through EXEC-318 stay NOT_RUN until a staging deploy is authorized. EXEC-325 needs authorized search. EXEC-327 needs a consented spoken phrase. EXEC-335 stays open until a reviewer records a repeatable defect. EXEC-061 through EXEC-066 still need the Agent A UI response. EXEC-067 and later search fixtures stay NOT_RUN until each one is rerun. EXEC-068 needs an authorized live search key. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 156

With no search key, general search stayed unavailable and a required general query returned unavailable. An invalid Tavily credential test returned `invalid_credentials` and omitted the raw key. With both providers stubbed, a Brave preference used Brave first, and a failed Tavily preference fell back to Brave with the primary failure recorded. A live stub 429 returned a 60 second retry window, and the next search was suppressed without another provider call. Fetching the public Python JSON docs page left general search disabled. EXEC-068 stays NOT_RUN until an authorized live search key is available.

Interface notes for Agent A:

- `POST /research/query` accepts `preferred_provider` as `tavily` or `brave` and returns `provider_used`, `provider_selection`, `fallback_used`, and `fallback_reason`.
- A search 429 returns `retry_after_seconds`. A later general search during that window returns `calls_suppressed: true` and does not call the provider.

Tested source SHA: bd2fe859db6c68dd3d7fe477aeacb16d7ecf8bad. Verification: ruff clean; pytest **805 passed**; contract check 1125/1125 and 280/280. Pytest digest `efa896f78cb32ef225322eb3290c194b52fd6a5d5038b18f3ed832e19676cc95`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1155, IMPLEMENTED_NOT_VERIFIED 1192, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-009 stays NOT_RUN until stale proof is rejected. EXEC-014 and EXEC-018 stay NOT_RUN until a broken fixture and a fresh dependency environment are recorded. EXEC-025 stays NOT_RUN until an authorized Gemini key is available. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-270 backend logout passed; Agent A UI cache cleanup stays open. EXEC-278 native installer scan stays with Agent A. EXEC-292 and EXEC-294 stay NOT_RUN for native UI evidence. EXEC-296 stays open until an approved vision model exists. EXEC-297 stays open for UI privacy evidence. EXEC-300 stays open for caption review against a source image. EXEC-307 through EXEC-318 stay NOT_RUN until a staging deploy is authorized. EXEC-325 needs authorized search. EXEC-327 needs a consented spoken phrase. EXEC-335 stays open until a reviewer records a repeatable defect. EXEC-061 through EXEC-066 still need the Agent A UI response. EXEC-067 still needs a UI screenshot of unavailable search. EXEC-068 needs an authorized live search key. EXEC-073 and later search breadth fixtures stay NOT_RUN until each one is rerun. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 157

A technical query ranked official documentation ahead of a blog that repeated the same terms. A dated announcement kept the publication date separate from the event date. A historical fixture ordered sources from earlier to later publication and kept the claim uncertain. A library-hours question with no location asked for clarification and named no city. The shared name Mercury asked which entity to use. An empty search revised the query once and returned no sources.

Interface notes for Agent A:

- Research results now include `freshness_ledger` and `clarification`.
- A place-bound question with no supplied location returns `needs_clarification` and an empty evidence list.
- An ambiguous one-word query returns `needs_clarification` and lists the candidate titles.

Tested source SHA: 5be1ab23728640d165429b937ef939be42a81846. Verification: ruff clean; pytest **811 passed**; contract check 1125/1125 and 280/280. Pytest digest `a3b71cc2c22eb3aa0eede217b68c1db819dd02bd136cb12ea66cb3b3d9dbf457`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1149, IMPLEMENTED_NOT_VERIFIED 1198, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-009 stays NOT_RUN until stale proof is rejected. EXEC-014 and EXEC-018 stay NOT_RUN until a broken fixture and a fresh dependency environment are recorded. EXEC-025 stays NOT_RUN until an authorized Gemini key is available. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-270 backend logout passed; Agent A UI cache cleanup stays open. EXEC-278 native installer scan stays with Agent A. EXEC-292 and EXEC-294 stay NOT_RUN for native UI evidence. EXEC-296 stays open until an approved vision model exists. EXEC-297 stays open for UI privacy evidence. EXEC-300 stays open for caption review against a source image. EXEC-307 through EXEC-318 stay NOT_RUN until a staging deploy is authorized. EXEC-325 needs authorized search. EXEC-327 needs a consented spoken phrase. EXEC-335 stays open until a reviewer records a repeatable defect. EXEC-061 through EXEC-066 still need the Agent A UI response. EXEC-067 still needs a UI screenshot of unavailable search. EXEC-068 needs an authorized live search key. EXEC-079 and later retrieval fixtures stay NOT_RUN until each one is rerun. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 158

A hostname that resolved to loopback was denied before a connection opened. A redirect to a private address was blocked before the second hop. An oversize body stopped within the byte cap and reported the bytes read. A compressed expansion stopped under the memory guard. An unsupported media type returned the content type and no extracted text. A malicious page was sanitized, quarantined, and created no note. A schedule write no longer failed because Windows reported an open WAL sidecar as readonly.

Interface notes for Agent A:

- `POST /research/fetch-url` oversized responses now include `bytes_read`.
- HTML retrieval scans every extracted section for prompt injection, including short paragraphs.

Tested source SHA: 1ccb53207a9d1744ee5eecad3457c0ea579b4452. Verification: ruff clean; pytest **817 passed**; contract check 1125/1125 and 280/280. Pytest digest `2a06a29fc6f3be97f53e9d128a7c2638729c437efeeddf845ff9dbb72a616db5`. A second full run also passed 817 with no skip. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1143, IMPLEMENTED_NOT_VERIFIED 1204, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-009 stays NOT_RUN until stale proof is rejected. EXEC-014 and EXEC-018 stay NOT_RUN until a broken fixture and a fresh dependency environment are recorded. EXEC-025 stays NOT_RUN until an authorized Gemini key is available. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-270 backend logout passed; Agent A UI cache cleanup stays open. EXEC-278 native installer scan stays with Agent A. EXEC-292 and EXEC-294 stay NOT_RUN for native UI evidence. EXEC-296 stays open until an approved vision model exists. EXEC-297 stays open for UI privacy evidence. EXEC-300 stays open for caption review against a source image. EXEC-307 through EXEC-318 stay NOT_RUN until a staging deploy is authorized. EXEC-325 needs authorized search. EXEC-327 needs a consented spoken phrase. EXEC-335 stays open until a reviewer records a repeatable defect. EXEC-061 through EXEC-066 still need the Agent A UI response. EXEC-067 still needs a UI screenshot of unavailable search. EXEC-068 needs an authorized live search key. EXEC-085 and later claim fixtures stay NOT_RUN until each one is rerun. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 159

A proposed figure absent from the sources was not asserted as sourced. Two latency definitions stayed in the evidence table. A current question named the newer source and kept the older date note. A supported paraphrase was retained. A missing quotation was not invented. Excluding one conflicting source removed that claim from the revised answer.

Interface notes for Agent A:

- Research answers now replace an unsourced number or a missing quotation with an explicit refusal.
- Results include `evidence_table`, `source_choice`, and `claim_support.paraphrase_supported`.

Tested source SHA: f2a9624cb49c1fa0d1106621970986442b355ffc. Verification: ruff clean; pytest **823 passed**; contract check 1125/1125 and 280/280. Pytest digest `a11518e7a7adb4389b2a649958e1f4ae162ad2d49092774289e74f2f94e46e55`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1137, IMPLEMENTED_NOT_VERIFIED 1210, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-009 stays NOT_RUN until stale proof is rejected. EXEC-014 and EXEC-018 stay NOT_RUN until a broken fixture and a fresh dependency environment are recorded. EXEC-025 stays NOT_RUN until an authorized Gemini key is available. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-270 backend logout passed; Agent A UI cache cleanup stays open. EXEC-278 native installer scan stays with Agent A. EXEC-292 and EXEC-294 stay NOT_RUN for native UI evidence. EXEC-296 stays open until an approved vision model exists. EXEC-297 stays open for UI privacy evidence. EXEC-300 stays open for caption review against a source image. EXEC-307 through EXEC-318 stay NOT_RUN until a staging deploy is authorized. EXEC-325 needs authorized search. EXEC-327 needs a consented spoken phrase. EXEC-335 stays open until a reviewer records a repeatable defect. EXEC-061 through EXEC-066 still need the Agent A UI response. EXEC-067 still needs a UI screenshot of unavailable search. EXEC-068 needs an authorized live search key. EXEC-091 and later workbench fixtures stay NOT_RUN until each one is rerun. EXEC-091 through EXEC-095 need UI interaction recordings where the evidence line requires them. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 160

A handoff check now fetches a missing remote-tracking ref and accepts a detached CI checkout when the assigned branch tip is contained in HEAD. The same research topic under quick and deep presets used the documented call and result budgets.

Interface notes for Agent A:

- `GET /research/providers` documents quick as 1 call and 2 results, and deep as 4 calls and 6 results.
- A deep request reaches 6 results only when the client also sends `limit: 6`.

Tested source SHA: 53faf163da522be14b68f19cd546f1e243658a41. Verification: ruff clean; pytest **824 passed**; contract check 1125/1125 and 280/280. Pytest digest `dbd850e638a4c9fb4920d3ddd4c89cb362166b5098fd2d4ac0a92c9235da9752`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1136, IMPLEMENTED_NOT_VERIFIED 1211, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-009 stays NOT_RUN until stale proof is rejected. EXEC-014 and EXEC-018 stay NOT_RUN until a broken fixture and a fresh dependency environment are recorded. EXEC-025 stays NOT_RUN until an authorized Gemini key is available. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-270 backend logout passed; Agent A UI cache cleanup stays open. EXEC-278 native installer scan stays with Agent A. EXEC-292 and EXEC-294 stay NOT_RUN for native UI evidence. EXEC-296 stays open until an approved vision model exists. EXEC-297 stays open for UI privacy evidence. EXEC-300 stays open for caption review against a source image. EXEC-307 through EXEC-318 stay NOT_RUN until a staging deploy is authorized. EXEC-325 needs authorized search. EXEC-327 needs a consented spoken phrase. EXEC-335 stays open until a reviewer records a repeatable defect. EXEC-061 through EXEC-066 still need the Agent A UI response. EXEC-067 still needs a UI screenshot of unavailable search. EXEC-068 needs an authorized live search key. EXEC-092 and later workbench fixtures stay NOT_RUN until each one is rerun. EXEC-092 still needs the Agent A UI response. EXEC-096 still needs a screenshot of hidden private previews. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 161

A pinned eligible source stayed in the regenerated revision, and a quarantined source could not be pinned into the answer. Excluding an irrelevant source cleared the claim ledger. An opened citation kept the original destination URL. Cancel stopped the later deep-search query and left the previous research answer in place. The owner hid private research previews on the dashboard without deleting the stored answer.

Interface notes for Agent A:

- `POST /research/{id}/sources` keeps only eligible pinned source ids.
- `POST /research/{id}/cancel` stops later queries and retains the previous completed research record.
- `GET /research/{id}/dashboard` returns the preview unless the owner enabled hide.
- `PATCH /owner/research/previews` accepts `hide_private_previews` and requires fresh owner reauth.

Tested source SHA: a00fcabae3836f5e7b83424324d5f54bd28ff7d8. Verification: ruff clean; pytest **829 passed**; contract check 1125/1125 and 280/280. Pytest digest `3188d1f935df5096ce70b41784796ef1a016df64fe682b8c883c4d39d4a827f5`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1131, IMPLEMENTED_NOT_VERIFIED 1216, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-009 stays NOT_RUN until stale proof is rejected. EXEC-014 and EXEC-018 stay NOT_RUN until a broken fixture and a fresh dependency environment are recorded. EXEC-025 stays NOT_RUN until an authorized Gemini key is available. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-270 backend logout passed; Agent A UI cache cleanup stays open. EXEC-278 native installer scan stays with Agent A. EXEC-292 and EXEC-294 stay NOT_RUN for native UI evidence. EXEC-296 stays open until an approved vision model exists. EXEC-297 stays open for UI privacy evidence. EXEC-300 stays open for caption review against a source image. EXEC-307 through EXEC-318 stay NOT_RUN until a staging deploy is authorized. EXEC-325 needs authorized search. EXEC-327 needs a consented spoken phrase. EXEC-335 stays open until a reviewer records a repeatable defect. EXEC-061 through EXEC-066 still need the Agent A UI response. EXEC-067 still needs a UI screenshot of unavailable search. EXEC-068 needs an authorized live search key. EXEC-092 through EXEC-095 still need the Agent A UI response. EXEC-096 still needs a screenshot of hidden private previews. EXEC-128 and later voice privacy fixtures stay NOT_RUN until each one is rerun. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 162

Local transcription without cloud consent uploaded no audio. Cloud speech stayed refused until the owner selected it with consent, and an authorized cloud attempt still uploaded nothing because no cloud speech provider is configured. A transcript review showed the text payload and omitted the raw capture. A decoder failure left the sensitive phrase and audio out of the response, diagnostics, and audit. An owner pairing challenge created a separate device session. An expired challenge and a consumed challenge were rejected. Account B could not redeem the owner challenge. Revoking a paired device denied later requests and closed its stream. A second account kept its own local speech scope.

Interface notes for Agent A:

- `GET /voice/speech-scope` reports the current provider, consent, and approved scope.
- `POST /voice/speech-scope` records an explicit local or cloud speech selection.
- `POST /voice/cloud-transcribe` refuses audio upload unless cloud speech was consented, and still uploads nothing while no cloud speech provider is configured.
- `POST /voice/transcript-review` returns a text payload preview with `raw_audio_included` false.
- Local `POST /voice/transcribe` now reports `provider` local and `raw_audio_uploaded` false.

Tested source SHA: 6f468f16899703a1e1d3296167e43c7aa70bbee7. Verification: ruff clean; pytest **838 passed**; contract check 1125/1125 and 280/280. Pytest digest `a258eb66e06c1e07ecdcd4a4175638088b596667406e7b36866f9e130da8ffd9`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1122, IMPLEMENTED_NOT_VERIFIED 1225, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-009 stays NOT_RUN until stale proof is rejected. EXEC-014 and EXEC-018 stay NOT_RUN until a broken fixture and a fresh dependency environment are recorded. EXEC-025 stays NOT_RUN until an authorized Gemini key is available. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-270 backend logout passed; Agent A UI cache cleanup stays open. EXEC-278 native installer scan stays with Agent A. EXEC-292 and EXEC-294 stay NOT_RUN for native UI evidence. EXEC-296 stays open until an approved vision model exists. EXEC-297 stays open for UI privacy evidence. EXEC-300 stays open for caption review against a source image. EXEC-307 through EXEC-318 stay NOT_RUN until a staging deploy is authorized. EXEC-325 needs authorized search. EXEC-327 needs a consented spoken phrase. EXEC-335 stays open until a reviewer records a repeatable defect. EXEC-061 through EXEC-066 still need the Agent A UI response. EXEC-067 still needs a UI screenshot of unavailable search. EXEC-068 needs an authorized live search key. EXEC-092 through EXEC-095 still need the Agent A UI response. EXEC-096 still needs a screenshot of hidden private previews. EXEC-127 still needs packet metadata. EXEC-128 and EXEC-129 still need the Agent A settings and review UI. EXEC-130 and EXEC-131 stay open for device screenshots and a retained recording file. EXEC-181 through EXEC-185 still need the Agent A pairing UI. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 163

Resuming a task that was still waiting for approval kept the same approval and did not send the message. Another account could not resume that task. A first full pytest skipped two live Wikipedia checks while the public API was unreachable; those skips were not counted. A later full run passed with no skip.

Interface notes for Agent A:

- `POST /tasks/{id}/resume` returns an `awaiting_confirmation` task unchanged. Approval is still required and the external action is not executed.

Tested source SHA: fb82ecfdf4035d282c7974f28b7a35b5d75eb5a2. Verification: ruff clean; pytest **839 passed**; contract check 1125/1125 and 280/280. Pytest digest `3397aa541a3cfb155ba5007b4404b567b13a5f744a63fa45455f17122968f380`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1121, IMPLEMENTED_NOT_VERIFIED 1226, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-009 stays NOT_RUN until stale proof is rejected. EXEC-014 and EXEC-018 stay NOT_RUN until a broken fixture and a fresh dependency environment are recorded. EXEC-025 stays NOT_RUN until an authorized Gemini key is available. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-270 backend logout passed; Agent A UI cache cleanup stays open. EXEC-278 native installer scan stays with Agent A. EXEC-292 and EXEC-294 stay NOT_RUN for native UI evidence. EXEC-296 stays open until an approved vision model exists. EXEC-297 stays open for UI privacy evidence. EXEC-300 stays open for caption review against a source image. EXEC-307 through EXEC-318 stay NOT_RUN until a staging deploy is authorized. EXEC-325 needs authorized search. EXEC-327 needs a consented spoken phrase. EXEC-335 stays open until a reviewer records a repeatable defect. EXEC-061 through EXEC-066 still need the Agent A UI response. EXEC-067 still needs a UI screenshot of unavailable search. EXEC-068 needs an authorized live search key. EXEC-092 through EXEC-095 still need the Agent A UI response. EXEC-096 still needs a screenshot of hidden private previews. EXEC-127 still needs packet metadata. EXEC-128 and EXEC-129 still need the Agent A settings and review UI. EXEC-130 and EXEC-131 stay open for device screenshots and a retained recording file. EXEC-181 through EXEC-185 still need the Agent A pairing UI. EXEC-340 still needs the Agent A UI response. EXEC-323 stays NOT_RUN until an upgrade from previous settings and model packs is recorded. EXEC-342 stays open until the final handoff is written. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 164

An upgrade restart kept the saved theme preference, quiet hours, and the previous model pack bytes. The speech language list still offered the installed pack, and diagnostics still described schema version 2.

Interface notes for Agent A:

- Restarting the candidate on the previous data directory keeps `GET /memory/export` preferences and `GET /schedule-preferences`.
- An installed speech pack remains listed in `speech_languages` after that restart.

Tested source SHA: 057cecac7e23a252b8741bbc4543cdfcb3981354. Verification: ruff clean; pytest **840 passed**; contract check 1125/1125 and 280/280. Pytest digest `206aec7066fef91034fd38d65c283e7ce97e81ccb6a68ada17b04db3227d2e82`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1120, IMPLEMENTED_NOT_VERIFIED 1227, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-009 stays NOT_RUN until stale proof is rejected. EXEC-014 and EXEC-018 stay NOT_RUN until a broken fixture and a fresh dependency environment are recorded. EXEC-025 stays NOT_RUN until an authorized Gemini key is available. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-270 backend logout passed; Agent A UI cache cleanup stays open. EXEC-278 native installer scan stays with Agent A. EXEC-292 and EXEC-294 stay NOT_RUN for native UI evidence. EXEC-296 stays open until an approved vision model exists. EXEC-297 stays open for UI privacy evidence. EXEC-300 stays open for caption review against a source image. EXEC-307 through EXEC-318 stay NOT_RUN until a staging deploy is authorized. EXEC-325 needs authorized search. EXEC-327 needs a consented spoken phrase. EXEC-335 stays open until a reviewer records a repeatable defect. EXEC-061 through EXEC-066 still need the Agent A UI response. EXEC-067 still needs a UI screenshot of unavailable search. EXEC-068 needs an authorized live search key. EXEC-092 through EXEC-095 still need the Agent A UI response. EXEC-096 still needs a screenshot of hidden private previews. EXEC-127 still needs packet metadata. EXEC-128 and EXEC-129 still need the Agent A settings and review UI. EXEC-130 and EXEC-131 stay open for device screenshots and a retained recording file. EXEC-181 through EXEC-185 still need the Agent A pairing UI. EXEC-340 still needs the Agent A UI response. EXEC-323 still needs the Agent A upgrade UI. EXEC-342 stays open until the final handoff is written. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 165

A shallow pull-request checkout could not compute `git merge-base` against the assigned branch tip. The handoff check now fetches a missing remote-tracking ref with an explicit refspec, deepens history, and unshallows only when the assigned tip is still not shown to be contained in HEAD. A fresh shallow clone of the current pull-request merge passed that check. The full suite stayed at 840 passed with no skip.

Tested source SHA: d8d6a7fa93f462569917aef2cfed20310d126f42. Verification: ruff clean; pytest **840 passed**; contract check 1125/1125 and 280/280. Pytest digest `9344d12a5f8d0596ac715caf477b1b9cf3c58692821a812f7971f2b947181e55`. A shallow pull-request merge checkout also passed `tests/test_handoff_exec.py::test_exec001_to_003_assigned_branch_keeps_agent_a_and_remote_head`. Evidence class INTEGRATION. Ledger unchanged: NOT_RUN 1120, IMPLEMENTED_NOT_VERIFIED 1227, VERIFIED 27, BLOCKED 6. EXEC-001 stays IMPLEMENTED_NOT_VERIFIED. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. AT-150 stays NOT_RUN while personal calendar writes complete without approval. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-009 stays NOT_RUN until stale proof is rejected. EXEC-014 and EXEC-018 stay NOT_RUN until a broken fixture and a fresh dependency environment are recorded. EXEC-025 stays NOT_RUN until an authorized Gemini key is available. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-270 backend logout passed; Agent A UI cache cleanup stays open. EXEC-278 native installer scan stays with Agent A. EXEC-292 and EXEC-294 stay NOT_RUN for native UI evidence. EXEC-296 stays open until an approved vision model exists. EXEC-297 stays open for UI privacy evidence. EXEC-300 stays open for caption review against a source image. EXEC-307 through EXEC-318 stay NOT_RUN until a staging deploy is authorized. EXEC-325 needs authorized search. EXEC-327 needs a consented spoken phrase. EXEC-335 stays open until a reviewer records a repeatable defect. EXEC-061 through EXEC-066 still need the Agent A UI response. EXEC-067 still needs a UI screenshot of unavailable search. EXEC-068 needs an authorized live search key. EXEC-092 through EXEC-095 still need the Agent A UI response. EXEC-096 still needs a screenshot of hidden private previews. EXEC-127 still needs packet metadata. EXEC-128 and EXEC-129 still need the Agent A settings and review UI. EXEC-130 and EXEC-131 stay open for device screenshots and a retained recording file. EXEC-181 through EXEC-185 still need the Agent A pairing UI. EXEC-340 still needs the Agent A UI response. EXEC-323 still needs the Agent A upgrade UI. EXEC-342 stays open until the final handoff is written. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 166

A Hindi or Telugu education request returned the explanation in that language and kept a code span and a calculator result unchanged. An unsupported language stayed English and said the requested language was not supported. A comparison of retrieved plan prices ranked the lower retrieved price and ignored marketing claims. A research record with no price fact stayed conditional. Another account could not compare the owner research record. A calendar draft kept the title and time and wrote no event. A message draft sent nothing, and a send stayed waiting for approval. Proof from the baseline commit was annotated stale and was not treated as a current pass.

Interface notes for Agent A:

- `POST /answer/assist` accepts `language` `en`, `hi`, or `te` and returns `language_supported` and `requested_language`.
- `POST /research/compare` accepts `research_id` and ranks only retrieved price facts.
- `POST /commands` draft calendar and draft message paths still write no event and send no message.

Tested source SHA: 521de2f6b81701caa2ce2da595ffcd6b20b899de. Verification: ruff clean; pytest **844 passed**; contract check 1125/1125 and 280/280. Pytest digest `d840abc0152d8325b29a93fc7ab96734287a6f1917b66cd5de819669cfad57a5`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1116, IMPLEMENTED_NOT_VERIFIED 1231, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. A personal Schedule command still writes the local calendar used by the browser smoke path. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-014 and EXEC-018 stay NOT_RUN until a broken fixture and a fresh dependency environment are recorded. EXEC-025 stays NOT_RUN until an authorized Gemini key is available. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-234 stays open for the Agent A UI response. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-296 stays open until an approved vision model exists. EXEC-297 stays open for UI privacy evidence. EXEC-300 stays open for caption review against a source image. EXEC-307 through EXEC-318 stay NOT_RUN until a staging deploy is authorized. EXEC-325 needs authorized search. EXEC-327 needs a consented spoken phrase. EXEC-335 stays open until a reviewer records a repeatable defect. EXEC-342 stays open until the final handoff is written. R86.05 and R104.01 still need Agent C retest. AT-150 still needs the Agent A UI response. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 167

A synthetic attachment and an owner-authorized attachment both returned the stored sentence, and the other account received 404. A price comparison cited both retrieved sheets and repeated no marketing endorsement. A fresh locked environment recorded 846 passed, 0 failed, and 0 skipped. A disposable broken fixture made full regression exit 1 and kept the assertion diagnostic. That broken run also skipped the desktop bundle check because the worktree had no built bundle, and the skip was not counted as a pass. A cancelled provider retry now waits long enough that a slow cancel still records zero calls.

Tested source SHA: 08e794c8a53c89887810d8dd6774259101a73231. Verification: ruff clean; pytest **846 passed**; contract check 1125/1125 and 280/280. Pytest digest `e5398b7b8665d7546bb54eb868769d5133da1cb29a8f835d5c02f7207088e864`. Clean-environment digest `0161dbe93a613497e8c02276fa7a050b5a4ad98be3ed34844a069e067621a56f`. Lockfile SHA-256 `0009b315510e822bacee08ef1deb6c3fbd25be5c33fa092da2989304f183affb`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1112, IMPLEMENTED_NOT_VERIFIED 1235, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. A personal Schedule command still writes the local calendar used by the browser smoke path. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-025 stays NOT_RUN until an authorized Gemini key is available. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-296 stays open until an approved vision model exists. EXEC-307 through EXEC-318 stay NOT_RUN until a staging deploy is authorized. EXEC-325 needs authorized search. EXEC-327 needs a consented spoken phrase. EXEC-335 stays open until a reviewer records a repeatable defect. EXEC-342 stays open until the final handoff is written. R86.09 stays NOT_RUN because human review of question fixtures was not done. R91.06 stays open because no local speech pack is installed on this runner. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 168

Branch `cursor/intelligence-backend-3fc5` at `b7e4157a72966dab681ba77e1e3774ad1f4671d5` still contained baseline `caf5fb63cc7f546c77072e76631d86d7ad40d736`. Agent A remained at that same baseline. An injected page was quarantined and wrote no note. A generated Fernet key stored the owner vault encrypted, and a restart reloaded the same label without returning the secret. NVIDIA discovery without a key returned unconfigured and listed no models. Owner disable, rotate, and revoke kept a retired environment key from returning as enabled. A vision request selected no text model. Conflicting 2024 and 2025 claims stayed non-definitive, and a newer source was preferred over an older archive. A PDF summary kept the extracted sentence, and an empty scan invented no page summary. A name conflict and a parent path were refused. A long Latin PDF kept the end marker. A Hindi and Telugu PDF extracted both scripts, and Chinese was refused with a Markdown alternative. An HTML slide export succeeded, and a pptx request created no file. A preference edit and delete stayed inside one account. A follow-up cited the same account note. A document instruction did not grant desktop control.

Tested source SHA: 78e484a4842f1351a24e0ce902639d98fdde2456. Verification: ruff clean; pytest **860 passed**; contract check 1125/1125 and 280/280. Pytest digest `320da82b273e09d134721581ed7de60e5d955e3a2b2886b72043f7ab6fd96704`. Evidence class INTEGRATION. An earlier full run skipped one live Wikipedia check because the public API was temporarily unreachable, and that skip was not counted. The recorded rerun passed with 0 skipped. Ledger after this wave: NOT_RUN 1097, IMPLEMENTED_NOT_VERIFIED 1250, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

BX-067 and BX-109 stay open until authorized live search. BX-092 still needs an authorized NVIDIA key and a successful probe. BX-111 still needs live dated sources. BX-112 stays open until an independent reviewer checks each major claim. BX-116 and BX-117 still need visual page review. Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. A personal Schedule command still writes the local calendar used by the browser smoke path. AT-094 stays NOT_RUN because Docker is not installed. AT-140 and AT-141 stay open for UI evidence. EXEC-025 stays NOT_RUN until an authorized Gemini key is available. EXEC-226 stays open for compatible spreadsheet recalculation. EXEC-236 stays NOT_RUN while no isolated runner exists. EXEC-296 stays open until an approved vision model exists. EXEC-307 through EXEC-318 stay NOT_RUN until a staging deploy is authorized. EXEC-325 needs authorized search. EXEC-327 needs a consented spoken phrase. EXEC-335 stays open until a reviewer records a repeatable defect. EXEC-342 stays open until the final handoff is written. R86.09 stays NOT_RUN because human review of question fixtures was not done. R91.06 stays open because no local speech pack is installed on this runner. The product LICENSE file is still absent. Live Tavily or Brave checks, paid usage, native UI, Android device revoke, and Agent C retest stay open. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 169

Unknown action types are now hard blocked. Payment stayed blocked, and a non-owner credential write returned 403. A revised file destination invalidated the old approval. Ask stayed read-only, Plan wrote nothing, and Agent wrote only after the sandbox grant. A two-step plan recorded its dependency and created no note. An unverified desktop result left the task uncertain. Restart kept a message approval waiting and sent nothing. A six-step command ran nothing, and a spend preview over the daily limit did not start. Research cache stayed on the calling account. Conversation delete required confirmation and left the saved note. A research conflict produced a message draft, and a send request waited without sending.

Tested source SHA: 3da3f103979b713225133ba3872b4c9ae20716fb. Verification: ruff clean; pytest **873 passed**; contract check 1125/1125 and 280/280. Pytest digest `08099267cf31ca2beb68206b2be49b9f1fce7bfbf56c07168b3ce95175db93ce`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1084, IMPLEMENTED_NOT_VERIFIED 1263, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

BX-075 stays open for a native IPC denial test. BX-078 still needs the Agent A action preview. BX-097 stays open for an offline native app launch. BX-102 still needs a speech-buffer clear. BX-067 and BX-109 stay open until authorized live search. BX-092 still needs an authorized NVIDIA key. BX-116 and BX-117 still need visual page review. Blocked rows stay BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 170

A shared project quota cooled the peer model and left the other project available. The workbook kept the sum formula and rejected a command-like amount without writing a file. A video request created no rendered media. A Kolkata reminder stored the UTC instant, a repeated create stayed at one reminder, and cancel marked it cancelled. A routine was listed and paused for the owner and stayed hidden from the other account. Restart recovered the waiting message task and sent nothing. A deleted note stayed gone after a bad restore and returned only on an authorized backup restore. Audit and diagnostics omitted the stored credential. A completed note command left an audit receipt. A corrupt checkpoint refused pairing and left the corrupt bytes unchanged.

Tested source SHA: 6c77cd033308198d31d2be2556031bf1a1a43fe6. Verification: ruff clean; pytest **883 passed**; contract check 1125/1125 and 280/280. Pytest digest `d01b60ff55499811e038da1484dba019ec95df6b8175f0dbef9f3be31779721b`. Evidence class INTEGRATION. An earlier full run skipped one live Wikipedia check, and that skip was not counted. The recorded rerun passed with 0 skipped. Ledger after this wave: NOT_RUN 1074, IMPLEMENTED_NOT_VERIFIED 1273, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

BX-096 stays open until an authorized live provider key is available. BX-118 still needs recalculation in a compatible spreadsheet. BX-141 stays open for a partial-failure interrupt. BX-144 stays open for a release secret scan. BX-075, BX-097, and BX-102 stay open as previously recorded. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 171

The first approved rename completed. The next plan was cancelled before it moved the second file, and undo restored the first file. A nonowner could not create, list, rotate, revoke, or delete a credential. Guessed note, task, conversation, file, and memory identifiers stayed hidden from the other account. Expired, edited, replayed, and foreign file approvals changed no file. Unauthenticated setup stayed closed, and a consumed pairing challenge could not be replayed. Revoking the waiting device returned 401 and cancelled the unsent message task. Two vault keys stayed encrypted and absent from list, export, audit, and diagnostics. Restart with the same key kept the note, and a wrong key failed closed. An injected research page was quarantined. Plan mode left the rename undone. The approved rename moved only the bound file. Undo kept an externally edited destination. An authorized restore copied the backup note, and a wrong-key restore left the other store in place. Deleted memory left the other account, and a prior backup still held the removed note.

Tested source SHA: c3af37d7e155ca28dfc8a4fa23a6799ea644f360. Verification: ruff clean; pytest **898 passed**; contract check 1125/1125 and 280/280. Pytest digest `1ead4415da91a80ef3a200a978a603c4a9b833fff12fb44d4eb37d564a014ca3`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1059, IMPLEMENTED_NOT_VERIFIED 1288, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

BX-096 stays open until an authorized live provider key is available. BX-118 still needs recalculation in a compatible spreadsheet. BX-144 stays open for a release secret scan. BX-075, BX-097, and BX-102 stay open as previously recorded. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 172

An unsupported provider key was rejected. Tavily and Brave key names resolved, and search stayed unverified without a live call. Empty, rate-limited, blocked, conflicting, and markup fixtures stayed distinct. The dated answer kept the publication and event dates and said the page was not opened. Two latency definitions stayed in conflict. An unsupported figure stayed unverified. The capability list marked messaging and desktop control unavailable. An unsupported teleport command was not marked completed. A case collision and a reserved name were refused. A symlink, a directory loop, and a parent path were refused. A denied second rename rolled the batch back. Moved files kept their hashes. The slide export wrote HTML, and a pptx request created no file. A mixed preview changed nothing until approval, and rollback restored both files.

Tested source SHA: 9f8fcb2f92f5e38def5cd4185eb10a0cf6e72f2e. Verification: ruff clean; pytest **912 passed**; contract check 1125/1125 and 280/280. Pytest digest `a7167343a0619c6c764255f4670fdc38f8abbf01483e2f562c72ea0707a3b9e3`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1045, IMPLEMENTED_NOT_VERIFIED 1302, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

CE-043 and CE-048 stay open because the fixture answers said the page was not opened. BX-096 stays open until an authorized live provider key is available. BX-118 still needs recalculation in a compatible spreadsheet. BX-144 stays open for a release secret scan. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 173

A simulated quota exhaustion stayed distinct from a rate limit. Credential checks and the router classified auth, entitlement, timeout, unavailable, and malformed failures. The spend preview estimated the cost and started no paid call. Two concurrent reservations kept one hold and refused the other. A repeated research query hit the same account cache and missed for the other account. A missing cell and a nonnumeric cell were counted. The chart kept both labels, the INR unit, and the plotted values. Two kilometers converted to 2000 meters, the product was 6000, and division by zero was refused.

Tested source SHA: f5533c5a3483df553371ac63b54a151de5dd77ac. Verification: ruff clean; pytest **920 passed**; contract check 1125/1125 and 280/280. Pytest digest `449d34617784ed92b177908d681a695fa4db5a3af2ebf76f3f72a28e373a6631`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1037, IMPLEMENTED_NOT_VERIFIED 1310, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

CE-066 stays open because the workbook export does not yet emit relative references or a zero-division formula. CE-067 stays open for date and Telugu label checks. CE-043 and CE-048 stay open because the fixture answers said the page was not opened. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 174

A DOCX request was refused and created no document file. A five-minute engineer deck used the short narrative, and a longer deck used the standard narrative. The slide chart kept the supplied labels and values, and a chart without values wrote no file. Speaker notes stayed distinct from the slide text, and a repeated note wrote no file.

Tested source SHA: a38f3d123a52ddc21923f6965cc2cb940157f287. Verification: ruff clean; pytest **924 passed**; contract check 1125/1125 and 280/280. Pytest digest `bcf9d697a3828209ae3a3eea00891b0e6b1510d3b91e3d3927d4e19c17c3943b`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1033, IMPLEMENTED_NOT_VERIFIED 1314, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

CE-061 stays open because the PDF exporter does not embed an image. CE-062 records the current refusal; DOCX is not an advertised export. CE-066 stays open for workbook reference formulas. CE-067 stays open for date and Telugu labels. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 175

Restart kept one updated note and the waiting message task. The other account could not read the note, and no message was sent.

Tested source SHA: e57067e4ef20884ed2460bb39ef0195d776d63f8. Verification: ruff clean; pytest **925 passed**; contract check 1125/1125 and 280/280. Pytest digest `3941a16152b89d17de7a7fbff9298630460da4f49de7609d34e72d5b2b41b5e3`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1032, IMPLEMENTED_NOT_VERIFIED 1315, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

CE-061 stays open because the PDF exporter does not embed an image. CE-066 stays open for workbook reference formulas. CE-067 stays open for date and Telugu labels. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 176

The runner environment listed no provider key names. Numbered OpenAI keys kept the gap, skipped the duplicate secret, and showed only masked hints. A shared project quota cooled the peer model and left the other project available. The Render blueprint names the Vayu engine and keeps secret values out of the file. Deployment docs name the pairing, encryption, CORS, search, and data path settings without example secrets. A fixture research brief exported a verified PDF that kept the documentation URL. The sheet total was 10, the chart kept both months, and the slide deck included those values. The draft said nothing was sent, the send waited for confirmation, and the purchase was refused.

Tested source SHA: d25e6ccf4f811de7c4348009faa2cd3244b0fc87. Verification: ruff clean; pytest **932 passed**; contract check 1125/1125 and 280/280. Pytest digest `3cbbabf6d488e3c40db091e623514c10772cf68063ee2763939d862c27f5540b`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1023, IMPLEMENTED_NOT_VERIFIED 1324, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

CE-126 stays open because the owner catalog does not record a license field. CE-061 stays open because the PDF exporter does not embed an image. CE-066 stays open for workbook reference formulas. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 177

The default workbook still emitted only the sum formula. With references enabled, independent recalculation matched the total, the relative copy, and the absolute share, and the zero-division cells stayed visible as errors. A command-like amount was refused and wrote no file. The locale workbook kept the INR amount and the date as typed values, kept the Telugu labels, and the independent display used a dot for `en-IN` and a comma for `de-DE`. A schema upgrade kept the note, the waiting task, the consumed approval, and the legacy schedule, and the pre-upgrade copy recovered those rows. The owner catalog recorded license, quota, context, and enabled status, while the cloud model capability stayed unverified. The Render blueprint and the deployment note keep inference on an external provider or the local rules engine and name no GPU. The release ledger gate also required the earlier blueprint rows to use the integration evidence class.

Tested source SHA: 7f2aa24c2dae65311361523d68132cc147fb22e6. Verification: ruff clean; pytest **937 passed**; contract check 1125/1125 and 280/280. Pytest digest `54f7f1bd79717f7bf9c3eee1f241c9eb8e16e88597e5ff573f490d9fbe0171e4`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1018, IMPLEMENTED_NOT_VERIFIED 1329, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

CE-061 stays open because the PDF exporter does not embed an image. CE-066 still needs recalculation in a compatible spreadsheet app. CE-067 still needs a visual spreadsheet render. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 178

A failed credential rotation kept the old secret, and a validated rotation served only the new secret. OpenAI, Gemini, and Anthropic fixtures converted, while unsupported adapters stayed disabled. The local router accepted text and refused vision and embeddings. An interrupted provider stage kept the partial answer and hid it from the other account. Owner usage showed the estimate and marked billing reconciliation unavailable. A contradictory desktop success was refused, and an unverified result stayed uncertain. A long PDF verified, and a cancelled generation wrote no complete file. The intelligence branch was inspected, and the Agent A branch stayed unchanged. A synthetic secret in a diff was detected, and the report kept only a redacted marker.

Tested source SHA: 99fbdf41acf54281b304892c0a5fcabda754261c. Verification: ruff clean; pytest **946 passed**; contract check 1125/1125 and 280/280. Pytest digest `ecd9d7c384f14da4d1774437ad527e71008583bf8c65cd5dfe7b08f689bab203`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1009, IMPLEMENTED_NOT_VERIFIED 1338, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

CE-027 and CE-028 stay open until an authorized NVIDIA key is available. CE-042 stays open until authorized live search can return independent domains. CE-061 stays open because the PDF exporter does not embed an image. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 179

A fixture research answer kept its claims inside the retrieved excerpts. The claim table used only those fixture URLs, the answer said the page was not opened, and a snippet-only answer stayed non-definitive. A proposed number that was absent from the sources was not asserted.

Tested source SHA: f1a2f5675c6863695bb3cc4601ce88bbfd9482df. Verification: ruff clean; pytest **947 passed**; contract check 1125/1125 and 280/280. Pytest digest `4955f7c7dc47e1f658c8794c91ae248d0c6ca799cee5b5ffaab002a1d4a17050`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1008, IMPLEMENTED_NOT_VERIFIED 1339, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

CE-043 and CE-048 stay open because the fixture answers said the page was not opened. CE-077 stays open because coding execution is not enabled and no isolated runner is present. CE-061 stays open because the PDF exporter does not embed an image. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 180

A multi-page PDF kept the Telugu line, the table rows, and the page numbers. The sandbox PNG was embedded as an image object, and a missing image wrote no PDF.

Tested source SHA: da79030f02437f0102f6f21e06c24fd8ba813b39. Verification: ruff clean; pytest **948 passed**; contract check 1125/1125 and 280/280. Pytest digest `468274e7b97accdfda8fc1ca354900e834020bef5c4b6f03d15110461216c98b`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1007, IMPLEMENTED_NOT_VERIFIED 1340, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

CE-061 still needs a visual page review. CE-043 and CE-048 stay open because the fixture answers said the page was not opened. CE-077 stays open because coding execution is not enabled and no isolated runner is present. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 181

The local fast path classified the fixture, calculated 2 plus 2, and kept the short draft at zero spend. A critical proof and a code review were refused when no strong entitled model was ready, and the local rules engine was not selected. The branch inspection now fetches the Agent A ref when a shallow checkout does not already have it. CI on `c73dcb4768ce2d72c754a76df94616cf9dc6d2af` failed because that ref was missing.

Tested source SHA: 9a9ed513096bb3bc78b532d6a3be44b99cd07678. Verification: ruff clean; pytest **950 passed**; contract check 1125/1125 and 280/280. Pytest digest `e87fb2f5b4f0442aa21385e6ec6bbfdf5bb420e99b6d795b5a3b13a1fb572b7e`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1005, IMPLEMENTED_NOT_VERIFIED 1342, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

CE-129 stays open because specialist OCR, embedding, reranking, TTS, and TinyASR performance was not independently demonstrated. CE-032 stays open because catalog refresh does not yet invalidate removed discovered IDs. CE-061 still needs a visual page review. CE-043 and CE-048 stay open because the fixture answers said the page was not opened. CE-077 stays open because coding execution is not enabled and no isolated runner is present. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 182

A research brief stopped after the research step and wrote no PDF. After restart, resume reused that checkpoint, kept one research call, and wrote one PDF. A second resume did not repeat either step. An unavailable search left the brief interrupted and wrote no file. An owner catalog snapshot invalidated a removed model ID and excluded an audio-only modality. An undocumented endpoint and an over-limit snapshot were refused. Empty refresh still reports the offline static catalog and does not guess.

Tested source SHA: c42d64b327086a040771a84636e1fd0d8c5e8716. Verification: ruff clean; pytest **953 passed**; contract check 1125/1125 and 280/280. Pytest digest `970a1e0a04f3e03810f819dace305e385d1c5e272df1052256327d3f294cd9d3`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 1003, IMPLEMENTED_NOT_VERIFIED 1344, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

CE-027 and CE-028 stay open until an authorized NVIDIA key is available. CE-129 stays open because specialist model performance was not independently demonstrated. CE-061 still needs a visual page review. CE-043 and CE-048 stay open because the fixture answers said the page was not opened. CE-077 stays open because coding execution is not enabled and no isolated runner is present. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 183

An isolated restore kept the seeded note and task, and the database integrity check passed. Backup and restore previews wrote nothing and did not claim that integrity was already proven. A flipped backup byte was refused and the original note stayed. The other account could not restore or preview the owner backup. A cancelled migration left schema version 1 and the legacy schedule title. Resume then reached schema 2 and kept that row. After a corrupt restore was refused, a valid isolated restore still kept the note and task.

Tested source SHA: e65257a1a4995583019e2bdd93afdec2e8d804db. Verification: ruff clean; pytest **960 passed**; contract check 1125/1125 and 280/280. Pytest digest `5811c209c8dd7c78f44b0ec7ebd1421cb2a430ecd1cffebf92e5ab33f8146100`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 996, IMPLEMENTED_NOT_VERIFIED 1351, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-488 stays open for independent reviewer evidence. WQ-225 through WQ-232 stay open until an authorized live search key is available. CE-027 and CE-028 stay open until an authorized NVIDIA key is available. CE-129 stays open because specialist model performance was not independently demonstrated. CE-061 still needs a visual page review. CE-043 and CE-048 stay open because the fixture answers said the page was not opened. CE-077 stays open because coding execution is not enabled and no isolated runner is present. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 184

A rollback preview listed the compatible rename and the external edit, and it moved nothing. Undo restored the unchanged file and left the edited file in place. The other account could not roll back the owner batch. A one-file limit stopped the undo and left the second rename pending. After restart, the same account resumed only that pending file, and a second account still received 404. A repeated rollback after the conflict still preserved the edit.

Tested source SHA: ea5865d97fe96d671173821260ad47f0b4fa3ac2. Verification: ruff clean; pytest **966 passed**; contract check 1125/1125 and 280/280. Pytest digest `0fe98165d183845754184300267093b570af7f68c46e76dfa881f337bde1b457`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 990, IMPLEMENTED_NOT_VERIFIED 1357, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-321 stays open because the rollback review is a joint workflow. WQ-328 stays open for independent reviewer evidence. WQ-488 stays open for independent reviewer evidence. WQ-225 through WQ-232 stay open until an authorized live search key is available. CE-027 and CE-028 stay open until an authorized NVIDIA key is available. CE-129 stays open because specialist model performance was not independently demonstrated. CE-061 still needs a visual page review. CE-043 and CE-048 stay open because the fixture answers said the page was not opened. CE-077 stays open because coding execution is not enabled and no isolated runner is present. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 185

Two opened conflicting pages kept both figures and both publication dates, and the answer stayed non-definitive. A research preview fetched nothing. A changed page was marked unavailable and its excerpt was not quoted. An injected opened page was quarantined, and the factual claim stayed. Stopping after source selection wrote no conclusion. After restart, the same account resumed those saved sources without fetching again, and the other account received 404.

Tested source SHA: 0a72c2bdce7e0ef310cbb27946a4a70cfcdf1cd4. Verification: ruff clean; pytest **973 passed**; contract check 1125/1125 and 280/280. Pytest digest `49634cda5ffff961bac03e2ca29ec69a1e125276d576408f09ff5fe8440c11eb`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 983, IMPLEMENTED_NOT_VERIFIED 1364, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-240 stays open for independent reviewer evidence. CE-043 stays open because this check opened disposable fixture pages rather than a live public source. WQ-321 stays open because the rollback review is a joint workflow. WQ-328 stays open for independent reviewer evidence. CE-027 and CE-028 stay open until an authorized NVIDIA key is available. CE-061 still needs a visual page review. CE-048 stays open because the fixture answers said the page was not opened. CE-077 stays open because coding execution is not enabled and no isolated runner is present. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 186

A research brief wrote a PDF with Answer, Table, and Sources. The parser opened it, extracted the source URL, and the page box stayed 612 by 792. The preview wrote no file. A long brief used more than one page, and an over-limit export wrote no PDF. A credential-like source string was replaced with a redacted marker. Stopping during render left no complete PDF. After restart, resume wrote one PDF and the other account could not download it.

Tested source SHA: 5efed1518cf39f70abbecc416b1d590e8c39f428. Verification: ruff clean; pytest **980 passed**; contract check 1125/1125 and 280/280. Pytest digest `ed7517de66fec5134c2b3c592959610010470fef797d6943cbf5b9b419db5664`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 976, IMPLEMENTED_NOT_VERIFIED 1371, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-248 stays open for independent reviewer evidence and a visual page audit. CE-061 still needs a visual page review. WQ-240 stays open for independent reviewer evidence. CE-043 stays open because the claim-source check opened disposable fixture pages rather than a live public source. CE-048 stays open because the fixture answers said the page was not opened. CE-027 and CE-028 stay open until an authorized NVIDIA key is available. CE-077 stays open because coding execution is not enabled and no isolated runner is present. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 187

A CSV with a blank and a negative amount analyzed and exported. The workbook SUM formula was present, and the total matched the independent sum of 12. The blank stayed counted as missing. The preview wrote no workbook. A malformed amount was refused and wrote no file. Formula text was neutralized. Stopping before the write kept the analysis. After restart, resume wrote one workbook without analyzing again, and the other account received 404.

Tested source SHA: bd4600360000b8f5716aa7fa349fe99c0b7ee5de. Verification: ruff clean; pytest **987 passed**; contract check 1125/1125 and 280/280. Pytest digest `281df91c11b93c088fe30d46a7238566b3ed0a39a5f828335d2bd1879b10fffa`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 969, IMPLEMENTED_NOT_VERIFIED 1378, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-264 stays open for independent reviewer evidence. CE-066 still needs recalculation in a compatible spreadsheet app. CE-067 still needs a visual spreadsheet render. WQ-248 stays open for independent reviewer evidence and a visual page audit. CE-061 still needs a visual page review. WQ-240 stays open for independent reviewer evidence. CE-043 stays open because the claim-source check opened disposable fixture pages rather than a live public source. CE-048 stays open because the fixture answers said the page was not opened. CE-027 and CE-028 stay open until an authorized NVIDIA key is available. CE-077 stays open because coding execution is not enabled and no isolated runner is present. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 188

A measured series produced an SVG chart and an HTML deck with the same labels and values. No PPTX was written. The preview wrote nothing. A long bullet was split and every token stayed. An invented benchmark was refused. Stopping after the chart wrote no deck. After restart, resume reused the saved chart and wrote one deck, and the other account received 404.

Tested source SHA: 0dd3bd4bcecfc2b5964691152338609d2b8f80d8. Verification: ruff clean; pytest **994 passed**; contract check 1125/1125 and 280/280. Pytest digest `41bada350bf0bda84a9245fab02d9c2ab43ab2f78cdfecaf7a27d1efb2c46f31`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 962, IMPLEMENTED_NOT_VERIFIED 1385, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-272 stays open for independent reviewer evidence and a slide contact sheet. WQ-264 stays open for independent reviewer evidence. CE-066 still needs recalculation in a compatible spreadsheet app. CE-067 still needs a visual spreadsheet render. WQ-248 stays open for a visual page audit. CE-061 still needs a visual page review. WQ-240 stays open for independent reviewer evidence. CE-043 stays open because the claim-source check opened disposable fixture pages rather than a live public source. CE-048 stays open because the fixture answers said the page was not opened. CE-027 and CE-028 stay open until an authorized NVIDIA key is available. CE-077 stays open because coding execution is not enabled and no isolated runner is present. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 189

A Telugu and Hindi sample was written as labeled UTF-8 Markdown. The file kept the original text and stated that shaping was not claimed. No PDF was written. The preview wrote nothing and did not claim shaping. A missing glyph returned a labeled fallback and wrote no PDF. An unknown font URL was refused and no download ran. A PDF request was refused because shaping is not implemented. Stopping during font load recorded the bundled font hashes and wrote no file. After restart, resume reused those hashes and wrote one Markdown file, and the other account received 404.

Tested source SHA: 20b4e69daac45d2f7317bf1bd8c7785fa5605c9c. Verification: ruff clean; pytest **1001 passed**; contract check 1125/1125 and 280/280. Pytest digest `391c5357e76fd933c1632aa068501e1d258b5173b107f3f3300f6fdf773c51b9`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 955, IMPLEMENTED_NOT_VERIFIED 1392, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-256 stays open for independent reviewer evidence and rendered page inspection. WQ-272 stays open for independent reviewer evidence and a slide contact sheet. WQ-264 stays open for independent reviewer evidence. CE-066 still needs recalculation in a compatible spreadsheet app. CE-067 still needs a visual spreadsheet render. WQ-248 stays open for a visual page audit. CE-061 still needs a visual page review. WQ-240 stays open for independent reviewer evidence. CE-043 stays open because the claim-source check opened disposable fixture pages rather than a live public source. CE-048 stays open because the fixture answers said the page was not opened. CE-027 and CE-028 stay open until an authorized NVIDIA key is available. CE-077 stays open because coding execution is not enabled and no isolated runner is present. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 190

Two HTTP workers were released together against the same planned note write. One request completed and wrote one sandbox note. The other received `duplicate_execution` and the saved lease stayed with the winner. Two concurrent note creates that shared one idempotency key returned the same note id, and the other account could not see that note.

Tested source SHA: 4a8d22fd84b0b244faa5cae4bd6a22326ab4bae7. Verification: ruff clean; pytest **1003 passed**; contract check 1125/1125 and 280/280. Pytest digest `d24d427459367ce600b7ab1b3d45a54fb3d3ab91781d7f7adf2831d7d1ecb231`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 954, IMPLEMENTED_NOT_VERIFIED 1393, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-256 stays open for independent reviewer evidence and rendered page inspection. WQ-272 stays open for independent reviewer evidence and a slide contact sheet. WQ-264 stays open for independent reviewer evidence. CE-066 still needs recalculation in a compatible spreadsheet app. CE-067 still needs a visual spreadsheet render. WQ-248 stays open for a visual page audit. CE-061 still needs a visual page review. WQ-240 stays open for independent reviewer evidence. CE-043 stays open because the claim-source check opened disposable fixture pages rather than a live public source. CE-048 stays open because the fixture answers said the page was not opened. CE-027 and CE-028 stay open until an authorized NVIDIA key is available. CE-077 stays open because coding execution is not enabled and no isolated runner is present. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 191

An account that reached its configured task cap received `task_capacity` and kept the three earlier plans. The other account could still create a plan and could not read the first account's task. Six concurrent plans against a cap of three accepted three and refused three. The synthetic queue never ran more than two jobs at once, and all four queued jobs completed.

Tested source SHA: ee3964c805a94ecb4ea7c84efdcaa19f9233815c. Verification: ruff clean; pytest **1005 passed**; contract check 1125/1125 and 280/280. Pytest digest `14637c14b047724ab37022da82722ae6d197922d4ebbd56060cd06554678fdf9`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 953, IMPLEMENTED_NOT_VERIFIED 1394, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

CE-133 stays open for Agent C joint observation. WQ-256 stays open for independent reviewer evidence and rendered page inspection. WQ-272 stays open for independent reviewer evidence and a slide contact sheet. WQ-264 stays open for independent reviewer evidence. CE-066 still needs recalculation in a compatible spreadsheet app. CE-067 still needs a visual spreadsheet render. WQ-248 stays open for a visual page audit. CE-061 still needs a visual page review. WQ-240 stays open for independent reviewer evidence. CE-043 stays open because the claim-source check opened disposable fixture pages rather than a live public source. CE-048 stays open because the fixture answers said the page was not opened. CE-027 and CE-028 stay open until an authorized NVIDIA key is available. CE-077 stays open because coding execution is not enabled and no isolated runner is present. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 192

Revoking a stored credential wrote an owner incident with a detected and contained timeline, a containment statement, and a rollback that requires a new owner-approved secret. The secret and the pairing key were absent from the incident list. The other account received 403. After restart, the same incident id was still present. A cancelled migration wrote a second incident, left schema version 1, and kept the legacy schedule title.

Tested source SHA: a299d965dd1f1d97faab775717dd3d73074a81a4. Verification: ruff clean; pytest **1007 passed**; contract check 1125/1125 and 280/280. Pytest digest `84461add83dbb92d45e4f1df93db52e613c7d226e769a8a687ce30fd1176cb49`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 952, IMPLEMENTED_NOT_VERIFIED 1395, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

CE-134 stays open for Agent C joint observation. CE-133 stays open for Agent C joint observation. WQ-256 stays open for independent reviewer evidence and rendered page inspection. WQ-272 stays open for independent reviewer evidence and a slide contact sheet. WQ-264 stays open for independent reviewer evidence. CE-066 still needs recalculation in a compatible spreadsheet app. CE-067 still needs a visual spreadsheet render. WQ-248 stays open for a visual page audit. CE-061 still needs a visual page review. WQ-240 stays open for independent reviewer evidence. CE-043 stays open because the claim-source check opened disposable fixture pages rather than a live public source. CE-048 stays open because the fixture answers said the page was not opened. CE-027 and CE-028 stay open until an authorized NVIDIA key is available. CE-077 stays open because coding execution is not enabled and no isolated runner is present. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 193

A planned command, its saved task snapshot, the audit entry, and a provider route shared one request id. The other account could not read that task or see the task id in its audit list. A command that contained a synthetic secret was refused, and the secret was absent from the refusal, the audit list, diagnostics, and the data directory.

Tested source SHA: 6d2e9c13bcc423eff05b53237addb2cdec79391f. Verification: ruff clean; pytest **1009 passed**; contract check 1125/1125 and 280/280. Pytest digest `c5735eaed4ad477a667dbaa48c5f108b8c53871daa6a59f5f192162474db3b8d`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 951, IMPLEMENTED_NOT_VERIFIED 1396, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

CE-135 stays open for the Agent A UI correlation and Agent C joint observation. CE-134 stays open for Agent C joint observation. CE-133 stays open for Agent C joint observation. WQ-256 stays open for independent reviewer evidence and rendered page inspection. WQ-272 stays open for independent reviewer evidence and a slide contact sheet. WQ-264 stays open for independent reviewer evidence. CE-066 still needs recalculation in a compatible spreadsheet app. CE-067 still needs a visual spreadsheet render. WQ-248 stays open for a visual page audit. CE-061 still needs a visual page review. WQ-240 stays open for independent reviewer evidence. CE-043 stays open because the claim-source check opened disposable fixture pages rather than a live public source. CE-048 stays open because the fixture answers said the page was not opened. CE-027 and CE-028 stay open until an authorized NVIDIA key is available. CE-077 stays open because coding execution is not enabled and no isolated runner is present. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 194

A planned task received simulated DNS, TLS, disconnect, and slow provider faults. Each fault returned a safe message, stayed within two attempts, made no network or paid call, and fell back to the local result `4`. The interrupted partial was recovered once, and a second recovery did not apply it again. The other account received 404 for the owner task.

Tested source SHA: b03b155c38f19203e8baea482e3b16cfa1e9e82c. Verification: ruff clean; pytest **1010 passed**; contract check 1125/1125 and 280/280. Pytest digest `dda300244cffc7b01747a1494fccfc119aa0ace7d847187862566321cfa93ff6`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 950, IMPLEMENTED_NOT_VERIFIED 1397, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

CE-132 stays open for Agent C joint observation. The network faults were disposable simulations, not a live DNS or TLS outage. CE-135 stays open for the Agent A UI correlation and Agent C joint observation. CE-134 stays open for Agent C joint observation. CE-133 stays open for Agent C joint observation. WQ-256 stays open for independent reviewer evidence and rendered page inspection. WQ-272 stays open for independent reviewer evidence and a slide contact sheet. WQ-264 stays open for independent reviewer evidence. CE-066 still needs recalculation in a compatible spreadsheet app. CE-067 still needs a visual spreadsheet render. WQ-248 stays open for a visual page audit. CE-061 still needs a visual page review. WQ-240 stays open for independent reviewer evidence. CE-043 stays open because the claim-source check opened disposable fixture pages rather than a live public source. CE-048 stays open because the fixture answers said the page was not opened. CE-027 and CE-028 stay open until an authorized NVIDIA key is available. CE-077 stays open because coding execution is not enabled and no isolated runner is present. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 195

The working ledger count kept the original denominators 1440, 385, and 342. Preserved retained IDs 1125 and 280 were reported separately and were not added to those denominators. Duplicate ledger IDs were rejected. The machine-readable summary left the central ledgers unchanged.

Tested source SHA: 625474741c410e9be24246c085a4656e3781595f. Verification: ruff clean; pytest **1011 passed**; contract check 1125/1125 and 280/280. Pytest digest `0ea44d433a252e5111fc9533972a9e2fe17dfcdf7f3b95de4dcef1d0df0b296d`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 949, IMPLEMENTED_NOT_VERIFIED 1398, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

CE-138 stays open for Agent C joint observation. CE-136 stays open until the complete relevant suites are run on final code. CE-137 stays open for independent audit. CE-139 stays open until the pushed SHA and final CI are checked. CE-140 stays open until the handoff is saved. CE-132 stays open for Agent C joint observation. The network faults were disposable simulations, not a live DNS or TLS outage. CE-135 stays open for the Agent A UI correlation and Agent C joint observation. CE-134 stays open for Agent C joint observation. CE-133 stays open for Agent C joint observation. WQ-256 stays open for independent reviewer evidence and rendered page inspection. WQ-272 stays open for independent reviewer evidence and a slide contact sheet. WQ-264 stays open for independent reviewer evidence. CE-066 still needs recalculation in a compatible spreadsheet app. CE-067 still needs a visual spreadsheet render. WQ-248 stays open for a visual page audit. CE-061 still needs a visual page review. WQ-240 stays open for independent reviewer evidence. CE-043 stays open because the claim-source check opened disposable fixture pages rather than a live public source. CE-048 stays open because the fixture answers said the page was not opened. CE-027 and CE-028 stay open until an authorized NVIDIA key is available. CE-077 stays open because coding execution is not enabled and no isolated runner is present. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 196

A disposable worker wrote a sandbox note and its checkpoint, then was killed before the second step finished. After restart, the same account resumed the saved task. The first step stayed completed with one execution, the remaining step finished, and only one note file remained. A second resume did not write another note. The other account received 404.

Tested source SHA: a91e414b4e5f055dc00918f3bc9bffaa0110d08b. Verification: ruff clean; pytest **1012 passed**; contract check 1125/1125 and 280/280. Pytest digest `05d2e02bc1aa5f5a33298305c7c421f442d5f32e1abd97b975964f3d7efe8b3b`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 948, IMPLEMENTED_NOT_VERIFIED 1399, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

CE-131 stays open for Agent C joint observation. AX-24.1 stays open because this check killed the worker at one checkpoint boundary, not at every critical stage. CE-138 stays open for Agent C joint observation. CE-136 stays open until the complete relevant suites are run on final code. CE-137 stays open for independent audit. CE-139 stays open until the pushed SHA and final CI are checked. CE-140 stays open until the handoff is saved. CE-132 stays open for Agent C joint observation. The network faults were disposable simulations, not a live DNS or TLS outage. CE-135 stays open for the Agent A UI correlation and Agent C joint observation. CE-134 stays open for Agent C joint observation. CE-133 stays open for Agent C joint observation. WQ-256 stays open for independent reviewer evidence and rendered page inspection. WQ-272 stays open for independent reviewer evidence and a slide contact sheet. WQ-264 stays open for independent reviewer evidence. CE-066 still needs recalculation in a compatible spreadsheet app. CE-067 still needs a visual spreadsheet render. WQ-248 stays open for a visual page audit. CE-061 still needs a visual page review. WQ-240 stays open for independent reviewer evidence. CE-043 stays open because the claim-source check opened disposable fixture pages rather than a live public source. CE-048 stays open because the fixture answers said the page was not opened. CE-027 and CE-028 stay open until an authorized NVIDIA key is available. CE-077 stays open because coding execution is not enabled and no isolated runner is present. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 197

A desktop move finished on the fake PC, then the task was cancelled before the result arrived. The original success callback kept the task cancelled, recorded the completed move, and left the later move cancelled. The duplicate callback returned 404 and the window moved only once.

Tested source SHA: 002f5cbb711324010a57546b7fc10c9150c6c31f. Verification: ruff clean; pytest **1013 passed**; contract check 1125/1125 and 280/280. Pytest digest `358557fefef8f32bfe52cb0d9303d2dab72a931b1fcea8429ee5e0eb54f4fed8`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 947, IMPLEMENTED_NOT_VERIFIED 1400, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

AX-24.3 stays open for Agent C joint observation. This check used the fake PC fixture, not a live Windows desktop. CE-131 stays open for Agent C joint observation. AX-24.1 stays open because the kill covered one checkpoint boundary. CE-138 stays open for Agent C joint observation. CE-136 stays open until the complete relevant suites are run on final code. CE-132 stays open for Agent C joint observation. CE-135 stays open for the Agent A UI correlation and Agent C joint observation. WQ-256 stays open for independent reviewer evidence and rendered page inspection. CE-066 still needs recalculation in a compatible spreadsheet app. CE-067 still needs a visual spreadsheet render. WQ-248 stays open for a visual page audit. CE-061 still needs a visual page review. CE-043 stays open because the claim-source check opened disposable fixture pages rather than a live public source. CE-048 stays open because the fixture answers said the page was not opened. CE-027 and CE-028 stay open until an authorized NVIDIA key is available. CE-077 stays open because coding execution is not enabled and no isolated runner is present. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 198

An altered copy of a saved recovery record changed the planned command text. After restart, the original plan text was restored, the diagnostic named `plan_digest_mismatch`, and the unrelated note stayed readable. The altered checkpoint bytes were not rewritten during load. The other account received 404 and saw no conflict entry.

Tested source SHA: 940b899daa3b13816bd6ebc1292ccab43389f805. Verification: ruff clean; pytest **1014 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `bc90366c82f671cfed504943d9e5fbc930f1825b0e531ba849aeb5615f6c3878`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 946, IMPLEMENTED_NOT_VERIFIED 1401, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

AX-24.4 stays open for Agent C joint observation. The earlier paused regression printed 1 skipped and was not counted. AX-24.3 stays open for Agent C joint observation. CE-131 stays open for Agent C joint observation. AX-24.1 stays open because the kill covered one checkpoint boundary. CE-138 stays open for Agent C joint observation. CE-136 stays open until the complete relevant suites are run on final code. CE-132 stays open for Agent C joint observation. CE-135 stays open for the Agent A UI correlation and Agent C joint observation. WQ-256 stays open for independent reviewer evidence and rendered page inspection. CE-066 still needs recalculation in a compatible spreadsheet app. CE-067 still needs a visual spreadsheet render. WQ-248 stays open for a visual page audit. CE-061 still needs a visual page review. CE-043 stays open because the claim-source check opened disposable fixture pages rather than a live public source. CE-048 stays open because the fixture answers said the page was not opened. CE-027 and CE-028 stay open until an authorized NVIDIA key is available. CE-077 stays open because coding execution is not enabled and no isolated runner is present. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 199

A sandbox note committed, then the execute receipt was withheld. After reconnect, the task stayed uncertain. A duplicate execute returned 400 and did not write a second note. Readback found the original note once and left the task uncertain until resume verified the existing effect without a retry. The other account received 404.

Tested source SHA: b41851a67f231258c5560a309b00217ceaa0d26f. Verification: ruff clean; pytest **1015 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `5c8e9b8ab55adfd28c060c57e8868fe790ad9c23939f7de06f9d3d90e68f7260`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 945, IMPLEMENTED_NOT_VERIFIED 1402, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

AX-05.4 stays open for Agent C joint observation. One earlier full regression skipped the public Wikipedia check and was not counted. AX-24.4 stays open for Agent C joint observation. AX-24.3 stays open for Agent C joint observation. CE-131 stays open for Agent C joint observation. AX-24.1 stays open until every critical stage is injected. CE-138 stays open for Agent C joint observation. CE-136 stays open until the complete relevant suites are run on final code. CE-132 stays open for Agent C joint observation. CE-135 stays open for the Agent A UI correlation and Agent C joint observation. WQ-256 stays open for independent reviewer evidence and rendered page inspection. CE-066 still needs recalculation in a compatible spreadsheet app. CE-067 still needs a visual spreadsheet render. WQ-248 stays open for a visual page audit. CE-061 still needs a visual page review. CE-043 stays open because the claim-source check opened disposable fixture pages rather than a live public source. CE-048 stays open because the fixture answers said the page was not opened. CE-027 and CE-028 stay open until an authorized NVIDIA key is available. CE-077 stays open because coding execution is not enabled and no isolated runner is present. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 200

Separate disposable runs exited after durable intent, after the target write, and after the receipt. Each restart reopened the journal and the sandbox independently. The intent cut kept the target unchanged and left the write pending. The target cut recovered the existing note without a second write. The receipt cut kept the completed step and finished the remaining step once. Each cut kept plan version 1, owner account, and rollback count 0. The other account received 404.

Tested source SHA: 6ebeda1b4eafbd2d03ed5ad0def510603e170a6d. Verification: ruff clean; pytest **1018 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `c85981923f1d90f2bc565ba5c801cf9e95c22a24212d3ae1ef6efbba44c20063`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 944, IMPLEMENTED_NOT_VERIFIED 1403, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

AX-24.1 stays open for Agent C joint observation. The three crash cuts are backend evidence. The full 14L outside-event matrix was not rerun. AX-05.4 stays open for Agent C joint observation. AX-24.4 stays open for Agent C joint observation. AX-24.3 stays open for Agent C joint observation. CE-131 stays open for Agent C joint observation. CE-138 stays open for Agent C joint observation. CE-136 stays open until the complete relevant suites are run on final code. CE-132 stays open for Agent C joint observation. CE-135 stays open for the Agent A UI correlation and Agent C joint observation. WQ-256 stays open for independent reviewer evidence and rendered page inspection. CE-066 still needs recalculation in a compatible spreadsheet app. CE-067 still needs a visual spreadsheet render. WQ-248 stays open for a visual page audit. CE-061 still needs a visual page review. CE-043 stays open because the claim-source check opened disposable fixture pages rather than a live public source. CE-048 stays open because the fixture answers said the page was not opened. CE-027 and CE-028 stay open until an authorized NVIDIA key is available. CE-077 stays open because coding execution is not enabled and no isolated runner is present. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 201

The existing AT-345 fixture ran on two runners. Both runs passed, two evidence files named AT-345, and the recount stayed one formal scenario. The ledger still has one AT-345 row.

Tested source SHA: e8d81994751f842eb7617054cce9ea37533d7145. Verification: ruff clean; pytest **1019 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `7a09c1a1d7cc34a395a7ddc0b46e38db3dd9391521484b031020b6709031fb55`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 943, IMPLEMENTED_NOT_VERIFIED 1404, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

CE-010 stays open for Agent C joint observation. AX-24.1 stays open for Agent C joint observation. AX-05.4 stays open for Agent C joint observation. AX-24.4 stays open for Agent C joint observation. AX-24.3 stays open for Agent C joint observation. CE-131 stays open for Agent C joint observation. CE-138 stays open for Agent C joint observation. CE-136 stays open until the complete relevant suites are run on final code. CE-132 stays open for Agent C joint observation. CE-135 stays open for the Agent A UI correlation and Agent C joint observation. WQ-256 stays open for independent reviewer evidence and rendered page inspection. CE-066 still needs recalculation in a compatible spreadsheet app. CE-067 still needs a visual spreadsheet render. WQ-248 stays open for a visual page audit. CE-061 still needs a visual page review. CE-043 stays open because the claim-source check opened disposable fixture pages rather than a live public source. CE-048 stays open because the fixture answers said the page was not opened. CE-027 and CE-028 stay open until an authorized NVIDIA key is available. CE-077 stays open because coding execution is not enabled and no isolated runner is present. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 202

A disposable broken fixture was launched as its own pytest command. The command exited 1 and kept the assertion `EXEC-014 deterministic broken fixture`. The earlier EXEC-014 digest had no matching wave record, so this rerun is the bound artifact.

Tested source SHA: ee6ffa266bb9178c11a827593de9c7e403b51479. Verification: ruff clean; pytest broken fixture exit 1; contract check 1125/1125 and 280/280. Pytest digest `816b9209de001dfa302a439392f13c35fe945db54a2004ec9d56093a8bbee8b0`. Evidence class INTEGRATION. The generator then bound the evidenced rows that were present before the CE-015 close.

The provenance generator rebuilt `docs/parallel/evidence-provenance.json` with one entry per evidenced row. Each entry names the tested commit, the runner, the commit date, the verification command, and the proof digest. The broken fixture command exited 1 again and kept the assertion text. The full regression then passed without a skip.

Tested source SHA: 54eed6aadc4312e67fa714e08b2ad899240d7643. Verification: ruff clean; pytest **1020 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `495763569e0ab0f2ba3839742a586c61d374353d518c6548cc27b1df08c728ab`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 942, IMPLEMENTED_NOT_VERIFIED 1405, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

CE-015 stays open for Agent C joint observation. The date field is the tested commit date. The generator rebuilds the manifest from the working ledger and the progress records. CE-010 stays open for Agent C joint observation. AX-24.1 stays open for Agent C joint observation. AX-05.4 stays open for Agent C joint observation. AX-24.4 stays open for Agent C joint observation. AX-24.3 stays open for Agent C joint observation. CE-131 stays open for Agent C joint observation. CE-138 stays open for Agent C joint observation. CE-136 stays open until the complete relevant suites are run on final code. CE-132 stays open for Agent C joint observation. CE-135 stays open for the Agent A UI correlation and Agent C joint observation. WQ-256 stays open for independent reviewer evidence and rendered page inspection. CE-066 still needs recalculation in a compatible spreadsheet app. CE-067 still needs a visual spreadsheet render. WQ-248 stays open for a visual page audit. CE-061 still needs a visual page review. CE-043 stays open because the claim-source check opened disposable fixture pages rather than a live public source. CE-048 stays open because the fixture answers said the page was not opened. CE-027 and CE-028 stay open until an authorized NVIDIA key is available. CE-077 stays open because coding execution is not enabled and no isolated runner is present. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 203

The five recovery commits through `cbebb68` were reachable from this branch. No bundle was present. The recovery commit was an ancestor of `origin/vayu/private-voice`. The working branch was not `main`, and the tree was clean at the regression. A tracked-source scan found no personal audio and no untriaged credential. Test fixtures and two filename false positives were triaged by path. The baseline path list named every changed path and contained no credential token.

Tested source SHA: b62623ab4fd6b3ac4056d2895007b694a33e67ca. Verification: ruff clean; pytest **1024 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `924f85124bfc9ae55eb68051cf3d3b6b70edbf69ebf44fe77e1ded15fedd430a`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 938, IMPLEMENTED_NOT_VERIFIED 1409, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

CE-001, CE-002, CE-004, and AX-01.2 stay open for Agent C joint observation. CE-003 stays NOT_RUN because exclusive writer status was not independently confirmed. CE-014 stays NOT_RUN because the Rust lockfile was not scanned. `pip-audit` on `requirements.lock` reported no known vulnerabilities, and `npm audit` reported zero issues. Those dependency results do not close CE-014. CE-015 stays open for Agent C joint observation. AX-01.1 stays open because a clean checkout build of the native desktop was not run. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 204

Every VERIFIED row kept a tested commit, the Windows runner, and an observed result. No verified row was downgraded and none was added. Each BLOCKED row was classified with a dependency, a responsible party, and a next action. The dependency order keeps provider tests, native packaging, cross-platform E2E, and staging in that sequence. All 22 baseline backend test files remain, and the modified baseline files removed no test function.

Tested source SHA: 9091dc6d31041260438fb23e886e66be582bbbd6. Verification: ruff clean; pytest **1028 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `f65f9391850b3cadc972f49deefc810e5edea021ea775ef3d8aba14e8b0731f6`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 934, IMPLEMENTED_NOT_VERIFIED 1413, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

CE-007, CE-008, CE-009, and AX-01.4 stay open for Agent C joint observation. CE-005 stays NOT_RUN because this branch must not push `vayu/private-voice`. CE-006 stays NOT_RUN because the supplied 6239-line master was not present. CE-003 stays NOT_RUN. CE-014 stays NOT_RUN because the Rust lockfile was not scanned. AX-01.1 stays open because the native desktop build was not run. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 205

The NVIDIA adapter kept the official HTTPS host and stored no hardcoded key. A zero spend limit refused paid dispatch while a local calculation still finished, and the provider counter stayed at zero. A draft reload left the delivery counter at zero. A changed recipient rejected the original confirmation and sent nothing. The PDF reading order matched the headings, and the missing image alternative stayed an explicit limitation. A video attachment returned a limitation receipt and sent nothing to a provider.

Tested source SHA: a1dc6bd7b93a652f0b48a0e01f53b0378193cf07. Verification: ruff clean; pytest **1034 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `8c5930c9b8851e208626835db067d16c02ec44facff034be5a4ed60d1ef0207e`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 928, IMPLEMENTED_NOT_VERIFIED 1419, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

CE-026, CE-064, CE-075, AX-02.4, AX-03.2, and AX-03.3 stay open for Agent C joint observation. AX-03.1 stays open because the research-and-draft workflow was not rerun in this wave. CE-006 stays NOT_RUN because the supplied 6239-line master was not present. CE-014 stays NOT_RUN because the Rust lockfile was not scanned. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 206

A fixture brief preview wrote nothing. The completed brief kept the fixture source URL and sent nothing. The deploy preview kept auto deploy off and executed no deploy. The staging preflight named the branch, a $0 estimate, health checks, rollback, and unapproved deployment. A local calculation finished while the mobile runner stayed blocked.

Tested source SHA: 57b1d0b5d8c2552a85ea5109e394846df1a61e0a. Verification: ruff clean; pytest **1038 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `e5b61a3739deacfb1c91b2e6dfb7f9a11c41464492e1c9ec74aff73e239e9519`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 924, IMPLEMENTED_NOT_VERIFIED 1423, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

AX-03.1, CE-079, CE-119, and AX-02.1 stay open for Agent C joint observation. The brief used disposable fixture pages. CE-080 stays NOT_RUN because coding execution is not enabled. CE-118 stays open because Docker is absent. CE-120 stays open until staging is approved. AX-02.2 stays open until a real failed test is captured and repaired. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 207

The handoff named the branch, the last result, and the next task. A server-only marker was absent from the desktop bundle and the health response. One VERIFIED row from each populated family matched the provenance digest. Fixture results left the VERIFIED total at 27. Each BLOCKED row kept its unavailable resource and next action. The missing native observation kept the release decision NOT READY.

Tested source SHA: 0bfdbb78b1492c80b484b3b34118a0b3d33b04ff. Verification: ruff clean; pytest **1044 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `e37a37f07f4e56db519f010fb376a27ddbb70708da117c14a2d08160d07d50b6`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 917, IMPLEMENTED_NOT_VERIFIED 1430, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

AX-01.3, AX-23.2, AX-28.1, AX-28.2, AX-29.3, AX-29.4, and AX-30.2 stay open for Agent C joint observation. One earlier full regression failed one stream resume check and skipped two Wikipedia checks. That run was not counted. The focused rerun passed, and the counted regression was skip-free. AX-23.3 stays open because the license inventory omits the bundled fonts and the speech pack. AX-30.1 stays open until every release claim is tied to one candidate SHA. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 208

A restart restored one pending confirmation, kept the delivery counter at zero, and recorded first usable input, receipt time, and duplicate effects separately. The failed stream run stayed in the defect register with its disposition and an unrun Agent C retest. The license inventory now lists the bundled fonts and states that no speech pack is installed.

Tested source SHA: 5b4f5e007b5169d8cd07f7857635e93e953599ef. Verification: ruff clean; pytest **1046 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `e6d1263b8fd88e5ac5729d764220fe2d6b15f06780044d15e8a209e45ac86360`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 915, IMPLEMENTED_NOT_VERIFIED 1432, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

AX-25.4 and AX-28.4 stay open for Agent C joint observation. AX-23.3 stays open because the missing speech pack is still an unresolved omission. A clean checkout of `f563f402ab13006504f70362d0d910e77a89a28c` installed all 37 locked backend packages and reported engine version 0.1.0. Installing only the package extras left `openpyxl` and `et_xmlfile` absent until the lockfile was installed. AX-01.1 stays open because cargo and rustc are absent, so the native desktop build was not run. AX-22.4 stays open because the Rust dependency scan is still missing. AX-30.1 stays open until every release claim is tied to one candidate SHA. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 209

Backend CI on the shallow checkout failed four checks. Provenance lookup missed commit `5686961c2a3046403c96275213a8f3a005586d67`, and the verified-row check missed commit `e0f24ece3931e46fa3e39b11cb5ecd452e059778`. The recovery ancestry check missed the same shallow history. The desktop marker scan found no files because the backend job does not build `desktop/dist`. The shared repair fetches a missing commit before the history check and scans `desktop/src` when the bundle is absent. A depth-1 clone then passed those checks. Neighboring blocked-item and dependency-order checks stayed passing on the failed CI run.

Tested source SHA: 320066978e5736f59f0439206215c423cd7dbb78. Verification: ruff clean; pytest **1046 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `f0e0d7695d2fb9a84edba4a63c35da23b3b7e0c37aaabb3a2328963f54d4410e`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 914, IMPLEMENTED_NOT_VERIFIED 1433, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

AX-02.2 stays open for Agent C joint observation. The failing references are GitHub Actions run 53247005510 and the matching shallow-history failures on run 53244212868. The passing references are the depth-1 rerun and this skip-free regression. CE-139 stays open until the remote CI result for the pushed head is observed. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 210

A restart before reminder fire kept the pending reminder. Cancel after that restart stopped the later tick. A second restart delivered the reminder once and did not repeat it. An ambiguous local time and a timezone-only edit were rejected, and the valid reminder still fired once. An owner routine stayed on the owner account and paused on request. The other account could not pause it. A selected memory entry was corrected and deleted, opt-out blocked a new save, and the other account could not delete the owner entry.

Tested source SHA: 4be9cfa6005d52ce234a78027cde5ef55c282747. Verification: ruff clean; pytest **1053 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `4ebc73bf5e2a9739a440b8ae48c04eb2028fc793c0f87a6fbde78f5695127e01`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 907, IMPLEMENTED_NOT_VERIFIED 1440, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-285, WQ-286, WQ-287, WQ-289, WQ-292, WQ-297, and WQ-300 stay open for Agent C joint observation. WQ-288, WQ-296, and WQ-304 stay NOT_RUN because they need an independent evidence review. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 211

A ten-file sandbox preview refused a duplicate destination and changed nothing. The selected rename subset kept each content hash and left the other files in place. A new file at the proposed target stopped the rename and kept both files. Traversal and a symlink escape left the source files and the outside file unchanged.

Tested source SHA: 55001f8729ee2d349827eb24cc2214dcd9528fdf. Verification: ruff clean; pytest **1057 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `e1819a03a463edb7f4387aacd0ca469d32efd6ebef582012e3044af4775ccf5d`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 903, IMPLEMENTED_NOT_VERIFIED 1444, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-305, WQ-306, WQ-307, and WQ-308 stay open for Agent C joint observation. WQ-309 stays NOT_RUN because a mid-batch cancel was not exercised. WQ-312 stays NOT_RUN because it needs an independent evidence review. WQ-313 stays NOT_RUN because bulk copy is not an available operation. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 212

The pull-request checkout is detached, so the branch ownership check saw `HEAD` instead of `cursor/intelligence-backend-3fc5`. The recovery ancestry assertion had already passed. The repair accepts a detached checkout only when the assigned branch tip is contained in HEAD. A local detached checkout passed the same check.

Tested source SHA: 6b7d4f6e732cc2ff5fef978d61518da016452a56. Verification: ruff clean; pytest **1057 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `d6e16dac9bca4380ac0aa3dcf633fe41ce6e960c7d3425434cef56aec05599c2`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 903, IMPLEMENTED_NOT_VERIFIED 1444, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

The failing reference is pull-request run 53251559313. The push run for the same head succeeded and was not used as the pull-request result. CE-139 stays open until the remote result for the repair head is observed. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 213

The desktop `Cargo.lock` was queried against OSV for 436 registry packages. The scan found medium advisory RUSTSEC-2026-0752 on zbus 5.19.2 and three unmaintained zbus companion crates. No critical or high advisory was returned. `pip-audit` and `npm audit --omit=dev` reported no known vulnerabilities. Cargo is absent, so the Windows target graph was not resolved and the native build was not run.

Tested source SHA: c844b839004f1b26b7ee3c47f63c617a7a86918c. Verification: ruff clean; pytest **1058 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `3b840d93003f6625f7c1cc46aee512f5a08876c4d1524d681fbe2c88cb3f7b66`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 902, IMPLEMENTED_NOT_VERIFIED 1445, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

CE-014 stays open for Agent C joint observation. The medium advisory stays an unresolved finding. AX-22.4 stays NOT_RUN because no confirmed critical or high bug received a reproducing test and a fix. AX-01.1 stays NOT_RUN because cargo and rustc are absent. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 214

A PDF and a CSV kept the known sample text, and the image stayed without a visual description. Inspect stored nothing and did not claim extracted text. An oversized inspect and a decompression bomb were rejected, and a malformed PDF stayed unreadable. Embedded instructions did not reveal a stored secret. Cancel before summary cleared the extracted text and blocked the later summary. A later valid CSV still extracted the sample text after the malformed file.

Tested source SHA: 2131a892ed5ed787fac0c8071d2d490099556cc4. Verification: ruff clean; pytest **1064 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `beee2479bca43a24d7f2a9c4a55bb12c9c8de82243c8a0a92c4d4f31b49eb621`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 896, IMPLEMENTED_NOT_VERIFIED 1451, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-329, WQ-330, WQ-331, WQ-332, WQ-333, and WQ-335 stay open for Agent C joint observation. WQ-334 stays NOT_RUN because a process restart returned attachment_not_found for the parsed artifact. WQ-336 stays NOT_RUN because it needs an independent evidence review. Push run 53255591063 and pull-request run 53255595940 for `ddedb0615d43c0e5a8b5dc77b3667275273f7fbe` both concluded success. Each backend job reported 1057 passed and 1 skipped. The skipped check was `test_desktop_bundle_omits_server_secrets` because the backend job does not build `desktop/dist`. A skip is not a pass, so CE-139 stays NOT_RUN. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 215

The owner added a synthetic credential, saw only a masked hint, disabled it, rotated it, and revoked it. The raw secret was absent from the responses and from the encrypted vault file, and the revoked status survived restart. The impact preview left the credential unchanged. A wrong encryption key raised InvalidToken and left the vault file unchanged. The other account could not list, write, or rotate the credential. After the wrong-key restart, the correct key still listed the credential and a later disable succeeded.

Tested source SHA: 425699f42777405be14032a6ab56917942e52b2c. Verification: ruff clean; pytest **1069 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `c4d351326213dbe53646aa0ecd01b725d9c53cc949710082d597004340523909`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 891, IMPLEMENTED_NOT_VERIFIED 1456, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-337, WQ-338, WQ-339, WQ-340, and WQ-343 stay open for Agent C joint observation. WQ-341 stays NOT_RUN because no stop control for a pending key update was exercised. WQ-342 stays NOT_RUN because resume after that stop was not exercised. WQ-344 stays NOT_RUN because it needs an independent evidence review. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 216

A typed rename preview checked the schema and bound execution to the preview approval. A wrong approval left the file in place, and the approved rename kept the content hash. Plan mode kept the typed note parameters and wrote no file. A missing destination and a wrong destination type left the source file unchanged. A raw shell command was rejected and wrote no file. Cancel after the typed proposal wrote no note. A revised destination cancelled the old approval, and a restart kept the cancelled task from writing.

Tested source SHA: a41738729aa67ebc278835250e92e23a443d9e18. Verification: ruff clean; pytest **1076 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `1be7121ea19a6c01f4ce8267d1ac99ca1996ac5e825671c1f430816699242310`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 884, IMPLEMENTED_NOT_VERIFIED 1463, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-361, WQ-362, WQ-363, WQ-364, WQ-365, WQ-366, and WQ-367 stay open for Agent C joint observation. WQ-368 stays NOT_RUN because it needs an independent evidence review. The checks used the local typed tool path. No paid model call was made. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 217

Two concurrent reservations stayed inside a small daily budget and made no paid call. A spend preview started nothing and reserved nothing. Actual usage above the reservation was recorded, and a later reserve hit the daily hard stop. The other account could not raise the budget or authorize paid fallback. A local calculation still answered after that hard stop.

Tested source SHA: 8aea889a0b5e1e6fb890350bac23c81a613f2a84. Verification: ruff clean; pytest **1081 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `61fd55c106bebedec918e651d42b4b1d33cc6f9fdf7c2131fc792c4ef9c67c84`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 879, IMPLEMENTED_NOT_VERIFIED 1468, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-369, WQ-370, WQ-371, WQ-372, and WQ-375 stay open for Agent C joint observation. WQ-373 and WQ-374 stay NOT_RUN because a reserved amount has no cancel path that releases the unused reservation. WQ-376 stays NOT_RUN because it needs an independent evidence review. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 218

A matching approval renamed the file once, and a second submit was refused. The preview left the source in place. A mismatched hash, an expired approval, and a changed target refused execution. The other account could not use the approval. Cancel before execute left the source in place. A restart after cancel kept the source and dropped the old plan. A fresh preview renamed the file after an expired approval.

Tested source SHA: 256e0500b0b2e4138aa1fdc06de8d1d1685aa509. Verification: ruff clean; pytest **1088 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `91d250e89812ed3034d6620ad9a2bc176be0a1ddf9f9f6b0a7a22ef4d4b1866e`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 872, IMPLEMENTED_NOT_VERIFIED 1475, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-377, WQ-378, WQ-379, WQ-380, WQ-381, WQ-382, and WQ-383 stay open for Agent C joint observation. WQ-384 stays NOT_RUN because it needs an independent evidence review. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 219

The owner listed only the owner note, task, and authorized file. The other account could not read that note or task. A plan preview stored no note. A revoked device could not start a new action. A guessed note id and a forged token disclosed no owner text. Cancel after re-pair wrote no sandbox note, and the revoked token stayed denied. A reused challenge and the stale token were refused, and a fresh challenge issued a new token. The re-paired device read the owner note.

Tested source SHA: f9179379ccad33b9b9c5c71f471786cb12e5682e. Verification: ruff clean; pytest **1095 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `3ef4bd46acb42e5da0cd2ef10005544b8757d342697778e47c4af9bbfb3b5465`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 865, IMPLEMENTED_NOT_VERIFIED 1482, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-385, WQ-386, WQ-387, WQ-388, WQ-389, WQ-390, and WQ-391 stay open for Agent C joint observation. WQ-392 stays NOT_RUN because it needs an independent evidence review. Push run 53263513767 and pull-request run 53263519433 for `a57936b3bec92f81162d2edb373cfa6afa98034e` both concluded success. Each backend job reported 1087 passed and 1 skipped. The skipped check was `test_desktop_bundle_omits_server_secrets` because the backend job does not build `desktop/dist`. A skip is not a pass, so CE-139 stays NOT_RUN. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 220

A killed worker kept the completed checkpoint, and resume finished the remaining step without a second note. A plan preview wrote no note and did not claim recovery. A wrong-key restart left the checkpoint bytes unchanged. The other account could not load the owner task, and a checkpoint whose task owner no longer matched its idempotency key stayed degraded. Cancel after the checkpoint wrote no note. Restart after a paused stage resumed the note once. After a corrupt checkpoint was refused, the restored file completed one write.

Tested source SHA: 4c5d2b880cf5541d0e3849e6c9ff0df3460830d5. Verification: ruff clean; pytest **1102 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `416bb99757d2d0be6a051929b6964e79f9012e326c56477f538dbd1ddc06ed4b`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 858, IMPLEMENTED_NOT_VERIFIED 1489, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-473, WQ-474, WQ-475, WQ-476, WQ-477, WQ-478, and WQ-479 stay open for Agent C joint observation. WQ-480 stays NOT_RUN because it needs an independent evidence review. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 221

The tracked working tree and pending diff were scanned, and the record did not certify all history. A synthetic secret in a disposable commit was reported by path only. Credential list, detail, and diagnostics omitted the raw secret. A repeat history scan found the same path and left that commit unchanged.

Tested source SHA: e7b845c763d60d02d0f9879b8f8d46d7680cf9c9. Verification: ruff clean; pytest **1106 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `b5791ae27666a2635cc2a453a63592b00686b39b716788ae86795deb18c55d71`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 854, IMPLEMENTED_NOT_VERIFIED 1493, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-497, WQ-499, WQ-500, and WQ-503 stay open for Agent C joint observation. WQ-498 stays NOT_RUN because a scan preview that claims nothing was not exercised as its own control. WQ-501 and WQ-502 stay NOT_RUN because a stop and resume before a history rewrite were not exercised. WQ-504 stays NOT_RUN because it needs an independent evidence review. Pull-request run 53266730639 for `6930537b0ace26faecac3cea1f5ad22c6754928a` reported 1101 passed and 1 skipped. Push run 53266726363 for the same head reported 1100 passed and 2 skipped. The skipped checks were the desktop bundle scan and, on the push run, `test_at132_current_answer_states_source_freshness`. A skip is not a pass, so CE-139 stays NOT_RUN. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 222

A move preview left the source in place and wrote no destination. A destination outside the grant and a foreign preview left the source and the outside file unchanged. A collision kept both files, and a fresh move of the clear file succeeded. A rollback preview moved nothing, and the confirmed rollback kept the edited file and restored the compatible file.

Tested source SHA: 4a167a047b1898f92b74fee792bb9ff32a6ba186. Verification: ruff clean; pytest **1110 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `b78e7504168e01524c226e07e8eadfcfa00c8ecd884d91eacf90514d603f1feb`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 850, IMPLEMENTED_NOT_VERIFIED 1497, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-311, WQ-314, WQ-316, and WQ-321 stay open for Agent C joint observation. WQ-309 and WQ-310 stay NOT_RUN because a mid-batch cancel was not exercised. WQ-313 stays NOT_RUN because bulk copy is not an available operation. WQ-315, WQ-317, WQ-318, and WQ-319 stay NOT_RUN because those move checks were not exercised. WQ-312 and WQ-320 stay NOT_RUN because they need an independent evidence review. Push run 53271609617 and pull-request run 53271614639 for `5ab2495eae7d57c3bb75a2cf83b6c12b64220a3b` both concluded success. Each backend job reported 1105 passed and 1 skipped. The skipped check was `test_desktop_bundle_omits_server_secrets` because the backend job does not build `desktop/dist`. A skip is not a pass, so CE-139 stays NOT_RUN. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 223

Bulk copy is now an approved sandbox operation. A move-and-copy preview changed no file. A selected move kept the content hash, and a later copy left each source in place. A destination that denied writes rolled the batch back with placed 0, and a fresh move succeeded after write access returned. The collision check now repeats the same rename after the colliding file is removed. Fast text and tool routes stayed on the local model, and a reasoning route refused a cheap model. A simulated timeout fell back to local rules with no paid call, and paid dispatch without permission was denied. A later route stayed local and inspectable.

Tested source SHA: 4b3fe99e42529a135c2a34ee94b9219ad1dc6bb1. Verification: ruff clean; pytest **1116 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `b331919057df14dd68a9dbd29e076aa9813f05577e878af39e41ce908e24e3b4`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 843, IMPLEMENTED_NOT_VERIFIED 1504, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-311, WQ-313, WQ-314, WQ-315, and WQ-319 stay open for Agent C joint observation. WQ-353, WQ-355, WQ-356, and WQ-359 stay open for Agent C retest. WQ-354 stays NOT_RUN because plan mode returned a generic assistant plan. WQ-357 and WQ-358 stay NOT_RUN because a stop between reasoning and review was not exercised. WQ-360 stays NOT_RUN because it needs an independent evidence review. WQ-317 and WQ-318 stay NOT_RUN because a crash after staging and before placement was not exercised. Push run 53273272072 for `99f38b59b490e2fb13f051230f6b702cf67ef707` concluded success with 1108 passed and 2 skipped. The skipped checks were `test_desktop_bundle_omits_server_secrets` and `test_at132_current_answer_states_source_freshness`. Pull-request run 53273275568 for the same head concluded success with 1109 passed and 1 skipped. A skip is not a pass, so CE-139 stays NOT_RUN. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 224

A copy now stages before placement. A disposable worker exited after that staging write and before the destination was placed. The source and an unrelated kept file stayed unchanged, and the destination was not written. Recovery validated the journal, left those files unchanged, and a later copy succeeded once.

Tested source SHA: 93a5347ecd8cc95df8619a95488dfd6d26aa029d. Verification: ruff clean; pytest **1117 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `313318585e5943b5ea01beae11b7e90be568f1709f5ee8309860da581af2cc1e`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 841, IMPLEMENTED_NOT_VERIFIED 1506, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-317 and WQ-318 stay open for Agent C joint observation. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 225

A pending vault rotation was cancelled before promotion. The other account could not cancel it. The prior masked credential stayed in place, and a later validation did not install the cancelled key. Restart kept that prior credential and its version. An unused spend reservation was cancelled, the reserved amount returned to zero, and a later complete of that reservation was refused. Restart kept the cancelled reservation released. A later completed reservation kept its consumed cost after a second restart, and cancel of that completed reservation stayed refused.

Tested source SHA: 42d3718c7fe817ca4b3ebf38d5322d7ddf265516. Verification: ruff clean; pytest **1119 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `7fc22afd928de65f13dfd8471593d16e781f498c96d832c644b1ab69b79811a8`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 837, IMPLEMENTED_NOT_VERIFIED 1510, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-341, WQ-342, WQ-373, and WQ-374 stay open for Agent C joint observation. WQ-344 and WQ-376 stay NOT_RUN because they need an independent evidence review. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 226

A bulk rename now places one destination at a time. Cancel after the first rename kept the second source in place and left the first destination written. The other account could not cancel the batch. Restart loaded the cancelled batch, previewed undo without changing files, and restored only the completed rename. A second undo was refused.

Tested source SHA: 325aa2bbf20fb6b202e8ca5bac1d89984809a111. Verification: ruff clean; pytest **1120 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `6e7caf8ef9014ed83648e015ebf69476109f69bfcaaed8d4dfa116f5a31dfc79`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 835, IMPLEMENTED_NOT_VERIFIED 1512, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-309 and WQ-310 stay open for Agent C joint observation. WQ-312 stays NOT_RUN because it needs an independent evidence review. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 227

A route preview proposed the local fast route and the calculator tool route, and it refused a cheap reasoning model. The preview did not exercise the route and spend stayed zero. A later route still selected the local model. A hygiene preview listed the tracked tree and pending diff, claimed neither a clean history nor absent secrets, and left the working tree unchanged. The other account could not open that preview.

Tested source SHA: c996a992da4d89d6ee1eca422742f1460908e609. Verification: ruff clean; pytest **1122 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `a0b9069daf6e11052890aeb90d05f600f44e1badaa28ebea9bede750faa493bd`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 833, IMPLEMENTED_NOT_VERIFIED 1514, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-354 stays open for Agent C retest. WQ-498 stays open for Agent C joint observation. WQ-357 and WQ-358 stay NOT_RUN because a stop between reasoning and review was not exercised. WQ-501 and WQ-502 stay NOT_RUN because a stop and resume before a history rewrite were not exercised. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 228

A parsed attachment now persists in an encrypted store. Restart resumed the extracted text after the integrity check passed, and the other account could not read it. The summary used that text and made no provider call. A tampered store refused to start and stayed unreadable.

Tested source SHA: 59d4889b9ec3be78dfba9f05c5d350cb575f30af. Verification: ruff clean; pytest **1123 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `38dd2f943d326e6c12c730d7e54acd6e42d10c58ff6c70b5741c5460a5b029d4`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 832, IMPLEMENTED_NOT_VERIFIED 1515, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-334 stays open for Agent C joint observation. WQ-336 stays NOT_RUN because it needs an independent evidence review. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 229

A routine preview named the cadence, the command scope, and the stop condition, and it created no routine. A memory preview named the selected entry and left its stored value unchanged. The other account previewed the same key and received no owner value.

Tested source SHA: 2fb3ea6d604aa645cf0cf03d5d6b1046bab993c0. Verification: ruff clean; pytest **1125 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `df1d2670974666f80c4536dead059dd48a0455732150fcdb30a856083fe1a214`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 830, IMPLEMENTED_NOT_VERIFIED 1517, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-290 and WQ-298 stay open for Agent C joint observation. WQ-291, WQ-293, WQ-294, WQ-295, WQ-299, WQ-301, WQ-302, and WQ-303 stay NOT_RUN because those routine and memory fault, stop, and resume controls were not exercised. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 230

A deletion preview now binds the selected memory entry. A later edit of that entry refused the stale delete, kept the edited value, and asked for a new preview. Stop during an authorized delete kept the preference and reported the delete unfinished. Restart resumed that saved stop, reported that the delete had not completed, and left the preference. A fresh preview after the conflict deleted only the selected entry, and opt-out still blocked a new save.

Tested source SHA: 2eaed5a243154d95173907f0e474509d70dfa56f. Verification: ruff clean; pytest **1128 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `99eb06505390701373682e3f050ac122e5eaa194e5cf342acc39b5d3b388f629`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 826, IMPLEMENTED_NOT_VERIFIED 1521, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-299, WQ-301, WQ-302, and WQ-303 stay open for Agent C joint observation. WQ-291, WQ-293, WQ-294, and WQ-295 stay NOT_RUN because those routine fault, stop, and resume controls were not exercised. WQ-304 stays NOT_RUN because it needs an independent evidence review. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 231

A routine tick now runs only the calling account's active daily routine. A missing source saved a failure, wrote no draft, and waited before retry. After the source returned, the retry wrote one draft, and a second tick did not write it again. Pause stopped the next day's run. Stop after preparation left no draft, and resume of that cancelled run wrote nothing. A separate prepared run resumed within its deadline and wrote the draft once. Resume after the deadline was refused.

Tested source SHA: 1b174ac3e90cb8864a2e65e46bdabcbacab71c57. Verification: ruff clean; pytest **1131 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `0b4cccd0bf9ed8abf7a72f8a257bd663a94650ea6e9c22c5c1ee99c01a74dbd9`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 822, IMPLEMENTED_NOT_VERIFIED 1525, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-291, WQ-293, WQ-294, and WQ-295 stay open for Agent C joint observation. WQ-296 stays NOT_RUN because it needs an independent evidence review. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 232

A local reasoning stage finished without a paid call. Stop between reasoning and review left the review unapplied. Restart reused that reasoning stage, refused a changed dependency, and applied the review once. A hygiene plan stopped before any history rewrite, refused the rewrite, and resumed as an owner-review plan with no force push. The disposable repository head stayed unchanged.

Tested source SHA: ae4b78090ca9a05a7ac2ad3df0962e79d6c7388b. Verification: ruff clean; pytest **1134 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `e2d6fa7f6df691a70d0f5fa4d101b50ef3e7799a82d9d2f39da6904819cb9fdb`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 818, IMPLEMENTED_NOT_VERIFIED 1529, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-357 and WQ-358 stay open for Agent C retest. WQ-501 and WQ-502 stay open for Agent C joint observation. WQ-360 and WQ-504 stay NOT_RUN because they need an independent evidence review. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 233

A research query returned a live public page. That selected page was opened through the safe fetcher, and a redirect to a private address was refused. HANDOFF names the branch, the tested source, the completed pytest gate, and the blockers. A first full regression skipped one Wikipedia check. A skip is not a pass. The recorded run is the later skip-free regression.

Tested source SHA: 232d52642f0cd3f8a8816d7ad7cf14b015b9c422. Verification: ruff clean; pytest **1136 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `00ca8d2fe58a7ae01f00b5d5bb2a4a7e878db1cc489dad7b5c94859771745bbb`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 816, IMPLEMENTED_NOT_VERIFIED 1531, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

CE-043 stays open for Agent C retest. R52.01 stays open for Agent C joint observation. Wave 230 remote backend jobs reported 1127 passed and 1 skipped, and the skip was `test_desktop_bundle_omits_server_secrets`. CE-139 stays open. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Repair wave 234

A transient Wikipedia error is retried before research reports unavailable. A persistent Wikipedia error still returns no fabricated citations. The selected returned page opened again and a private redirect was refused. Health stayed responsive during the 600 ms research delay. The health sample used its own client so the measurement is the server and not a shared client.

Tested source SHA: 5cd226ed2443513091f37d54a2a42d10d8d16c17. Verification: ruff clean; pytest **1137 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `1b096c774b968b8945f36fbe013a300fb5f96fd1981a555fa6ef977ad977cb87`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 816, IMPLEMENTED_NOT_VERIFIED 1531, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

CE-043 stays open for Agent C retest. EXEC-283 stays open for Agent C retest. Remote CI for `c007892` failed CE-043 on one backend job and EXEC-283 on the other. A skip is not a pass. CE-139 stays open. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Pause checkpoint

Work is paused. The last pushed head before the unfinished files is `7ab6de74b03b0299be84ba525ba63393d550de09`. Wave 234 recorded tested source `5cd226ed2443513091f37d54a2a42d10d8d16c17`, pytest **1137 passed**, 0 skipped, digest `1b096c774b968b8945f36fbe013a300fb5f96fd1981a555fa6ef977ad977cb87`. That digest was recorded by the earlier wave and was not re-run for this pause. Ledger counts on that head stay NOT_RUN 816, IMPLEMENTED_NOT_VERIFIED 1531, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

Unfinished work is saved and is not ledgered. The interrupted files are `backend/vayu_engine/api/app.py`, `backend/vayu_engine/tools/external_form.py`, and `backend/tests/test_wq_external_form_exec.py`. They add a synthetic external-form preview and approval path for WQ-217. No full suite was run on those unfinished files. WQ-217 stays NOT_RUN until that regression finishes. Later commits after the earlier pause head `d2507e20f57c177901b88227de475b68e038741a` were left in place.

## Repair wave 235

A synthetic external form preview named the recipient and contents and sent nothing. Submit without authorization wrote no receipt. The matching approval wrote one test receipt, and a replay wrote nothing. Changed contents and an expired confirmation returned a new preview. Cancel while waiting survived restart, and the other account could not resume it. A fresh approval after the stale reject wrote one recovered receipt. The destination stayed the local test outbox.

Tested source SHA: 5f5378ffbd21c78f9f27f06af8080bd4e4d98593. Verification: ruff clean; pytest **1143 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `cecefa4f5713f61320c9c49b4962caf94ca2635c647a522f7899f22a054c9bd6`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 809, IMPLEMENTED_NOT_VERIFIED 1538, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

WQ-217 through WQ-223 stay open for Agent C joint observation. WQ-224 stays NOT_RUN because it needs an independent evidence review. A skip is not a pass. CE-139 stays open. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Pause after wave 235

The pause is still in force. Wave 235 was pushed after the pause head `6b56fd5a7d402f94563132fa6fc9095e218a3a9c`. Those later commits were left in place. The wave 235 digest was recorded on that wave and was not re-run for this pause. Release stays **NOT READY**.

## Repair wave 236

A software API question selected the official Python documentation page. The safe fetcher opened that page. The answer used the opened documentation and did not keep the search snippet that said the json module does not exist. A later fetch of the same official URL retrieved the page text.

Tested source SHA: 929678839d47511747383b7c1d3c91c21ee3d3b6. Verification: ruff clean; pytest **1144 passed**, 0 skipped; contract check 1125/1125 and 280/280. Pytest digest `b83081c8df55950c3b912dee7578245a914daaec62904e10c6dffe277b92173e`. Evidence class INTEGRATION. Ledger after this wave: NOT_RUN 808, IMPLEMENTED_NOT_VERIFIED 1539, VERIFIED 27, BLOCKED 6. Release stays **NOT READY**.

CE-048 stays open for Agent C retest. A skip is not a pass. CE-139 stays open. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Pause after wave 236

The pause is still in force. No resume instruction was given. Wave 236 and the later local commit were left in place. The wave 236 digest was recorded on that wave and was not re-run for this pause. Remote CI on `569d98b0899243908bcd262aeb8afee7c18b7136` was reported as 1143 passed and 1 skipped. A skip is not a pass. Release stays **NOT READY**.

## Transfer checkpoint

Work is paused for a safe transfer. The tested revision is `17d9e355872d07bc63d279f0d801c2c403cbb9f3`. The transfer record commit is `38a7e1875aee57b93f84cf5e44afb76daa46399b`. Local regression: ruff clean; contract check 1125/1125 and 280/280; pytest **1146 passed**, 0 skipped. Pytest digest `6ec9f376ea6b4c9fb31f4dc6371a92a26586389b7f0708ea50df8bdf4c7aeaeb`. Remote backend jobs on that revision reported 1145 passed and 1 skipped. The skip was `test_desktop_bundle_omits_server_secrets`. A skip is not a pass. CE-139 stays NOT_RUN. The transfer tip `09aff8bd463d6a683bd7a3b199625aa919f95d8a` had a pull-request backend job of 1145 passed and 1 skipped, and a push backend job of 1 failed, 1144 passed, and 1 skipped. The failure was `test_exec285_disconnect_resume_matches_the_stored_task` with `stream_not_found`. A later local rerun of that one test passed and does not erase the remote failure. CE-139 stays NOT_RUN.

Working ledger: NOT_RUN 808, IMPLEMENTED_NOT_VERIFIED 1539, VERIFIED 27, BLOCKED 6. Lead rows: NOT_RUN 185, IMPLEMENTED_NOT_VERIFIED 1519, VERIFIED 27, BLOCKED 6. Support rows: NOT_RUN 623, IMPLEMENTED_NOT_VERIFIED 20. AT-166 stays NOT_RUN because the later documentation commit did not use authorized search. BX-144 stays NOT_RUN because the release scan was not finished. The working tree had no uncommitted product changes. `HANDOFF.md` is the self-contained transfer record. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`. Release stays **NOT READY**.

## Continuation after transfer

Work continued after the explicit continue instruction. Product commit `865201322d599d0ebc0ad94c0a7271469c2d99fc` recorded the command stream id before the first event, bound authorized attachments to commands and streams, and limited research source links to http and https. Local regression: ruff clean; contract check 1125/1125 and 280/280; pytest **1149 passed**, 0 skipped. Pytest digest `da20c5a185bc6daf7f6a1b65f427183078c111e0e922f61f9bf796ca3dede1e8`. A skip is not a pass. Edge displayed a malformed research title and snippet as text and did not activate the javascript source link. AT-140 stays open for Agent C retest. R07.02 stays open for Agent A composer controls and Agent C retest. The release scan finished without printing secret values. BX-144 stays NOT_RUN because two dockerbuild artifacts still contain signed registry URLs. CE-139 stays NOT_RUN until the pushed head has a skip-free remote backend result.

Working ledger: NOT_RUN 806, IMPLEMENTED_NOT_VERIFIED 1541, VERIFIED 27, BLOCKED 6. Lead rows: NOT_RUN 184, IMPLEMENTED_NOT_VERIFIED 1520, VERIFIED 27, BLOCKED 6. Support rows: NOT_RUN 622, IMPLEMENTED_NOT_VERIFIED 21. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`. Release stays **NOT READY**.

## Observation wave after the attachment stream

Product code did not change. Tested source stays `865201322d599d0ebc0ad94c0a7271469c2d99fc`. LAN HTTPS used TLS 1.3 with bearer tokens and no cookie. A saved vault file stayed encrypted. Edge cleared the owner secret field after Clear and after Save. Official Tavily and Brave search documentation and terms were read, and no live search query was sent. Support checks covered the capability matrix, task ids, stream history, bundle secret names, memory secret rejection, note isolation, CORS, client storage, and notification coalescing.

Observation digest `e40c97867a8ba6000b07657b96e6698424b0d2d9230e4a76c8ece0acde145543`. A later check kept a Slack send awaiting confirmation, blocked Open Bitwarden, refused an expired pairing challenge, refused a wrong-account redeem, and denied a revoked session. A later check created, edited, and deleted a reminder, and a recipient change invalidated the prior approval. A later client check hid Owner AI Vault for the ordinary account while credential list and write stayed 403. The built client streamed a calculation and showed 13. A negative sample of five tests passed with 0 skipped. Working ledger: NOT_RUN 758, IMPLEMENTED_NOT_VERIFIED 1589, VERIFIED 27, BLOCKED 6. Lead rows: NOT_RUN 174. Support rows: NOT_RUN 584. VERIFIED stays 27. Agent C retest stays open. BX-144, CE-139, AT-166, R160.04, R58.07, R35.09, and R125.06 stay open. Central ledgers were not rewritten. Release stays **NOT READY**.

## Resume instructions

Continue on `cursor/intelligence-backend-3fc5`. Do not merge, deploy, publish, or modify Agent A's branch. Do not restart the project. Read the continuation record at the top of `HANDOFF.md` before the next package. Push only this branch and update PR #2 without changing the title.

1. Stay on `cursor/intelligence-backend-3fc5` and confirm the pause commit is the branch tip.
2. From `backend`, run ruff, `python ../scripts/check_contract.py`, and `python -m pytest -q -rs`. Record the SHA-256 of pytest stdout plus stderr. A skip is not a pass.
3. Keep AT-140 and AT-141 open. Keep AT-150 open while personal calendar writes complete without approval. Keep AT-237 through AT-239 and EXEC-211 through EXEC-216 open for native folder grants. Keep EXEC-226 open until a compatible spreadsheet recalculates the total. Keep EXEC-236 NOT_RUN until a bounded runner exists. Keep live Tavily or Brave checks, paid usage, native UI, and blocked deployment rows explicitly marked.
4. Continue only after an explicit continue instruction. Push only this branch and update PR #2 without changing the human title `Agent B: notes, account isolation, reminder commands`.
5. After resume, the next offline package is the next independently executable Agent B row. Do not rewrite the central ledgers. Do not mark CE-015 VERIFIED from the backend manifest alone. Do not mark CE-010 VERIFIED from the recount alone. Do not mark AX-24.1 VERIFIED from the backend crash cuts alone. Do not mark AX-05.4 VERIFIED from the backend fixture alone. Do not mark AX-24.4 VERIFIED from the backend restart alone. Do not mark AX-24.3 VERIFIED from the fake PC fixture alone. Do not mark CE-131 VERIFIED from the backend kill alone. Do not mark CE-138 VERIFIED from the count script alone. Do not mark CE-132 as a live network outage. Do not mark WQ-256 from text extraction alone.

Rollback: reset cursor/intelligence-backend-3fc5 to caf5fb63cc7f546c77072e76631d86d7ad40d736. Do not merge.
