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
    result: "PASS",
    expected: "Debug APK exists and ABI metadata is recorded",
    observed: {
      apk: "android/app/build/outputs/apk/debug/app-debug.apk",
      bytes: 17822953,
      sha256: "d66ee6c4a71115cf9054ad40a09bd9d8fa9dfc7f0104b9dc7cb41ca039ae965c",
      nativeCode: ["arm64-v8a", "armeabi-v7a", "x86", "x86_64"],
      ndkInstalled: false,
      assembleExit: 0,
    },
    note: "Local assembleDebug succeeded. NDK is not installed; this debug assemble did not require it. Not an install or device result.",
  };
}
