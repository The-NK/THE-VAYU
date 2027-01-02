# VAYU staging decision · awaiting owner approval

**Proposed spend ceiling $0 incremental.** Use one existing dedicated Linux VM with Docker Compose v2, private VPN, DNS, device-trusted certificate, encrypted disk and encrypted backup capacity already paid for by the owner. Reserve 2 vCPU, 2 GiB RAM and 10 GiB free as an initial planning estimate. These resources and their availability are unconfirmed. No rental, domain purchase, paid CI, external API, public ingress or paid inference is authorized. If capacity, certificate renewal, VPN, backup, transfer or electricity incurs a new charge, stop and obtain an itemized quote and a new approval. No automatic deployment or provider activation.

**Approval requested before provisioning** — confirm this private host arrangement, a private interface IP, certificate DNS name, permitted Windows and Android testers, a two-hour test window, retention and $0 ceiling. Supply only nonsecret details. Keep provider use disabled. Stop after the window and retain encrypted evidence and the recovery snapshot for seven days subject to owner approval. Never paste keys into chat.

## Scope and controls

Use The-NK/THE-VAYU branch vayu/private-voice, local engine candidate 1dd1c465792c2638a42d88740be530e0e8a56c16 based on 925eeb4a2def36e06017685b6f84668fb5348560. The original FastAPI object runs as one Uvicorn worker, UID 10001. Use the separate reviewed staging files here with the tested candidate image. No changes to main, Render, production, or the native artifacts. No second runtime. The existing free Render blueprint lacks durable storage.

The local Linux image ID is sha256:29d624e070db939b0d68a29907f50d1320dcef5c5b8fe176564da6f614196214. This is an image ID, not a registry digest. Transfer by owner-approved private channel after approval, verify the export hash independently and compare docker image inspect output. A new build needs fresh verification because dependencies can change.

## Offline reproduction

Activate the backend virtual environment with tzdata 2026.6 installed and Docker Buildx available. From the repository root verify that vayu-validation:925eeb4 has image ID sha256:c5eaaeb15a52725d62d1f195b0694fdc01edf1578f60e65e2831f3556fb9712d before building. The staging Dockerfile copies just the five updated Python modules and the pinned tzdata package into that exact local base. The original base loses notes on restart. Never revert to that base for active note storage. If the base is unavailable rebuild from the original backend Dockerfile at the candidate commit and repeat all tests and approval with the new ID.

```sh
sh staging/build-offline.sh
sh staging/rehearse.sh vayu-validation:wq-v2
```

The disposable rehearsal uses loopback, synthetic keys and temporary mounts. It verifies TLS, access controls, encrypted archive integrity and application restart. It cannot verify the VPN, host disk, real certificate, native clients, power loss, restore time or firewall. The separate persistent Docker volume test at 925eeb4 covered the credential registry. The note store rewrites its encrypted file on each change. Keep staging small and use one writer only.

## Only after approval

1. On the dedicated VM, configure split DNS for the VPN IP and a trusted full-chain certificate for that hostname. Require a current Docker engine. Deny incoming TCP 8443 except from the two approved VPN peers in the forwarding firewall including Docker forwarding rules. Deny other ingress and container-initiated outbound traffic including DNS, IPv6 and metadata endpoints. Allow established replies. Verify from an excluded peer before pairing. Private binding alone does not enforce these controls.
2. Owner creates /etc/vayu-staging on encrypted storage, directory root:10001 mode 0750, files root:10001 mode 0440. Restrict administrator and Docker access. Use the owner's secret manager to create independent random 32-byte lowercase hex values in files owner and device. Generate a separate stable Fernet key with cryptography.fernet.Fernet.generate_key() into fernet. Store recovery copies separately in the owner vault. Provide fullchain.pem, key.pem and trust.pem (CA bundle). No other files. The wrapper maps these to VAYU_PAIRING_KEY, tester in VAYU_SECONDARY_KEYS and VAYU_ENCRYPTION_KEY inside the process. The owner key stays on the owner workstation. Rotate the tester key between testers and restart to invalidate sessions. Replacing the Fernet key directly will lock out the data.
3. Use an encrypted Docker data root. Ensure launch.py is readable by UID 10001 and protected against modification. In the staging directory set these nonsecret values with the approved host details. Keep the firewall closed to clients during initialization.

```sh
export VAYU_STAGE_IMAGE=sha256:29d624e070db939b0d68a29907f50d1320dcef5c5b8fe176564da6f614196214
export VAYU_STAGE_VOLUME=vayu-staging-001
export VAYU_STAGE_IP='<approved private IPv4>'
export VAYU_STAGE_HOST='<approved DNS name>'
docker compose config -q
docker image inspect "$VAYU_STAGE_IMAGE" --format '{{.Id}}'
docker volume create "$VAYU_STAGE_VOLUME"
docker compose run --rm --no-deps engine python /app/launch.py initialize
docker compose up -d --no-build --wait --wait-timeout 120 engine
docker compose exec -T engine python /app/launch.py check
```

Use a fresh unique volume name. Initialization requires an empty mount writable by UID 10001. If the volume is inaccessible stop and have the host administrator verify its mapping and ownership. Never initialize restored data. The marker binds the volume to the storage key. The read-only service uses /var/lib/vayu for state. Tauri's Windows webview may send http://tauri.localhost or https://tauri.localhost. Both are allowed CORS origins. Network requests still require HTTPS. Native Android sends no browser origin.

4. From each authorized peer check https://HOST:8443/health (200, status ok, version 0.4.0), /ready (200, ready and checkpoint_ok true), /version and unauthenticated /tasks (401). Never bypass TLS checks. Verify blocked origin, anonymous registration 403, tester denial of /owner/credentials and no unexpected egress. Monitor Docker health every 30 seconds. The check validates certificate hostname, both JSON responses and disk write/fsync. Three consecutive failures mark unhealthy. Docker does not automatically roll back. Stop traffic on a single integrity, authorization, TLS or data isolation failure. Review sanitized request IDs only.
5. Use [the device checklist](DEVICES.md). Create a synthetic note and plan, restart once, pair again and compare IDs and contents. Check unrelated account isolation. Record UTC time, build hashes, disk space, observed responses and redacted failure detail. Live search and provider tests need separate scope and budget.

## Backup and rollback

Before any change close client access, run docker compose stop engine and confirm no writers. Take an encrypted, consistent host snapshot of the full volume including hidden files and ownership. Keep a protected file SHA-256 manifest, image ID, wrapper revision and key version separately. Test restoration to a fresh isolated volume before switching versions. Do not copy a live database. Proposed recovery point is the last stopped snapshot. Allow 30 minutes as a recovery target, unmeasured on the host.

On failure stop the service, preserve the failed volume, restore the last approved snapshot to a different volume, verify its manifest and UID, restore the matching secret version and previous wrapper and image. Set VAYU_STAGE_VOLUME to the restored volume and VAYU_STAGE_IMAGE to the previous ID. Run docker compose up -d --no-build --force-recreate --wait engine without initialization. Repeat all health, permission and account checks before reopening the firewall. On the first deployment or any mismatch leave staging stopped. Never use down -v. Record any post-snapshot writes for owner review. Revoke tester access and close VPN rules after tests.
