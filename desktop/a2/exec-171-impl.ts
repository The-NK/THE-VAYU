// EXEC-171 Unit suite. Source lines 62969-62973.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-171",
  title: "Unit suite",
  sourceLines: "62969-62973",
  criterion: "EXEC-171: Unit suite\n  Setup and fixture: Native Android code checked out\n  Operator or automated action: Run existing unit tests\n  Acceptance / failure boundary: Exact counts and failure details\n  Evidence to retain: JUnit XML",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "FAILED",
    expected: "Existing Android unit tests run and report exact counts",
    observed: {
      command: ".\\gradlew.bat :app:testDebugUnitTest --no-daemon",
      testsExecuted: 0,
      junitXml: false,
      failure: "compileDebugUnitTestKotlin failed: AnswerFormatTest.kt:33:15 Unresolved reference 'E'.",
      cause: "The Kotlin raw string treats $$E as a template, so the unit-test sources did not compile.",
    },
    note: "Local JVM unit-test compile on the freeze Android sources. No handset, emulator, or Test Lab result is claimed. android/ was not edited.",
  };
}
