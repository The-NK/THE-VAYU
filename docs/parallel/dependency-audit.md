# Dependency and secret audit

This record keeps the scanner result and the fixture triage. It does not claim zero risk.

## EXEC-277 pinned dependencies

- Command: `python -m pip_audit -r requirements.lock --format json`
- Scanner: pip-audit 2.10.1
- Timestamp: `2027-01-01T08:03:50.185310+00:00`
- Result: No known vulnerabilities found
- Packages scanned: 36
- Artifact: `docs/parallel/evidence/exec-277-pip-audit.json`
- Artifact SHA-256: `0014b1e7bb36ee4d04fdf98a39d11720b0a29aa9096fa4731a428da508448830`
- A later advisory can still appear. `/owner/dependencies` stays `not_run` on a fresh process because that endpoint does not rerun the scanner.

## EXEC-278 desktop bundle

The generated `desktop/dist` on this VM contained 11 files. A credential-pattern scan found 0 hits. Native installer and Android package builds were not scanned.

## EXEC-279 prepublish hook

`scripts/prepublish_scan.py` flags a credential-like value in a patch and exits 1 before commit. The flag output does not print the full value.

## EXEC-281 license inventory

`docs/parallel/license-inventory.md` lists locked packages and installed license metadata. The product still has no LICENSE file, so release stays blocked on that provenance gap. colorama 0.4.6 publishes `License :: OSI Approved :: BSD License` and ships `LICENSE.txt`.

## EXEC-282 false positive

`sk-vault-fixture-attachment-19` is a non-secret test fixture used by attachment tests. The scanner pattern matches that fixture shape. The triage keeps the fixture label and does not include a real key.
