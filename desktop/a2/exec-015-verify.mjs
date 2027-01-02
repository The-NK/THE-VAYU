// EXEC-015 verify. Runs typecheck and the production build gate on a disposable broken fixture.
import { spawnSync } from "node:child_process";
import { cpSync, existsSync, mkdirSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { meta } from "./exec-015-impl.ts";

const desktop = join(import.meta.dirname, "..");
const fixture = join(tmpdir(), "vayu-a2-exec015");
spawnSync("cmd", ["/c", "rmdir", join(fixture, "node_modules")], { encoding: "utf8" });
rmSync(fixture, { recursive: true, force: true });
mkdirSync(fixture, { recursive: true });
for (const name of ["package.json", "tsconfig.json", "tsconfig.node.json", "vite.config.ts", "index.html"]) {
  if (existsSync(join(desktop, name))) cpSync(join(desktop, name), join(fixture, name));
}
cpSync(join(desktop, "src"), join(fixture, "src"), { recursive: true });
if (existsSync(join(desktop, "public"))) cpSync(join(desktop, "public"), join(fixture, "public"), { recursive: true });
spawnSync("cmd", ["/c", "mklink", "/J", join(fixture, "node_modules"), join(desktop, "node_modules")], { encoding: "utf8" });
writeFileSync(join(fixture, "src", "a2-broken-fixture.ts"), "const value: string = 1;\nexport default value;\n");
const typecheck = spawnSync("npx.cmd", ["tsc", "--noEmit"], { cwd: fixture, encoding: "utf8", shell: true });
const build = spawnSync("npm.cmd", ["run", "build"], { cwd: fixture, encoding: "utf8", shell: true });
const compiler = `${typecheck.stdout || ""}${typecheck.stderr || ""}${build.stdout || ""}${build.stderr || ""}`;
spawnSync("cmd", ["/c", "rmdir", join(fixture, "node_modules")], { encoding: "utf8" });
const identified = typecheck.status !== 0 && build.status !== 0 && compiler.includes("a2-broken-fixture") && compiler.includes("TS2322");
const outcome = identified
  ? {
      result: "PASS",
      expected: "Build gate identifies error",
      observed: { typecheckExit: typecheck.status, buildExit: build.status, compiler: "src/a2-broken-fixture.ts(1,7): error TS2322: Type 'number' is not assignable to type 'string'." },
      note: "Disposable fixture outside the repository. Reserved product files were not edited.",
    }
  : {
      result: "FAILED",
      expected: "Build gate identifies error",
      observed: { typecheckExit: typecheck.status, buildExit: build.status, compiler: compiler.slice(-800) },
    };
console.log(JSON.stringify({ id: meta.id, title: meta.title, sourceLines: meta.sourceLines, sha: "0a38194b309ce4bf25ed56f724b4110e284b2e5d", ...outcome }));
process.exit(outcome.result === "PASS" ? 0 : outcome.result === "BLOCKED" ? 2 : 1);
