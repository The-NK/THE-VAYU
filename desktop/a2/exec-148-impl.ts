// EXEC-148 Tab suspend. Source lines 62834-62838.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-148",
  title: "Tab suspend",
  sourceLines: "62834-62838",
  criterion: "EXEC-148: Tab suspend\n  Setup and fixture: Active browser capture\n  Operator or automated action: Background tab under OS restriction\n  Acceptance / failure boundary: Accurate status and safe stop or resume\n  Evidence to retain: Browser lifecycle",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Tab suspend",
    observed: "Edge stand-in dictation reached Listening. Bringing another page forward and minimizing the window left document.hidden false and Listening still active. A forced document.hidden event stopped dictation with the status Dictation stopped manually. The OS background restriction was not observed.",
    prerequisite: "This session did not put the Edge tab into a hidden OS lifecycle state while capture was active.",
    note: "The forced visibility handler is not an OS tab-suspend result.",
  };
}
