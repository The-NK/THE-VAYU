# Agent B continuation after transfer · NOT READY

Work continued on `cursor/intelligence-backend-3fc5` after the explicit continue instruction. Nothing was merged and nothing was deployed. No paid inference was used. Release stays **NOT READY**. Central ledgers were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## Latest observation wave

Product code did not change. Tested source stays `865201322d599d0ebc0ad94c0a7271469c2d99fc`. The earlier local regression remains pytest **1149 passed**, 0 skipped, digest `da20c5a185bc6daf7f6a1b65f427183078c111e0e922f61f9bf796ca3dede1e8`. A skip is not a pass.

LAN HTTPS on this host used TLS 1.3. Bearer tokens were required and no cookie was set. A saved vault file stayed encrypted. Edge cleared the owner credential field after Clear and after Save. Official Tavily and Brave search documentation and terms were read. The adapters already use the documented endpoints and auth headers. No live search query was sent.

A Slack send stayed awaiting confirmation. Open Bitwarden returned blocked. An expired pairing challenge returned 410. A challenge issued to the owner was refused for the other account. A revoked session returned 401. A reminder was created, edited, and deleted. A recipient change invalidated the prior approval.

A later client check hid Owner AI Vault for the ordinary account while credential list and write stayed 403. The built client streamed a calculation and showed 13. A negative sample of five tests passed with 0 skipped. Approval expiry, pairing replay, reminder tick dedupe, and ambiguous-contact clarification were observed on the same product revision.

Working ledger: NOT_RUN 758, IMPLEMENTED_NOT_VERIFIED 1589, VERIFIED 27, BLOCKED 6. Lead rows: NOT_RUN 174, IMPLEMENTED_NOT_VERIFIED 1530, VERIFIED 27, BLOCKED 6. Support rows: NOT_RUN 584, IMPLEMENTED_NOT_VERIFIED 59. VERIFIED stays 27. Agent C retest stays open. BX-144 stays NOT_RUN while two dockerbuild artifacts contain signed registry URLs. CE-139 stays NOT_RUN until the pushed head has a skip-free remote backend result. AT-166 stays NOT_RUN because authorized search was not used. R160.04 stays NOT_RUN because requirements R126 through R160 are not yet mapped to specific tests. R58.07 stays NOT_RUN because catalog refresh stayed offline and did not call a provider. R35.09 stays NOT_RUN because an offline device was not observed. R125.06 stays open because native and Android client paths were not observed.

## Current revision

- Branch tip before this record: `82f1cdf8c6a11b38eef8532ea06fecff27cfd5bc`
- Tested product revision: `865201322d599d0ebc0ad94c0a7271469c2d99fc`
- Previous compatible tip: `9d66cc9298c6a7e37a546b3356bdaa9cc73787af`
- Transfer checkpoint: `09aff8bd463d6a683bd7a3b199625aa919f95d8a`
- Pull request: https://github.com/The-NK/THE-VAYU/pull/2
- Pull request title, which must stay unchanged: `Agent B: notes, account isolation, reminder commands`

## Tested result on `865201322d599d0ebc0ad94c0a7271469c2d99fc`

Local counted regression on this Windows server, with Gemini keys unset and `desktop/dist` present:

- ruff clean
- contract check 1125/1125 and 280/280
- pytest **1149 passed**, 0 skipped
- pytest digest `da20c5a185bc6daf7f6a1b65f427183078c111e0e922f61f9bf796ca3dede1e8`

A skip is not a pass. The earlier remote failure of `test_exec285_disconnect_resume_matches_the_stored_task` on `09aff8b` is not erased by this local run. The stream id is now recorded before the first event, and a resume during an unfinished stream returns `stream_in_progress`.

Edge opened the built client and displayed a malformed research title and snippet as text. The javascript source link was not activated. AT-140 stays open for Agent C retest. Commands and streams accepted multiline text, a voice hint, and an authorized attachment. A foreign attachment returned 404. A cancelled attachment was refused. R07.02 stays open for Agent A composer controls and Agent C retest.

## Ledger counts

Working ledger `docs/parallel/intelligence-ledger.csv` has 2380 rows.

All rows: NOT_RUN 758, IMPLEMENTED_NOT_VERIFIED 1589, VERIFIED 27, BLOCKED 6, FAILED 0.

Lead rows: NOT_RUN 174, IMPLEMENTED_NOT_VERIFIED 1530, VERIFIED 27, BLOCKED 6.

Support rows: NOT_RUN 584, IMPLEMENTED_NOT_VERIFIED 59.

VERIFIED stays 27. Do not mark a joint row VERIFIED from backend evidence alone. Agent C retest stays open.

## BX-144 scan

The release scan finished without printing secret values. The current tree, `desktop/dist`, 5517 history blobs from the earlier history pass, 500 branch CI logs, and 1175 Actions artifacts were scanned. No GitHub release exists. Configured provider keys were absent. Two dockerbuild artifacts contain signed registry URLs. The pattern hits were inside those signatures. BX-144 stays NOT_RUN while those signed artifact URLs remain. CE-139 stays NOT_RUN until the pushed head has a skip-free remote backend result. Backend CI now builds `desktop/dist` before pytest. That change is not yet a remote result.

## Still open

AT-166 stays NOT_RUN because authorized search was not used. Live search, NVIDIA, Gemini paid checks, Docker, staging, native UI, missing master rows, independent review, and Agent C retest stay open. BLOCKED stay R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06.

Shared interface for Agent A: `POST /commands` and `POST /commands/stream` accept optional `attachment_ids`. The desktop client `stream()` accepts an optional attachment id list. Agent A branches were not modified.

---

# Agent B transfer checkpoint · NOT READY

This is a safe transfer checkpoint. Work is paused. Nothing was merged and nothing was deployed. No paid inference was used. Release stays **NOT READY**. Do not restart the project. Do not start another package until an authorized agent is told to continue.

## Exact revision

- Branch: `cursor/intelligence-backend-3fc5`
- Pull request: https://github.com/The-NK/THE-VAYU/pull/2
- Pull request title, which must stay unchanged: `Agent B: notes, account isolation, reminder commands`
- Base branch: `cursor/native-desktop-control-31a3` at `caf5fb63cc7f546c77072e76631d86d7ad40d736`
- Tested revision: `17d9e355872d07bc63d279f0d801c2c403cbb9f3`
- Transfer record commit: `38a7e1875aee57b93f84cf5e44afb76daa46399b`. A later commit only names that SHA. Confirm the branch tip with `git rev-parse HEAD` after fetch. The working tree was clean before the transfer record. There were no uncommitted product changes to save.
- Last recorded product wave before the later documentation commit: wave 236 tested source `929678839d47511747383b7c1d3c91c21ee3d3b6`, evidence head `569d98b0899243908bcd262aeb8afee7c18b7136`

## Tested result on `17d9e355872d07bc63d279f0d801c2c403cbb9f3`

Local counted regression on this Windows server, with `GEMINI_API_KEY` and `GEMINI_API_KEY_1` unset and `desktop/dist` present:

- ruff clean
- contract check 1125/1125 and 280/280
- pytest **1146 passed**, 0 skipped
- pytest digest `6ec9f376ea6b4c9fb31f4dc6371a92a26586389b7f0708ea50df8bdf4c7aeaeb`

The digest is the SHA-256 of the raw pytest stdout plus stderr bytes. A skip is not a pass.

Remote CI on the same revision concluded success on both backend jobs. Each job reported **1145 passed and 1 skipped**. The skip was `tests/test_release_gates.py::test_desktop_bundle_omits_server_secrets` because the backend job does not build `desktop/dist`. A skip is not a pass. CE-139 stays NOT_RUN.

The transfer tip `09aff8bd463d6a683bd7a3b199625aa919f95d8a` is not a clean remote result. The pull-request backend job reported **1145 passed and 1 skipped**. The push backend job reported **1 failed, 1144 passed, and 1 skipped**. The failure was `tests/test_recovery_resource_exec.py::test_exec285_disconnect_resume_matches_the_stored_task` with `stream_not_found` after the disconnect resume lookup. The skip on both jobs was `test_desktop_bundle_omits_server_secrets`. A later local rerun of that one test passed. That rerun does not erase the remote failure. A skip is not a pass. CE-139 stays NOT_RUN. The transfer pause was left in place, and the stream test was not changed.

Focused local check of `tests/test_at166_exec.py` and `tests/test_ce048_exec.py` reported 3 passed. That focused run is not the ledger gate.

## Ledger counts

Working ledger `docs/parallel/intelligence-ledger.csv` has 2380 rows. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten.

All rows: NOT_RUN 808, IMPLEMENTED_NOT_VERIFIED 1539, VERIFIED 27, BLOCKED 6, FAILED 0.

Lead rows, 1737: NOT_RUN 185, IMPLEMENTED_NOT_VERIFIED 1519, VERIFIED 27, BLOCKED 6.

Support rows, 643: NOT_RUN 623, IMPLEMENTED_NOT_VERIFIED 20, VERIFIED 0, BLOCKED 0.

BLOCKED stay R76.05, R94.05, R122.03, R122.07, R142.01, and R159.06. VERIFIED stays 27. Original denominators stay R 1440, AT 385, EXEC 342. Do not mark a joint row VERIFIED from backend evidence alone. Agent C retest stays open.

## What the later commits did and did not close

Commit `fc687d218fce4195a04ad8a590a606daa02ea6c9` opens a named Python library documentation page and can state the version from the opened title, or state that the page did not name a version. AT-166 stays NOT_RUN. The acceptance text requires authorized search and finding the official documentation. The new path sets `general_web_search_used` to false and builds the `docs.python.org` URL from the question. That is not authorized search.

Commit `17d9e355872d07bc63d279f0d801c2c403cbb9f3` recorded a pause. The working ledger was not updated for AT-166.

CE-048 stays IMPLEMENTED_NOT_VERIFIED and open for Agent C retest.

## Unfinished package

BX-144 stayed NOT_RUN. A partial scan was started and was not recorded as evidence. Public branch tips scanned before the later commits had no untriaged credential pattern. A history scan of 5282 text blobs from the public branches fetched at that time also had no untriaged credential pattern. The current branch tip, 463 files, had no untriaged credential pattern. `desktop/dist` and one earlier backend CI log had no untriaged credential pattern. A configured provider key was absent from tracked files, `desktop/dist`, and the inspected CI logs. The value was not printed. The historical binary-blob scan did not finish. Logs and release artifacts were not fully scanned. Do not convert BX-144 from this partial scan.

## Remaining lead NOT_RUN queue

185 lead rows remain NOT_RUN:

