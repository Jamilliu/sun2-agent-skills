---
name: sun2-vc9-server-build
description: "Build and verify SUN2 newSun server candidates locally with VS 2008 VC9 x86, SelfHosted1601, VCBuild, linker MAPs and digest-bound stages. Trigger for AgentServer/FieldServer/BattleServer/GameDBProxy changes or GameOption B5:F2 wire and SQL commit semantics. 适用于 VC9 隔离构建、协议兼容、链接符号核对、事务证据及封板。"
---

# SUN2 VC9 server build and compatibility

## 1. Purpose & When to Trigger

- Use for intentional C++ source changes in `newSun/src/SRC_2008` that need a SUN2 1601 x86 build and reviewable server artifacts.
- Targets include `AgentServer_d.exe`, `GameDBProxy_d.exe`, `FieldServer_d.exe` and `BattleServer_d.exe`. Derive the exact product set from the approved component scope.
- Use for client/server wire or DBProxy contract changes that require old-client replay, not just a successful compile.
- A build does not authorize product execution, production SQL, deployment, or opening any network port.

## 2. Non-Negotiable Rules / Invariants

- Do not alter existing Wave 3/4 builds, active `test-env`, frozen stages or `Data/Resource.wpk`.
- Build only into new, disjoint scratch/output roots. Modify shadow project files, not the baseline project tree, to route intermediates and artifacts.
- Pin the approved VC9 x86 compiler, linker, build configuration, SDK, dependent archives and defines; never silently substitute a newer ABI.
- Rebuild with non-incremental linking for the deterministic gate. Do not reuse `.obj`, generated files, PDBs, intermediate libs or products across build A and B.
- Keep all packet layouts version-scoped. Do not reuse bytes from an unrelated field or assume global macro changes are harmless.
- Treat `.map` symbols as linkage evidence only. Verify selected branch behavior separately using controlled compiled witnesses.
- Do not log real credentials, character/account identifiers, or production DB results. Use synthetic fixtures and safe summaries.
- Separate binary freeze from release approval; any unknown required behavior remains a block.

## 3. Workflow

### Step 1 — Define the build and packet scope

1. Pin the source identity (commit when present, otherwise content digest/patch manifest) and preserve the untouched baseline.
2. Capture target configuration, product names, dependency hashes, project definitions and baseline image hashes.
3. Identify common libraries and both channel endpoints affected by a layout change, even when only one binary seems to own the feature.
4. Inventory changed headers, macros, static libraries and generated outputs. Make unrelated platform/protocol changes a separate request.
5. Distinguish external CG compatibility from private AD pairing restrictions. A wire-compatible client does not imply mixed Agent/DBProxy versions are supported.

### Step 2 — Construct and verify the VC9 x86 environment

1. Start a dedicated shell/worker with the approved VC9 environment. On a complete installed toolset, invoke its x86 environment initializer and `VCBuild.exe` in the same shell.
2. For a pinned extracted SDK, compose `PATH`, `INCLUDE` and `LIB` explicitly. Route `TEMP`/`TMP` to the new run root; clear ambient `CL`, `_CL_`, `LINK`, `_LINK_` and non-pinned `LIBPATH`.
3. Log resolved absolute compiler, linker and VCBuild paths and version evidence. For the observed RTM profile the x86 compiler reports `15.00.21022.08`.
4. Inspect the actual configuration and command line rather than relying on a default IDE selection. Historical candidates used `SelfHosted1601|Win32`, with explicit content-epoch defines where applicable.
5. Stop on absent SDKs, incorrect versions or unexpected path resolution rather than pulling dependencies or selecting another profile.

### Step 3 — Rebuild target products and check symbols

1. Generate or copy auditable shadow projects. Repoint every output, intermediate directory, PDB and MAP path to the new run.
2. Build dependent libraries before linked server projects. Use `VCBuild.exe /rebuild /useenv` (not a GUI) and log commands, return code and output counts.
3. Enable linker MAP output and record symbols for the changed handler, dispatch table, neighboring unchanged entries and required cross-component hooks.
4. Verify PE32/x86, expected imports, product image hashes, linker bases and address-to-module bindings. Check disassembly/relocation as relevant to the claim.
5. A MAP that names an `UPDATE_ACK` handler does not show which SAVE branch is selected. Pair it with preprocessor/configuration and compiled execution evidence.
6. Inspect expected warning baselines; new errors, unexpected products, or unowned extra payloads are blocking.

### Step 4 — Gate GameOption when relevant

