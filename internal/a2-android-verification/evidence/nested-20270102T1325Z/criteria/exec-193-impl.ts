// EXEC-193 Main navigation. Source lines 63099-63103.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-193",
  title: "Main navigation",
  sourceLines: "63099-63103",
  criterion: "EXEC-193: Main navigation\n  Setup and fixture: TalkBack enabled\n  Operator or automated action: Swipe through landing screen\n  Acceptance / failure boundary: Each core control has meaningful label\n  Evidence to retain: Audio-free reviewer notes",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Main navigation",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
