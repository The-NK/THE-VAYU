// AT-293 Telugu transcript. Source lines 61395-61400.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-293",
  title: "Telugu transcript",
  sourceLines: "61395-61400",
  criterion: "AT-293: Telugu transcript\n  Platform/scope: English Telugu Hindi and additional supported packs\n  Given: Consented Telugu evaluation corpus\n  When: Transcribe and compare references\n  Then: Report WER/CER and show editable Unicode text\n  Required evidence: Corpus manifest and results",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Telugu transcript",
    observed: "No speech pack was installed. Stand-in dictation was not treated as recognition evidence. Criterion re-read: AT-293: Telugu transcript Platform/scope: English Telugu Hindi and additional supported packs Given: Consented Telugu evaluation corpus When: Transcribe and compare references Then",
    prerequisite: "A pinned speech pack, licensed or consented audio sample, and a recognition decode are not available on this host.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
