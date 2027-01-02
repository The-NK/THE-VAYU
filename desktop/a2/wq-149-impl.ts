// WQ-149 TYPE APPROVED TEXT INTO EDITOR / Stop, cancellation and safe pause. Source lines 52697-52703.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-149",
  title: "TYPE APPROVED TEXT INTO EDITOR / Stop, cancellation and safe pause",
  sourceLines: "52697-52703",
  criterion: "WQ-149 \u2014 Stop, cancellation and safe pause\n  Setup: Open the workflow (Type approved text into editor) with permitted scope and make its stop control observable.\n  Operator / test action: Perform the allowed workflow up to this boundary: Interrupt midway through typing. Then use the relevant cancellation/stop control.\n  Observable check: Inspect which operations actually completed, which were pending, and whether future side effects stopped.\n  Acceptance boundary: No pending unauthorized action executes after stop. If already-completed effects exist, report them accurately; follow existing scoped recovery protocol.\n  Evidence: Record cancellation event, last completed operation, pending stage, recovery choices and measured timing where feasible.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "TYPE APPROVED TEXT INTO EDITOR / Stop, cancellation and safe pause",
    observed: "No speech pack was installed. Stand-in dictation was not treated as recognition evidence. Criterion re-read: WQ-149 — Stop, cancellation and safe pause Setup: Open the workflow (Type approved text into editor) with permitted scope and make its stop control observable. Operator / test acti",
    prerequisite: "A pinned speech pack, licensed or consented audio sample, and a recognition decode are not available on this host.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
