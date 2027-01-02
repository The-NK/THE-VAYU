# Release gates

Release stays NOT READY. These gates are independent. Passing one gate does not pass another.

## Correctness

Backend correctness on this branch is the offline suite: ruff, the contract check, and `python -m pytest -q` from `backend/`. A passing offline suite does not prove live providers, native clients, or staging.

## Security

Security gates include pairing, account isolation, origin denial, secret redaction, and refusal of coding execution. A gate that was not run stays unverified.

## Privacy

Privacy gates include account-scoped notes, drafts, and research records. Optional telemetry stays opted out and sends nothing.

## Usability

Usability gates that need the desktop or Android display stay open for Agent A. This branch does not mark those gates passed from backend tests alone.

## Accessibility

Accessibility gates that need a manual screen-reader run stay open. An automated backend test does not replace that run.

## Performance

Performance gates that need measured device latency stay open. A bounded offline credential sample is not a device performance result.

## Capability audit

`GET /capabilities` sets `omnipotent` false and `production_verified` false. Live provider, coding execute, and messaging send flags stay false. Wikipedia is encyclopedia only. General web search stays unavailable until an owner authorizes a search credential.

## Defects before release approval

Confirmed critical or major defects stay release blockers. The wave 91 ledger used platform `windows` and CI failed the release ledger gate that requires `windows-server-2022-vm`. That defect was corrected before later checkpoints. Release approval is still withheld because required gates remain unverified or blocked.

## Minor issues

The platform label defect was a ledger label error, not a product authorization bypass. Impact: CI failed on `a83d63c` until the labels were corrected. The negative test `test_release_ledger_keeps_commit_environment_and_evidence_class` remains in the suite.

## Counts

Acceptance counts come from the intelligence ledger and the contract check. Marketing ratings are not used. Historical traceability totals are recorded in `docs/parallel/baseline-review.md` and are not current branch evidence.
