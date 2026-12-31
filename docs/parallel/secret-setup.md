# Secret setup guide

Configuration names only. This file contains no secret values.

## Server names

| Name | Where it lives | Purpose |
|---|---|---|
| `VAYU_PAIRING_KEY` | Server environment | Owner pairing secret. Rotate this to end sessions. |
| `VAYU_ENCRYPTION_KEY` | Server environment | Stable Fernet key for encrypted local stores. |
| `VAYU_SECONDARY_KEYS` | Server environment | Optional `account:key` entries for non-owner accounts. |
| `VAYU_DATA_DIR` | Server environment | Directory for encrypted memory, notes, vault and checkpoints. |
| `VAYU_CORS_ORIGINS` | Server environment | Exact client origins. Staging uses `http://tauri.localhost`. |
| `VAYU_STAGE_IMAGE` | Staging host environment | Verified local image ID. Not a secret. |
| `VAYU_STAGE_VOLUME` | Staging host environment | Dedicated volume name. Not a secret. |
| `VAYU_STAGE_IP` | Staging host environment | Approved private interface address. Not a secret. |
| `VAYU_STAGE_HOST` | Staging host environment | Certificate DNS name. Not a secret. |
| Provider keys | Owner vault or server environment | Never placed in a client build. |

Clients receive a session token after pairing. They do not receive provider keys or the encryption key.

## Missing key

Production startup refuses to run when `VAYU_ENCRYPTION_KEY` or `VAYU_PAIRING_KEY` is missing. A development profile may create a local key file once and reuse that same file on the next start. An existing encrypted store opened with a different key fails closed. The ciphertext is left unchanged.

## Rotation and recovery

1. Copy the data directory to a disposable location.
2. Keep the original `VAYU_ENCRYPTION_KEY` with that copy until the copy has been read back.
3. Open the copy with the original key and confirm notes, grants and pending review state.
4. A wrong key must fail and must not rewrite the store.
5. Replacing the Fernet key in place locks the old ciphertext. Recovery uses the matching key and the matching backup.
6. Rotate `VAYU_PAIRING_KEY` separately when sessions must end. That rotation does not replace the encryption key.

## Backup scope

A disposable backup covers the encrypted data directory: memory, notes, owner vault, SQLite schedules, and the task checkpoint. Desktop jobs are memory-only and are not restored. Provider secret values are not written into this guide.

## Rollback

Restore a disposable copy. Compatible checkpoint schema version 1 reloads pending review without dispatching desktop jobs, because jobs are memory-only. An incompatible checkpoint schema leaves the service degraded and does not rewrite the checkpoint bytes. Test restoration on the disposable copy only.

## Retention and recovery limits

Notes, memory, calendar, reminders and the task checkpoint stay until the owner deletes them or replaces the data directory. This build does not expire those records on a timer. Desktop jobs live only in memory and disappear on restart. A failed checkpoint write marks the service degraded and later commands are refused until recovery. Recovery time was not measured on this machine. Checkpoint migration accepts schema version 1. SQLite backup restore accepts schema versions 1 and 2. An incompatible schema is left unchanged.
