# Render staging design review

Review date: 2027-01-01. No deployment was attempted. No Render workspace was opened. No SRIT resource was changed.

## EXEC-301 Isolation

`render.yaml` defines one web service, `vayu-engine`. The inspected staging files are `render.yaml`, `staging/compose.yaml`, `staging/PLAN.md`, `docs/deployment.md`, `docker-compose.yml`, and `.github/workflows/ci.yml`. A case-insensitive search of `render.yaml`, `staging/compose.yaml`, `staging/PLAN.md`, `docker-compose.yml`, and the CI workflow found no SRIT name. `docs/deployment.md` names SRIT only in the prohibition against touching that workspace. The files match the Agent A baseline `caf5fb63cc7f546c77072e76631d86d7ad40d736`.

## EXEC-302 Region

Render's published region list on 2027-01-01 names Oregon, Ohio, Virginia, Frankfurt, and Singapore. India is not a listed region. Singapore is the listed region nearest India. The blueprint keeps `region: singapore`. Changing that region needs a new owner decision because Render does not move an existing service to another region.

Source: https://render.com/docs/regions

## EXEC-303 Secrets

The blueprint lists only these variable names, each with `sync: false` and no value:

- `VAYU_PAIRING_KEY`
- `VAYU_ENCRYPTION_KEY`
- `VAYU_CORS_ORIGINS`

Model and search keys stay outside the committed blueprint. The documented names are `OPENAI_API_KEY`, `GEMINI_API_KEY`, `TAVILY_API_KEY`, and `BRAVE_API_KEY`. Values belong in the owner vault or the host secret store. `docs/parallel/secret-setup.md` lists names only.

## EXEC-304 Free plan

The blueprint uses `plan: free` and defines no persistent disk. The staging plan states that the free Render blueprint lacks durable storage. `docs/deployment.md` states that the free tier sleeps after idle time, starts cold, and resets the local filesystem on restart. Recurring schedules are not reliable on that tier. The documented spend ceiling for the private staging plan is $0 incremental. No paid instance was created.

## EXEC-305 Auto-deploy

`render.yaml` sets `autoDeployTrigger: "off"`. The CI workflow publishes an image only when the ref is `refs/heads/main`. This review made no deploy and did not enable a production trigger.

## EXEC-306 Approval

`staging/PLAN.md` still says the decision is awaiting owner approval. This run prepared the review and did not deploy. Live staging checks EXEC-307 through EXEC-310 stay NOT_RUN until an owner authorizes a staging deploy and the required keys.
