// AT-098 Android package verification. Source lines 59010-59015.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-098",
  title: "Android package verification",
  sourceLines: "59010-59015",
  criterion: "AT-098: Android package verification\n  Platform/scope: Android\n  Given: Compatible SDK and test signing available\n  When: Build and install debug package on authorized test device\n  Then: Launch, permissions and basic voice/text tests run\n  Required evidence: APK checksum, test log and platform version",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Android package verification",
    observed: {
      apkSha256: "d66ee6c4a71115cf9054ad40a09bd9d8fa9dfc7f0104b9dc7cb41ca039ae965c",
      versionName: "0.4.0",
      signer: "CN=Android Debug",
      installed: false,
    },
    prerequisite: "A debug APK was assembled and signed on this VM. It was not installed. No emulator, Test Lab, or device launch was run.",
    note: "Local assemble evidence is not install or launch acceptance.",
  };
}
