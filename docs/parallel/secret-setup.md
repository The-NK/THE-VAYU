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

Provider environment names use a base name such as `OPENAI_API_KEY` and optional numbered suffixes such as `OPENAI_API_KEY_1`. Discovery reads the base name and any numbered suffix. It does not stop at 10, 20, or 27 keys. Empty values are skipped. Malformed values are skipped. An identical secret is counted as a duplicate and is not stored again. The public list omits the secret and the deduplication tag. A metadata backup accepts at most 500 records. A larger backup is refused with `backup_too_large`. A bounded check of 40 synthetic numbered keys is the performance sample. That sample is not a claim of unlimited capacity.

## Owner recovery

The owner recovers access by pairing again with `VAYU_PAIRING_KEY` on the server. There is no unauthenticated recovery route. A public registration request returns 403. A lost pairing key is replaced in the server environment. The replacement ends existing sessions. It does not reveal the previous key. Credential replacement stages the new secret and keeps the previous secret until a later validation. A failed replacement keeps the previous secret. Deletion removes the credential immediately. A metadata backup contains no secret. Restoring that backup after deletion requires secret re-entry and does not revive the deleted secret.

## Missing key

Production startup refuses to run when `VAYU_ENCRYPTION_KEY` or `VAYU_PAIRING_KEY` is missing. A development profile may create a local key file once and reuse that same file on the next start. An existing encrypted store opened with a different key fails closed. The ciphertext is left unchanged.

## Rotation and recovery

1. Copy the data directory to a disposable location.
2. Keep the original `VAYU_ENCRYPTION_KEY` with that copy until the copy has been read back.
3. Open the copy with the original key and confirm notes, grants and pending review state.
4. A wrong key must fail and must not rewrite the store.
5. Replacing the Fernet key in place locks the old ciphertext. Recovery uses the matching key and the matching backup.
6. Rotate `VAYU_PAIRING_KEY` separately when sessions must end. That rotation does not replace the encryption key.

## Compromised provider credential

1. Revoke the credential in the owner vault. Revocation clears the stored secret and marks the credential revoked.
2. Confirm a later credential test reports revoked and does not return the secret.
3. Replace the provider key at the provider, then store the new key through the owner vault. Do not paste the key into chat, diagnostics, or this guide.
4. Review the owner audit for the revoke event. The audit names the credential id and omits the secret value.
5. Revoke the paired device or rotate `VAYU_PAIRING_KEY` when the session itself may be compromised.

## Backup scope

A disposable backup covers the encrypted data directory: memory, notes, owner vault, SQLite schedules, and the task checkpoint. Desktop jobs are memory-only and are not restored. Provider secret values are not written into this guide.

## Rollback

Restore a disposable copy. Compatible checkpoint schema version 1 reloads pending review without dispatching desktop jobs, because jobs are memory-only. An incompatible checkpoint schema leaves the service degraded and does not rewrite the checkpoint bytes. Test restoration on the disposable copy only.

## Retention and recovery limits

Research records stay in process memory for the life of the engine. They keep the query, source URL, title, short snippet, retrieval time, and status. They do not keep a raw page body. A restart drops those research records. Notes, memory, calendar, reminders and the task checkpoint stay until the owner deletes them or replaces the data directory. This build does not expire those records on a timer. Desktop jobs live only in memory and disappear on restart. A failed checkpoint write marks the service degraded and later commands are refused until recovery. Recovery time was not measured on this machine. Checkpoint migration accepts schema version 1. SQLite backup restore accepts schema versions 1 and 2. An incompatible schema is left unchanged.
