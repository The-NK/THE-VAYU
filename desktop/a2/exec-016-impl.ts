// EXEC-016 Wrong flags. Source lines 62064-62068.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-016",
  title: "Wrong flags",
  sourceLines: "62064-62068",
  criterion: "EXEC-016: Wrong flags\n  Setup and fixture: Misconfigure test selection\n  Operator or automated action: Compare executed tests to manifest\n  Acceptance / failure boundary: Skipped mandatory group reported\n  Evidence to retain: Collected tests",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "FAILED",
    expected: "Skipped mandatory group reported",
    observed: {
      manifestFiles: 22,
      fullCollect: 313,
      partialFile: "tests/test_access.py",
      partialCollected: 10,
      partialExit: 0,
      wrongMarkerExit: 5,
      wrongMarkerDeselected: 313,
      mandatoryGroupReported: false,
    },
    note: "Selecting one backend test file collected 10 of 313 tests and exited 0. The run did not report a skipped mandatory group. A nonexistent marker deselected 313 tests and also did not name a mandatory group.",
  };
}
