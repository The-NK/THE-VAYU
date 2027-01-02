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
    observed: "The host CPU was not replaced with a lower-feature fixture, and the native engine was not initialized. Criterion re-read: AT-298: Unsupported CPU Platform/scope: Tauri Rust and host device Given: Simulated or actual missing required feature When: Initialize engine Then: Clear fallback without illegal ",
    prerequisite: "A lower-feature or missing-feature CPU fixture and the Tauri runtime are not available. cargo and the MSVC linker are absent.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
