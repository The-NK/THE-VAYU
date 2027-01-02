// AT-269 Extended usage memory. Source lines 60877-60882.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-269",
  title: "Extended usage memory",
  sourceLines: "60877-60882",
  criterion: "AT-269: Extended usage memory\n  Platform/scope: Backend/client\n  Given: Representative bounded repeated task fixture\n  When: Run workload and observe memory\n  Then: No uncontrolled growth; actual resource limits documented\n  Required evidence: Time-series evidence",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Extended usage memory",
    observed: "Isolated local engine: 238 paced session and task loops over 180.7s all returned 200. Engine working set moved from 63623168 to 64270336 bytes. A faster series hit HTTP 429 slow_down after about 240 requests in a minute. No installed client and no multi-hour workload.",
    prerequisite: "A representative installed-client workload is not available. The local three-minute series does not close the criterion.",
    note: "Local backend time series only. Not an installed Windows or Android result.",
  };
}
