# Owner actions still required

Ordered checklist. This file contains no secret values. Release stays NOT READY.

1. Approve or decline private staging. The staging plan still awaits owner approval and a zero incremental spend ceiling.
2. Approve or decline any Render deployment. `render.yaml` keeps auto deploy off. Singapore is named in the blueprint and was not deployed from this branch.
3. Supply live provider credentials only through the owner vault or server environment if live inference is wanted. Live provider calls are unauthorized until that approval.
4. Authorize live Tavily or Brave search only if general web search must be verified. R142.01 stays blocked until then.
5. Provide a Docker host if container build and staging TLS checks must run. This runner has no Docker.
6. Provide Windows and Android devices for native window, microphone, reminder UI, and pairing display checks. Agent A owns those surfaces.
7. Ask Agent C to retest the recorded SHAs independently.
8. Ask Agent C to retest the schema 1 upgrade and the restored pre-upgrade copy for R37.08.
9. Provide an isolated coding runner before execute, reset, or suggested tests can run.
10. Provide a compatible spreadsheet application before workbook recalculation, and a browser measurement before slide overflow can close.
11. Record an advisory scan before dependency findings can close.
12. Induce a disk-full condition if that storage check must close. A read-only write already returned 503.
