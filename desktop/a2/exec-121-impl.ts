// EXEC-121 English reference. Source lines 62679-62683.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-121",
  title: "English reference",
  sourceLines: "62679-62683",
  criterion: "EXEC-121: English reference\n  Setup and fixture: Short known script with proper nouns\n  Operator or automated action: Decode selected English pack\n  Acceptance / failure boundary: Record WER and correction cases\n  Evidence to retain: Reference comparison",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "English reference",
    observed: "No speech pack was installed. Stand-in dictation was not treated as recognition evidence. Criterion re-read: EXEC-121: English reference Setup and fixture: Short known script with proper nouns Operator or automated action: Decode selected English pack Acceptance / failure boundary: Record",
    prerequisite: "A pinned speech pack, licensed or consented audio sample, and a recognition decode are not available on this host.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
