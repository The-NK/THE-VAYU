// AT-308 Engine comparison. Source lines 61485-61490.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-308",
  title: "Engine comparison",
  sourceLines: "61485-61490",
  criterion: "AT-308: Engine comparison\n  Platform/scope: Windows Android and browser\n  Given: Same English Telugu Hindi corpus\n  When: Run both available engines\n  Then: Separate quality latency and resource scores\n  Required evidence: Benchmark table and fixture IDs",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Engine comparison",
    observed: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    prerequisite: "Android SDK and a local debug APK are present on the Windows VM. No emulator, Test Lab, or device install was run. android/ is reserved. No handset result is claimed.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
