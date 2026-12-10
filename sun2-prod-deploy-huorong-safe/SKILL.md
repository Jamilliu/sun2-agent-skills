---
name: sun2-prod-deploy-huorong-safe
description: "Prepare or review an explicitly authorized SUN2 Windows Server release or read-only health check with Huorong left enforced. Trigger for manifest verification, approved SCP staging, Agent 55901 → Field/Battle → 20002 startup, backup, rollback or sanitized deployment receipts. 适用于火绒保护主机的变更前检查、依赖门禁、回读和回滚；不会自行访问生产。"
---

# SUN2 deployment with Huorong left enforced

## 1. Purpose & When to Trigger

- Use to design or review an authorized server-artifact maintenance window and rollback, or an independently authorized read-only health check.
- Applies to planned replacement of existing SUN2 deployment artifacts, not new admin tools, new tasks, client Portal publication, or SQL migration.
- Default to offline planning. Documentation, a sign-off, or a pre-existing remote session is not permission to contact production.
- For a future live action, require an explicit decision covering the exact host, operation, time, approved transport, component scope, and evidence collected.

## 2. Non-Negotiable Rules / Invariants

- Huorong stays active and unchanged. Never disable protection, add exclusions, allow quarantined objects, or attempt to bypass alerts.
- No PowerShell `GZipStream` + `MemoryStream` + Base64 transfer wrapper, encoded command, in-memory loader, or alternate path to evade controls.
- No dropped `.ps1`, `.bat`, `.exe` helper or temporary Scheduled Task. Only approved in-place replacement of an already-deployed server executable is in scope.
- Plain OpenSSH `scp` with a verified host identity is permitted only where approved by the change and security owners, into a documented non-executable `.payload` staging path. The payload remains subject to normal inspection.
- If a payload is blocked, quarantined or inaccessible, stop and report through the existing security process. Never rename or retry to defeat that decision.
- Never put credentials, account data, private SQL output or production endpoints in the skill, logs or receipts. Use placeholders such as `<PROD_HOST>` and `<SSH_USER>`.
- No player SQL mutation. Do not alter configs, firewall, SSH settings, protected ports, tasks, host reboot state, or unrelated processes to force a gate to pass.
- Never alter `Data/Resource.wpk`, prior stages or active test files as part of release preparation. Never launch game or launcher GUI.
- No source archives, tools, symbols, or debug sidecars in the transferable set. No additional artifact may be introduced after independent sign-off.

## 3. Workflow

### Step 1 — Establish authorization and baseline

1. Classify the request as plan-only, read-only observation, change, or rollback. A read-only observation never starts, stops or replaces anything.
2. Record change ID, approval scope, freeze window, responsible operator, reviewer, security contact and rollback authority using safe aliases.
3. Bind the independent Phase 3 `PASS` to the exact final manifest hash. Confirm path mapping, lengths and SHA-256 for only approved targets.
4. Collect approved read-only observations: release lock, task state, process/PID/start time/image, owning listeners, public health, dependency state, event watermark, recent matching crash evidence, and aggregate player count if required.
5. Require fresh zero-player evidence if the approved maintenance plan requires it. Missing or stale aggregate counts are not equivalent to zero.
6. Confirm available backup space, immutable restore inputs, cutover timeouts, and a recovery path using existing approved administration mechanisms.

### Step 2 — Backup and validate staged material

1. Back up each exact target before changing it. Keep its relative destination, prior task state, byte count and readback SHA-256 in the receipt.
2. Bind the backup bytes to independent prechange hashes. Missing, changed or unusable backups block application.
3. Use approved plain SCP staging only. Transfer original bytes, not a compressed or encoded wrapper. Do not upload scripts, tools or credentials.
4. Compare each staged `.payload` against the frozen manifest (size and SHA-256) before stopping services. Keep backups, staged bytes and final destinations scoped to this change.
5. Validate final/payload paths under the approved roots, reject reparse surprises and confirm the supported same-volume replace path. Require verified copy/readback, not a transfer exit code alone.
6. Record any handling alert, incomplete upload or manifest drift as a stop; preserve evidence without disclosing sensitive values.

### Step 3 — Apply within the approved stop boundary

1. Recheck the lock, backups, prior artifacts and fresh player count immediately before stopping anything. On drift, pause rather than retry blindly.
2. If Agent is included, stop its approved dependent Field/Battle roles before Agent. Do not touch unchanged services if the planned scope does not require it.
3. Verify every approved task stopped and old process exited. A task status alone does not prove its mapped file is closed.
4. Replace only pre-existing approved destinations using the attested same-volume replacement primitive. No helper executable, script file or new task is installed.
5. A filesystem replacement is atomic per file, not as a multi-file group. Track exactly which files changed, verify each postimage, and stop on a partial application.
6. Do not treat a blocked replacement as reason to open forceful side channels; hold and follow the authorized rollback or security path.

### Step 4 — Restore service readiness in dependency order

