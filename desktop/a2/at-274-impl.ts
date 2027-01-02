// AT-274 TalkBack large text floating flow. Source lines 60907-60912.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-274",
  title: "TalkBack large text floating flow",
  sourceLines: "60907-60912",
  criterion: "AT-274: TalkBack large text floating flow\n  Platform/scope: Android\n  Given: Actual native build, large font and TalkBack enabled\n  When: Open floating panel, choose mode, stop and collapse\n  Then: Usable controls and announcements without inaccessible overlay\n  Required evidence: Manual device audit",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "TalkBack large text floating flow",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
