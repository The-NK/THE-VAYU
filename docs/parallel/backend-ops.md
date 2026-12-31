# Backend operations

Instructions for the intelligence branch. No secret values. Tested source SHA: `8856e3a0f6ada6dd0db7405918c64314565b6185`. The snapshot SHA is also recorded in `docs/parallel/intelligence-progress.md`.

## Configuration

Set these names in the server environment. Do not put values in chat, client builds, or this file.

- `VAYU_PAIRING_KEY`
- `VAYU_ENCRYPTION_KEY`
- `VAYU_SECONDARY_KEYS`
- `VAYU_DATA_DIR`
- `VAYU_CORS_ORIGINS`
- `VAYU_ENV`
- `VAYU_PORT`

`VAYU_ENV` must be `development`, `staging`, or `production`. `VAYU_PORT` must be an integer from 1 to 65535. `VAYU_ENCRYPTION_KEY` must be a Fernet key. An invalid value raises a named remediation and does not repeat the key.

## Health checks

- `GET /health` returns status `ok` and version `0.4.0`.
- `GET /ready` returns `ready` when the checkpoint loaded, and `degraded` when checkpoint recovery is required.
- `GET /diagnostics` requires a paired session and sets `secrets_exposed` false.

A foreign `Origin` returns 403. The configured origin is allowed.

## Deployment limits

No host was deployed from this branch. `render.yaml` keeps `autoDeployTrigger` off. Image publish stays limited to `main`. A free Render tier sleeps, has a cold start, and is not a reliable background scheduler. Schedules run only when `/schedules/tick` is called. Deployment, merge, and publish need owner approval.

## Troubleshooting

- Quota: a provider 429 is classified as rate limited or quota exhausted. Wait for the recorded retry guidance. Do not retry in a storm. Live provider calls are not authorized on this branch.
- Connection: an unauthenticated request returns 401. A disconnected command stream leaves the task cancelled. Read the task snapshot and the saved draft before retrying. `GET /drafts/{session_id}` returns the preserved draft.
- Unavailable device: PC control stays unavailable while the desktop broker reports no online device. Android was not run on this runner and stays unavailable in the capability matrix.
- Checkpoint: a damaged checkpoint makes `/ready` degraded and pairing return 503 `checkpoint_recovery_required`. The damaged bytes are left unchanged.

## Regression command

From `backend/`:

```
python -m ruff check vayu_engine tests
python -m pytest -q
python ../scripts/check_contract.py
```