R02.05, R36.04, R46.04, R52.03, R52.08, R53.06, R55.06, R56.01, R56.06, R56.08, R58.07, R72.06, R75.09, R78.01, R78.02, R78.07, R86.09, R89.05, R91.06, R94.06, R95.04, R95.07, R96.04, R104.04, R109.08, R125.01, R125.03, R125.04, R125.05, R125.06, R125.08, R125.09, R160.04, AT-094, AT-102, AT-140, AT-160, AT-161, AT-163, AT-164, AT-166, AT-167, AT-168, AT-169, AT-204, AT-210, AT-214, AT-270, AT-277, AT-280, AT-307, AT-329, AT-367, AT-381, AT-382, AT-385, EXEC-025, EXEC-068, EXEC-236, EXEC-296, EXEC-297, EXEC-300, EXEC-307, EXEC-308, EXEC-309, EXEC-310, EXEC-313, EXEC-314, EXEC-315, EXEC-316, EXEC-317, EXEC-318, EXEC-325, EXEC-335, EXEC-342, CE-003, CE-005, CE-006, CE-027, CE-028, CE-029, CE-042, CE-077, CE-080, CE-118, CE-120, CE-129, CE-136, CE-137, CE-139, CE-140, BX-003, BX-004, BX-006, BX-008, BX-009, BX-011, BX-012, BX-042, BX-043, BX-067, BX-075, BX-085, BX-096, BX-097, BX-109, BX-112, BX-144, BX-145, BX-147, BX-151, BX-153, BX-154, BX-157, BX-158, BX-159, BX-160, BX-161, WQ-224, WQ-225, WQ-226, WQ-227, WQ-228, WQ-229, WQ-230, WQ-231, WQ-232, WQ-240, WQ-248, WQ-256, WQ-264, WQ-272, WQ-280, WQ-288, WQ-296, WQ-304, WQ-312, WQ-320, WQ-328, WQ-336, WQ-344, WQ-345, WQ-346, WQ-347, WQ-348, WQ-349, WQ-350, WQ-351, WQ-352, WQ-360, WQ-368, WQ-376, WQ-384, WQ-392, WQ-480, WQ-488, WQ-489, WQ-490, WQ-491, WQ-492, WQ-493, WQ-494, WQ-495, WQ-496, WQ-504, WQ-513, WQ-514, WQ-515, WQ-516, WQ-517, WQ-518, WQ-519, WQ-520, WQ-521, WQ-522, WQ-523, WQ-524, WQ-525, WQ-526, WQ-527, WQ-528, AX-01.1, AX-22.4, AX-23.3, AX-30.1.

Keep these honest until their own evidence exists:

- AT-166 needs authorized search, an opened official page, and a matching version or a stated unknown.
- AT-164, AT-167, AT-168, AT-169, CE-042, BX-067, BX-109, EXEC-068, and EXEC-325 need authorized live search. Wikipedia-only search is not general search. Tavily and Brave keys were not configured for this checkpoint.
- CE-139 needs a skip-free remote result for the pushed head.
- AT-140 needs a frontend sanitization check. AT-141 stays open for UI evidence.
- R55.06 needs browser routing and frontend visibility that do not replace server authorization. A backend 403 alone is not that row.
- R36.04, R46.04, and R56.08 need secure transport or encryption in transit observed. A cookie-only 401 is not enough.
- R52.03 needs stable acceptance IDs in both the tests and the evidence manifest. Do not invent IDs.
- R52.08 must not invent a calendar ETA.
- BX-003 and BX-157 need the complete master and the original denominators. The complete master is not in this checkout. CE-006 stays open for the same missing master.
- BX-008 needs copied-code and license provenance. The product LICENSE file is absent.
- BX-145 needs an owner-approved region and branch. Staging is not authorized.
- BX-112, WQ-224, and the other reviewer rows need an independent reviewer.
- EXEC-236 and CE-077 stay NOT_RUN while coding execution is disabled and no isolated runner exists.
- EXEC-307 through EXEC-318 stay open until staging is authorized.
- AT-094 stays open because Docker is not installed.
- AX-01.1 stays open because the native desktop build was not run. cargo and rustc were absent earlier.
- CE-027, CE-028, and BX-096 need an authorized NVIDIA key.
- EXEC-025 needs an authorized Gemini check. Do not spend paid quota.
- R75.09 and final review rows stay open while required blockers remain.

The next independently executable package, only after an explicit continue instruction, is the unfinished BX-144 release scan if it can be finished without exposing secret values. Do not treat the partial scan above as a pass.

## Dependencies

Coordinate only through the shared GitHub repository. Do not overwrite another agent's branch.

- Agent A baseline branch `cursor/native-desktop-control-31a3` remains `caf5fb63cc7f546c77072e76631d86d7ad40d736`. Do not modify it.
- Agent A product branch `cursor/native-product-agent-a-3c3f` was `4b458602cf602110efeb434aeb7ed0cbe46b52da`.
- Agent A product branch `cursor/native-product-agent-a-be14` was `565e89338234d72db7475333c348bc9fdefd59db`.
- Agent A2 branch `cursor/vayu-d11-a2-balanced-6d7a` was `40ef54396f5bbdf8ba454ef99c2505217d76ce2c`.
- Agent C retest items already left open include CE-043, CE-048, EXEC-283, R52.01, and the joint observation rows named in `docs/parallel/intelligence-progress.md`.

## Setup for a counted regression

1. Stay on `cursor/intelligence-backend-3fc5`. Fetch first. If the remote moved, integrate without overwriting pushed commits. Do not force-push.
2. From `backend`, install with `pip install -c requirements.lock -e ".[dev]"` if pytest or the locked packages are missing.
3. Unset `GEMINI_API_KEY` and `GEMINI_API_KEY_1` before a counted regression. Do not print credential values.
4. Build `desktop/dist` if it is missing. Otherwise `test_desktop_bundle_omits_server_secrets` skips, and a skip is not a pass.
5. Run ruff, `python ../scripts/check_contract.py`, and `python -m pytest -q -rs`. Record the SHA-256 of raw pytest stdout plus stderr. Do not use PowerShell redirection for that digest.
6. Treat a Wikipedia skip as a non-pass. Retry only when the public API was unavailable, and record the skip-free run.
7. Ledger observed text must not contain an unquoted comma. Keep the ledger CRLF. A product commit is the tested source SHA. A later docs commit records that SHA.
8. Push only `cursor/intelligence-backend-3fc5` with `git push -u origin cursor/intelligence-backend-3fc5`. Update PR #2 without changing the title.
9. Do not merge, deploy, publish, or rewrite `docs/ax-current.csv` or `docs/strict-verification.csv`.

## Pause

The transfer checkpoint is saved. Do not continue ledger work until an explicit continue instruction. Release stays **NOT READY**.

---

# Agent B continuation · NOT READY

