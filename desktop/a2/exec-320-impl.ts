// EXEC-320 Version labeling. Source lines 63839-63843.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-320",
  title: "Version labeling",
  sourceLines: "63839-63843",
  criterion: "EXEC-320: Version labeling\n  Setup and fixture: Same branch builds desktop and Android\n  Operator or automated action: Compare manifest\n  Acceptance / failure boundary: Both identify expected commit and version\n  Evidence to retain: Manifest diff",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Version labeling",
    observed: "Android handset, emulator image, and Android SDK are absent. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android handset, emulator image, and Android SDK are absent. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
