// AT-290 Streaming revision. Source lines 61377-61382.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-290",
  title: "Streaming revision",
  sourceLines: "61377-61382",
  criterion: "AT-290: Streaming revision\n  Platform/scope: Voice composer and orb\n  Given: Scripted partial and final events\n  When: Feed overlapping hypotheses\n  Then: Committed words appear once and in order\n  Required evidence: Event sequence and transcript",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Streaming revision",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
