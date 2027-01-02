// WQ-511 PERFORMANCE AND RESOURCE PRESSURE / Regression and fault interaction. Source lines 55681-55687.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-511",
  title: "PERFORMANCE AND RESOURCE PRESSURE / Regression and fault interaction",
  sourceLines: "55681-55687",
  criterion: "WQ-511 \u2014 Regression and fault interaction\n  Setup: Re-use the same fixture, then compare the normal operation with the concrete fault: Slow provider or memory pressure.\n  Operator / test action: Run a bounded supported repeat after fixing or recovering from the fault, verifying normal workflow still functions.\n  Observable check: Compare resulting state, resource scope and permission handling to first nominal result; inspect unhandled or repeated error conditions.\n  Acceptance boundary: Success remains report p50/p95 and hardware, correctness maintained under load. If fault persists, show bounded degradation and safe stop; do not skip verification. No repeated side effects from recovery.\n  Evidence: Save regression test result, forward-compatible evidence and defect reference if any discrepancy remains.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "PERFORMANCE AND RESOURCE PRESSURE / Regression and fault interaction",
    observed: "Local engine memory was sampled earlier. No speech model was loaded, and a multi-hour client session was not run. Criterion re-read: WQ-511 — Regression and fault interaction Setup: Re-use the same fixture, then compare the normal operation with the concrete fault: Slow provider or memory pressure. Operator / te",
    prerequisite: "An active speech model, installed clients, and the required workload duration are not available.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
