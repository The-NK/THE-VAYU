// EXEC-170 Repository throttle. Source lines 62964-62968.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-170",
  title: "Repository throttle",
  sourceLines: "62964-62968",
  criterion: "EXEC-170: Repository throttle\n  Setup and fixture: Mock Maven returns 429\n  Operator or automated action: Run controlled dependency resolution\n  Acceptance / failure boundary: Bounded retries and actionable blocker\n  Evidence to retain: Gradle logs",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Repository throttle",
    observed: "Android handset, emulator image, and Android SDK are absent. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android handset, emulator image, and Android SDK are absent. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
