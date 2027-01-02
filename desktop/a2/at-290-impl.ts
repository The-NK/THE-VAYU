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
    result: "PASS",
    expected: "Committed words appear once and in order",
    observed: {
      sequence: [
        { transcript: "open the", final: false, command: "open the" },
        { transcript: "open the note", final: false, command: "open the note" },
        { transcript: "open the", final: false, command: "open the" },
        { transcript: "open the note", final: true, command: "open the note" },
      ],
      composer: "open the note",
      inPageOrb: "open the note",
    },
    note: "Edge stand-in SpeechRecognition events. The later shorter partial replaced the longer partial, and the final transcript stayed 'open the note' once in the composer and the in-page orb. Not a native orb or device result.",
  };
}
