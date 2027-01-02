// EXEC-255 Private content. Source lines 63459-63463.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-255",
  title: "Private content",
  sourceLines: "63459-63463",
  criterion: "EXEC-255: Private content\n  Setup and fixture: Hidden preview mode\n  Operator or automated action: Receive note notification\n  Acceptance / failure boundary: Sensitive text omitted from lock preview\n  Evidence to retain: Screenshot",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Sensitive text omitted from lock preview",
    observed: {
      hideControlVisible: true,
      hiddenLabel: "Private previews hidden.",
      taskSummaryVisibleAfterHide: false,
      lockPreview: "not observed",
    },
    prerequisite: "Hide private previews masked the in-app task summary. The criterion requires a lock-preview screenshot, and this session was not locked.",
  };
}