1. Compare baseline and candidate structure packing and lengths, distinguish legacy naked frames from optional correlation trailers, and validate length before parsing.
2. Run legacy-client and candidate-client byte fixtures, including legacy replies with no trailer. Extended frames must be conditional on proven compatibility and strictly bounded.
3. Check character/connection generation and role binding before accepting responses. Never substitute an object key or uninitialized cached GUID for an independently established database identity.
4. On a commit-aware path, require a successful database terminal result and transaction commit before Agent updates its committed cache or emits success `B5:F2`.
5. Preserve dirty state until the matching ACK. Treat `98`, malformed ACK, lost response, disconnect and conflicting generation as negative cases, not silent success.
6. A legacy naked `F2` establishes at most the historical handling/forwarding boundary. Do not call it a SQL commit receipt.

### Step 5 — Separate evidence levels

| Claim | Minimum applicable evidence | Not established by |
| --- | --- | --- |
| Correct component/configuration compiled | Resolved tool versions and build logs | Executable basename or file timestamp |
| Handler linked | MAP/address plus candidate digest | Presence of similarly named source text |
| Old/new framing works | Actual candidate bytes/handler replay with malformed cases | `sizeof` alone |
| Failure blocks the success ACK | Compiled handler replay with controlled faults | A successful build or happy-path disassembly |
| Database stores the value after commit | Separately authorized isolated DB evidence with committed readback | Mock ODBC, synthetic terminal status or naked ACK |

- Use synthetic role and connection identities to show concurrent or late requests do not cross generations.
- Test register/packing/ABI, error status propagation, ownership with the gameplay session held elsewhere, and later reads against the applicable claims.
- Check what happens if AD accepts a write and never returns a terminal reply while the connection stays open. Do not clear write barriers merely on timeout.
- Build-only work may document database verification as unrun; it cannot turn the unrun gate into a pass.

### Step 6 — Rebuild independently and prepare the manifest

1. Repeat the run from the same pinned input into a second clean scratch root.
2. Compare the allowlisted products file-by-file by length and SHA-256. Keep proof artifacts outside the shipping stage.
3. If outputs differ, investigate embedded timestamps, absolute paths, map/PDB identities and tool input; report the byte differences before making any exception.
4. Do not normalize, selectively ignore or recycle a binary merely to claim exact equality. Any accepted nondeterminism needs a separately approved rule.
5. Stage only approved output files in a fresh candidate directory with canonical relative path, bytes and SHA-256. Do not add PDB/MAP/logs or credentials to a production manifest.
6. Give the reviewer the source and toolchain identifiers, independent receipts, symbol/behavior evidence, negative cases and all open release blockers.

### Step 7 — Produce a compatibility handoff

- Record the supported old/new client × matched server pairs and mark unsupported Agent/DBProxy combinations explicitly.
- Identify what must remain unchanged: existing binary contract, feature macros for unrelated GameOption types, and unrelated products.
- Do not reuse an old stage manifest after replacing any artifact; generate a fresh candidate manifest, then verify it independently.
- Keep local rollback input identities in the handoff. Rollback rehearsal on scratch is not production rollback validation.

### Step 7a — Review baseline and error cases before handoff

| Case | Capture in the report |
| --- | --- |
| Same source, different compiler banner or default include order | Reproduction refused; explain the environment difference. |
| Build succeeds via stale library or wrong machine type | Refuse scope; identify the exact library or incompatible product. |
| Compiled MAP differs from remembered image | Use the candidate's address mapping and run a new witness. |
| Old framing succeeds but old ACK semantics differ | Keep distinct acceptance and persistence statuses. |
| Paired services use different private layout/profile | Mark unsupported; do not test on a shared environment. |
| Stable repeated build but isolated DB is unavailable | Report determinism as passed and real SQL as not run. |

### Step 7b — Make the evidence independently reproducible

- The witness must identify which code was actually linked and called and where substitutes begin.
- Record raw sizes or hashes in the report along with positive and negative assertions, rather than only test counts.
- Preserve the synthetic fixture contract and any relevant failure injection timing or ordering.
- Self-review output is a precheck; the independent reviewer must receive the same candidate hashes, not a newly rebuilt substitute.

## 4. Verification & Acceptance Gate

- **Input gate:** source, tools, libs and profile are independently traceable; all writes redirect to the isolated root.
- **Build gate:** all approved targets rebuild with expected machine/profile and no unexplained new warnings or products.
- **Link gate:** MAP/address checks bind the tested binary; witness confirms changed and inherited code paths.
- **Wire gate:** framing, legacy compatibility, malformed input, delayed/wrong role responses, optional trailer and matched-server pairing are tested.
- **Commit gate:** for a commit promise, establish post-commit ACK and durable stored readback in the authorized scope; clearly separate simulation from real SQL.
- **Stage gate:** exactly the approved files, independent manifest/hash verification and explicit unresolved cases. Any unmet mandatory claim is `BLOCK`.

## 5. Bundled Resources

- [VC9 build guide](references/sun2-vc9-build-guide.md) — build invocation notes, historical packet contracts, evidence and known blockers.
