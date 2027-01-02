// EXEC-278 verify. Builds the desktop distribution outside the repository and scans for credential values.
import { spawnSync } from "node:child_process";
import { readdirSync, readFileSync, rmSync, statSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, relative } from "node:path";
import { meta } from "./exec-278-impl.ts";

const desktop = join(import.meta.dirname, "..");
const out = join(tmpdir(), "vayu-a2-exec278-dist");
rmSync(out, { recursive: true, force: true });
const build = spawnSync("npm.cmd", ["run", "build", "--", "--outDir", out, "--emptyOutDir"], { cwd: desktop, encoding: "utf8", shell: true });
const patterns = [
  ["pairing_env_name", /VAYU_PAIRING_KEY/],
  ["encryption_env_name", /VAYU_ENCRYPTION_KEY/],
  ["private_key_block", /BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY/],
  ["github_pat", /ghp_[A-Za-z0-9]{20,}/],
  ["openai_style", /sk-(?:proj-|ant-)?[A-Za-z0-9]{20,}/],
  ["aws_access", /AKIA[0-9A-Z]{16}/],
];
const hits = [];
let files = 0;
function walk(dir) {
  for (const name of readdirSync(dir)) {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) walk(path);
    else if (/\.(js|css|html|map|json)$/i.test(name)) {
      files += 1;
      const text = readFileSync(path, "utf8");
      for (const [label, pattern] of patterns) {
        if (pattern.test(text)) hits.push({ file: relative(out, path), pattern: label });
      }
    }
  }
}
if (build.status === 0) walk(out);
const outcome = build.status === 0 && hits.length === 0
  ? {
      result: "PASS",
      expected: "No embedded credential values",
      observed: { buildExit: build.status, files, hits },
      note: "Generated desktop distribution scanned for credential-shaped values. Not an installed-client result.",
    }
  : {
      result: build.status === 0 ? "FAILED" : "BLOCKED",
      expected: "No embedded credential values",
      observed: { buildExit: build.status, files, hits, buildTail: `${build.stdout || ""}${build.stderr || ""}`.slice(-500) },
      prerequisite: build.status === 0 ? undefined : "Desktop production build did not complete.",
    };
console.log(JSON.stringify({ id: meta.id, title: meta.title, sourceLines: meta.sourceLines, sha: "0a38194b309ce4bf25ed56f724b4110e284b2e5d", ...outcome }));
process.exit(outcome.result === "PASS" ? 0 : outcome.result === "BLOCKED" ? 2 : 1);
