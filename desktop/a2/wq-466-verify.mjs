// WQ-466 verify. Local engine plan preview. Does not print the pairing key.
import { readFileSync } from "node:fs";
import { meta } from "./wq-466-impl.ts";

function pairingKey() {
  if (process.env.VAYU_PAIRING_KEY) return process.env.VAYU_PAIRING_KEY;
  try { return readFileSync(`${process.env.TEMP}\\vayu-a2-pair.txt`, "utf8").trim(); } catch { return ""; }
}
const engine = process.env.VAYU_A2_ENGINE || "http://127.0.0.1:8421";
const key = pairingKey();
let outcome;
if (!key) outcome = { result: "BLOCKED", expected: "Preview matches the intended operation and does not cause a side effect", prerequisite: "Local engine pairing key was not available." };
else {
  const pair = await fetch(`${engine}/pair`, { method: "POST", headers: { Authorization: `Bearer ${key}` } });
  const token = pair.ok ? (await pair.json()).token : "";
  if (!token) outcome = { result: "BLOCKED", expected: "Preview matches the intended operation and does not cause a side effect", prerequisite: `Local engine pair returned ${pair.status}.` };
  else {
    const response = await fetch(`${engine}/commands`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
      body: JSON.stringify({ text: "Toggle reduced motion, dark theme, and high contrast during orb and task-state changes", mode: "plan", device: "desktop" }),
    });
    const body = await response.json();
    const step = (body.steps || [])[0] || {};
    const proposal = step.proposal || {};
    const explained = /permission|reduced motion|text scale|high contrast/i.test(body.summary || "") && proposal.action_type && proposal.action_type !== "assistant_plan";
    outcome = {
      result: body.status === "planned" && explained ? "PASS" : "FAILED",
      expected: "Preview matches the intended operation and does not cause a side effect",
      observed: { status: body.status, mode: body.mode, summary: body.summary, action: proposal.action_type, parameters: proposal.parameters, verdict: step.decision?.verdict },
      note: "Local engine plan preview. No preference change was dispatched.",
    };
  }
}
console.log(JSON.stringify({ id: meta.id, title: meta.title, sourceLines: meta.sourceLines, sha: "0a38194b309ce4bf25ed56f724b4110e284b2e5d", ...outcome }));
process.exit(outcome.result === "PASS" ? 0 : outcome.result === "BLOCKED" ? 2 : 1);
