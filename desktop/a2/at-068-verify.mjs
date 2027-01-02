// AT-068 verify. Records the local engine and Edge unavailable PC-control result. Not an installed native result.
import { meta, run } from "./at-068-impl.ts";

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
