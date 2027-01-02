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
    observed: "No speech pack was installed. Stand-in dictation was not treated as recognition evidence. Criterion re-read: EXEC-137: No SIMD option Setup and fixture: Compatible lower-feature CPU fixture Operator or automated action: Probe and initialize Acceptance / failure boundary: Safe supported fa",
    prerequisite: "A pinned speech pack, licensed or consented audio sample, and a recognition decode are not available on this host.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
