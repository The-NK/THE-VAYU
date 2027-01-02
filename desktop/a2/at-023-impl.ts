// AT-023 Background capture disabled. Source lines 58560-58565.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-023",
  title: "Background capture disabled",
  sourceLines: "58560-58565",
  criterion: "AT-023: Background capture disabled\n  Platform/scope: Native clients\n  Given: Hands-free off\n  When: Minimize or exit client\n  Then: Microphone not accessed in background\n  Required evidence: OS permission indicator and process trace",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Background capture disabled",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
