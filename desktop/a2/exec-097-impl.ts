// EXEC-097 Upstream pin. Source lines 62539-62543.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-097",
  title: "Upstream pin",
  sourceLines: "62539-62543",
  criterion: "EXEC-097: Upstream pin\n  Setup and fixture: Chosen official revision and models\n  Operator or automated action: Resolve checksums\n  Acceptance / failure boundary: Exact versions recorded\n  Evidence to retain: Lock manifest",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Upstream pin",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
