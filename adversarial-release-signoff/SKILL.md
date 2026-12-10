---
name: adversarial-release-signoff
description: "Run an independent, read-only Phase 3 release sign-off: verify stage manifests and SHA-256, inspect source or disassembly diffs, assess rollback and boundary evidence, and issue PASS or BLOCK. 独立只读发布验收：复核构建产物、哈希清单、反汇编差异、边界与回滚证据，适用于交叉审核和发布阻断决策。"
---

# Adversarial Release Sign-off

## 1. Purpose & when to trigger

Use this skill when a candidate is already staged and needs an independent release decision.
It applies to native binaries, packaged applications, and any release sealed with a file manifest.
The goal is to find reasons **not** to release, not to reproduce the author's summary.

- Trigger on Phase 3, cross-audit, sign-off, release readiness, or a requested independent check.
- Do not use it as a build, deployment, hotfix authoring, or environment repair procedure.
- The output is a narrowly scoped verdict, independent receipts, and any unverified surfaces.
- Review one sealed candidate at a time; later byte changes invalidate that verdict.

## 2. Non-negotiable rules / invariants

- Author and auditor are different roles; a second invocation of the author's report is not independent.
- The candidate, baseline, and manifests are read-only; write receipts outside them.
- Treat a manifest as a claim. Check its provenance, then independently derive file sets, sizes, and hashes.
- Never skip unexpected files because the intended files all passed.
- Do not execute candidate binaries, connect to services, or simulate traffic without distinct authorization.
- Keep any authorized dynamic evidence in a separately approved, isolated test environment.
- Static code paths and previous receipts are not runtime observations by this auditor.
- Do not echo sensitive bytes or identifiers into findings. Record sanitized roles and stable evidence IDs.
- An unclear requirement or missing authoritative input is a coverage gap, not a success.
- Do not repair a finding during sign-off. Return it to the author and rerun against a resealed stage.

## 3. Workflow

### Step 1 — Pin the candidate and the decision scope

1. Record release identity, candidate and baseline paths, manifest hash and source, and the decision owner.
2. Enumerate permitted deltas and untouched surfaces (files, configuration, data schema, compatibility boundaries).
3. Record which environments and probe types were authorized and which were explicitly out of bounds.
4. Agree on required acceptance evidence and any approved exclusions before examining results.
5. Refuse verdict reuse when the stage, baseline, manifest, environment, or requirement changed.

### Step 2 — Independently verify inventory and hashes

1. Walk a quiescent stage from the filesystem, not from entries selected by the author.
2. Compare the physical payload paths and exact bytes to the manifest. The JSON tool accepts list and map schemas.
3. Confirm declared install destinations independently if they differ from local payload paths.
4. Record the manifest hash and positive/negative tool exit codes; check actual receipt content.
5. Identify missing artifacts, extra files, aliases, links, malformed entries, and unstable reads.
6. For an intentionally non-payload inventory, define it separately; do not filter violations out of this audit.

```sh
python scripts/audit_stage_manifest.py <STAGE_DIR> --json
```

If the stage carries its own manifest, pin its digest from a separately trusted source.
Passing a self-consistent stage and manifest is not authentication of either one.

### Step 3 — Review independent diffs

1. Compare candidate to the trusted clean baseline, not merely to an intermediary.
2. Partition changes into expected, attributable build metadata, and unexplained differences.
3. Inspect changed instructions with original bytes and address context if only a binary is available.
4. For native boundaries, trace normal and failure exits and confirm calling convention, ownership, and original fallback.
5. Compare loader declarations, imports, exports, resource inventories, and code/data permissions when relevant.
6. Independently evaluate whether unchanged guard behavior is still reached, not just whether its bytes survived.
7. A decompiler's guessed type, unresolved target, or inferred path is not conclusive evidence.

### Step 4 — Challenge boundary and lifecycle behavior

1. Reduce each release claim to an observable invariant and the expected result when it fails.
2. Cover exact minimum and maximum, one beyond each boundary, malformed input, and default behavior.
3. Inspect partial success, cleanup order, repeated entry, owner changes, and resource release.
4. Check concurrent initiation, cancellation, and state change between lookup and use.
5. Check repeated rollback, stale work arriving after rollback, and a clean retry after a failed attempt.
6. If applicable, cover disconnect-before-commit and disconnect-after-commit as different states.
7. Use only benign fixtures and available authorized evidence. Report what was not exercised.

### Step 5 — Cross-check regressions and rollback

1. Choose cases sensitive to altered code and to neighboring untouched behavior.
2. Compare baseline, candidate, and rollback against the same expected outputs.
3. Verify restore inputs independently, including configuration and compatibility, not only executables.
4. Confirm whether the rollback was rehearsed, modeled, or only documented.
5. Reject a rollback story that does not account for irreversible or partially committed state.
6. Record any dependent component that must be stopped, drained, or restored with its peer.

### Step 6 — Assign findings and decide

- P0: immediate safety, integrity, or irreversible state risk, or a fundamentally untrustworthy candidate.
- P1: any material regression or missing mandatory coverage that can affect the release decision.
- P2: bounded non-blocking defect or improvement with an explicit reason it does not compromise acceptance.
- `VERDICT: BLOCK` for any P0/P1, incomplete mandatory scope, or an unsealed/untrusted inventory.
- `VERDICT: PASS` only when all mandatory checks have adequate evidence and no P0/P1 remains.
- A scoped PASS must not be presented as a deploy authorization or live environment sign-off.
- Distinguish an observed failure from a blocked or inconclusive test in every finding.

## 4. Verification & acceptance gate

Close the following items before issuing PASS:

- [ ] Independent reviewer identity and artifact provenance are recorded.
- [ ] Candidate, baseline, and manifest identity are pinned to exact digests or scoped inventory evidence.
- [ ] Missing files and unexpected files were both checked by an independent walk.
- [ ] Changes are attributable and disassembly or source diffs were matched to the sealed bytes.
- [ ] Mandatory boundary, error, concurrency, disconnect, re-entry, and recovery cases have evidence or a justified not-applicable decision.
- [ ] Regression and rollback results distinguish actual execution from inspection or modeling.
- [ ] Every finding records severity, expected/observed result, evidence location, and next owner.
- [ ] Verdict states tested scope and all unverified surfaces without implying their absence.

Record raw filenames, hashes, commands, and tool versions in the audit receipt when safe.
If an audit tool checks byte identity only, state that privilege, signatures, and behavior were not checked by it.
A positive receipt should still permit another reviewer to reproduce the same negative-case matrix.
Reseal and re-review if any on-disk state changes after the verdict.

For a blocked candidate, say what minimum evidence would unblock review and who supplies it.
Do not carry a positive result forward to a candidate with a different digest.

## 5. Bundled resources

- [Independent stage manifest auditor](scripts/audit_stage_manifest.py) — read-only byte and file-set verification.
- [Sign-off playbook](references/signoff-playbook.md) — schemas, negative cases, and coverage vocabulary.
- [Phase 3 report template](templates/phase3-signoff-report.md) — evidence, findings, and verdict format.
