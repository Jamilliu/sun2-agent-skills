# Huorong-safe SUN2 deployment runbook

This offline resource describes checks for a separately approved maintenance window. It is not authorization to connect to `<PROD_HOST>`, inspect users, change security settings or deploy. Use the operator's existing approved command channel and host verification policy; do not copy production commands/configurations verbatim into this repository. If policy does not permit a proposed transfer or action, stop and escalate rather than looking for another transport or filename to make it pass.

## Preflight decision matrix

| Gate | Minimum acceptable evidence | Stop when |
| --- | --- | --- |
| Scope and lock | Authorized operator, change window, affected destinations and tasks, and current exclusive deployment coordination | Missing authority, conflicting window, active deployment or unknown lock owner |
| Manifest | Independent Phase 3 PASS on exact final digest; stable path, length and SHA-256 per artifact | Output drift, modified prior release, unknown extra file, unexpected redirect |
| Service baseline | Existing task states, expected PIDs/start/image paths, listening owners, business registration, public health and fresh aggregate player count when required | Unknown snapshot, nonzero protected workload, unexplained outage |
| Backup/restore | Each prior image copied and hashed; rollback staging verified and available | Prior mismatch, unknown replace semantics, insufficient disk, path escape |
| Security | Existing enforcement unchanged; plain authorized SCP and inspection preserved | Block/quarantine, authentication or host trust mismatch, unknown route |

A non-executable `.payload` is a plain staging file validated by digest before approved replacement of an existing managed file. Do not execute staged content. No remote helper files, temporary tasks, policy edits, Base64 payloads, or encoded/compressed PowerShell transfer wrappers; do not use a staging suffix to circumvent inspection or a block. Verify host identity independently and use secrets only through the approved credential mechanism.

## Dependency and scope gates

| State | Principal evidence | Next allowed transition |
| --- | --- | --- |
| Before cutover | Prior hashes, exact backup hashes, untouched dependency readiness, initial PID/creation times, event watermark | Stop only the approved roles, dependent roles before their Agent if all are in scope. |
| Stopped | Existing task state and old process no longer running; correct files available for replacement | Apply only verified bytes; record partial changes. |
| Agent ready | Expected Agent image and PID own TCP `55901`; required existing dependencies available | Start FieldServer/BattleServer as approved. |
| Dependents registered | Role logs and correlated links to the same Agent and existing GameDBProxy if applicable | Check external `20002`, which historically appears after Field registration. Confirm it is owned by that Agent, not another process. |
| Stable | Repeated samples agree for PID, creation time, ownership, role registration, hashes and unchanged scopes | Verify only authorized public endpoints and finalize cleanup. |
| Failure | A specific required gate failed with safe evidence | Use approved rollback; do not retry a broad restart. |

Do not alter firewall rules, start disabled tasks, restart unrelated services, or open a management port to make the public check succeed. Historical Wave 2 noted Field/Battle links to the existing Agent `55901` and GameDB `55960`; re-evaluate expected ports for the approved topology. A TCP or HTTP health check is not proof of player login, instance creation, DB persistence, or actual client behavior.

## Historical lessons from local prelaunch receipts

- `SERVER-WAVE2-DEPLOY-RECEIPT.md`: The first attempt waited for external `20002` before Field started. Agent was already listening on `55901`; the gate timed out and rollback was necessary. The corrected attempt verified `55901`, started Field/Battle, observed registration, then verified Agent-owned `20002`.
- The same receipt recorded 13 running and 3 disabled tasks and stable identities across two observations separated by about 28 seconds. These are historical counts/intervals, not a universal task baseline or maintenance timeout. Preserve the audit window defined in the approved plan.
- `SERVER-GAMEPLAY-FIXES.md`: Re-delivered historical WER reports looked new by record number. Attribution required matching ReportId, signature and executable identity; an unmatched new report or a currently failing process remains a block. Do not blanket-ignore WER IDs or depend on PID alone.
- Both reports describe collision-prone PowerShell short function names (`H`, `Compare`) interfering with hash or identity checks. Ad-hoc aliases are unreliable; use explicit cmdlet names or reviewed unique identifiers and independently read back the operating state.
- `CHAR-DELETE-SERVER-FIX.md` and `OBSTACLE-BLINK-FIX.md`: Prior image hash and fresh aggregate player count were verified before the approved swap; plain staging left no added helper executable, script, task or security changes. That historical success does not authorize the next operation.

## Recovery and assertions

For an SSH/transport drop, incomplete state, lock expiry, unexpected process owner, postimage mismatch or security block, record the last verified checkpoint and any partial changes. Treat unobserved operations as unknown. Do not reapply the candidate just because the wrapper failed; determine actual state with authorized read-only observations first.

A rollback reuses the same path validation, digest verification and dependency gates. Independently rehash every restored destination, check the correct existing task states and runtime identity, and verify no owned staging residue remains. Keep recovery inputs protected. If recovery cannot be proved, report `BLOCK — recovery unverified` and transfer control to the authorized operator.
