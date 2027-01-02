# Rust dependency scan

This record is the lockfile scan for the desktop candidate. It does not claim the native build ran.

## Scope

- Lockfile: `desktop/src-tauri/Cargo.lock`
- Lockfile SHA-256: `d6a079c96621b3381800e79ee0352816e597675ce615a99029a37cd168c848f1`
- Registry packages queried: 436
- Scanner: OSV query batch at `https://api.osv.dev/v1/querybatch`
- Companion scans: `pip-audit` on `backend/requirements.lock` reported no known vulnerabilities. `npm audit --omit=dev` in `desktop` reported 0 vulnerabilities.
- Secret scan: the existing path-only tracked-source scan remains the secret check. This file contains advisory identifiers only.

## Findings

| Package | Version | Advisory | Class | Fixed in |
| --- | --- | --- | --- | --- |
| zbus | 5.19.2 | RUSTSEC-2026-0752 | Medium denial of service. CVSS 3.1 AV:L/AC:L/PR:L/UI:N/S:U/C:N/I:N/A:H | 5.19.3 or 6.12.0 |
| zbus_names | 4.3.5 | RUSTSEC-2026-0371 | Informational unmaintained | none listed |
| zvariant | 5.15.2 | RUSTSEC-2026-0370 | Informational unmaintained | none listed |
| zvariant_derive | 5.15.1 | RUSTSEC-2026-0372 | Informational unmaintained | none listed |

No critical or high advisory was returned for the queried versions.

`tauri-plugin-single-instance` lists `zbus` in the lockfile. Cargo and rustc are absent on this VM, so the Windows target graph was not resolved. The finding stays recorded until a native build confirms whether the crate is linked.

## Disposition

CE-014 can record this scan. The medium advisory and the three unmaintained crates stay open findings. They are not treated as resolved. AX-22.4 stays open because no confirmed critical or high bug received a reproducing test and a fix. AX-01.1 stays open because the native desktop build was not run. Release stays NOT READY.
