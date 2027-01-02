// AT-030 Barge-in. Source lines 58602-58607.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-030",
  title: "Barge-in",
  sourceLines: "58602-58607",
  criterion: "AT-030: Barge-in\n  Platform/scope: Voice client\n  Given: Assistant speaking supported output\n  When: Interrupt with a stop command\n  Then: Playback stops; no unrelated tool action begins\n  Required evidence: Playback and input timestamps",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Barge-in",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
