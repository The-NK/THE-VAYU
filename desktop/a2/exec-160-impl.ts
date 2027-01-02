// EXEC-160 First launch. Source lines 62904-62908.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-160",
  title: "First launch",
  sourceLines: "62904-62908",
  criterion: "EXEC-160: First launch\n  Setup and fixture: Physical PC after install\n  Operator or automated action: Start and open settings\n  Acceptance / failure boundary: Native app opens without developer dependencies\n  Evidence to retain: Screen capture",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "First launch",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
