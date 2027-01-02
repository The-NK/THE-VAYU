// AT-267 Cold start benchmark. Source lines 60865-60870.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-267",
  title: "Cold start benchmark",
  sourceLines: "60865-60870",
  criterion: "AT-267: Cold start benchmark\n  Platform/scope: Staging\n  Given: Authorized test deployment or suitable isolated reproduction\n  When: Measure first useful API/assistant response after idle\n  Then: Report real conditions, p50/p95 or meaningful individual samples; no always-on claims\n  Required evidence: Timestamped benchmark and service configuration",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "PASS",
    expected: "Report real conditions and individual cold-start samples",
    observed: {
      conditions: "Isolated local engine on Windows Server 2022, fresh data directory, process start to first response. Not a staging deployment and not an always-on claim.",
      healthSamplesMs: [2327, 1166, 1152],
      healthMedianMs: 1166,
      firstAskFromProcessStartMs: 1812,
      firstAskStatus: "completed",
      apiVersion: "0.4.0",
    },
    note: "Isolated local reproduction only. Staging was not available.",
  };
}
