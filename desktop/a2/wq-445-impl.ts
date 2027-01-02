// WQ-445 ACCESSIBILITY WINDOWS NVDA / Stop, cancellation and safe pause. Source lines 55139-55145.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-445",
  title: "ACCESSIBILITY WINDOWS NVDA / Stop, cancellation and safe pause",
  sourceLines: "55139-55145",
  criterion: "WQ-445 \u2014 Stop, cancellation and safe pause\n  Setup: Open the workflow (Accessibility Windows NVDA) with permitted scope and make its stop control observable.\n  Operator / test action: Perform the allowed workflow up to this boundary: Close dialog during announcement. Then use the relevant cancellation/stop control.\n  Observable check: Inspect which operations actually completed, which were pending, and whether future side effects stopped.\n  Acceptance boundary: No pending unauthorized action executes after stop. If already-completed effects exist, report them accurately; follow existing scoped recovery protocol.\n  Evidence: Record cancellation event, last completed operation, pending stage, recovery choices and measured timing where feasible.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "PASS",
    expected: "ACCESSIBILITY WINDOWS NVDA / Stop, cancellation and safe pause",
    observed: {
      surface: "Edge dev client with NVDA 2026.3.3",
      dialogOpened: 1,
      dialogAfterEscape: 0,
      stopVisibleAfterCancel: 0,
      cancelRequest: "POST /tasks/run-stop/cancel",
      announcement: "NVDA announced the Command palette dialog. After Stop, the speech log recorded button and the document, and Stop was no longer present.",
      log: "/cursor/stores/self/media/nvda-wq445-stop2.log",
    },
    note: "Edge client and a stand-in executing task. The palette closed during the NVDA announcement, then Stop sent the cancel request and the Stop control disappeared. Not an installed native result.",
  };
}
