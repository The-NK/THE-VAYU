// EXEC-147 Storage eviction. Source lines 62829-62833.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-147",
  title: "Storage eviction",
  sourceLines: "62829-62833",
  criterion: "EXEC-147: Storage eviction\n  Setup and fixture: Browser model cache removed\n  Operator or automated action: Open speech engine\n  Acceptance / failure boundary: Missing pack detected without crash\n  Evidence to retain: UI",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Storage eviction",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
