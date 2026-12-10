---
name: sun2-portal-v2-hotupdate
description: "Stage and verify SUN2 Portal Protocol v2 full-file client hot-updates with stage-manifest.json, SHA-256, rollback planning and headless fresh/incremental replay. Trigger for zero-restart patch publication or release readback. 用于客户端热更暂存、双路径双轮幂等复放和回滚验收。"
---

# SUN2 Portal v2 hot-update

## 1. Purpose & when to trigger

Use for publishing a signed-off full-file client update through Portal v2 without
restarting the Portal, game services or launcher. Also use before handing off a
local stage, comparing it to the public manifest, or planning a channel rollback.

This is not the runbook for server binary deployment or account/database changes.
The bundled checker only reads local files. A local stage pass cannot authorize
a publish, prove the current channel, or certify the updater's behavior.

## 2. Non-negotiable rules / invariants

- No network access, uploads, production reads or publication in local-only scope.
- For future live use, require explicit operator approval for the exact channel,
  candidate, predecessor, time window and rollback plan before side effects.
- Never launch `Sungame.exe` or `newSun.Launcher.exe` to produce evidence.
- Never write or ship `Data/Resource.wpk`; check size and SHA-256 before and after.
- This lane uses full-file payloads only: `wpkEntries`, `fileDeltas` and `assets`
  must be absent or empty. Historical archive references are not upload payloads.
- Do not publish symbols, temporary files, credentials, logs or internal receipts.
- Do not lower TLS requirements, retry a possibly committed publish blindly,
  or restart an unrelated service to make a health check pass.
- An independent sign-off must identify exact bytes and disclose unverified paths.
- Do not record administrative secrets in requests, transcripts, stages or receipts.

## 3. Workflow

### Step 1 — Choose the release lane and input baselines

1. Record channel, scope, candidate stage hash and expected current release ID.
2. Pin two independent inputs: clean distribution (A) and prior release (B).
3. Keep immutable copies of the previous manifest and every required payload.
4. Determine whether rollback requires restoring prior bytes, removing added files,
   or both. Do not assume setting a pointer deletes files on installed clients.
5. Stop if the predecessor is unknown or client and server changes are mixed.

### Step 2 — Assemble and verify a disposable stage

1. Copy approved bytes into an isolated directory rather than writing the build.
2. Record each install `path`, local `payloadPath` (when different), `size` and
   `sha256` in `stage-manifest.json`; use relative `/`-separated paths.
3. Retain predecessor replacement intent and base hashes in the release evidence.
4. Seal and independently re-enumerate payloads. Reject extras and unsafe paths.
5. Run the bundled verifier from this skill folder:

```powershell
python .\scripts\verify_portal_stage.py <LOCAL_STAGE>
```

Replace the placeholder with a quoted local directory. Copy only `files` rows
into the publish request, not `referenceWpkEntries`. A leading slash, URL,
traversal, ambiguous Windows name, archive pathname or digest mismatch is a block.

### Step 3 — Reconcile stage, request and expected wire set

1. Distinguish local stage manifest, authenticated request and public wire manifest.
2. Check every staged file against its publish request row and desired target path.
3. Compare expected effective wire set, including prior inherited marker if present.
4. Do not require admin history fields on the wire. Verify predecessor and assets
   at the authority that actually records them.
5. Attach dependency and sign-off evidence to the decision, not to the stage payload.

### Step 4 — Publish only in authorized scope

1. Local-only: stop before the boundary. Prepare a sanitized report and dry fixture.
2. Authorized operator: confirm expected predecessor/readiness and obtain an
   authenticated receipt via the approved interface, without exposing credentials.
3. If the response is ambiguous, read history and manifest state before any retry.
4. Compare installed/current manifest readback, published history and approved
   public v2 manifest bytes. Treat a mismatch as BLOCK; follow the rollback gate.
5. Check continuity against baseline process identity and health, not uptime alone.

### Step 5 — Replay A and B twice, headless

1. Use byte-identified updater libraries in a test harness, not a GUI entry point.
2. Per baseline, use a fresh independent sandbox and the same target manifest.
3. In replay 1 record payload requests, actual bytes read, and files installed.
4. Verify *every* final file size and SHA-256, including inherited markers.
5. In replay 2 keep that installed state: require zero payload GETs, zero payload
   bytes and zero writes. A manifest request may still be expected.
6. For each run, require unchanged WPK and marker controls, no `.part` residuals,
   and file events consistent with fingerprints and write counts.

An offline fixture can verify behavior against local bytes. Only exercise a real
published endpoint when separately authorized; local evidence is not public proof.

### Step 6 — Close, rollback or hand off

1. Report release/previous IDs, sign-off digest, wire digest, file counts and all
   four replay results at the appropriate authority level.
2. If a critical gate fails, halt further rollout; reconcile the current pointer.
3. Use only the approved rollback mechanism and a proved predecessor inventory.
4. Re-read the effective manifest and independently replay both rollback baselines.
5. Clean up disposable inputs and request bodies within the explicitly owned scope.
6. Report untested production, live GPU/UI and unrelated service surfaces by name.

## 4. Verification & acceptance gate

| Gate | Required result |
| --- | --- |
| Local inventory | Exact declared regular files, byte sizes and SHA-256; no forbidden payload |
| Release join | Approved manifest and payload identity reconcile across all relevant surfaces |
| Fresh first pass | Complete expected file set installed and hashed |
| Incremental first pass | Only changed payloads downloaded; full final set hashed |
| Both second passes | Zero payload GETs, payload bytes and file writes |
| Immutable controls | WPK and inherited marker unchanged; no partial files |
| Operations | Health continuity and rollback readiness proven, or explicitly not exercised |

When a gate is missing, say which scope was verified. Do not label a local-only
artifact as published or declare a no-restart result from a stage hash alone.

## 5. Bundled resources

- [Portal stage verifier](scripts/verify_portal_stage.py) — local inventory and digest verification.
- [Portal v2 publish runbook](references/portal-v2-publish-runbook.md) — schema, historical replay and rollback evidence.
