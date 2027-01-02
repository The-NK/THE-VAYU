// EXEC-254 Repeated events. Source lines 63454-63458.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-254",
  title: "Repeated events",
  sourceLines: "63454-63458",
  criterion: "EXEC-254: Repeated events\n  Setup and fixture: Ten duplicate status updates\n  Operator or automated action: Deliver notifications\n  Acceptance / failure boundary: Coalesced according to policy\n  Evidence to retain: Delivery count",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Repeated events",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
