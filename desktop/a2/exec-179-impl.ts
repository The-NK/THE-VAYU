// EXEC-179 Battery saver. Source lines 63014-63018.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-179",
  title: "Battery saver",
  sourceLines: "63014-63018",
  criterion: "EXEC-179: Battery saver\n  Setup and fixture: OS restricts background work\n  Operator or automated action: Start permitted task then background app\n  Acceptance / failure boundary: Accurate degraded state, no hidden bypass\n  Evidence to retain: Device notes",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Battery saver",
    observed: "No battery-saver state was available to observe. Criterion re-read: EXEC-179: Battery saver Setup and fixture: OS restricts background work Operator or automated action: Start permitted task then background app Acceptance / failure boundary: Accura",
    prerequisite: "This VM reported no battery, and an OS background restriction was not applied to an installed app.",
    note: "The generic next step was replaced with the specific missing fixture and the attempt already made.",
  };
}
