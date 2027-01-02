// EXEC-186 Offline device. Source lines 63054-63058.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-186",
  title: "Offline device",
  sourceLines: "63054-63058",
  criterion: "EXEC-186: Offline device\n  Setup and fixture: Paired device disconnected then revoked\n  Operator or automated action: Reconnect\n  Acceptance / failure boundary: Revocation enforced on next contact\n  Evidence to retain: Connection record",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "BLOCKED",
    expected: "Offline device",
    observed: "Local engine 8423: a second paired device session returned 200, owner revoke returned 200 with revoked true, the old token then returned 401 pairing_required, and the owner session stayed 200. No physical device was disconnected.",
    prerequisite: "A paired physical or installed device that can disconnect and reconnect is not available on this host.",
    note: "The local API revocation check is not an offline-device result. The row stays unresolved.",
  };
}
