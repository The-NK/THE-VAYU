// EXEC-118 End of turn. Source lines 62659-62663.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-118",
  title: "End of turn",
  sourceLines: "62659-62663",
  criterion: "EXEC-118: End of turn\n  Setup and fixture: Natural pause in utterance\n  Operator or automated action: Run VAD policy\n  Acceptance / failure boundary: Finalization only according to configured threshold\n  Evidence to retain: Timing trace",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "End of turn",
    observed: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    prerequisite: "The original runbook fixture is not available on this host, and reserved product files were left unchanged.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
