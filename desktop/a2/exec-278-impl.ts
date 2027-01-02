// EXEC-278 Node build bundle. Source lines 63594-63598.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-278",
  title: "Node build bundle",
  sourceLines: "63594-63598",
  criterion: "EXEC-278: Node build bundle\n  Setup and fixture: Generated desktop distribution\n  Operator or automated action: Scan synthetic secrets\n  Acceptance / failure boundary: No embedded credential values\n  Evidence to retain: Bundle scan",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Node build bundle",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
