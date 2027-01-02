// WQ-193 VISUAL GROUNDING FALLBACKS / Nominal real workflow. Source lines 53065-53071.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-193",
  title: "VISUAL GROUNDING FALLBACKS / Nominal real workflow",
  sourceLines: "53065-53071",
  criterion: "WQ-193 \u2014 Nominal real workflow\n  Setup: Initialize Authorized image of ordinary test app where semantic labels unavailable. Establish the initial actual state, permissions and device capability.\n  Operator / test action: Perform exactly: Locate requested visible control in image and revalidate before permitted action.\n  Observable check: Observe the result independently through the actual applicable UI/API/OS or file parser; do not infer completion from a tool success string.\n  Acceptance boundary: Target confidently verified or ask clarification; no arbitrary coordinate guessing.\n  Evidence: Record before/after observations and wrong-target avoidance and screenshot egress evidence.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "VISUAL GROUNDING FALLBACKS / Nominal real workflow",
    observed: "No desktop screenshot fixture was captured through the installed client. Criterion re-read: WQ-193 — Nominal real workflow Setup: Initialize Authorized image of ordinary test app where semantic labels unavailable. Establish the initial actual state, permissions and device",
    prerequisite: "An approved desktop capture target and an installed client screen-capture path are required.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
