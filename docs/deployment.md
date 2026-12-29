# Deployment runbook

## Isolation and approval

No remote service was provisioned. The Blueprint describes only the backend. Use the separate **Vayu** Render workspace in **Singapore**. Before authorizing a sync, inspect the selected workspace and change list. Stop if SRIT, an existing shared resource, a paid plan or a different region appears. Do not reuse another project's secrets, custom domain, volume or service. The repository must contain this revision on the branch selected for the Blueprint. Changes here are local commits.

Automatic deployment is off. A first Blueprint sync can create a public endpoint even with automatic deployment off. Obtain release approval before syncing. The free configuration is for evaluation with disposable data. It can sleep, lose filesystem state and invalidate sessions on restart. Do not store sensitive data there. Plan isolated persistent storage, backups, retention and key recovery before relying on saved data. A private deployment with restricted network access is preferred.

## Configuration

| Variable | Use |
|---|---|
| VAYU_PAIRING_KEY | Required random owner secret of at least 32 ASCII characters. Use 32 random bytes encoded as URL-safe text. Never embed this in an app or Vite variable |
| VAYU_ENCRYPTION_KEY | Required in production. Base64 Fernet key. Preserve it across restarts. Changing it without migration makes stored memory unreadable |
| VAYU_CORS_ORIGINS | Comma-separated exact origins, including scheme and port where applicable. Use only the intended HTTPS client in production. No wildcard |
| PORT | Render injects this. The backend binds 0.0.0.0 and the health check follows this value. VAYU_PORT defaults to 8420 in Docker |
| VAYU_DATA_DIR | /var/lib/vayu in Docker, writable by UID 10001. Restrict the directory to the service |
| VAYU_ALLOWED_HOSTS | Comma-separated domains for engine URL validation. This does not give the server browsing access |
| VAYU_BATCH_CONFIRMATION_THRESHOLD | Existing policy item limit, default 5 |
| VITE_VAYU_ENGINE_URL | Public backend URL, no trailing slash. Set at web build time. Defaults to http://127.0.0.1:8420 |
| VAYU_ENGINE_BASE_URL | Android build environment. Set the exact HTTPS origin. The inherited emulator HTTP default is rejected by the client |

Use a private terminal or password manager to generate two independent values. For example, with the Python environment active, both of these export values without printing them.

```sh
export VAYU_PAIRING_KEY="$(python -c 'import secrets; print(secrets.token_urlsafe(32))')"
export VAYU_ENCRYPTION_KEY="$(python -c 'from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())')"
```

Keep the values in a secret manager. Pair only from trusted, locally built clients. Restart with a new pairing secret to reset all sessions after suspected exposure. Do not rotate the encryption key as part of that operation.

## Loopback Docker

Run from the repository root with both secrets exported. Prepare the optional model first if wanted. Use one worker and one replica.

```sh
docker compose config -q
docker compose up --build -d
curl -fsS http://127.0.0.1:8420/health
curl -fsS http://127.0.0.1:8080/healthz
```

Open http://127.0.0.1:8080 locally. Use docker compose down to stop. The named volume survives ordinary shutdown. On a managed network with a private CA use a trusted BuildKit secret on each standalone build, for example
```sh
docker build --secret id=ca,src=/etc/ssl/certs/ca-certificates.crt -t vayu-engine backend
```

The secret mount is optional and used only during dependency installation. No CA or pairing key is baked into the image.

## Render preflight and later release

Validate locally with PyYAML and jsonschema installed. The schema checks structure. Account entitlements, region capacity, secrets, TLS, streaming behavior through the proxy and first deploy still require verification on Render.

```sh
curl -fsSL https://render.com/schema/render.yaml.json -o /tmp/render-schema.json
python -c "import json,yaml,jsonschema; jsonschema.validate(yaml.safe_load(open('render.yaml')),json.load(open('/tmp/render-schema.json')))"
```

After approval, select the isolated workspace, repository and release branch, review render.yaml, enter the three sync-disabled variables privately and check the plan again. Build the web client separately with the resulting HTTPS origin. Serve it over HTTPS, restrict framing, allow audio only on the intended origin and avoid analytics or request-body logging. A hosted engine only receives submitted text. It cannot access a user's microphone or launch local programs.

Before accepting traffic, verify GET /health, a 401 from GET /tasks without credentials, exact CORS behavior, successful pairing, denial with a revoked grant, a reversible test note and line-by-line streaming. Check that proxies preserve authorization and disable response buffering. On failure stop traffic, revert to the previous known-good image and restore the matching data snapshot and encryption key. Never downgrade encrypted data files into the previous plaintext reader.
