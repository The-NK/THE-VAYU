// AT-287 Sample-rate conversion. Source lines 61359-61364.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-287",
  title: "Sample-rate conversion",
  sourceLines: "61359-61364",
  criterion: "AT-287: Sample-rate conversion\n  Platform/scope: Desktop and Android microphone\n  Given: 16, 44.1 and 48 kHz reference inputs\n  When: Compare normalized waveforms and transcript\n  Then: Duration retained within recorded tolerance\n  Required evidence: Audio fixture results",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Sample-rate conversion",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
