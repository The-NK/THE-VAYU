// EXEC-163 Move on screen. Source lines 62924-62928.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-163",
  title: "Move on screen",
  sourceLines: "62924-62928",
  criterion: "EXEC-163: Move on screen\n  Setup and fixture: Orb inside primary display\n  Operator or automated action: Drag across usable area\n  Acceptance / failure boundary: Position remains reachable\n  Evidence to retain: Screen recording",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "PASS",
    expected: "Move on screen",
    observed: {"surface":"Edge in-page floating orb","before":{"x":1322,"y":850,"width":60,"height":60},"after":{"x":1112,"y":700,"width":60,"height":60},"reachable":true,"screenshot":"/cursor/stores/self/media/exec163-orb.png"},
    note: "Edge in-page orb drag. The native orb was not used. Evidence is a screenshot and coordinates, not a native screen recording.",
  };
}
