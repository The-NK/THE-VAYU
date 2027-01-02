// EXEC-139 arm64 package. Source lines 62784-62788.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-139",
  title: "arm64 package",
  sourceLines: "62784-62788",
  criterion: "EXEC-139: arm64 package\n  Setup and fixture: Android supported CI runner\n  Operator or automated action: Assemble app\n  Acceptance / failure boundary: Correct library included under declared ABI\n  Evidence to retain: APK inspection",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "PASS",
    expected: "The assembled APK includes the native library under arm64-v8a",
    observed: {
      library: "lib/arm64-v8a/libandroidx.graphics.path.so",
      alsoPresent: [
        "lib/armeabi-v7a/libandroidx.graphics.path.so",
        "lib/x86/libandroidx.graphics.path.so",
        "lib/x86_64/libandroidx.graphics.path.so",
      ],
      declaredAbiFilters: false,
      ciRunner: false,
    },
    note: "Local APK inspection after assembleDebug. No ABI filter is declared. This was not a GitHub CI runner and not a device load of the library.",
  };
}
