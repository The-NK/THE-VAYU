// EXEC-191 High contrast. Source lines 63084-63088.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-191",
  title: "High contrast",
  sourceLines: "63084-63088",
  criterion: "EXEC-191: High contrast\n  Setup and fixture: Windows high contrast enabled\n  Operator or automated action: Open model and voice settings\n  Acceptance / failure boundary: Required text and focus remain visible\n  Evidence to retain: Screenshots",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "High contrast",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
