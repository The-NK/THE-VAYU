// R130.09 [P0] Track per-language word and character error rates where meaningful.. Source lines 61021-61021.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "R130.09",
  title: "[P0] Track per-language word and character error rates where meaningful.",
  sourceLines: "61021-61021",
  criterion: "R130.09 [P0] Track per-language word and character error rates where meaningful.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "[P0] Track per-language word and character error rates where meaningful.",
    observed: "The Edge client and local engine were used where a command could be submitted. The named desktop fixture was not present. Criterion re-read: R130.09 [P0] Track per-language word and character error rates where meaningful.",
    prerequisite: "The named workflow needs an installed client that can control the target app, window, editor, or shortcut.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
