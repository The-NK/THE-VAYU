// AT-101 Low memory stability. Source lines 59028-59033.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-101",
  title: "Low memory stability",
  sourceLines: "59028-59033",
  criterion: "AT-101: Low memory stability\n  Platform/scope: Native/backend\n  Given: Representative constrained environment\n  When: Run supported repeated conversations and task cancel\n  Then: No uncontrolled memory growth; resource limits documented\n  Required evidence: Memory trace and workload definition",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Low memory stability",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
