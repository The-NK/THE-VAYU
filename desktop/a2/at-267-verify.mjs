// AT-267 verify. Records the isolated local cold-start samples. Not a staging result.
import { meta, run } from "./at-267-impl.ts";

const outcome = await run();
console.log(
  JSON.stringify({
    id: meta.id,
    title: meta.title,
    sourceLines: meta.sourceLines,
    sha: "0a38194b309ce4bf25ed56f724b4110e284b2e5d",
    ...outcome,
  }),
);
process.exit(outcome.result === "PASS" ? 0 : outcome.result === "BLOCKED" ? 2 : 1);
