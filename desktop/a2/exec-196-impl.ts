// EXEC-196 Large font. Source lines 63114-63118.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-196",
  title: "Large font",
  sourceLines: "63114-63118",
  criterion: "EXEC-196: Large font\n  Setup and fixture: System font size at large setting\n  Operator or automated action: Open approval screen\n  Acceptance / failure boundary: Actions not cropped or off-screen\n  Evidence to retain: Screenshot",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Large font",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
