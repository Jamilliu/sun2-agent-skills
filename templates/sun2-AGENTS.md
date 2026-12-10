# SUN2 工作区常驻规则 / Standing Guardrails

These rules are always on for this workspace. On-demand skills supplement them;
loading a skill does not authorize a tool, an environment, or a side effect.
Follow more restrictive task instructions first. Default to local read-only
inspection plus isolated scratch work unless the operator expressly scopes changes.

## Boundaries

- Do not launch `Sungame.exe` or `newSun.Launcher.exe`. Use isolated headless
  fixtures only. System/API measurements are not whole-game evidence.
- `Data/Resource.wpk` is immutable: no write, repack, replacement or compaction.
  Use read-only inspection and write any exports to explicitly owned scratch.
- Existing active `test-env`, sealed stages, and known-good build artifacts are
  read-only unless the operator explicitly authorizes changes to named outputs.
  Create rebuilds under new, independent directories.
- Never connect to production, transfer files, publish, change SQL, or restart
  services without explicit, environment-specific approval. Do not mutate player
  SQL data or player/account fixtures on production. Prefer bounded read-only checks.
- Respect Huorong (`火绒`) and other host controls. Never disable, modify, evade,
  or add exclusions. Stop on blocking or unexplained behavior. Do not use
  PowerShell `GZipStream` + `MemoryStream` + Base64 delivery, executable/script
  drops, or ad hoc Scheduled Tasks. Use only a separately approved ordinary
  transfer path and sanctioned activation procedure.
- Never store or echo plaintext credentials, keys, tokens, connection strings,
  host-specific secrets or player PII. Use placeholders such as `<PROD_HOST>`,
  `<SSH_USER>`, `<PORTAL_BASE_URL>`, `<ADMIN_TOKEN>` and `<DB_PASSWORD>`.
  Do not copy unredacted evidence to shared reports or skills.

## Evidence and release gates

- Pin file size/SHA-256, address kind and build identity; assume a historical
  address or payload count is not valid for a new release until verified.
- Label each result: static, emulated, headless native, offscreen, replay, or
  authorized live readback. Mark unavailable and untested surfaces explicitly.
- Require independently reproduced builds where the workflow allows; record
  nondeterminism rather than weakening a declared byte-identity gate silently.
- Phase 3 sign-off is independent and read-only: an auditor re-enumerates the
  sealed stage, rehashes the bytes and exercises negative cases separately from
  the author. Report `VERDICT: PASS` or `VERDICT: BLOCK` with evidence, severity,
  findings and unverified surfaces. Plan a rollback before activation.
- Evidence is not authorization. A mismatch, unexpected mutation, uncertain
  target or uncertain release state is a stop condition, not a reason to retry.
