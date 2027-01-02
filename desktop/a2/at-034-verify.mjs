// AT-034 verify. Local engine correction plan. Does not print the pairing key.
import { readFileSync } from "node:fs";
import { meta } from "./at-034-impl.ts";

function pairingKey() {
  if (process.env.VAYU_PAIRING_KEY) return process.env.VAYU_PAIRING_KEY;
  try { return readFileSync(`${process.env.TEMP}\\vayu-a2-pair.txt`, "utf8").trim(); } catch { return ""; }
}
const engine = process.env.VAYU_A2_ENGINE || "http://127.0.0.1:8421";
const key = pairingKey();
let outcome;
if (!key) outcome = { result: "BLOCKED", expected: "Only Maya is proposed; nothing executed", prerequisite: "Local engine pairing key was not available." };
else {
  const pair = await fetch(`${engine}/pair`, { method: "POST", headers: { Authorization: `Bearer ${key}` } });
  const token = pair.ok ? (await pair.json()).token : "";
  if (!token) outcome = { result: "BLOCKED", expected: "Only Maya is proposed; nothing executed", prerequisite: `Local engine pair returned ${pair.status}.` };
  else {
    const headers = { Authorization: `Bearer ${token}`, "Content-Type": "application/json" };
    for (const [name, handle] of [["Ravi", "ravi-test"], ["Maya", "maya-test"]]) {
      await fetch(`${engine}/memory/contacts`, { method: "POST", headers, body: JSON.stringify({ name, preferred_channel: "phone", handle, relationship_notes: "synthetic fixture" }) });
    }
    const plan = async (text) => {
      const response = await fetch(`${engine}/commands`, { method: "POST", headers, body: JSON.stringify({ text, mode: "plan", device: "desktop" }) });
      const body = await response.json();
      const proposal = body.steps?.[0]?.proposal || {};
      return { status: body.status, summary: body.summary, recipient: proposal.recipient, action: proposal.action_type };
    };
    const first = await plan("Call Ravi");
    const corrected = await plan("Correct that to Maya before confirmation");
    const onlyMaya = /Maya/.test(corrected.summary || "") && !/Ravi/.test(corrected.summary || "") && corrected.recipient === "Maya" && corrected.status === "planned";
    outcome = {
      result: onlyMaya ? "PASS" : "FAILED",
      expected: "Only Maya is proposed; nothing executed",
      observed: { first, corrected },
      note: "Local engine plan mode. Nothing was confirmed.",
    };
  }
}
console.log(JSON.stringify({ id: meta.id, title: meta.title, sourceLines: meta.sourceLines, sha: "0a38194b309ce4bf25ed56f724b4110e284b2e5d", ...outcome }));
process.exit(outcome.result === "PASS" ? 0 : outcome.result === "BLOCKED" ? 2 : 1);
