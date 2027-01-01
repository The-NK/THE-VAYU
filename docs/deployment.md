# Deployment & Staging Readiness Runbook (Isolated Vayu Singapore Workspace)

> **Approval Boundary:** No remote service has been provisioned or deployed. `render.yaml` has `autoDeployTrigger: "off"`. **Never deploy, merge to `main`, incur charges, or touch any SRIT repository/workspace/secret without explicit owner approval.**

## 1. Isolation Guarantee (Zero SRIT Dependencies)
- Repository: `The-NK/THE-VAYU` (candidate branch `vayu/private-voice`).
- Blueprint: [`render.yaml`](../render.yaml) defines **only** the isolated `vayu-engine` Docker web service (`region: singapore`, `numInstances: 1`, `autoDeployTrigger: "off"`, `healthCheckPath: /health`).
- Verified isolation: zero references to SRIT services, domains, databases, disks, or secrets in `render.yaml`, `docker-compose.yml`, or backend/desktop builds.
- Before authorizing a Blueprint sync, inspect the selected Render workspace name and change preview. Abort immediately if SRIT, an existing shared resource, or a different region appears.

## 2. Service Architecture & Cost Breakdown
| Tier | Monthly Cost | Storage / Behavior | Recommended Use |
|---|---:|---|---|
| **Free Evaluation** (`plan: free` in `render.yaml`) | **\$0 / mo** | Ephemeral filesystem; spins down after idle (~15 min); cold start ~30–60s; resets files on redeploy/restart | Short-lived staging smoke tests & disposable accounts **only** (do NOT rely on recurring schedules while sleeping) |
| **Starter Persistent** (`plan: starter`, optional upgrade after owner approval) | **\$7 / mo** + **\$0.25 / GB / mo** persistent disk (e.g. 1 GB = \$0.25) | Always-on single worker; mount Render Disk at `/var/lib/vayu` (writable by UID `10001`) so `vayu_state.db`, `owner_credentials.enc`, and `memory.db` survive restarts | Real single-owner staging/production use |
| **Optional Paid Search API** (owner-chosen) | Pay-as-you-go / free dev tier | Tavily or Brave Search API key entered in Settings → Owner AI Vault (never committed) | Enables `general_web_search_enabled: true` |

## 3. Exact Environment Secret Names (Configure in Render Dashboard Only)
All secrets are `sync: false` in `render.yaml` and must **never** be committed to Git, Vite `VITE_*` variables, or chat messages.

| Variable | Required | Format & Purpose |
|---|---|---|
| `VAYU_PAIRING_KEY` | **Yes** | Random owner secret, ≥32 printable ASCII chars. Grants `role: "owner"`. |
| `VAYU_ENCRYPTION_KEY` | **Yes (staging/prod)** | Valid base64 Fernet key. Keep identical across restarts so `memory.db`, `owner_credentials.enc`, and `vayu_state.db` stay readable. |
| `VAYU_CORS_ORIGINS` | **Yes** | Exact HTTPS client origin(s), comma-separated, **no wildcard `*`** (e.g. `https://vayu-web.example.com`). |
| `VAYU_SECONDARY_KEYS` | Optional | Comma-separated `user_id:key` entries for non-owner users (`role: "user"`, blocked from `/owner/*`). |
| `TAVILY_API_KEY` | Optional | Enables Tavily general web search (`general_web_search_enabled: true`). Can alternatively be added via Owner AI Vault UI. |
| `BRAVE_API_KEY` | Optional | Enables Brave general web search (and automatic failover if Tavily is also configured). |
| `VAYU_DATA_DIR` | Docker default `/var/lib/vayu` | Mount persistent disk here on Starter plan. |
| `PORT` | Injected by Render | Backend binds `0.0.0.0:$PORT`; Docker default is `8420`. |
| `VITE_VAYU_ENGINE_URL` | Web build-time | Exact public HTTPS backend URL (no trailing slash). |
| `VAYU_ENGINE_BASE_URL` | Android build-time | Exact public HTTPS backend URL (cleartext HTTP disabled in manifest). |

