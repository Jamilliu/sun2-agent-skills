---
name: pe-x86-binary-patching
description: "Plan, review, and validate authorized offline x86 PE32 binary maintenance without source: section-table slack, RX/RW separation, PIC, x86 ABI, PE checksum, relocations, and independent dual builds. 当需要离线维护已获授权的 32 位 Windows EXE/DLL、核查节表余量、ABI、校验和或可复现构建时触发。"
---

# PE32 x86 Binary Patching

## Purpose & When to Trigger

Use for an authorized i386 PE32 maintenance change on a copy of a stable artifact.
Choose it when source rebuilds are unavailable and the change requires a local byte diff,
a new section, a calling-convention review, or independently reproduced PE outputs.

Review-only tasks run the validators without emitting or modifying binaries.
Return a feasibility report, not a patch, when ownership, baseline identity, or the
supported image profile is unclear. Prefer an ordinary source rebuild when possible.

## Non-Negotiable Rules / Invariants

- Keep the source image immutable and hash it before any build.
- Start every candidate directly from the same clean baseline, never a patched predecessor.
- Keep executable code RX and mutable data RW/NX. Do not weaken existing mitigations.
- Treat section headers, backing data, VA ranges, and the file overlay as separate regions.
- No added `HIGHLOW` relocations; compare targets as well as counts.
- Use declared storage for persistent state, never borrowed bits in existing structures.
- Maintain the caller-visible x86 contract for registers, flags, stack, and return values.
- Never bypass access controls, integrity enforcement, or signing policy.
- Do not assume an Authenticode signature survives byte changes or a checksum refresh.
- Record unsupported features and unverified surfaces; do not promote a static pass to a runtime pass.

## Workflow

### 1. Freeze identity and scope

1. Write down the artifact kind, expected architecture, input SHA-256, and allowed change.
2. Record version, section inventory, relocations, imports, certificate table, and overlay.
3. Identify patch sites by exact expected original bytes and by release-specific context.
4. Separate file offsets, RVAs, preferred VAs, and runtime addresses in every note.
5. Define which bytes, headers, data directories, and entry paths may change.
6. Mark ABI assumptions as unverified until backed by caller and callee observations.

Stop on a baseline mismatch. Do not select the nearest address or a similarly named symbol.
If present, place original symbol/debug material in the read-only evidence set.

### 2. Budget section headers before building

Compute `table_end = e_lfanew + 4 + 20 + SizeOfOptionalHeader + 40 * NumberOfSections`.
Compute physical slack to the first nonempty raw section independently of the declared header span.
The writable header budget ends at the lower of `SizeOfHeaders` and that raw offset.
One new PE section header uses 40 bytes. A pair needs 80 usable, reviewed bytes.

- Confirm the candidate range is unused header padding, not a directory, stub, or metadata.
- Distinguish absent raw backing from a defined raw offset of zero.
- Do not extend headers into the first raw section, shift raw ranges casually, or claim the gap as free.
- No usable room means choose a separately reviewed layout or stop.
- Track section count, `FileAlignment`, `SectionAlignment`, raw/virtual extents, and `SizeOfImage`.
- Review file-offset directories separately from directories expressed as RVAs.

### 3. Choose code and data representation

- Prefer a change that adds no sections when it is genuinely smaller and easier to audit.
- If adding sections, place only code/read-only constants in nonwritable storage.
- Place mutable records, reference counters, and scratch state in dedicated nonexecutable storage.
- Use image-relative offsets and relocation-independent references in reviewed code.
- Avoid new absolute image addresses, literals tying data to a preferred base, and pointer fields in new static data.
- Design initialization, shutdown, reset, and error paths with an explicit state owner.
- Preserve field widths, signedness, padding, neighboring state, and documented ABI alignment.
- If another component owns a structure or a field is unknown, keep new state separate.

### 4. Check the calling boundary and control flow

At each change site, trace predecessor and successor instructions on both normal and error paths.
Record which registers and flag bits remain live, not just the formal nonvolatile registers.
At each call boundary record stack arguments, register arguments, stack cleanup, result shape,
and exception or callback expectations.

- `cdecl`: check caller cleanup and variadics; stack argument order alone is not proof.
- `stdcall`: check callee cleanup count against the real call shape.
- `thiscall`: check the receiver in `ECX` for the relevant compiler and method form.
- `fastcall`: check register argument allocation and stack cleanup for the exact compiler.
- Record what happens to floating-point/vector state if the original path relies on it.
- Confirm replaced instructions are complete; compare their effects, not their visual length.
- Verify branch targets, fall-through, and all observed inbound edges around altered bytes.

Do not label an unknown convention as `cdecl` merely to get a harness running.
Use the checklist below for subregister, flags, and call/return checks.

### 5. Build twice and verify the final bytes

1. Set fixed build inputs, options, paths or path remapping, and timestamp sources.
2. Build into `build-a` from the baseline and preserve the observed command/results.
3. Recreate the input state and build independently into `build-b`.
4. Do not populate `build-b` by copying or unpacking `build-a`.
5. Recalculate the checksum after all final byte changes, including any authorized release processing.
6. Run the PE verifier against the actual candidate and clean baseline.
7. Run the dual-build verifier against both complete quiescent output trees.
8. Match final hashes to what will actually be staged; never stage unchecked later output.

```text
python scripts/verify_pe_integrity.py build-a/module.dll --baseline baseline/module.dll --format json
python scripts/verify_dual_build.py build-a build-b --format json
```

Keep both directories separate and non-nested. Do not hide nondeterminism by ignoring
unexpected files or deleting differing output after the fact; fix the source of drift.

## Verification & Acceptance Gate

- [ ] Baseline identity and original site bytes are recorded and match.
- [ ] Planned section count and actual header/table extents agree; padding ownership is reviewed.
- [ ] Final code is RX and data RW/NX; existing protections were not weakened.
- [ ] Final `SizeOfImage`, checksum, and raw/virtual bounds pass on the candidate.
- [ ] The baseline comparison reports zero added `HIGHLOW` records at any RVA.
- [ ] All changed executable ranges and inbound edges were independently disassembled and reviewed.
- [ ] ABI, data ownership, and cleanup invariants have isolated functional evidence or a named gap.
- [ ] Independent, nonempty output trees match file-for-file in path, size, and SHA-256.
- [ ] Signing and actual loader/runtime behavior are reported separately from these static checks.

Report baseline/candidate hashes, allowed vs observed changes, validator exit codes,
changed ranges, unresolved runtime surfaces, and the exact artifact authorized for handoff.
Fail closed on structural errors, any added `HIGHLOW`, byte drift, or a missing mandatory test.

## Bundled Resources

- [PE32 patching and ABI checklist](references/pe32-patching-checklist.md)
- [Read-only PE32 integrity verifier](scripts/verify_pe_integrity.py)
- [Independent build-tree verifier](scripts/verify_dual_build.py)