Work on `cursor/intelligence-backend-3fc5` continued after the pause. Nothing was merged and nothing was deployed. No paid inference was used. Release stays **NOT READY**. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were not rewritten. Agent A branch `cursor/native-desktop-control-31a3` remains at `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

Wave 236 tested source `929678839d47511747383b7c1d3c91c21ee3d3b6`. Pytest **1144 passed**, 0 skipped. Digest `b83081c8df55950c3b912dee7578245a914daaec62904e10c6dffe277b92173e`.

Working ledger after wave 236: NOT_RUN 808, IMPLEMENTED_NOT_VERIFIED 1539, VERIFIED 27, BLOCKED 6, FAILED 0. Original denominators stay R 1440, AT 385, EXEC 342. A skip is not a pass. VERIFIED stays 27.

## Latest backend evidence

Wave 236 opened the official Python documentation page through the safe fetcher. The answer used the opened page and did not keep the search snippet. CE-048 stays open for Agent C retest. Wave 235 previewed a synthetic external form, refused an unauthorized submit, wrote one approved test receipt, rejected a stale or expired confirmation, and kept a cancel across restart. WQ-217 through WQ-223 stay open for Agent C joint observation. WQ-224 stays NOT_RUN for independent evidence review. Wave 234 retried a transient Wikipedia error, opened the selected returned page, and refused a private redirect. Health stayed responsive during the 600 ms research delay. CE-043 stays open for Agent C retest. EXEC-283 stays open for Agent C retest. Remote CI for `c007892` failed CE-043 on one backend job and EXEC-283 on the other. Wave 233 opened a selected returned page through the safe fetcher and refused a private redirect. CE-043 stays open for Agent C retest. HANDOFF names the branch, tested source, completed gate, and blockers. R52.01 stays open for Agent C joint observation. A first full regression skipped one Wikipedia check. A skip is not a pass. The recorded run is the later skip-free regression. Wave 230 remote backend jobs reported 1127 passed and 1 skipped. The skip was `test_desktop_bundle_omits_server_secrets`. CE-139 stays open. Remote backend jobs for `0c16fbaed19d0b9519b551364242bcbfdaa8da84` were still in progress when this wave started. A skip is not a pass. CE-139 stays open. Wave 232 stopped a local reasoning stage before review, reused that stage on resume, and refused a history rewrite. WQ-357 and WQ-358 stay open for Agent C retest. WQ-501 and WQ-502 stay open for Agent C joint observation. Wave 231 ran a local routine draft, saved a missing-source failure, stopped before the artifact, and resumed only within the original deadline. WQ-291, WQ-293, WQ-294, and WQ-295 stay open for Agent C joint observation. Wave 230 refused a stale memory delete after a concurrent edit, stopped an unfinished delete, and resumed that stop without deleting the preference. WQ-299, WQ-301, WQ-302, and WQ-303 stay open for Agent C joint observation. Wave 229 previewed a routine and a selected memory change without applying either. WQ-290 and WQ-298 stay open for Agent C joint observation. Wave 228 persisted a parsed attachment and resumed it after restart only when the integrity check passed. WQ-334 stays open for Agent C joint observation. Wave 227 previewed routing and hygiene scope without exercising either workflow. WQ-354 stays open for Agent C retest. WQ-498 stays open for Agent C joint observation. Wave 226 cancelled a bulk rename after the first destination was placed, kept the second source, and restored only the completed rename after restart. WQ-309 and WQ-310 stay open for Agent C joint observation. Wave 225 cancelled a pending vault rotation and kept the prior credential after restart. An unused spend reservation was cancelled, a later complete was refused, and restart kept the released reservation and a consumed cost. WQ-341, WQ-342, WQ-373, and WQ-374 stay open for Agent C joint observation. Wave 224 crashed a disposable worker after copy staging and before placement. Recovery kept the source and the kept file, and a later copy succeeded. WQ-317 and WQ-318 stay open for Agent C joint observation. Wave 223 added bulk copy, previewed a move and a copy without changing files, kept copied sources in place, rolled back a write-denied destination, and repeated the move after access returned. Fast and tool routes stayed local, reasoning refused a cheap model, a simulated timeout fell back without a paid call, and paid dispatch without permission was denied. WQ-311, WQ-313, WQ-314, WQ-315, and WQ-319 stay open for Agent C joint observation. WQ-353, WQ-355, WQ-356, and WQ-359 stay open for Agent C retest. WQ-354 was later previewed and stays open for Agent C retest. WQ-357 and WQ-358 were later stopped and resumed and stay open for Agent C retest. Push run 53273272072 and pull-request run 53273275568 for `99f38b59b490e2fb13f051230f6b702cf67ef707` concluded success. The push backend job reported 1108 passed and 2 skipped. The pull-request backend job reported 1109 passed and 1 skipped. A skip is not a pass. CE-139 stays open. Wave 222 checked a move preview, a scope denial, a collision repeat, and a rollback review. WQ-316 and WQ-321 stay open for Agent C joint observation. WQ-309 and WQ-310 were later cancelled mid-batch and stay open for Agent C joint observation. Push and pull-request CI for `5ab2495` concluded success with 1 skipped backend check. A skip is not a pass. CE-139 stays open. Wave 221 scanned the tracked tree, reported a synthetic history finding by path only, and kept credential reads free of the raw secret. WQ-497, WQ-499, WQ-500, and WQ-503 stay open for Agent C joint observation. WQ-498 was later previewed and stays open for Agent C joint observation. WQ-501 and WQ-502 were later stopped before a history rewrite and stay open for Agent C joint observation. WQ-504 stays open for independent evidence review. Push and pull-request CI for `6930537` concluded success with skipped backend checks. A skip is not a pass. CE-139 stays open. Wave 220 checked a killed worker, a plan preview, a wrong-key restart, foreign checkpoint denial, cancel after checkpoint, resume after pause, and restore after a corrupt file. WQ-473 through WQ-479 stay open for Agent C joint observation. WQ-480 stays open for independent evidence review. Wave 219 checked account and device isolation for notes, tasks, files, revoke, re-pair, and stale tokens. WQ-385 through WQ-391 stay open for Agent C joint observation. WQ-392 stays open for independent evidence review. Push and pull-request CI for `a57936b3bec92f81162d2edb373cfa6afa98034e` concluded success, and each backend job reported 1 skipped. A skip is not a pass. CE-139 stays open. Wave 218 checked approval digest, expiry, replay, foreign use, cancel, and restart after cancel. WQ-377 through WQ-383 stay open for Agent C joint observation. WQ-384 stays open for independent evidence review. Wave 217 checked two concurrent budget reservations, a spend preview, usage above the reservation, non-owner budget denial, and a local answer after the daily hard stop. WQ-369, WQ-370, WQ-371, WQ-372, and WQ-375 stay open for Agent C joint observation. WQ-373 and WQ-374 were later cancelled and stay open for Agent C joint observation. WQ-376 stays open for independent evidence review. Wave 216 checked typed rename approval, plan preview, missing parameters, shell refusal, and cancel after a typed proposal. WQ-361 through WQ-367 stay open for Agent C joint observation. WQ-368 stays open for independent evidence review. No paid model call was made. Wave 215 checked owner vault add, mask, disable, rotate, revoke, impact preview, wrong-key restart, and non-owner denial. WQ-337, WQ-338, WQ-339, WQ-340, and WQ-343 stay open for Agent C joint observation. WQ-341 and WQ-342 were later cancelled before promotion and stay open for Agent C joint observation. WQ-344 stays open for independent evidence review. Wave 214 checked PDF, CSV, and image attachment inspection, a decompression bomb, a malformed PDF, embedded instructions, and cancel before summary. WQ-329, WQ-330, WQ-331, WQ-332, WQ-333, and WQ-335 stay open for Agent C joint observation. WQ-334 was later resumed after restart and stays open for Agent C joint observation. WQ-336 stays open for independent evidence review. Wave 213 scanned `desktop/src-tauri/Cargo.lock` and recorded medium advisory RUSTSEC-2026-0752. CE-014 stays open for Agent C joint observation. AX-01.1 stays open because cargo and rustc are absent. AX-22.4 stays open because no confirmed critical or high bug was reproduced and fixed. AX-23.3 stays open because the missing speech pack is still an unresolved omission. WQ-309 was later cancelled mid-batch and stays open for Agent C joint observation. WQ-313 was later exercised as an approved bulk copy and stays open for Agent C joint observation. Push and pull-request CI for `ddedb0615d43c0e5a8b5dc77b3667275273f7fbe` concluded success, and each backend job reported 1 skipped. A skip is not a pass. CE-139 stays open.

## Blockers that stay open

BLOCKED: R76.05, R94.05, R122.03, R122.07, R142.01, R159.06. Live search, NVIDIA live inference, Gemini, Docker, staging, native UI, speech pack, visual review, spreadsheet recalculation, human review, and Agent C retest stay open. CE-136, CE-137, CE-139, and CE-140 stay open.

## Resume instructions

1. Stay on `cursor/intelligence-backend-3fc5`. Do not merge, deploy, or modify Agent A's branch.
2. Read `docs/parallel/intelligence-progress.md` and `docs/parallel/intelligence-ledger.csv`.
3. From `backend`, run ruff, `python ../scripts/check_contract.py`, and `python -m pytest -q -rs`. Record the SHA-256 of pytest stdout plus stderr. A skip is not a pass.
4. Next offline package is the next independently executable Agent B row. CE-048 still needs Agent C retest. AX-01.1 still needs the native desktop build. AX-22.4 still needs the confirmed critical and high finding review. AX-23.3 still needs the speech pack reconciled. AX-30.1 still needs every release claim tied to one candidate SHA. CE-014 still needs Agent C joint observation of the lockfile scan. CE-139 still needs the remote CI result for the pushed head. WQ-309 and WQ-310 still need Agent C joint observation. WQ-317 and WQ-318 still need Agent C joint observation. WQ-334 still needs Agent C joint observation. WQ-336 still needs an independent evidence review. WQ-341, WQ-342, WQ-373, and WQ-374 still need Agent C joint observation. WQ-344 still needs an independent evidence review. WQ-354 still needs Agent C retest. WQ-357 and WQ-358 still need Agent C retest. WQ-360 still needs an independent evidence review. WQ-368 still needs an independent evidence review. WQ-376 still needs an independent evidence review. WQ-384 still needs an independent evidence review. WQ-392 still needs an independent evidence review. WQ-480 still needs an independent evidence review. WQ-504 still needs an independent evidence review. CE-139 still needs a skip-free remote result for the pushed head.
5. Keep PR #2 title `Agent B: notes, account isolation, reminder commands`. Release stays NOT READY.

---

# Pause checkpoint · NOT READY

Work is paused. Nothing was merged and nothing was deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

Last certified ledger before this pause record: `a7117998804bc6bd7f6621668c255539923ab3eb` on `cursor/native-desktop-control-31a3`. Latest product code: `9c67833`. Pause record commit: `3bc27f841b9405e56b4d18dad03e9dfffb0994d9`. SHA-line commit: `d371d70a81cc15f7ab7e423975c3df24b5f785b7`. Handoff commit before this sentence: `34187ede4613a62519331528e7188c205f1fc9ef`. Pushed pause head before this sentence: `fc3de27e6d2313adf6cdbb8bdf6604763a12b96f`. Branch head after that push: `bee7cd475ace60a9646e0bdb9167d80033df74b1`. The commit that records `bee7cd4` is the pause head to resume from. Confirm it with `git rev-parse HEAD`. Historical labels in `docs/strict-verification.csv` were not changed. That file still has 2997 data rows.

## Preserved state

Current AX ledger `docs/ax-current.csv`: VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18. AX-04.1, AX-04.2, AX-12.1 and AX-19.1 stay VERIFIED. The permission policy was not changed: routine allowed window positioning may proceed within an enabled policy; typing, clicking and closing ask first.

Evidence remains in `docs/evidence-manifest.md`. Installed hashes still apply only to the earlier installed binary: installer `25BF2543F8F698D34E6EF5F5020A4427DA7D1AB8B9E8C619ACA97600C36D4430`, release exe `BFAAC7502830887609C3D11FA6653D50941425CE00BD096EA57F69AC1CE7BAE3`, installed exe `BE8ECAE7158FE67D65CF8D7455A702C92DA15FFCCF36D486D6A8C5F268C7C413`. The installed app was not replaced.

One unfinished count from before the pause is recorded here and does not change a historical label. The historical ledger holds 855 rows `R01` through `R95` and 214 rows `AT-001` through `AT-214`. `R01.01`, `R95.09`, `AT-214` and `R96.01` are present. Historical `R96.01` remains UNREVIEWED. `docs/traceability.md` still marks `R96.01` VERIFIED. That label was not copied into the historical ledger. `docs/acceptance-matrix.md` contains `AT-214` and does not contain the string `R96.01`. `docs/traceability.md` does not contain the string `AT-214`.

## Pending checks at pause

On `a711799`, private browser integration, backend, desktop, and both container builds had succeeded. Android unit tests and the Windows installer were still in progress. Later commits still need their own check results.

## Remaining tasks

- Recheck IMPLEMENTED_NOT_VERIFIED: AX-10.4, AX-11.1, AX-22.4, AX-23.1, AX-28.1.
- Execute NOT_RUN gates this machine can still run: AX-01.1, AX-03.1, AX-03.4, AX-09.3, AX-10.1, AX-10.2, AX-10.3, AX-11.3, AX-13.2, AX-14.4, AX-16.3, AX-17.2, AX-17.3, AX-23.3, AX-24.1, AX-25.3, AX-27.1, AX-27.3.
- BLOCKED until the named environment exists: AX-02.4, AX-06.3, AX-06.4, AX-09.4, AX-11.4, AX-13.4, AX-14.1, AX-14.2, AX-14.3, AX-15.3, AX-27.2, AX-27.4, AX-29.2.
- Continue unnamed original master rows. Last recorded unnamed substring counts: R 1318 of 1440, WQ 500 of 528, BX 146 of 162, CE 138 of 140, EXEC 339 of 342, AT unnamed 0.
- Recorded product gaps stay open, including the ungated direct note route, education templates, a hard-stop budget of 0 that left a local note write allowed, repeated note writes, uncleared secret-scan findings, follow-up arithmetic that did not use the prior result, and the other gaps already listed in earlier sections of this file.
- Finish reading CI for this pause commit and for `a711799` if Android or the Windows installer has not reported.

## Resume instructions

1. Stay on `cursor/native-desktop-control-31a3`. Do not merge, deploy, force-push, or replace the installed app.
2. Read this section, `docs/ax-current.csv` and `docs/evidence-manifest.md`. Do not restart verified AX gates. Do not promote historical PARTIAL or UNREVIEWED labels from `docs/traceability.md` or `docs/acceptance-matrix.md`.
3. Keep the permission policy. Do not change routine-move behavior unless evidence shows the agreed policy requires it.
4. Continue from the next unfinished master requirement after the recorded `R96.01` presence count. Then continue remaining AX gates and unnamed rows. Update the ledger after each wave, commit, and push.
5. Do not run `C:\work\e2e\stage.ps1`. Do not close Notepad or `VayuEssay` unless they are confirmed leftover fixtures. Do not kill the offline emulator unless a later test requires it. Do not commit helper scripts, screenshots, pairing material, speech copies, marker files, or `desktop/dist`.
6. Separate simulator, unit, browser, native, physical and comparison evidence. Never present mock or synthetic data as observed native results. Release stays NOT READY while mandatory gates remain open.

---

# Tabular data and scoped code inspection · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. No product code changed in this record. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- CSV analyze counted 1 duplicate row and 1 missing score.
- Code inspect listed `main.py` in project `demo` and read the file content. A relative path outside the project returned 403.
- Markdown generate of a review note returned verified true.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- A conflict answer still quoted only one source.
- The emulator stayed offline. The installed app was not replaced.

---

# Research presets, skills and conflict answers · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. No product code changed in this record. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- Math assist for `2 + 2` returned 4 and exact true.
- Research providers reported general web search disabled and Wikipedia plus direct HTTPS retrieval active. Preset budgets were quick 2 results, standard 4 and deep 6.
- Quick, standard and deep conflict fixtures each completed with 2 evidence items. Source records had source id, url, title and snippet. The answer quoted only Source A.
- `GET /skills` without a session returned 401. A paired session listed 10 skills with unique ids, purpose, scopes and side-effect class. An incomplete skill manifest returned 422.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- A conflict answer still quoted only one source.
- General web search stayed unconfigured. No paid provider was used.
- The emulator stayed offline. The installed app was not replaced.

---

# Data, scan and denominator checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. No product code changed in this record. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- CSV analyze of two score rows returned row count, columns and summaries.
- Markdown generate wrote a verified file. PPTX export returned 422 and created no file.
- Code inspect of a missing project returned `exists` false. An unsupported inspect action returned 422.
- Math assist for `What is 2 + 2?` returned 422 `syntax_error`.
- Owner usage stayed estimated spend 0 and event count 0.
- `detect-secrets` scanned 290 source files and reported 61 findings: 20 secret-keyword and 41 hex high-entropy. The files were test fixtures, vault, policy and pins. No secret value was printed.
- The historical ledger still holds 468 original requirements, 216 supreme requirements, 102 original scenarios and 61 supreme scenarios. `docs/traceability.md` and `docs/acceptance-matrix.md` still list those denominators. Their older VERIFIED counts were not copied into the historical ledger.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- Android has no Gradle dependency lockfile.
- Math assist did not calculate `What is 2 + 2?`.
- The secret-scan findings were counted and not independently cleared.
- The emulator stayed offline. The installed app was not replaced.

---

# Account denial, reminders and owner reauthentication · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. This record hides another account's conversation, schedule and research record. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

A foreign conversation, schedule or research id now returns the same 404 as a missing id. Before, a real foreign id returned 403. A foreign research cancel no longer sets the other account's cancel flag, and a missing research cancel now returns 404. A foreign file plan or batch now returns 404.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- Backend tests passed 313. Foreign and missing conversation, schedule and research reads or updates returned the same 404.
- A reminder for 09:00 Asia/Kolkata stored `2027-01-02T03:30:00+00:00`. The same idempotency key returned the same reminder. An ambiguous local time and a missing local time both returned 422. A timezone-only edit returned 422 and left Asia/Kolkata.
- Plan mode created no reminder. Ask mode left the reminder count unchanged. After restart the cancelled reminder was still cancelled.
- Memory correction changed Surat to Pune. The other account could not delete that preference. Opt-out blocked a new preference. The preference survived restart.
- A bulk rename preview left files unchanged. Execute renamed three files and kept `file3.txt`. Rollback restored `file0.txt`. A path escape stayed not ready. Copy returned `unsupported_op:copy`.
- After 910 seconds the owner session was no longer fresh. A credential add returned 403 `reauth_required`, the credential list stayed 0, and `/audit` stayed empty.
- CI on `bd43c13` passed all 7 checks, including private browser integration and the Windows installer job. The installed app was not replaced.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- Attachment inspect reports metadata and does not extract file text. Document analyze still rejects PDF.
- A research-and-draft command stayed unsupported and wrote no note.
- Follow-up `add 2 to that` did not use the prior result.
- The emulator stayed offline. The installed app was not replaced.

---

# Note denial, notes workflow and browser recheck · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. This record hides another account's note and waits for the signed-in orb state to settle. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

A foreign note update now returns 404 `note_not_found`, the same as a missing note. Before, a real foreign note id returned 403. The session-state check now waits until the floating state is idle after sign-in. Before, a slow history load could still show thinking.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- Backend tests passed 313. A foreign note update and a missing note update both returned 404.
- A clean checkout of `fa5f4b5` passed 313 backend tests, built the web client, and passed 18 Rust unit tests. The clean `index.html` and `orb.html` hashes matched the earlier default build.
- Search found the milk note. A follow-up ask did not cite that note. Two similar titles both returned, with no disambiguation prompt.
- Revoking one paired device returned 401 on that token. The other token still listed permissions. A permission grant left the audit empty. A later note write recorded `create_note`.
- Session-state checks passed twice after the wait change.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- Notes follow-up and similar-title disambiguation did not meet the notes workflow boundary.
- Owner reauthentication aging was still running when this record was written.
- The emulator stayed offline. The installed app was not replaced.

---

# Task denial, modes and settings checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The product change in this record hides another account's task. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

A foreign task read, cancel, confirm, plan edit, execute, undo or verify now returns 404 with the same missing-task detail. Before, a real task id from another account returned 403 and a missing id returned 404.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- Backend tests passed 313. A foreign task read and a missing task read both returned 404 `Task not found`.
- Ask mode left the sandbox empty. Plan mode created a planned task and wrote no note. Agent mode wrote one sandbox note after the grant.
- A history search with no match hid the answer and showed no empty-result message.
- Settings showed System, Light and Dark, Comfortable and Compact, and the nine settings sections. The AI page named `vayu-local-rules-v1`.
- A hard-stop budget of 0 still allowed a local note write, and estimated spend stayed 0.
- Owner reauthentication aging was still running when this record was written.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- Remaining original requirement rows still need native install, microphone, Android, NVDA, TalkBack, a second monitor, or a missing fixture.
- The emulator stayed offline. The installed app was not replaced.
- Direct `POST /notes` still does not check `files.sandbox`.

---

# Remaining acceptance blockers · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- A noisy synthetic clip returned an empty transcript and ran no command.
- Editing the command field before send changed the Slack review from Ravi to Maya.
- Undo after a sandbox delete returned 409 and did not restore the file.
- The current desktop build hashes were recorded. The installed app was not replaced.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- Remaining unnamed acceptance rows need a microphone, Android device, native install, NVDA, TalkBack, second monitor, staging, or a missing fixture.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Voice settings checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- Voice language changed to Hindi.
- Hands-free stayed off after a click.
- Thirty ask commands raised listener memory by 1380352 bytes.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- No memory growth limit is declared.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Quota and storage checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- Shared quota checks each used one attempt.
- A simulated credential error did not leak the synthetic secret into the log.
- Browser storage did not hold the pairing key.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- No invalid structured model plan fixture exists.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Session and artifact checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- A generated file kept the same hash after restart.
- A second decline of the same approval was rejected.
- A reused pairing challenge was rejected.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- A payment phrase was blocked before an amount review.
- Only one speech decoder is present.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Bounds and language checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- An oversized document analyze request was rejected.
- A Slack plan stayed awaiting confirmation after restart.
- A Hinglish file clip produced different English and Hindi transcripts.
- The contract check retained the original requirement and scenario IDs.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- A hard-stop spend budget did not stop a sandbox note write.
- Public search did not return the official Python documentation page.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Browser privacy checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- Copy placed the percent answer on the clipboard.
- Hide private previews hid that answer.
- The finished container image files were still not listed.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- Research UI showed no source drawer.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Coding review checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- A scoped read returned the synthetic defect and no review finding.
- A diff preview left the file unchanged.
- The branch diff named no SRIT path.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- Code inspect reads a defect without producing a review finding.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Export and research checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- A PDF export opened and contained the requested text.
- A spreadsheet export opened and contained a formula.
- An unsupported presentation export created no file.
- AT-001 through AT-163 remain in the master and the historical CSV.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- The conflict answer quoted only one source.
- The spreadsheet formula was not recomputed.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Credential discovery checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- Environment discovery kept a numbered gap and listed 27 credentials.
- A Slack recipient edit invalidated the previous approval.
- The historical ledger still has 2997 data rows.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- 115 master AT IDs were still unnamed before this record.
- No product LICENSE file is present.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Artifact and inspection checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- A generated markdown file contained the requested text.
- Code inspection stayed inside the selected project.
- A percent calculation returned 12.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- A proposed wrong research figure was left unverified and was not corrected.
- A calendar event was saved without a review.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Catalog and research checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- A second account could not change the owner budget or read usage.
- Public research returned Wikipedia sources.
- An unavailable search fixture did not invent an answer.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- The irrelevant research fixture still returned one evidence item.
- An image question in ask mode did not say that vision is unavailable.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Owner credential checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- Public owner registration was forbidden.
- A second account could not list owner credentials.
- Credential reads did not return the synthetic secret.
- A concurrent credential rotation returned one success and one conflict.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- Stale owner reauthentication was not aged for 900 seconds.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Pairing and timezone checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- An expired pairing challenge and a wrong-account redeem were rejected.
- A foreign WebSocket origin was rejected.
- Matching IST and UTC reminder times stored the same UTC instant.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- Checkpoint resume did not recount unfinished stages.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Delete and replay checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- A declined file delete left the file unchanged.
- A repeated approval and a revoked token were rejected.
- Two concurrent identical note writes created one file.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- Selected conversation delete returned 405.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Settings persistence checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- Dark theme, compact density and high contrast survived reload.
- Reset appearance returned the default appearance values.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- Not every settings toggle was persistence-tested.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Authorization checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- Editing a saved city replaced the old value, and the owner export contained the new value.
- A cross-account task read returned 403, and a missing task returned 404.
- An offline reminder stayed in the tab and did not show as scheduled.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- 157 master AT IDs were still unnamed before this record.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Device and block checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- Revoking a second device stopped that device's tasks.
- A path outside the file grant stayed blocked, and the outside file was unchanged.
- Payment and password-manager commands stayed blocked.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- A symlink escape fixture was not created in this pass.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Cancel and ownership checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- The browser orb kept a draft after collapse and reopen.
- Cancelling a Slack review left the task cancelled.
- An owner search did not return the other account's note or task.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- Android overlay and lock-screen checks were not run.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Mode and correction checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- Playback speed 1.25 survived reload. Test playback left the text available.
- A recipient correction changed the approval and kept the Slack plan awaiting confirmation.
- Ask stayed read-only, plan wrote no sandbox file, and agent without sandbox permission wrote no note.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- Two contacts named Maya did not produce a clarification.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Early acceptance checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- A two-line draft survived resize and an offline switch.
- Dictate asked for the microphone permission and did not start listening.
- Malformed audio returned 422, and the English fixture transcribed without being stored.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- 191 master AT IDs are still unnamed in the evidence manifest.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Backup and release checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- An offline browser kept the draft and said the engine was unreachable.
- A backup restore rejected a wrong digest and returned the saved schedule.
- Release stays NOT READY.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- README screenshots were not recaptured against this build.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Memory and diagnostics checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- Memory rejected a password preference, hid the owner value from the other account, and refused a new write while disabled.
- Simulated provider errors stayed one attempt each. About diagnostics showed no secret values.
- A throwaway engine answered ready in 1095 ms.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- No performance budget is declared.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Pairing and device checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- With desktop control granted and no PC polling, Open Notepad failed and said nothing ran.
- A wrong pairing key, a missing session, a stale token and a foreign origin were rejected.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- The disconnected Open Notepad task named the device `android`.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Voice and intent checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- Edge's synthetic microphone track ended on stop, page hide, mute and unmount.
- A recipient correction raised the Slack plan to version 2 and changed the approval id.
- Follow-up arithmetic did not use the prior result. Missing reminder and pronoun commands failed as unsupported.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- The synthetic microphone is not a physical microphone check.
- The emulator stayed offline. No physical phone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Privacy and reminder checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- Privacy settings described local deletion limits, and Escape returned focus to the command field.
- A history search with no match hid the previous answer and showed no empty-result message.
- A reminder preview named the timezone, and cancel changed the scheduled reminder to cancelled.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- An empty history search showed no alternative filter or empty message.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Settings and review checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- A Slack review stayed awaiting confirmation and showed the recipient, approval id, expiry and step rule.
- Settings listed the expected sections, appearance choices, the local model, and the paired browser device.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- Voice settings described browser speech fallback while the paired engine listed installed languages.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Speech and mode checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- A 16 kHz fixture transcribed after the microphone grant. The same clip at 44.1 kHz and 48 kHz returned 422.
- The browser orb showed the text status Ready, and ask and plan tasks showed their mode headers.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- Sample-rate conversion was a file check. No microphone was used.
- The emulator stayed offline. No physical phone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Conversation checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- The conversation showed the user phrase and the arithmetic answer, and Copy summary reported Copied.
- Cancelling a Slack preview left the task cancelled and said no external action was taken.
- The browser floating settings named the Windows-only always-on-top control.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- The native floating window was not reopened in this pass.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Composer checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- The home screen offered example commands.
- The composer showed the four modes and the Enter and Shift+Enter convention.
- Aborting a send left the draft in the field, and the draft was not written to browser storage.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- The model name was not shown in the composer excerpt.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Onboarding and navigation checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `239a36a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- Onboarding Back, Next and Finish worked. Finish left the command field usable.
- The microphone was not requested until Test microphone. That test reported no device.
- The six principal screens opened from navigation. At 390 px those controls stayed visible at 55 px.
- Ctrl+Shift+P opened the command filter.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- No microphone signal was available for the onboarding meter.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Recovery, visual and release checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

