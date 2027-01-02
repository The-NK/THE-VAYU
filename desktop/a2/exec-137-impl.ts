// EXEC-137 No SIMD option. Source lines 62769-62773.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-137",
  title: "No SIMD option",
  sourceLines: "62769-62773",
  criterion: "EXEC-137: No SIMD option\n  Setup and fixture: Compatible lower-feature CPU fixture\n  Operator or automated action: Probe and initialize\n  Acceptance / failure boundary: Safe supported fallback or explicit unavailable\n  Evidence to retain: Capability log",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "No SIMD option",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
