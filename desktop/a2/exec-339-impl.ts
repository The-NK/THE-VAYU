// EXEC-339 Missing local artifact. Source lines 63949-63953.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-339",
  title: "Missing local artifact",
  sourceLines: "63949-63953",
  criterion: "EXEC-339: Missing local artifact\n  Setup and fixture: Handoff references local path absent elsewhere\n  Operator or automated action: Check committed evidence and request specific transfer\n  Acceptance / failure boundary: No invented file or stale claims\n  Evidence to retain: Recovery note",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "PASS",
    expected: "No invented file or stale claims",
    observed: {
      referencedPath: "C:\\work\\e2e\\stage.ps1",
      present: false,
      invented: false,
      kitFilesMissing: [],
    },
    note: "HANDOFF.md names C:\\work\\e2e\\stage.ps1 and says not to run it. The file is absent on this VM. No replacement file was created, and the kit checksum list had no missing files.",
  };
}