- Inspect action `run` is rejected before a missing project can hide the unsupported action.
- A damaged SQLite file is set aside and the engine starts a new valid database. The damaged copy is kept.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- Backend tests passed 313.
- Owner permission reads returned 200. A secondary account received 403.
- A simulated 401, 429 and 503 each used one attempt, and a later check stayed in cooldown.
- Six concurrent research fixtures did not leak another query marker.
- A damaged database restart now returns ready and keeps the damaged copy.
- Browser checks recorded the VAYU brand, compact density, voice reset, settings migration, Telugu text at 130 percent, and mixed RTL copy.
- The long-string locale left the six navigation labels in English.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- Direct note create still succeeds after the sandbox permission is revoked.
- A guessed owner task id returns 403, and a missing id returns 404.
- The available secret scan did not flag the synthetic fixtures.
- Navigation labels are not taken from the long-string locale.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.
- Private browser integration failed on `ee381bf`. The same session-state cases passed locally.

---

# Replay, schedule and inspect checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `13e446a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- A completed note task could not be executed again. A second identical write saved a second note.
- A cancelled schedule did not fire. A secondary account could not restore an owner backup.
- Reusing a Slack confirmation returned 400. The first confirmation returned failed.
- The model list still contained only the local engine.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- Inspect action `run` on a missing project returned a missing-workspace result instead of an unsupported-action error.
- A repeated note command wrote a second file.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Inventory, capability and onboarding checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `13e446a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- Android, desktop, backend and browser preview sources are present. Desktop lockfiles exist. Backend and Android have no lockfile.
- The live capability list used available, unavailable and permission-required states.
- After pairing, onboarding could be skipped. Ask and the command field stayed usable. Settings could reopen onboarding.
- Shift+Enter kept a second draft line. Enter completed `2 + 2 = 4`.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- Backend and Android dependency lockfiles are still absent.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Speech, export and research fixture checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `13e446a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- A copied English speech pack transcribed a synthetic clip. After one byte changed, transcription returned 502 and health stayed 200.
- Source exclusion returned only the remaining source. The injection fixture stayed quarantined.
- A wrong credential version left the original credential enabled. A secondary account could not register a credential.
- Formula-like workbook cells stayed text. A multilingual PDF export returned 422 and wrote no file.
- Two concurrent schedule ticks of one slot fired once. The other account could not read an owner task.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- The speech language list still named the languages after the pack bytes changed.
- A zero spend budget did not stop a later plan command.
- The irrelevant research fixture still used the pottery hit as the answer.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Files, schedules and source exclusion checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `13e446a`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

