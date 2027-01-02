// EXEC-182 verify. Uses the local engine when a pairing key file is present. Does not print the key.
import { readFileSync } from "node:fs";
import { meta } from "./exec-182-impl.ts";

function pairingKey() {
  if (process.env.VAYU_PAIRING_KEY) return process.env.VAYU_PAIRING_KEY;
  try {
    return readFileSync(`${process.env.TEMP}\\vayu-a2-pair.txt`, "utf8").trim();
  } catch {
    return "";
  }
}

const engine = process.env.VAYU_A2_ENGINE || "http://127.0.0.1:8421";
const key = pairingKey();
let outcome;
if (!key) {
  outcome = { result: "BLOCKED", expected: "Rejected without account access", prerequisite: "Local engine pairing key was not available." };
} else {
  const pair = await fetch(`${engine}/pair`, { method: "POST", headers: { Authorization: `Bearer ${key}` } });
  const token = pair.ok ? (await pair.json()).token : "";
  if (!token) {
    outcome = { result: "BLOCKED", expected: "Rejected without account access", prerequisite: `Local engine pair returned ${pair.status}.` };
  } else {
    const created = await fetch(`${engine}/pairing/challenge`, {
      method: "POST",
      headers: { Authorization: `Bearer ${token}`, "Content-Type": "application/json" },
      body: JSON.stringify({ ttl_seconds: 15 }),
    });
    const challenge = created.ok ? await created.json() : {};
    await new Promise((resolve) => setTimeout(resolve, 16000));
    const redeem = await fetch(`${engine}/pairing/redeem`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ code: challenge.code || "missing", account_id: challenge.account_id || "owner", device_name: "expiry-probe", platform: "browser" }),
    });
    const redeemBody = await redeem.json().catch(() => ({}));
    const me = await fetch(`${engine}/session/me`, { headers: { Authorization: `Bearer ${token}` } });
    const rejected = redeem.status === 410 && redeemBody.detail === "challenge_expired" && !redeemBody.token;
    outcome = rejected
      ? {
          result: "PASS",
          expected: "Rejected without account access",
          observed: { challengeStatus: created.status, redeemStatus: redeem.status, redeemBody, issuerSessionStillValid: me.ok },
          note: "Local engine expiry check. Not an Android device result.",
        }
      : {
          result: "FAILED",
          expected: "Rejected without account access",
          observed: { challengeStatus: created.status, redeemStatus: redeem.status, redeemBody, issuerSessionStillValid: me.ok },
        };
  }
}
console.log(JSON.stringify({ id: meta.id, title: meta.title, sourceLines: meta.sourceLines, sha: "0a38194b309ce4bf25ed56f724b4110e284b2e5d", ...outcome }));
process.exit(outcome.result === "PASS" ? 0 : outcome.result === "BLOCKED" ? 2 : 1);
