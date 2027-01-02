// EXEC-140 JNI malformed input. Source lines 62789-62793.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-140",
  title: "JNI malformed input",
  sourceLines: "62789-62793",
  criterion: "EXEC-140: JNI malformed input\n  Setup and fixture: Synthetic invalid PCM size\n  Operator or automated action: Invoke bridge validation\n  Acceptance / failure boundary: Error handled without native crash\n  Evidence to retain: JNI tests",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "JNI malformed input",
    observed: {
      androidSdkPresent: true,
      jniSources: 0,
      externalFun: 0,
      unitTestCompile: "AnswerFormatTest.kt:33 unresolved reference E",
      jniTestsRun: 0,
    },
    prerequisite: "No JNI bridge or JNI test was found in android/. Unit-test sources also failed to compile. android/ was not edited.",
    note: "Local source inspection only. No native crash test was executed.",
  };
}
