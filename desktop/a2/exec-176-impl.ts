// EXEC-176 Overlay grant. Source lines 62999-63003.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-176",
  title: "Overlay grant",
  sourceLines: "62999-63003",
  criterion: "EXEC-176: Overlay grant\n  Setup and fixture: User explicitly enables grant\n  Operator or automated action: Show draggable orb\n  Acceptance / failure boundary: Controls stay inside display and safe areas\n  Evidence to retain: Physical capture",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Overlay grant",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
