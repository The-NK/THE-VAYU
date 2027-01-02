// EXEC-152 Final latency. Source lines 62859-62863.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-152",
  title: "Final latency",
  sourceLines: "62859-62863",
  criterion: "EXEC-152: Final latency\n  Setup and fixture: Ten utterances with known speech end\n  Operator or automated action: Measure final transcript completion\n  Acceptance / failure boundary: Report p50 p95 independently\n  Evidence to retain: Timing CSV",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Final latency",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