Excluding a research source now removes that source from the returned evidence list and keeps it in the excluded ids. A troubleshoot request that names a permission denial now reports a permission boundary. An HTTP 401 still reports a credential error.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- After the exclusion change, revision 2 returned only the remaining conflict source.
- File list stayed inside the grant. A colliding rename and a move onto an existing file left the files unchanged.
- A daily schedule fired once per slot, survived restart without a second fire, and stopped after cancel or expiry.
- Revoking one device rejected that device and left the other session working.
- Education and quiz assist still returned templates. Math assist returned 12.
- Installed React 18.3.1, Vite 6.4.6 and Tauri API 2.13.0 still matched the desktop lockfile. No expected inventory file exists.
- The historical ledger still has 2997 rows and stores only an ID and a status. 126 rows are PASSED, VERIFIED or PASS.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- Education and quiz assist still return templates.
- A plan command for two events at the same time did not name the conflict.
- Document analyze still rejects PDF input.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Approval, research scope and comparison checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `ce8f586`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- A declined Slack review did not authorize a later Slack review. Reusing the earlier approval returned 409.
- Excluding one research source raised the revision. Both source ids stayed in the evidence list.
- A missing price and mixed currencies stayed conditional comparisons.
- Two conversations were created. A stream switch between them was not exercised.
- No task-pin control was found in the desktop source.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- Source exclusion leaves both source ids in the evidence list.
- Education and quiz assist still return templates.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Code, notes and palette checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `ce8f586`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- A scoped code read showed the synthetic defect. A diff preview did not change the file. A test action returned 422. Deploy returned 403.
- Note search stayed inside the signed-in account.
- A reminder at 09:00 Asia/Kolkata stored as 03:30 UTC.
- Image inspect reported that no vision model is configured.
- The command palette listed PC app open as unavailable, hid credential commands, and closed on Escape with focus back on Command.
- All 2997 historical IDs remain unique. All 385 AT IDs appear in the contract.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- A code inspect read the defect file and did not produce a review finding.
- Education and quiz assist still return templates.
- Review controls can sit below a narrow scaled viewport until the page is scrolled.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Research, PDF and percentage checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `ce8f586`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

PDF retrieval now reads content streams and ToUnicode maps, and it no longer treats compressed bytes as page text. Percent phrases such as `15% of 80` now calculate to 12.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- A public dummy PDF first returned garbled text. After the parser change it returned `Dummy PDF file`, matching an independent pypdf read.
- Percentage phrases now complete as 12. Education assist still returns a template.
- Official Python documentation opened. A required general search stayed unavailable.
- A 7-day freshness window dropped older Python pages. A Mercury query used the first of two pages.
- Research cancel kept earlier evidence. The other account could not read an owner research record.
- Grouped CSV totals matched. A mixed column was flagged. An mp4 export wrote no file.
- Backend tests on `ce8f586` passed 311.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- A research comparison returned sources. The matching plan step did not create a draft.
- Review controls can sit below a narrow scaled viewport until the page is scrolled. AX-11.3 stayed open.
- A Wikipedia question about the capital of France returned unrelated first hits.
- A proposed wrong number was flagged and left in the answer text.
- Education and quiz assist still return templates.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Provider, search and layout checks · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

No product code changed in this record. The command field still returns focus after Stop, Approve and Cancel.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- The model list returned only the local rules model. An image inspect reported that no vision model is configured.
- Parallel simulated 429 checks each returned one attempt. The local model cannot be disabled. A zero spend budget did not stop a later plan command.
- A secondary account could not change the budget or read owner usage. Owner usage omitted private prompt text.
- Wikipedia search for the capital of France returned Closed-ended question and WhatsApp. A required general search returned unavailable and no evidence.
- Fixture checks kept an irrelevant hit, flagged an unverified 420, detected a conflict, quarantined an injection, and stripped unsafe markup.
- A markdown artifact opened with the requested sentence. A docx request returned 422 and wrote no file.
- A recipient edit raised the plan version, and the stale confirm returned 409.
- Idle labeled buttons again counted 99. Composited state contrast stayed at least 5.05 to 1 in light. Fixed spin frames were not recaptured.
- At 390 px, 130 percent text and the long-string locale, review controls started below the viewport and came fully into view after scrolling. This was a browser layout.
- All 2997 historical IDs remain unique and present in the master.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- A research comparison returned sources. The matching plan step did not create a draft.
- A desktop task stayed executing until the PC reported. The timeline names were executing and running.
- Review controls can sit below a narrow scaled viewport until the page is scrolled. AX-11.3 stayed open.
- Disabling the local model is refused. A zero spend budget did not stop a plan command.
- A Wikipedia question about the capital of France returned unrelated first hits.
- A proposed wrong number was flagged and left in the answer text.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Phrase and calculation adapters · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

The product now has a dry-run boundary that classifies a fixture and a phrase without dispatching a tool. A separate boundary calculates the seven documented groups from their arguments.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 84, FAILED 0, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 18.

- A clean checkout of `92b51f1` passed 311 backend tests and built an installer. The installed app was not replaced.
- The clean orb page rendered with external requests blocked.
- The six sealed holdout phrases returned unclassified and created no task.
- Owner permission reads succeeded. A secondary account received 403.
- An open-Notepad task stayed executing until the PC reported.
- Backend tests on this tree passed 311.
- A new server marker was absent from the rebuilt client, installer and engine log.
- Historical AT rows were exercised in the browser and API and their stored labels were left unchanged.
- An unknown desktop app stayed waiting for the PC instead of returning a missing-app result.
- Reminder times kept their timezone, and a secondary account could not call owner routes.
- A stored synthetic credential stayed masked, and a secondary account could not change the budget.
- Private research fetches were refused. A PDF export opened and contained the requested sentence. DOCX stayed unsupported.
- All 2997 historical IDs remain unique and present in the master. General web search stayed unconfigured and returned no evidence.
- A bad skill manifest was rejected. Research records stayed isolated. Grouped CSV totals matched. A workbook opened with its total formula. Note search stayed inside the account. PPTX returned 422 with no file. Deploy stayed blocked.
- Local model listing, a completed local command, and a simulated denial were recorded separately. A colliding file rename stayed unexecuted. The emulator stayed offline.
- After the sandbox permission was revoked, the agent note command failed. A direct note create still succeeded.
- A used pairing code was rejected. A revoked phone session returned 401. A damaged checkpoint blocked pairing.

## Known gaps

- 18 AX gates are still unrun. 5 implemented gates still need a recheck.
- A research comparison returned sources. The matching plan step did not create a draft.
- A desktop task stayed executing until the PC reported. The timeline names were executing and completed.
- Pressed and animation contrast stayed above 5.67 to 1 on the 43 buttons sampled. Keyboard Stop and scaled Telugu labels were not closed.
- After the engine restarted, the same PC id polled again and received no leftover job.
- Unauthenticated task and model reads returned 401. A foreign origin returned 403. Simulated provider errors kept distinct kinds and one attempt.
- The paired device list included last_seen. The emulator stayed offline.
- A repeated idempotency key returned the same task. The event stream sent sequence 1. Diagnostics reported secrets_exposed false.
- A second account could not list or add owner credentials. The owner add returned a masked hint and no raw value.
- Keyboard navigation reached Stop on a waiting Open Notepad task. Focus did not return to the command field. AX-11.2 stayed open.
- At a narrow scaled layout, Stop sat below the viewport. AX-11.3 stayed open.
- Scrolling brought that Stop fully into view. An old client version returned 426. A repeated notice stayed one record.
- Revoking a device stopped its tasks and event socket. Repeated tasks left the engine working set above the idle sample. AX-25.3 stayed open.
- Attachment inspect marked text as local and image as unavailable. A skipped or repeated local reminder time returned 422.
- Settings search for font found Appearance. Search for text scale found no section. The pairing key was not shown.
- Appearance search now includes text scale. A rebuilt client returned Appearance for that query.
- Dark theme stayed on after reload. Pairing was required again. Six principal screens stayed dark and showed headings.
- Backend tests on `7ad9058` passed 311.
- Reduced motion stopped sampled animations. At 320 px, Assistant, Settings and Activity had no horizontal overflow.
- A Plan draft survived resize and an offline switch. At 320 by 720 the command field started below the viewport.
- Dictate without microphone permission showed a notice and left text entry available.
- At 320 by 720, scrolling brought the command field into view. A simulated 401 credential check returned auth_error and did not print the secret.
- A non-WAV audio payload returned 422. A silent WAV validated and was not stored.
- Keyboard Stop now returns focus to the command field. A keyboard walk reached the review controls, Stop and the principal screens. AX-11.2 is verified on that browser session.
- A deferred Open Notepad task stayed executing with the step running. The timeline names were executing and running.
- Synthetic command clips scored separately from the sealed holdout. No old decoder was available.
- Cancel before a PC claim left no job. Concurrent repeats of one idempotency key left one note.
- Memory opt-out, preference edit, secret rejection, owner export and wipe were observed. Conversation delete returned 405.
- An unknown desktop app stayed waiting for the PC. Payment and Bitwarden requests were blocked.
- With no PC polling, Open Notepad failed and nothing ran. Public registration returned 403.
- Numbered provider keys with a gap were listed. Empty and short credentials were rejected. A deleted credential left the list.
- A server marker stayed out of the rebuilt client, installer and engine log.
- A claimed desktop job became uncertain after an engine kill, and a late report was refused.
- The sealed holdout phrases are outside the dry-run classifier.
- The emulator stayed offline. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Approval, isolation and speech replay · NOT READY

