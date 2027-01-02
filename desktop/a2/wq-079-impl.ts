// WQ-079 TELUGU RECOGNITION REMEDIATION / Regression and fault interaction. Source lines 52117-52123.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-079",
  title: "TELUGU RECOGNITION REMEDIATION / Regression and fault interaction",
  sourceLines: "52117-52123",
  criterion: "WQ-079 \u2014 Regression and fault interaction\n  Setup: Re-use the same fixture, then compare the normal operation with the concrete fault: Mixed Telugu/English words or fast speaking returns empty text.\n  Operator / test action: Run a bounded supported repeat after fixing or recovering from the fault, verifying normal workflow still functions.\n  Observable check: Compare resulting state, resource scope and permission handling to first nominal result; inspect unhandled or repeated error conditions.\n  Acceptance boundary: Success remains recognized language or explicit failure, no guessed command when uncertain. If fault persists, surface uncertainty, compare alternate permitted local fallback. No repeated side effects from recovery.\n  Evidence: Save regression test result, forward-compatible evidence and defect reference if any discrepancy remains.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "TELUGU RECOGNITION REMEDIATION / Regression and fault interaction",
    observed: "No speech pack was installed. Stand-in dictation was not treated as recognition evidence. Criterion re-read: WQ-079 — Regression and fault interaction Setup: Re-use the same fixture, then compare the normal operation with the concrete fault: Mixed Telugu/English words or fast speaking ret",
    prerequisite: "A pinned speech pack, licensed or consented audio sample, and a recognition decode are not available on this host.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
