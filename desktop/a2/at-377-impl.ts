// AT-377 Concurrent workload. Source lines 61899-61904.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-377",
  title: "Concurrent workload",
  sourceLines: "61899-61904",
  criterion: "AT-377: Concurrent workload\n  Platform/scope: Backend and all clients\n  Given: Multiple synthetic research requests\n  When: Run at configured concurrency limit\n  Then: No unbounded queue or cross-task leakage\n  Required evidence: Load trace",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "No unbounded queue or cross-task leakage",
    observed: {
      parallelRequests: 8,
      statuses: [200],
      eachResponseKeptItsOwnQuery: true,
      crossQueryLeak: false,
      configuredResearchConcurrencyLimit: null,
      providerRouterMaxConcurrencyPerProject: 4,
      tryAcquireProjectSlotCalled: false,
      localServerLimitConcurrency: null,
    },
    prerequisite: "Eight concurrent local research fixtures returned without cross-query leakage. The provider router defines a project concurrency of 4, but try_acquire_project_slot is not called, and the local server does not set limit_concurrency. The LAN limit of 64 applies only to a LAN listener, which was not started. Client load was not run.",
    note: "Local engine fixture only. Not a client or staging load result.",
  };
}
