// EXEC-151 First partial latency. Source lines 62854-62858.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-151",
  title: "First partial latency",
  sourceLines: "62854-62858",
  criterion: "EXEC-151: First partial latency\n  Setup and fixture: Ten short consented utterances\n  Operator or automated action: Time onset to first partial\n  Acceptance / failure boundary: Report p50 p95 and sample count\n  Evidence to retain: Timing CSV",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "First partial latency",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