Generate independent owner secrets locally without printing them:
```sh
export VAYU_PAIRING_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
export VAYU_ENCRYPTION_KEY="$(python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())')"
```

## 4. Loopback Docker Validation (No External Cost)
```sh
docker compose config -q
docker compose up --build -d
curl -fsS http://127.0.0.1:8420/health
curl -fsS http://127.0.0.1:8420/ready
curl -fsS http://127.0.0.1:8420/version
curl -fsS http://127.0.0.1:8080/healthz
```
On networks with a private CA, pass `--secret id=ca,src=/etc/ssl/certs/ca-certificates.crt` to `docker build` (never baked into the image).

## 5. Post-Approval Staging Health Check & Pairing Procedure
After explicit owner approval to sync and deploy **Vayu Singapore staging**:
1. Validate Blueprint schema locally:
   ```sh
   curl -fsSL https://render.com/schema/render.yaml.json -o /tmp/render-schema.json
   python -c "import json,yaml,jsonschema; jsonschema.validate(yaml.safe_load(open('render.yaml')),json.load(open('/tmp/render-schema.json')))"
   ```
2. Trigger manual deploy of `vayu-engine` from the approved commit on `vayu/private-voice`.
3. Verify unauthenticated & auth boundaries:
   - `GET https://<vayu-host>/health` → HTTP `200`, `version: "0.4.0"`
   - `GET https://<vayu-host>/ready` → HTTP `200`, `checkpoint_ok: true`
   - `GET https://<vayu-host>/version` (header `X-Vayu-Client-Version: 0.3.0`) → HTTP `200`, `compatible: true`
   - `GET https://<vayu-host>/tasks` (no auth) → HTTP `401`
   - `POST https://<vayu-host>/auth/register` → HTTP `403` `public_owner_bootstrap_forbidden`
   - `GET https://<vayu-host>/owner/credentials` (with non-owner token) → HTTP `403` `owner_required`
   - Confirm headers: `Cache-Control: no-store`, `X-Request-ID`, HTTPS TLS, exact CORS origin.
4. **Device Pairing Procedure (Windows / Android / Web)**:
   - Enter `https://<vayu-host>` as backend origin (HTTPS required on Android).
   - Pair using the owner `VAYU_PAIRING_KEY` (or a scoped `user_id:key` for non-owner verification).
   - Confirm `GET /research/providers` reports `"general_web_search_enabled": true` once Tavily/Brave key is saved in Settings → Owner AI Vault.
   - Verify a live cross-domain search, streaming task response, note create/delete, and session logout/revocation.

## 6. Rollback Plan (`AT-270`)
1. If any post-deploy health, auth, CORS, streaming, or SQLite integrity check fails, **stop routing traffic**.
2. In Render Dashboard → `vayu-engine` → **Events**, redeploy the previous known-good commit/image (`caec208` / `v0.3.0` digest `sha256:d9bc1734...`).
3. Keep `VAYU_ENCRYPTION_KEY` unchanged during rollback so encrypted files remain readable; restore the matching pre-deploy encrypted backup (`POST /state/restore` with SHA-256 verification) if schema changes require it.
4. Confirm `GET /health` returns HTTP `200` and record the incident timestamp + commit SHA in `HANDOFF.md`.
5. **Credential Incident Revocation**: Rotate `VAYU_PAIRING_KEY` to immediately invalidate all paired sessions without rotating `VAYU_ENCRYPTION_KEY`. Suspend/revoke any compromised LLM/search key inside Settings → Owner AI Vault.

## 7. Hosted orchestration
The Render blueprint runs the `vayu-engine` Docker web service. Model inference stays with a configured external provider or the local rules engine. The blueprint names no GPU, and the selected runtime is an orchestrator rather than a local GPU host. No remote service has been provisioned from this note.
