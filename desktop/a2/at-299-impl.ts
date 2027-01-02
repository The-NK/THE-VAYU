// AT-299 Android arm64 build. Source lines 61431-61436.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-299",
  title: "Android arm64 build",
  sourceLines: "61431-61436",
  criterion: "AT-299: Android arm64 build\n  Platform/scope: Compose JNI and arm64 device\n  Given: CI runner with NDK\n  When: Assemble and inspect APK native libraries\n  Then: Correct ABI and signed artifact produced\n  Required evidence: Build log and APK manifest",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Android arm64 build",
    observed: {
      apkSha256: "d66ee6c4a71115cf9054ad40a09bd9d8fa9dfc7f0104b9dc7cb41ca039ae965c",
      arm64Library: "lib/arm64-v8a/libandroidx.graphics.path.so",
      debugSigner: "CN=Android Debug",
      ndkInstalled: false,
      ciRunner: false,
      arm64Device: false,
    },
    prerequisite: "A debug APK was assembled and signed with the Android Debug certificate, and the arm64 library is present. The criterion still requires a CI runner with NDK and an arm64 device. NDK is not installed, and no device or Test Lab run was available.",
    note: "Local assemble evidence is retained. It is not an NDK CI or arm64 device result.",
  };
}
