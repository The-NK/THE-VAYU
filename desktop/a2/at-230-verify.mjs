// AT-230 verify. Local engine mixed-script answer. Does not print the pairing key.
import { readFileSync } from "node:fs";
import { meta } from "./at-230-impl.ts";

function pairingKey() {
  if (process.env.VAYU_PAIRING_KEY) return process.env.VAYU_PAIRING_KEY;
  try { return readFileSync(`${process.env.TEMP}\\vayu-a2-pair.txt`, "utf8").trim(); } catch { return ""; }
}
const engine = process.env.VAYU_A2_ENGINE || "http://127.0.0.1:8421";
const key = pairingKey();
let outcome;
if (!key) outcome = { result: "BLOCKED", expected: "Meaning and technical names preserved within provider capability", prerequisite: "Local engine pairing key was not available." };
else {
  const pair = await fetch(`${engine}/pair`, { method: "POST", headers: { Authorization: `Bearer ${key}` } });
  const token = pair.ok ? (await pair.json()).token : "";
  if (!token) outcome = { result: "BLOCKED", expected: "Meaning and technical names preserved within provider capability", prerequisite: `Local engine pair returned ${pair.status}.` };
  else {
    const response = await fetch(`${engine}/commands`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
      body: JSON.stringify({ text: "Explain in Telugu and English: the function parseJSON keeps the name parseJSON.", mode: "ask", device: "desktop" }),
    });
    const body = await response.json();
    const summary = body.summary || "";
    const teluguPresent = /[\u0C00-\u0C7F]/.test(summary);
    const technicalNamePreserved = summary.includes("parseJSON");
    outcome = {
      result: teluguPresent && technicalNamePreserved ? "PASS" : "FAILED",
      expected: "Meaning and technical names preserved within provider capability",
      observed: { status: body.status, mode: body.mode, summary, teluguPresent, technicalNamePreserved },
      note: "Local engine ask result. Not a bilingual human review of a provider translation.",
    };
  }
}
console.log(JSON.stringify({ id: meta.id, title: meta.title, sourceLines: meta.sourceLines, sha: "0a38194b309ce4bf25ed56f724b4110e284b2e5d", ...outcome }));
process.exit(outcome.result === "PASS" ? 0 : outcome.result === "BLOCKED" ? 2 : 1);
