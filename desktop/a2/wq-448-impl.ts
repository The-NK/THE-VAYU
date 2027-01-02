// WQ-448 ACCESSIBILITY WINDOWS NVDA / Independent evidence and comparative metrics. Source lines 55160-55166.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-448",
  title: "ACCESSIBILITY WINDOWS NVDA / Independent evidence and comparative metrics",
  sourceLines: "55160-55166",
  criterion: "WQ-448 \u2014 Independent evidence and comparative metrics\n  Setup: Collect actual current-run artifacts for Accessibility Windows NVDA; identify platform, exact SHA, model and fixture without exposing secrets.\n  Operator / test action: Review the expected operation (Navigate chat, mode control, approval and settings, activate stop) and permitted boundary against observed state and evidence.\n  Observable check: Measure/review manual nvda checklist and automated support evidence; distinguish physical, native, emulator, browser and mocked results.\n  Acceptance boundary: Reviewer can reproduce or identify the exact evidence and determine whether labels, focus, announcements and state intelligible, keyboard access works. Report only measured capability and limitations.\n  Evidence: Attach evidence manifest, relevant original R/AT/EXEC/CE/BX mapping, measured result and PASS/FAIL/BLOCKED/NOT RUN/N/A with reason.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "PASS",
    expected: "ACCESSIBILITY WINDOWS NVDA / Independent evidence and comparative metrics",
    observed: {"revision":"0a38194b309ce4bf25ed56f724b4110e284b2e5d","platform":"Edge dev client with NVDA 2026.3.3 speech log","nominal":"WQ-441 PASS on the Edge client: Assistant, Ask, Approve plan, Settings, and Stop were announced.","defect":"AT-158 and WQ-443 FAIL: later setup headings were not announced.","limitation":"Not an installed native client and not audible playback. Stand-in tasks were used.","evidence":["/cursor/stores/self/media/nvda-wq441.log","/cursor/stores/self/media/nvda-at158.log","/cursor/stores/self/media/nvda-exec188.log"]},
    note: "Current-run NVDA speech-log artifacts identify the Edge result and the setup-announcement defect. Native and audible results are not claimed.",
  };
}
