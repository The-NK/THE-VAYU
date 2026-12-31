# Agent B · Universal intelligence

Working checkpoint for the isolated intelligence workstream. Central ledgers `docs/ax-current.csv` and `docs/strict-verification.csv` were left unchanged.

## Snapshot

- Branch: `cursor/intelligence-backend-3fc5`
- Tested source SHA: `eaf5ab2a526e601b945685525b4943f730c9b66a`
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

## Next executable action

Retest AX-21.1 export/draft counters, AX-21.3 delayed session reply, reminder recovery, provider entitlement states, and remaining B-lead productivity rows. Resume:

```
cd backend && python -m pytest -q tests/test_notes_workflow.py
```

Rollback: reset `cursor/intelligence-backend-3fc5` to `caf5fb63cc7f546c77072e76631d86d7ad40d736`. Do not merge.
