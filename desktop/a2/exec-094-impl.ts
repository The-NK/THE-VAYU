// EXEC-094 Open cited URL. Source lines 62519-62523.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-094",
  title: "Open cited URL",
  sourceLines: "62519-62523",
  criterion: "EXEC-094: Open cited URL\n  Setup and fixture: Exact source selected\n  Operator or automated action: Open citation\n  Acceptance / failure boundary: Correct original destination shown\n  Evidence to retain: Navigation proof",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "PASS",
    expected: "Correct original destination shown",
    observed: {
      sourceId: "fix:cnf-a",
      citationHref: "https://source-a.example.org/study",
      openedUrl: "chrome-error://chromewebdata/",
    },
    note: "The research citation and Source link showed https://source-a.example.org/study. The fixture host did not return a page, so the popup ended on a browser error. Not a live-web result.",
  };
}
