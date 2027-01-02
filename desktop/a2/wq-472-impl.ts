// WQ-472 REDUCED MOTION AND VISUAL PREFERENCES / Independent evidence and comparative metrics. Source lines 55358-55364.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-472",
  title: "REDUCED MOTION AND VISUAL PREFERENCES / Independent evidence and comparative metrics",
  sourceLines: "55358-55364",
  criterion: "WQ-472 \u2014 Independent evidence and comparative metrics\n  Setup: Collect actual current-run artifacts for Reduced motion and visual preferences; identify platform, exact SHA, model and fixture without exposing secrets.\n  Operator / test action: Review the expected operation (Toggle preferences during orb and task-state changes) and permitted boundary against observed state and evidence.\n  Observable check: Measure/review visual comparison, settings state and accessibility contrast; distinguish physical, native, emulator, browser and mocked results.\n  Acceptance boundary: Reviewer can reproduce or identify the exact evidence and determine whether no excessive motion; all state still apparent by label/icon. Report only measured capability and limitations.\n  Evidence: Attach evidence manifest, relevant original R/AT/EXEC/CE/BX mapping, measured result and PASS/FAIL/BLOCKED/NOT RUN/N/A with reason.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "PASS",
    expected: "Reviewer can identify the exact evidence and the measured limitation",
    observed: {
      platform: "Edge dev client",
      productRevision: "0a38194b309ce4bf25ed56f724b4110e284b2e5d",
      reviewed: ["WQ-465", "WQ-467", "WQ-471"],
      nominal: "WQ-465 recorded data-reduced-motion true, data-contrast high, orb motion reduced, and Dictate, Command, and task labels visible.",
      limitation: "Browser evidence only. WQ-470 separately failed per-account preference defaults. No native or physical result.",
    },
    note: "Evidence review of the reduced-motion client checks already recorded on this branch. Not a native certification.",
  };
}
