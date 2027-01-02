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
    observed: "Edge Voice settings listed 3 local voices. Test playback showed Playback interrupted. Text remains available. Speaking never started, so Stop was not offered.",
    prerequisite: "Assistant speech playback did not start on this host.",
    note: "Barge-in was not observed because playback did not start.",
  };
}
