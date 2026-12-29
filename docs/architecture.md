# Vayu System Architecture & Security Boundary Specification

## 1. Design Philosophy

Vayu is built around one architectural rule: **the LLM or planner never possesses ambient authority.**

Every action proposed by natural language understanding passes through deterministic policy verification (`PolicyEngine`), capability scoping (`SandboxExecutor`), explicit user confirmation when high-impact, and immutable audit recording (`AuditLogger`).

---

## 2. Twelve-Step Execution Pipeline

1. **Ingest**: Receive voice audio frames or typed text along with active device metadata (`android` or `desktop`) and session ID.
2. **Transcribe & Normalize**: If voice, stream through the low-latency STT adapter with user vocabulary hints (contacts, app names). Normalize filler words and self-corrections (e.g., *"Wait, send it to Maya instead"*).
3. **Resolve Intent & Context**: Combine current utterance, active session turns, encrypted user memory (frequent contacts, preferred apps, active projects), and device capabilities.
4. **Safety & Policy Evaluation**: Run deterministic rules against the intent, target app/package/domain, action type, and volume.
5. **Hard Block Gate**: If blocked (payment, banking, crypto, password manager, authenticator, unapproved install, system security tampering), terminate immediately, log the blocked attempt, and explain calmly without workarounds.
6. **Confirmation Gate**: If high-impact (outbound message, deletion/overwrite, shared resource mutation, batch > threshold), pause the task in `AWAITING_CONFIRMATION`, persist a structured preview, and wait for explicit user approval.
7. **Structured Action Planning**: Emit an ordered `ActionPlan` of typed, minimal-privilege `ActionStep` nodes with expected outcomes and rollback strategies.
8. **Sandboxed Execution**: Dispatch each step through `SandboxExecutor`, enforcing workspace directory jails, network host allowlists, timeouts, and transient retries.
9. **Outcome Verification**: Verify post-conditions (e.g., file moved to expected path, calendar event ID returned, message dispatch receipt).
10. **Memory Update**: Store non-sensitive preference updates or project context (actively scrubbed for secrets/credentials). Detect repeated behavior patterns to propose optional routines.
11. **Audit Recording**: Persist an append-only `AuditEntry` containing actor, intent, policy verdict, redacted parameters, outcome, and reversal handle.
12. **Concise Response**: Deliver a calm, verifiable summary (*"Message sent to John via Slack"*, *"Moved 14 PDFs to Documents/Invoices — Undo available"*).

---

## 3. Defense-in-Depth Safety Boundaries

| Layer | Component | Responsibility |
| --- | --- | --- |
| **Client Pre-Flight (Android)** | `LocalSafetyGuard.kt` & `VayuAccessibilityBridge.kt` | Rejects blocked package names and sensitive UI windows before inspecting screen nodes or dispatching intents. |
| **Client Pre-Flight (Desktop)** | `src-tauri/src/safety.rs` | Blocks forbidden URLs, financial binaries, and system credential stores inside the Rust IPC host. |
| **Backend Policy Engine** | `policy_engine.py` | Authoritative classification (`ALLOW`, `REQUIRE_CONFIRMATION`, `HARD_BLOCK`) with domain, package, keyword, and batch-size rules. |
| **Execution Sandbox** | `executor.py` | Path traversal prevention (`realpath` jail), host allowlisting, soft-delete trash staging for reversal. |
| **Memory Guard** | `memory.py` | Pattern-based secret rejection + symmetric field encryption (`Fernet`). |

---

## 4. Cross-Platform Continuity

Tasks live in a shared backend session model (`TaskSession`). A user can initiate a multi-step research and scheduling workflow via voice on Android while commuting, pause at a confirmation card, and review the full side-by-side plan and audit trail on the Desktop workspace to approve and complete execution.