1. Verify existing dependencies needed for the approved release (including the unchanged GameDBProxy where applicable).
2. Start approved existing AgentServer task/service if it was stopped; prove the expected **AgentServer PID owns listening TCP `55901`** before starting FieldServer/BattleServer.
3. Start the approved FieldServer and BattleServer roles and verify their registration and connection ownership, including existing DB links where applicable.
4. **Only after Field/Battle readiness** check external TCP `20002` as a release gate; historically the Agent opened it when Field registered. Confirm listener ownership by the same Agent PID.
5. If Agent was not restarted, verify it already owns `55901` and remains stable before the dependent restart. Never open or edit a firewall rule to force `20002`.
6. Bound every wait. If a gate expires, capture identity and errors, and take the approved rollback decision. Do not loop restarts.

### Step 5 — Verify, clean up and hand off

1. Recompute on-disk hashes, validate task/PID/start time/image bindings, and take at least two observations in the approved stability window.
2. Check relevant registrations and two-sided TCP ownership, not merely that a port returned a connection. Record unchanged dependency and unrelated identities.
3. Compare WER/application/role logs against their prechange watermarks and signatures; check new failures and confirm whether duplicate historical evidence is actually the same occurrence.
4. Observe only the authorized public listeners/health endpoints. Collect redacted response conditions, not credentials, player data or response dumps.
5. Delete only verified residual `.payload` paths owned by this change; independently re-list them as absent after success or rollback. Do not delete arbitrary paths or recovery backups.
6. Record gaps separately: no real login, gameplay, SQL write, or durability verification unless that distinct evidence was authorized and supplied. A healthy listener alone proves none of them.

### Step 6 — Roll back on a failed required gate

1. Keep or restore authority to stop and recover; do not create a second window by assumption.
2. Stop just the approved replacement scopes, observe their process exit, and restore every already-changed artifact using the verified backup.
3. Recheck restored bytes and original task/config state. Restart in the same dependency order and independently re-sample runtime and public readiness.
4. If the rollback procedure exits nonzero, do not report recovery based on a wrapper result. An operator must confirm hashes and effective live state.
5. Record both the failed change and recovery status. Hold subsequent attempts until a reviewed correction and renewed approval.

### Step 7 — Preserve an evidence-only audit trail

- Bind preflight/backup/apply/rollback/stability events to UTC timestamps, exact approved manifest and sanitized receipt identifiers.
- Use redacted event classifications rather than complete production event bodies; tie any permitted restricted logs to a private evidence location under owner control.
- Write `unverified`, `not run`, or `unknown` for absent checks rather than substituting an earlier deployment's outcome.
- Do not treat completion of read-only checks as consent to perform the change.

### Step 7a — Rehearse stop decisions without a target

| Simulated condition | Required decision |
| --- | --- |
| Read-only approval or no production approval | Do not stage, stop, replace, or start anything. |
| Unknown host trust or blocked transfer | Stop before cutover; preserve normal security enforcement. |
| A late scope or manifest change | Invalidate prior sign-off for the changed set and return to preflight. |
| New process fails after some replacements | Account for each applied file; do not label a partial deployment as successful. |
| Agent listens on `55901`, Field has not registered | Do not treat missing `20002` as the Agent startup failure. |
| Port is listening under the wrong PID | `BLOCK`; investigate the ownership mismatch without scope expansion. |
| Task appears stable but WER correlation is unresolved | Do not infer a clean observation window. |
| Recovered files match but runtime gates are unavailable | Rollback bytes restored; service recovery remains unverified. |

### Step 7b — Keep observations meaningful

- For listener evidence preserve the expected role, owning identity and timestamp; do not store addresses of remote clients.
- Distinguish an unrelated pre-existing warning from a repeated or newly attributable startup fault; retain the review rationale.
- Report when a check was sampled, not that it continuously held during an unsampled period.
- Keep public and internal observations distinct. Passing one does not substitute for the other.
- Treat simultaneous readers and active locks as state to inspect, not processes to forcefully terminate outside scope.

## 4. Verification & Acceptance Gate

- **Preflight:** live action separately authorized; exact digest, approved transport, scope, backups, lock and required fresh aggregate count confirmed.
- **Cutover:** only approved destinations changed; payload checks passed; security stayed enabled; no new task/helper, real SQL mutation or unrelated changes.
- **Runtime:** expected Agent owns `55901`, Field/Battle then register, and the same Agent owns `20002` after downstream readiness; independent stability observations agree.
- **Readback:** target sizes/hashes, unchanged task states, residual absence, approved health, and reviewed error/WER deltas recorded.
- **Failure:** any missing required evidence, drift or security alert is `BLOCK`; verified rollback is reported as `ROLLED BACK`, never as deployed.

## 5. Bundled Resources

- [Huorong-safe deployment runbook](references/huorong-safe-deploy-runbook.md) — gates, authorized observations, historical failure patterns and rollback conditions.
- [Deployment receipt template](templates/deploy-receipt-template.md) — sanitized sign-off, cutover, health and rollback handoff.
