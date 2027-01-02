// AT-298 Unsupported CPU. Source lines 61425-61430.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-298",
  title: "Unsupported CPU",
  sourceLines: "61425-61430",
  criterion: "AT-298: Unsupported CPU\n  Platform/scope: Tauri Rust and host device\n  Given: Simulated or actual missing required feature\n  When: Initialize engine\n  Then: Clear fallback without illegal instruction crash\n  Required evidence: CPU capability evidence",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Unsupported CPU",
    observed: "The original acceptance platform is not available for a complete observation on this host.",
    prerequisite: "The original acceptance platform is not available for a complete observation on this host.",
    note: "Missing hardware or native capacity stays blocked for device acceptance. Nearby client checks are not counted as this result.",
  };
}
