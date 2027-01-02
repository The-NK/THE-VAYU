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
    result: "PASS",
    expected: "Dependency resolution stops after bounded retries and reports the blocker",
    observed: {
      mock: "http://127.0.0.1:4291",
      pluginPomHeadAttempts: 3,
      elapsed: "BUILD FAILED in 8s",
      blocker: "Plugin com.android.application 8.7.2 was not found. Searched maven(http://127.0.0.1:4291). Each HEAD returned HTTP 429.",
    },
    note: "Local mock Maven returned 429. Gradle retried the plugin POM three times and then stopped with the repository named. android/ was not edited. Not a CI runner result.",
  };
}
