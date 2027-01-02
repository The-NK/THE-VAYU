// AT-230 Localization mixed script. Source lines 60643-60648.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "AT-230",
  title: "Localization mixed script",
  sourceLines: "60643-60648",
  criterion: "AT-230: Localization mixed script\n  Platform/scope: Client/answer\n  Given: Mixed Telugu/English or other supported scripts and technical syntax fixture\n  When: Submit translation or explanation\n  Then: Meaning and technical names preserved within provider capability\n  Required evidence: Bilingual review and visual screenshot",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "FAILED",
    expected: "Meaning and technical names preserved within provider capability",
    observed: {
      status: "completed",
      mode: "ask",
      summary: "Ask mode is read-only — no action was executed. Switch to Plan to review steps or Agent to run with policy checks.",
      teluguPresent: false,
      technicalNamePreserved: false,
    },
    note: "Local engine ask response did not explain the mixed Telugu and English fixture and did not keep the technical name parseJSON.",
  };
}
