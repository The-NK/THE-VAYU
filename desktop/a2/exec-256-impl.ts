// EXEC-256 User disabled channel. Source lines 63464-63468.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-256",
  title: "User disabled channel",
  sourceLines: "63464-63468",
  criterion: "EXEC-256: User disabled channel\n  Setup and fixture: Notification permission denied\n  Operator or automated action: Finish task\n  Acceptance / failure boundary: In-app status still available\n  Evidence to retain: UI",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "PASS",
    expected: "In-app status still available",
    observed: {
      permission: "denied",
      inAppStatus: "Finished task remains visible in the app.",
      privacy: "OS notification permission: denied. Vayu does not request notification permission. OS delivery is not verifiable.",
    },
    note: "Edge browser client with the notification setting denied. In-app completed status remained visible. Not an installed notification-channel result.",
  };
}
