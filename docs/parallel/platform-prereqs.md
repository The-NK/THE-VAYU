# Platform prerequisites

Recorded on the Windows Server 2022 runner for branch `cursor/intelligence-backend-3fc5`. No secret values.

## Present on this runner

- Python 3.12.10
- Node v22.24.0 and npm 10.9.9
- Backend virtual environment at `.venv`
- Desktop lockfile `desktop/package-lock.json`
- Native lockfile `desktop/src-tauri/Cargo.lock`
- Android project sources and Gradle wrapper under `android/`
- Browser preview scripts under `desktop/*.mjs`

## Absent or not run on this runner

- Docker is not installed. Container build and staging TLS checks were not run.
- `rustc` and `cargo` are not on PATH. Rust unit checks were not run here.
- Android SDK and emulator were not used. Android unit checks were not run here.
- No live provider credentials were used.
- No hosting tier was deployed. This runner stores state on local disk. A hosting tier without durable disk would lose schedules, notifications and backups across restart. Persistence on a chosen host stays unverified until that host is deployed.
- Schedules run only when `/schedules/tick` is called. A Render free tier that sleeps is not a reliable background scheduler.

## Setup notes

Backend tests use `backend/requirements.lock` with `pip install -c requirements.lock -e ".[dev]"`.
Desktop build uses `npm ci` and `npm run build` from `desktop/`.
CI backend job runs ruff, the contract check, and pytest without live credentials.
