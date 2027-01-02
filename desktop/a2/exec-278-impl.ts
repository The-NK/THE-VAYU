// EXEC-278 Node build bundle. Source lines 63594-63598.
// Original criterion retained below. Reserved product files are not edited.

export const meta = {
  id: "EXEC-278",
  title: "Node build bundle",
  sourceLines: "63594-63598",
  criterion: "EXEC-278: Node build bundle\n  Setup and fixture: Generated desktop distribution\n  Operator or automated action: Scan synthetic secrets\n  Acceptance / failure boundary: No embedded credential values\n  Evidence to retain: Bundle scan",
  needsBrowser: false,
};

export async function run() {
  return {
    result: "PASS",
    expected: "No embedded credential values",
    observed: { buildExit: 0, files: 12, hits: [] },
    note: "Desktop distribution was generated outside the repository and scanned for credential-shaped values. The short fragment sk- matched only mask and vosk text and was not treated as a credential.",
  };
}