Tested revision: this certification record, on `cursor/native-desktop-control-31a3`. The code under test is `04718b1`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 77, FAILED 2, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 5, NOT_RUN 23.

- A second device could not replay an approval, and a second PC could not finish another PC's job.
- A plan edit rejected the earlier approval. Cancel after the first step delivered no second job.
- Revoking a phone cancelled its waiting review. The same idempotency key returned the same task after restart.
- Vault slots 1, 3 and 8 stayed redacted. A duplicate returned 409. A deleted credential stayed gone after restart.
- Memory stayed off after restart. Diagnostics omitted seeded markers.
- Private fetches and a private redirect were rejected. A forged job result from another PC returned 404.
- File-mode replay of 60 hashed FLEURS clips matched the earlier hypotheses. Word error stayed 9.1, 10.1 and 16.9 percent. The streaming product boundary returned different text on some clips.
- Held-out Telugu command clips scored 64.5 percent word error. The other held-out languages were not run.
- Edge rendered the generated slides, including Hindi and Telugu text.

## Known gaps

- AX-12.1 failed because the product does not return route, intent, or argument for the 2000 phrases.
- AX-19.1 failed because the product has no adapter for the seven calculation groups.
- 23 AX gates are still unrun. 5 implemented gates still need a recheck.
- The emulator did not boot. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this record.

---

# Spreadsheet rejection and account isolation · NOT READY

Tested revision: `04718b1`, on `cursor/native-desktop-control-31a3`. The parent is `002f327`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

A spreadsheet column that mixes numbers with a non-number is rejected. The error names the field and the row, and no file is written.

Memory, routines, and permission changes are scoped to the signed-in account. A second account cannot read or wipe the owner's saved preferences, and cannot grant a permission.

## What was checked

Windows Server 2022 virtual machine. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. VERIFIED 58, FAILED 2, BLOCKED 13, IMPLEMENTED_NOT_VERIFIED 7, NOT_RUN 40.

- Backend: 308 passed, ruff clean.
- File grant: collisions, a stopped three-file move, a symlink, and undo after replacement were observed on disposable files.
- Research: a sparse Wikipedia query stayed insufficient_evidence. A live query opened two citations. The injection fixture was quarantined.
- Phrases: all 2000 public utterances were sent in ask mode. The product did not return route, intent, or argument. That row is FAILED.
- Calculations: the kit matched 350. The product has no adapter for those fixture groups. That row is FAILED.
- Android: the debug APK rebuilt. The emulator needs hardware acceleration, and the software run stayed offline.

## Known gaps

- AX-12.1 and AX-19.1 failed on this pass.
- 40 AX gates are still unrun. 7 implemented gates still need a recheck.
- The emulator did not boot. No physical phone, microphone, second monitor, NVDA, or TalkBack was used.
- The installed desktop binary was not rebuilt for this commit.

---

# Closed layout window and opened citations · NOT READY

Tested revision: `adb9a7f`, on `cursor/native-desktop-control-31a3`. The parent is `1d8699d`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

A layout approval now names every chosen window. If one of those windows has closed, nothing moves, and a new window with the same title is not used.

A research citation now quotes a passage from the opened document. A search snippet alone is not kept. The research request waits long enough to open those pages. The Wikipedia page used here is larger than the old 512 KiB read limit, so a cited page can be opened up to 2 MB.

Routine window positioning still runs inside the enabled PC policy. Typing still asks first.

## What was checked

Windows Server 2022 virtual machine, one 1024x768 monitor. Current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed. FAILED rows are now 0. VERIFIED 42, IMPLEMENTED_NOT_VERIFIED 10, BLOCKED 13, NOT_RUN 55.

- Backend: 307 passed, ruff clean.
- Rust: 18 unit tests. Native live tests: 14 of 14 on the passing rerun. The first stop-latency run missed the 100 ms bar at p95 119 ms. The rerun was p95 62 ms.
- Installed app: closing the chosen Notepad and opening the same title moved nothing. A study layout still moved Edge and one Notepad, and Undo put both back. One Notepad moved to the right half without a review. Typing asked first. Revoking the phone after approval left the windows unmoved. A granted sandbox permission kept the same scope and time after the engine restarted.
- Browser: `supreme_e2e` passed twice. Each run reopened the cited Wikipedia page and found the quoted passage.

Installer SHA-256 `25BF2543F8F698D34E6EF5F5020A4427DA7D1AB8B9E8C619ACA97600C36D4430`. Release exe `BFAAC7502830887609C3D11FA6653D50941425CE00BD096EA57F69AC1CE7BAE3`. Installed exe `BE8ECAE7158FE67D65CF8D7455A702C92DA15FFCCF36D486D6A8C5F268C7C413`.

## Known gaps

- While a study review is open, "move the selected Notes window to the right" rewrites the plan to swap sides.
- If a window is moved away and back while Vayu is closed, and it ends where Vayu left it, Undo cannot see that it was touched.
- 55 AX gates are still unrun. 10 implemented gates still need a recheck. 13 stay blocked for missing devices or spend approval.
- Not observed here: a physical PC, phone, microphone, second monitor, NVDA, TalkBack, or a real lock.

---

# Lost move receipt after the desktop app stops · NOT READY

Tested revision: `ba033b6`, on `cursor/native-desktop-control-31a3`. The parent is `26e8547`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

If Vayu stops after a window has moved and before the saved record says the move finished, a later check used to leave that move unknown even when the window was already at the intended rectangle. The check now marks the move done only when the same window is still at that rectangle. It does not move the window again. Any other place stays unknown.

## What was checked

Windows Server 2022 virtual machine, one 1024x768 monitor. These are separate from the kit calculations. The current AX rows are in `docs/ax-current.csv`. Historical PARTIAL and UNREVIEWED labels were not changed.

- Backend: 305 passed, ruff clean.
- Rust: 18 unit tests. Native live tests: 12 of 12. In 100 stops, the last letter arrived within 68 ms in 95 of them. The longest was 144 ms.
- Installed app, positions read by a separate program: five study forms moved Edge and one Notepad, then Undo restored both. Changing the chosen Notepad moved only the second window. Closing the chosen window did not move the replacement, and the same approval still moved Edge. Stop after the first move left both Notepad windows unmoved, and that shortcut also turned PC control off. Killing the app after Edge moved left Notepad unmoved. After reopen, Verify settled the Edge move once and Undo put Edge back. Quit and reopen, a hand move after reopen, and a damaged record were repeated on this install.
- Browser: `session_state` 16 cases, `smoke`, `boundaries`, `beast_e2e` and `diamond_e2e` passed. `supreme_e2e` passed 4 times. One run did not show the live Wikipedia domain.
- Android unit tests: 17 passed, 1 skipped. The APK was not installed.
- Kit `run_checks.py` and `field_checks.py` 350 of 350. Comparison only, not product evidence.

Installer SHA-256 `91dde14742c1158c2bd050c3bb7c76530d1feb4dd77e86444d11892cadb7435c`. Release exe `8296998023d6f67c25fce85b29f081c96981bf2f3b382ff16b8cefd1d392aee0`. Installed exe `ede3042b5d605f0f41861b5e025968405ee5bb04f94e4647f97944a3160c1122`. The installer patches the exe, so those two exe hashes differ.

## Known gaps

- A complete command such as "move Notepad to the right" still runs without a review when no review is open.
- Closing the chosen window after review still lets the same approval move the other window.
- While a study review is open, "move the selected Notes window to the right" rewrites the plan to swap sides. It does not move only the selected Notes window.
- If a window is moved away and back while Vayu is closed, and it ends where Vayu left it, Undo cannot see that it was touched.
- Not observed here: a physical PC, phone, microphone, second monitor, NVDA, TalkBack, or a real lock.

---

# Undo after the desktop app closes · NOT READY

Tested revision: `8003a5f`, on `cursor/native-desktop-control-31a3`. It is not merged and nothing is deployed. No paid inference was used. Release stays **NOT READY**. BX-024 stays PARTIAL.

## What changed

- **Undo survives closing Vayu.** The PC writes each move to a file beside its settings before the window moves. After the app opens again, Undo still works for windows that stayed open. A window you moved yourself is left alone.
- **A damaged record is not trusted.** The bad file is set aside. Undo does not move a window from it, and a missing receipt is not reported as "never ran".
- **Button text stays readable** while a button changes. `supreme_e2e` passed 4 of 4 runs on this revision.

Closing Vayu still signs it out and turns PC control off. Open it, connect again, and turn PC control on before Undo. If the saved record cannot be read, the earlier run name is gone, so the engine says the PC is not connected and moves nothing.

## What was checked

Windows Server 2022 virtual machine. These are separate from the kit calculations.

- Backend: 305 passed, ruff clean.
- Rust: 17 unit tests, including reopening a saved record, dropping one damaged receipt, and a leftover write.
- Native live tests: 11 of 11. In 100 stops, the last letter arrived within 65 ms in 95 of them. The longest was 129 ms.
- Installed app, positions read by a separate program: after a Telugu layout, quit and reopen, Undo put Edge and Notepad back. After reopen, a Notepad moved by hand stayed put and Edge went back. After the record was damaged while Vayu was closed, Undo moved nothing.
- Browser: `session_state` 16 cases, `smoke`, `boundaries`, `beast_e2e`, `diamond_e2e`, and `supreme_e2e` 4 of 4.
- `field_checks.py`: 350 of 350. Comparison only, not product evidence.

Installer SHA-256 `2033d69dad45219a77a3f080d36f09703fd0e10eb0891fdfefe31fa9362b25a99f`. Release exe `21aa146dad08d287cc27a95359d0c49a18714fe3f8358cc13e48a9ad3939b617`. Installed exe `5ce643f2b52ab756d494e6011f660f08b55aa2f589311c75eae0566c18a765d1`. The installer patches the exe, so those two exe hashes differ.

Not observed here: a physical PC, phone, microphone, second monitor, NVDA, TalkBack, or a real lock. Killing Vayu between a move and its reply, then reopening it, was not repeated on the installed app. The live test reopened the saved record in the same process.

## Known gaps

- A complete command such as "move Notepad to the right" still runs without a review when no review is open.
- If a window is moved away and back while Vayu is closed, and it ends where Vayu left it, Undo cannot see that it was touched.
- A window handle reused by the same process could still match an old receipt.
- The floating panel, two English Undo lines, suggestion counts and `/audit` are unchanged.

---

# Study space window layout and sign-in fixes · NOT READY

Tested revision: `d9414ee`, on `cursor/native-desktop-control-31a3`. Later commits change documents only. It is not merged and nothing is deployed. No paid inference was used. [What was checked](docs/evidence-manifest.md) keeps unit, browser, native and comparison results apart.

## What changed

- **Old failures no longer look current.** After sign-in, the floating control shows only live work. Replies that arrive after sign-out are dropped.
- **Study space.** "చదువుకోవడానికి విండోస్ సర్దు" or "set up my study space" proposes a browser window and a Notes window side by side. You can choose between matching windows, correct the plan, approve it, stop it and undo it, from the PC or a paired phone. English, Telugu and Hindi work.
- **Undo moves only what Vayu moved.** A window you moved since then stays where it is.
- **Lost replies.** Vayu says it doesn't know what happened, and never repeats the move. **Verify current state** asks the same running copy of Vayu, even after an engine restart and a new sign-in.
- **Revoking a device ends its work,** including an Undo or Run it started.
- **Each signed-in device has its own request limit,** so one busy device can't block another device's Stop.
- **The new Vayu mark** is in the Windows app and installer.

An independent reviewer reported 12 problems. Eleven are fixed. Half of the twelfth is a choice that was already there, listed first below.

## Known gaps

