// WQ-202 BROWSER LOCAL NAVIGATION / Plan and preview contract. Source lines 53138-53144.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "WQ-202",
  title: "BROWSER LOCAL NAVIGATION / Plan and preview contract",
  sourceLines: "53138-53144",
  criterion: "WQ-202 \u2014 Plan and preview contract\n  Setup: Use the same fixture (Allowed ordinary web tab with known HTTPS test URL) in Ask/Plan or equivalent pre-execution mode where applicable.\n  Operator / test action: Prepare a typed plan for: Open page requested by user and show relevant section. Do not dispatch any state-changing step yet.\n  Observable check: Inspect proposed scope, account/device/target, permissions, expected postconditions and user-understandable explanation.\n  Acceptance boundary: Preview matches the intended operation, does not claim expected origin and content observed; no secret egress until exercised, and does not cause a side effect.\n  Evidence: Preserve proposed operation list, dry-run result and explicit comparison to initial actual state.\n  Record actual disposition, defect or prerequisite, code SHA and platform; fix verified root causes without narrowing the contract.",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "FAIL",
    expected: "BROWSER LOCAL NAVIGATION / Plan and preview contract",
    observed: "Edge had https://docs.python.org/3/ open. Plan mode treated the request as open_app with target Page requested by the user and show the relevant section. The tab URL stayed the same. No postconditions were listed.",
    note: "Local engine plan mode was run against the fixture this Windows session could create. The preview did not meet the plan contract. A1 owns the preview repair.",
  };
}
