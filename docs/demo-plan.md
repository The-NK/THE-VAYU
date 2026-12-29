# Vayu 3-Minute Demonstration Plan (Synthetic Tasks Only)

Run locally against a fresh disposable engine (`VAYU_PAIRING_KEY` generated randomly, empty `VAYU_DATA_DIR`, zero real accounts or secrets).

1. **0:00–0:25 — First run & first useful answer**:
   - Open `http://127.0.0.1:8080`, enter pairing key, dismiss or step through the 4-step skippable onboarding card (show local vs. cloud speech note).
   - Enable `Sandbox File Organization` and `Calendar Management` in **Permissions**.
   - Return to **Assistant** and run `Write note Pack synthetic demo kit` in **Agent** mode; show the streamed `Thinking → Executing → Saved` card with real `task_id` and elapsed timing.

2. **0:25–0:55 — Floating Orb expand, listen, correct, stop & collapse**:
   - Click the floating **Orb** (bottom-right) to expand the compact panel; drag it across the viewport to demonstrate clamping/relocation.
   - Type a draft in the orb panel, collapse and reopen to verify the draft and mode remain synchronized with the main composer.
   - Click **Voice** (with mic permission enabled) or demonstrate the live RMS meter & **Stop** / `Escape` interruption; edit the draft before pressing **Send**.

3. **0:55–1:25 — Ask vs. Plan vs. Agent modes**:
   - Switch to **Ask** and submit `Write note Should not write` → show strictly read-only response (`skipped`, zero files created).
   - Switch to **Plan** and submit `Write note Planned draft` → show `Proposed plan (v1) · Not executed`.
   - Click **Run in Agent mode** → executes behind policy gate and saves note.

4. **1:25–1:45 — Real authorized & verified low-risk action**:
   - Run `List files` in **Ask** mode to verify the sandbox file listing shows only authorized workspace files (no traversal/symlinks).
   - Show the expandable **Steps** timeline with real `step_id`, rule ID, and risk level.

5. **1:45–2:10 — Rejected high-risk request & cancelled confirmation**:
   - Submit `Open Coinbase` → immediately **HARD BLOCKED** (`HARD_BLOCK_FINANCIAL`) in all modes.
   - Submit `Delete that note` → inspect the Review & Confirmation box showing `approval_id` and expiry → click **Cancel** (`Cancelled. No external actions were taken.`).

6. **2:10–2:30 — Provider setting & live toggle persistence**:
   - Open **Settings → AI** → click **Check connection** (`Status: ok`, local deterministic engine, zero API egress).
   - Open **Settings → Appearance** → switch **Dark**, **Compact**, **130%** text, **Reduced motion** → reload page to confirm persistence → click **Reset appearance only** and confirm **Voice** settings stayed intact.

7. **2:30–2:45 — Network interruption & recoverable error**:
   - Toggle browser offline, enter a draft command, press **Send** → verify honest `Engine unreachable` banner and draft preservation; restore online and retry.

8. **2:45–3:00 — Light/Dark, accessible text & clean close**:
   - Toggle Light/Dark theme, verify readable labels & keyboard focus (`Ctrl+K`, `Escape`), then click **Disconnect** to revoke the session token cleanly.
