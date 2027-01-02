// AT-379 Long session. Source lines 61911-61916.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-379",
  title: "Long session",
  sourceLines: "61911-61916",
  criterion: "AT-379: Long session\n  Platform/scope: Backend and all clients\n  Given: Representative multi-hour workload\n  When: Track memory and responsiveness\n  Then: No unacceptable unbounded growth; measurements recorded\n  Required evidence: Profile",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Long session",
    observed: "A local three-minute memory series was recorded earlier. A representative multi-hour workload on the backend and all clients was not run.",
    prerequisite: "Installed clients and a representative multi-hour workload are not available.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