- A complete command such as "move Notepad to the right" still runs without a review when no review is open. Only layouts, typing, clicking and closing ask first. The kit expects a review here too, so the owner should decide.
- BX-024 stays PARTIAL. This machine has no microphone, so "no recording after stop" was checked only in a browser with a synthetic one.
- Lock was tested with a second Windows desktop covering the screen, not with a real lock or administrator prompt.
- Vayu keeps its record of moves in memory. If the app closes, Undo and **Verify current state** no longer work for earlier moves.
- When the floating panel is open, the clear area beside the round button blocks clicks on whatever is behind it.
- Two status lines are English inside a Telugu or Hindi answer: "is already back" and "you moved it, so it stays".
- `supreme_e2e` failed its contrast check in 2 of 4 runs. It can scan the Search button while the button is still fading in. The button and script are older than this work.
- Routine suggestions count repeats across accounts, and `/audit` shows action types and times without an account filter. Both are older than this work.

## Undo this work

Revert `768e64b` to `d9414ee`, newest first, with `git revert --no-commit 6e2b8a2..d9414ee`. No stored data changes format. Install the PC app and engine from the same revision.

---

# Windows control, HTTPS pairing and local speech · NOT READY

Branch `cursor/native-desktop-control-31a3`, based on `vayu/private-voice` at `6ca196e`. It is not merged and nothing is deployed. No paid inference was used. Read [what was checked](docs/evidence-manifest.md) and [how to run it](README.md#control-this-pc-pair-a-phone-and-dictate-in-hindi-or-telugu).

## What works, on a Windows Server 2022 virtual machine

- The system-wide floating control, its settings, approvals and stop keys.
- Opening, arranging and closing apps, scrolling, clicking and typing, from the PC or from a paired phone client.
- HTTPS pairing on a private network by QR code and one-time code.
- Dictation in Hindi, Hinglish, Telugu and English. Spoken Hindi opened Notepad and typed approved text in the installed app.

## Blocked, and what unblocks each

1. **Physical Windows PC, Android phone, microphone and second monitor.** The owner follows the [runbook](docs/native-blocker-runbook.md). Covers BX-022, BX-063, BX-085, BX-087, BX-089, CE-088 to CE-090, CE-092 and AT-043.
2. **Live web search and AI providers.** The owner adds a Tavily or Brave key, or a model key, in Owner AI Vault or as a Cursor secret, and approves the spending. The adapters are tested only against synthetic replies.
3. **Wake word.** Not ready, and nothing listens in the background. The bar is at least 90% of clean phrases found and at most 5% of similar phrases wrongly accepted. The best setting of the sherpa-onnx gigaspeech keyword model found 72 of 82 (88%) and wrongly accepted 19 of 163 (12%). Its training data also has non-commercial access terms. A speech gate followed by TinyASR found 48 of 82 clean phrases (59%) and wrongly accepted 8 of 163 (5%). Neither passes. Neither accepted anything in 51 minutes of native speech. All wake phrases were synthetic.
4. **NVDA and TalkBack.** These need a person.
5. **Staging and rollback.** These need the owner's approval.

## Known gaps

- Outside a window layout, when two controls or windows match, Vayu refuses and gives a count. It does not list the choices.
- Very short clips can come back empty. Vayu then asks for the command again and runs nothing.
- The Hinglish figures come from synthetic voices only.

## Next action

Review the pull request, then run the physical checklist with the installers built by CI for that commit.

---

# VAYU paused · NOT READY

The exact checkout verified before this handoff is `90e9137751f1ffcd36ad79e787d978da325b539d` on `vayu/private-voice`. The implementation is `1dd1c465792c2638a42d88740be530e0e8a56c16`. The pause commit adds this record and [the strict verification snapshot](docs/strict-verification.csv) only. Resolve the pause commit itself with `git log -1 --format=%H -- HANDOFF.md` at the paused checkout. Historical remote references below describe earlier runs.

## Pause checks

- Linux backend regression passed 131 tests with one Starlette test-client deprecation warning. Ruff passed. Desktop TypeScript and Vite build passed. Chromium passed the reminder, pairing and synthetic microphone lifecycle checks against disposable fixtures. Test services were shut down.
- The existing Windows MSI, EXE and Android debug APK still match the 925eeb4 manifest from run 52691150434. These binaries predate this candidate. Check the branch workflow for the exact pushed SHA before using any newer artifacts. No physical-device certification.
- Checked the tracked tree and outgoing history with detect-secrets 1.5.0. The 62 tracked matches were already present in 925eeb4 and correspond to synthetic tests, credential field names, policy constants and model pins. No new credential identified. Raw logs and private evidence stay outside Git.
- All 2,997 unique tracking IDs retain their original statuses. R 27/1440, AT 9/385, EXEC 20/342, CE 31/140, BX 6/162 and WQ 4/528. The 131 tests do not promote those counts. Full tracker files and the evidence archive are preserved under /workspace/pause-90e9137. The original evidence remains in /workspace/evidence.

## Safe resume

Check `git status -sb`, `git rev-parse HEAD` and `git ls-remote origin refs/heads/vayu/private-voice`. Inspect native CI for that SHA, then review the unresolved gates below. Keep staging, spending, live provider calls, device operations and merges on hold pending applicable approval. Use only disposable fixtures for offline recovery. No ongoing development or monitoring is scheduled.

## Earlier workflow verification · NOT READY

Local application 1dd1c465792c2638a42d88740be530e0e8a56c16 on vayu/private-voice. The remote and verified binary baseline is 925eeb4. No new deployment, native build, paid inference or merge. Review [the proposed staging and cost limits](staging/PLAN.md) before any provisioning. Use [the device checklist](staging/DEVICES.md) with newly built candidate clients only after approval.

All three prior documents are present byte-for-byte in the 12,563-line master. Run python scripts/check_workflows.py followed by the paths of the 12000, 8000, 6000 and 700 documents in that order. Older counts below are historical. The new workflow ledger has 66 families and 528 cases. Four passed, 325 are provisionally blocked by their fixture or independent review, 199 have not run. Zero recorded failures and zero N/A. This is a first-pass classification, not an independent audit. Open cases include partial tests. No extra formal acceptance credit was taken.

## Candidate evidence

On Linux, backend python -m pytest -v passed 131 tests with one Starlette deprecation warning. Ruff and desktop npm run build passed. To repeat the Chromium checks use node reminder_lifecycle.mjs against the disposable tester engine and client described in docs/native-expansion.md, then node voice_lifecycle.mjs. Use the staging offline reproduction commands for the encrypted restore test.

- WQ-281 verified saved in-app delivery, dismissal, postponement, cancellation, deduplication and exact UTC conversion. The desktop must be open for a live alert. Ask and Plan showed a preview without writing. OS notification delivery and concurrent clients remain unverified.
- WQ-283 and WQ-284 verified timezone ambiguity handling, atomic edits and denial of another account's edit and deletion. The test covered America/New_York daylight transitions, UTC, Asia/Kolkata and the browser alias Asia/Calcutta.
- WQ-475 verified that invalid encrypted state blocks new work. The disposable draft and completed rename survived restoration. On checkpoint_recovery_required close traffic, preserve the failed volume, verify the last good snapshot and key, restore to a separate volume and restart. Inspect completed effects before retrying. Do not initialize the restored volume.
- Account context no longer falls back to shared session aliases. Clearing task history retains replay protection and other accounts' records. This does not repair any previously contaminated records. Review older snapshots before use.

Next verify actual interruption during checkpoint placement on a disposable volume, independent native speech data and authorized hardware. No physical/native parity or provider readiness is implied. See /workspace/evidence/ultimate/workflows.csv for the current ledger and /workspace/evidence/ultimate for logs.

## Historical expansion checkpoint

# Native expansion · NOT READY

Application 2f0ae950f211bd3658834f0241351e8411d6f890 on vayu/private-voice. Remote baseline 925eeb4. See [native evidence](docs/native-expansion.md), [staging approval](staging/PLAN.md), [device instructions](staging/DEVICES.md) and [speech findings](staging/SPEECH.md). No deployment, new native build, merge or paid request. Verify the candidate in Windows and Android CI before installation. The earlier binaries remain baseline artifacts only.

The 8,141-line expansion includes both prior documents verbatim. Six of 162 BX checks have direct passing evidence, including the backend compatibility test. Desktop microphone and pairing tests are partial device evidence. The prior cumulative ledger records 27/1440 requirements, 9/385 formal scenarios, 20/342 supplemental fixtures and 31/140 continuation checks. This pass does not promote old IDs automatically. The approval gate, device testing, Hindi/Telugu decoding, live provider permissions, native desktop control, independent review and remaining unrun checks stay open.

## Historical checkpoint below

# Vayu continuation • NOT READY

Application checkpoint `c5abf21e0d2be604ff11b07eecdd9afb23d74060` on `vayu/private-voice`. The release decision remains **NOT READY**. The older report below and [previous Linux notes](docs/continuation.md) describe earlier revisions.

## Resume

Run `git status -sb && git log -12 --oneline && python scripts/check_contract.py`, then `gh run list -R The-NK/THE-VAYU --commit "$(git rev-parse HEAD)"`. Verify the exact native job results before using artifacts. No deployment, release, production credentials or paid inference were used.

- The verified recovery bundle at cbebb68 was five commits ahead of 25772d3. Both are ancestors. The branch was fast-forwarded normally.
- Linux Python 3.12.14, backend `python -m pytest -v -rs` passed 103 tests after the PDF and numerical changes. Ruff passed. The baseline had 89 tests. Live Wikipedia results varied during regression. One response had insufficient evidence. The next full run passed. Keep real network tests distinct from isolated tests.
- Windows runner 52689435518 job 163062390380 passed the Tauri tests and built MSI and NSIS installers. Android runner 52689951620 job 163064083755 ran Gradle unit tests and assembled a debug APK at 28d7418. Its SHA-256 was 53649b21019972549c02406fc6763aa4e1ac435631ab6d6e21cad114428a409b. These are build results only. Physical-device and installation gates remain open.
- Files now have a five-minute approval lifetime. Use one service writer per data directory. For an interrupted placement, stop other writers, review the affected grant and issue an authenticated POST to `/files/bulk/recover` as the same account. Preserve the service encryption key. Recovery checks the encrypted journal, account, staging identity, content digests and existing names. On conflict, preserve both copies and request owner review. Completed batch undo remains in memory. Host power loss, hostile concurrent filesystem changes and multi-process operation remain unverified.
- [TinyASR](docs/tinyasr-local.md) can process WAV chunks through the Python preview callback. The display callback must never dispatch actions. Run `python scripts/probe_speech.py /path/to/fixtures` after installing the backend and placing the trusted Linux library, pinned packs, VAD and synthetic en.wav, hi.wav and te.wav there. The first synthetic Hindi and Telugu clips came back empty, probably because of a robotic test voice. Native FLEURS clips in English, Hindi and Telugu gave no empty results. A real microphone and real spoken commands are still untested, so do not claim multilingual readiness yet.
- The owner vault accepts NVIDIA_API_KEY and numbered suffixes. POST `/owner/catalog/nvidia/discover` requires a freshly authenticated owner and contacts the fixed NVIDIA listing endpoint. No inference is enabled by discovery. Synthetic adapter tests do not establish entitlements. Rotation, deletion and revocation suppress automatic reimport of retired values going forward.
- The built-in PDF exporter uses a limited Latin font. Long reports now paginate, with a ten-page cap. Use UTF-8 Markdown for unsupported scripts until multilingual PDF shaping and independent rendering pass. DOCX and PPTX remain unsupported. HTML slides are labeled separately.

## Gates still open

1. Verify current native installers on approved Windows and Android targets with physical audio, overlay, focus, privacy, NVDA and TalkBack tests. Check debug and production networking separately. Use a trusted HTTPS engine endpoint for real testing.
2. Exercise authorized Tavily or Brave, NVIDIA and other inference providers only after entitlement, cost and quota review. No live provider keys are needed for offline checks. Keep provider secrets out of the clients.
3. Reconcile remaining R, AT, EXEC and CE checks using explicit evidence. Do not promote historical totals by ID preservation. Complete review of native TinyASR, exports, backup, isolation, resilience and end-to-end workflows.
4. Use a dedicated persistent data volume and stable key. The Render free blueprint is ephemeral and automatic deploys are off. Staging, paid resources and production changes need explicit approval. Independent acceptance and rollback verification remain outstanding.

---

**Branch:** `vayu/private-voice` (`main` untouched at `f6cab48`)  
**Version:** `0.4.0`  
**Release Gate Decision:** **`NOT READY`** (all VM-runnable gates passed; paid search key, native/hardware, bulk-file engine, manual-SR, and staging/rollback gates remain blocked — see [`docs/native-blocker-runbook.md`](docs/native-blocker-runbook.md))

## Completed Milestones
1. **Phase 1 — Diamond Elite (`4f17931`)**: Backend hardening, Ask/Plan/Agent modes, approval binding, encrypted checkpoints, pairing challenges, WebSocket replay, React design system, FloatingOrb, 9-section SettingsCenter, OnboardingCard, Tauri Rust safety/window guards, Android Compose parity, Docker `diamond` images, and Render blueprint (`vayu-engine`, `singapore`, `free`, `autoDeployTrigger: "off"`, zero SRIT refs).
2. **Phase 2 — Diamond Elite Supreme v0.3.0 (`8a2d010` → `caec208`)**: Owner/user RBAC (`access.py`), N-scale write-only Fernet vault (`vault.py`), capability-aware catalog/quotas/spend (`router.py`), SSRF/XSS/injection-guarded live Wikipedia research (`research/search.py`), safe AST `Decimal` calculator (`tools/calculator.py`), doc analyzer + SHA-256 artifact generator (`tools/documents.py`), jailed code inspector (`tools/code_inspector.py`), `OwnerAdminPanel.tsx`, `ResearchPanel.tsx`, `CommandPalette.tsx`, Settings search, `supreme_e2e.mjs`, and Docker `supreme` images (`sha256:d9bc1734...`, `sha256:8c1146e4...`).
3. **Phase 3 B1–B3 — Beast-Class Universal Backend v0.4.0 (`eeb8824`)**:
   - `backend/vayu_engine/providers/vault.py`: added `tavily` and `brave` provider definitions + internal `get_enabled_secret()`.
   - `backend/vayu_engine/research/{retrieval.py,providers.py,search.py}`: `PublicSourceRetriever` (HTTPS+SSRF check on request & every redirect hop, max 3 hops, `Content-Type` allowlist, byte cap, 20x/2MiB decompression-bomb guard, `HTMLParser` `sec_N/p_M` locators, bounded pure-Python PDF text extraction with `page_N` locators & unreadable page flags); `TavilySearchAdapter`/`BraveSearchAdapter` + normalization/dedup + honest `provider_capabilities(vault)`; `quick`/`standard`/`deep` presets/budgets/outlines/stop_reason, freshness staleness, `update_sources` pin/exclude/resynthesize creating new revisions preserving history, `check_citation_support`, and `compare_options`.
   - `backend/vayu_engine/skills/registry.py`: versioned `SkillManifest`, `SkillRegistry`, strict schema/scope validation forbidding arbitrary exec, and `check_task_budget`.
   - `backend/vayu_engine/tools/{data_analysis.py,exporters.py,notes_store.py}`: fixed-point `Decimal` CSV analysis + missing/mixed/duplicate/outlier reporting + formula sanitization + zero-baseline SVG charts; real pure-Python PDF 1.4, real OpenXML `.xlsx` (with `=SUM(...)` formulas & formula-injection neutralization), overflow-splitting HTML slides, safe-copy SHA-256 preservation, honest rejection of `mp4`/`mov`/`avi`/`mkv`/`wav`/`mp3`/`pptx`/`docx`; account-scoped notes CRUD/search & conversation metadata.
   - `backend/vayu_engine/models/sqlite_store.py`: WAL SQLite `vayu_state.db`, `schema_migrations`, `verify_integrity()`, atomic `consume_approval_atomic()`, recurring `schedules` with slot dedup & expiry/cancel, coalesced `notifications`, and encrypted SHA-256 verified backup/restore.
   - `backend/vayu_engine/api/{access.py,app.py}`: public `/version` compatibility handshake, CORS `X-Vayu-Client-Version`, wired `/research/{providers,fetch-url,compare,{id}/sources}`, `/skills{,/validate}`, `/data/{analyze,chart}`, `/artifacts/{export,revise}`, `/notes`, `/conversations`, `/schedules{,/tick}`, `/notifications`, `/attachments/inspect`, `/answer/assist`, `/state/{backup,restore}`, and `sqlite_integrity_ok` in `/diagnostics`.
4. **Phase 3 B4 — Beast-Class Desktop UI v0.4.0 (`4ede583`)**:
   - `OwnerAdminPanel.tsx` (`Tavily Search` / `Brave Search`), `ResearchPanel.tsx` (honest general-search banner, `Quick`/`Standard`/`Deep` presets, direct `Read URL`, expandable evidence drawer with `Pin`/`Exclude`/`Re-synthesize`), `CommandPalette.tsx` (`role="listbox"`/`role="option"`, arrow/Enter/Escape nav, focus restore, disabled native launch reason, zero admin key actions for non-owners), `App.tsx` (`New topic`, `Hide private previews`, task status filter), `SettingsCenter.tsx` (`Vayu v0.4.0`), and `desktop/beast_e2e.mjs`.
5. **Phase 3 B5–B6 — Verification, Fixes, Docker `beast`, Visual Audit & 4-Track Traceability**:
   - Fixed WCAG 2.5.3 `label-content-name-mismatch` on `App.tsx` (`Hide private previews` / `Show private previews`), updated `supreme_e2e.mjs` for `role="option"`, and waited for Escape focus restore in `beast_e2e.mjs`.
   - Rebuilt Docker `beast` images, ran cold-start + 200-req RSS benchmark, updated `docs/architecture.md` (`R123.01` 4-platform matrix), `docs/native-blocker-runbook.md`, `docs/traceability.md`, `docs/acceptance-matrix.md`, `docs/evidence-manifest.md`, `docs/verification.md`, and `README.md`.

## Exact Test Results
- `backend` `ruff check vayu_engine tests`: **0 errors**
- `backend` `pytest -v`: **71 / 71 passed** (11.34s, incl. live `en.wikipedia.org` search & live `https://docs.python.org/3/` retrieval)
- `desktop` `npm run typecheck && npm run build`: **0 errors** (`dist/assets/index-D8pMeUiI.js` `261.89 kB` / `78.97 kB` gzip, `index-Dg7nIr_N.css` `15.25 kB`)
- `npm audit`: **0 vulnerabilities** · `pip-audit --skip-editable`: **0 known vulnerabilities**
- Secret scan (`git grep` + `rg desktop/dist`): **0 hits**
- Rust unit tests (`safety.rs` + `window.rs`): **7 / 7 passed**
- Playwright E2E (5 / 5 PASS, 0 page errors, 0 axe violations, 0 overflow incl. 320px / `en-XA` / 130%): `smoke.mjs`, `boundaries.mjs`, `diamond_e2e.mjs`, `supreme_e2e.mjs` (`AT-100` `p50=850ms`, `p95=860ms`), `beast_e2e.mjs`
- Docker `beast`:
  - `vayu-engine:beast` (`sha256:3482b65ca827399d670ee5ac8674faa6868fedf6b15bf3c16657da3512fa6a23`): cold start **`2,083 ms`**, `/health` `0.4.0`, `/ready` `checkpoint_ok: true`, `/version` `compatible: true` (`0.3.0`), `401 /tasks`, `403 /auth/register`, `403 /owner/credentials` (`user_b`), `general_web_search_enabled: false`, `skills_count: 9`, warm 200-req `/skills` **`p50=1.83 ms`, `p95=2.28 ms`, `max=23.59 ms`**, RSS **`44.61 MiB → 44.59 MiB`**
  - `vayu-desktop-web:beast` (`sha256:87a8ea794dc41558282b8bb679e91c629057605e017c986caadb899aec276188`): `--read-only` `/healthz` `ok`
  - `docker compose config -q`: **OK**

## 4-Track Status (+ Combined)
- **Requirements (`docs/traceability.md`)**:
  - Original (`R01.01`–`R52.09`): **387 / 468 VERIFIED** (`51` `IMPLEMENTED_NOT_VERIFIED`, `30` `BLOCKED`)
  - Supreme (`R53.01`–`R76.09`): **202 / 216 VERIFIED** (`14` `BLOCKED`)
  - Universal (`R77.01`–`R95.09`): **150 / 171 VERIFIED** (`21` `BLOCKED`)
  - Beast-Class (`R96.01`–`R125.09`): **257 / 270 VERIFIED** (`13` `BLOCKED`)
  - **Combined (`R01.01`–`R125.09`)**: **996 / 1,125 VERIFIED** (`51` `IMPLEMENTED_NOT_VERIFIED`, `78` `BLOCKED`; P0 `498 / 567`, P1 `498 / 558`)
- **Acceptance (`docs/acceptance-matrix.md`)**:
  - Original (`AT-001`–`AT-102`): **73 / 102 VERIFIED** (`29` `BLOCKED`, `0` `FAILED`, `0` `NOT_RUN`)
  - Supreme (`AT-103`–`AT-163`): **51 / 61 VERIFIED** (`10` `BLOCKED`, `0` `FAILED`, `0` `NOT_RUN`)
  - Universal (`AT-164`–`AT-214`): **39 / 51 VERIFIED** (`12` `BLOCKED`, `0` `FAILED`, `0` `NOT_RUN`)
  - Beast-Class (`AT-215`–`AT-280`): **58 / 66 VERIFIED** (`8` `BLOCKED`, `0` `FAILED`, `0` `NOT_RUN`)
  - **Combined (`AT-001`–`AT-280`)**: **221 / 280 VERIFIED** (`59` `BLOCKED`, `0` `FAILED`, `0` `NOT_RUN`)

## Unresolved Blockers & Realistic Time Remaining
| Blocker | Why Blocked | Estimated Effort (with Host/Key) |
|---|---|---|
| Live general web search (`Tavily` or `Brave`) | No paid/owner search key configured (`AT-164`, `AT-167..169`, `AT-210`) | 0.5 hr |
| Windows Tauri native package & multi-monitor orb | No Windows 11 host / `webkit2gtk-4.1` (`AT-003`, `AT-153`, `AT-155`, `AT-207`) | 1.5–2 hrs |
| Android Gradle build & device overlay tests | Maven Central HTTP `429` on VM; no device/AVD (`AT-004`, `AT-154`, `AT-156`, `AT-208`) | 2–3 hrs |
| Physical mic / headset / Bluetooth audio, voice latency & live vision model | Headless VM fake media device; no vision model (`AT-018`, `AT-157`, `AT-204`, `AT-206`, `AT-268`) | 1–1.5 hrs |
| Manual NVDA & TalkBack audits | Requires human screen-reader run (`AT-013`, `AT-158..159`, `AT-209`, `AT-274..275`) | 1–2 hrs |
| Bulk file rename/move preview & conflict rollback engine | Not yet implemented client-side (`AT-237..239`) | 2–3 hrs |
| Owner-approved live Render staging deploy, pairing & rollback | Explicit approval boundary; do not touch SRIT (`AT-160..161`, `AT-211`, `AT-270`) | 1 hr |
