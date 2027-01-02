// AT-294 Mixed-language command. Source lines 61401-61406.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-294",
  title: "Mixed-language command",
  sourceLines: "61401-61406",
  criterion: "AT-294: Mixed-language command\n  Platform/scope: English Telugu Hindi and additional supported packs\n  Given: English-Telugu sample with names\n  When: Run selected and automatic language modes\n  Then: Record differences without inventing confidence\n  Required evidence: Comparative outputs",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Mixed-language command",
    observed: "No speech pack was installed. Stand-in dictation was not treated as recognition evidence. Criterion re-read: AT-294: Mixed-language command Platform/scope: English Telugu Hindi and additional supported packs Given: English-Telugu sample with names When: Run selected and automatic language",
    prerequisite: "A pinned speech pack, licensed or consented audio sample, and a recognition decode are not available on this host.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
