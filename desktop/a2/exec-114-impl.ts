// EXEC-114 App shutdown. Source lines 62634-62638.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-114",
  title: "App shutdown",
  sourceLines: "62634-62638",
  criterion: "EXEC-114: App shutdown\n  Setup and fixture: Active recording\n  Operator or automated action: Close through normal control\n  Acceptance / failure boundary: OS mic indicator goes off\n  Evidence to retain: Physical observation",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "App shutdown",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
