# Dependency order

Work stays in this order. A later item does not start while its prerequisite is open.

1. Backend offline checks on `cursor/intelligence-backend-3fc5`. Agent B owns this step. The current regression is the local gate.
2. Provider tests that need an authorized key. These wait for the owner credential. No paid call is made from this branch.
3. Native packaging. This waits for cargo, rustc, and the Agent A desktop branch. Agent A owns native UI and installer evidence.
4. Cross-platform E2E. This waits for the native package, an installed app, and Agent C joint observation.
5. Staging and deploy. These wait for owner approval. Nothing on this branch is deployed.

Duplicate effort is avoided by leaving Agent A paths and the central ledgers unchanged.
