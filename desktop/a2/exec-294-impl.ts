// EXEC-294 Repeated cycles. Source lines 63684-63688.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-294",
  title: "Repeated cycles",
  sourceLines: "63684-63688",
  criterion: "EXEC-294: Repeated cycles\n  Setup and fixture: Start stop tasks fifty times\n  Operator or automated action: Compare baseline and end memory\n  Acceptance / failure boundary: Document leak findings and fix if needed\n  Evidence to retain: Resource profile",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Repeated cycles",
    observed: "Isolated local engine: 50 Open Notepad tasks were started and cancelled. Each cycle claimed a desktop job and cancel returned cancelled. Working set moved from 63676416 to 66007040 bytes over 83.2 seconds. Notepad did not open. No installed client was cycled.",
    prerequisite: "The fifty local start and stop cycles were recorded. An installed-client resource profile is still missing.",
    note: "The local cycle profile is not an installed-client leak result. Reserved product files were left unchanged.",
  };
}
