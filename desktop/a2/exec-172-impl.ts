// EXEC-172 Assemble debug. Source lines 62974-62978.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-172",
  title: "Assemble debug",
  sourceLines: "62974-62978",
  criterion: "EXEC-172: Assemble debug\n  Setup and fixture: Required SDK and NDK available\n  Operator or automated action: Build test APK\n  Acceptance / failure boundary: APK exists and expected ABI metadata matches\n  Evidence to retain: Artifact hash",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Assemble debug",
    observed: "Android handset, emulator image, and Android SDK are absent. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android handset, emulator image, and Android SDK are absent. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
