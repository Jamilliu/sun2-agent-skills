---
name: win32-safe-loose-file-loader
description: "Design and verify legacy Win32 archive-backed loose-file overrides with a Scheme B exact allowlist, bounded path canonicalization, original-archive fallback, and per-manager Load/Unload ownership. 当需要为旧版 Win32 归档加载器添加本地文件覆盖、排查路径匹配与回退或验证卸载生命周期时触发。"
---

# Safe Win32 Loose-File Loader

## Purpose & When to Trigger

Use when an authorized legacy Win32 loader must selectively prefer a local file over
its archive resource without changing the behavior of any other key.

The goal is a constrained override, not a generic search path or archive replacement.
Choose the original loader unchanged when a first-party override mechanism already
meets the requirements. Use the matrix for design review even if no implementation is requested.

## Non-Negotiable Rules / Invariants

- Scheme B means default-deny: only explicitly listed canonical **complete keys** may override.
- The original loader stays authoritative for ineligible keys, unsatisfied prerequisites, and rejected loose files.
- The original raw key, flags, context, and expected ABI must survive fallback unchanged.
- Canonicalize only the matching copy; never rewrite caller memory or accept a prefix match.
- The loose root and key-to-relative-file mappings are selected by trusted configuration, not current directory.
- Keep reads and validation within a file and resource budget; open once, then inspect that same handle.
- Publish ownership only after the loose resource is fully constructed and safe to return.
- `Unload` uses recorded origin, never current filesystem existence, pointer appearance, or a fresh path check.
- Do not mutate the archive, bypass platform containment, or change policy for a single test to pass.

## Workflow

### 1. Establish both lifecycle boundaries

1. Locate the actual load and unload boundary and identify all callers consuming their results.
2. Record accepted path representation, buffer provenance and capacity, manager identity, and allocator pairing.
3. Determine whether a handle, pointer, or explicit resource ID is the stable unit of ownership.
4. Identify duplicate loads, pointer reuse, manager destruction, and callback or concurrent re-entry.
5. Establish how the original API reports failure, handles references, and releases backing memory.
6. Freeze original lookup precedence and observable error behavior before adding the override.

If the hook cannot prove a bounded readable extent or an unambiguous ownership key, stop.
Do not introduce optimistic cleanup logic or invent an additional calling convention.

### 2. Define bounded canonical matching

1. Read only within both the caller-proven readable extent and the configured maximum key size.
2. Require a NUL terminator in that bound; match the entire byte sequence up to the first NUL.
3. For the matching copy only, change ASCII `A`–`Z` to `a`–`z` and `/` to `\`.
4. Reject non-ASCII and control bytes in the override key; the archive sees the original key unchanged.
5. Reject empty, rooted, drive-qualified, device, and UNC paths; reject colon/stream syntax.
6. Reject empty components, `.` and `..`, reserved device names, and trailing dots/spaces.
7. Match the remaining canonical input against the configured keys by length and byte equality.
8. Reject duplicate canonical keys at configuration load; do not silently pick one.

Use no locale-aware case conversion, percent decoding, filesystem-driven alias expansion,
substring matching, or auto-removal of components. No loose access occurs before exact eligibility.

### 3. Configure and contain the loader

- Bind each eligible key to one fixed relative path and an expected parser or asset contract.
- Pin a local, controlled loose root independently of the working directory.
- Audit root ancestry and reject junctions, symlinks, and other unreviewed reparse behavior.
- Open the intended regular file and verify resolved containment for the handle actually read.
- Establish how concurrent tree changes are prevented or coherently rejected.
- Enforce size, version, format, and complete-read rules before allocating or returning data.
- Use the correct allocator and destruction routine for the native object being constructed.

An existence precheck followed by a fresh path-based open is not containment evidence.
If race-resistant containment cannot be established in the deployment model, disable loose overrides.

### 4. Preserve original fallback semantics

For an eligible key, a loose candidate may be published only after parsing and ownership
registration both succeed. Any missing, unreadable, oversized, malformed, or containment-rejected
loose file takes the same original path. Do not leave partial state behind.

1. Close the handle and release temporary buffers and partial native objects before fallback.
2. Forward the original key and context, not the canonical matching copy.
3. Preserve the original error/result convention; do not turn a rejection into an apparent success.
4. Use an original-call boundary that cannot re-enter the override by accident.
5. Record the classification separately, with bounded diagnostics that do not expose raw ambient paths.

Never pass a malformed loose resource to a caller and expect `Unload` to repair the situation.

### 5. Bind load and unload to the same owner

- Scope records to a live manager instance or a generation-qualified manager identity.
- Record origin, owner, live identity, resource kind, reference semantics, and release routine.
- Reject ambiguous registrations before exposing objects; finalize or roll back publication atomically.
- Pin or transition records before release so that racing unload cannot free twice.
- Do not hold a bookkeeping lock across unknown original-loader callbacks or native destructors.
- Delegate an owned archive object only as its original contract requires; a loose object is released by its matching owner.
- Distinguish a truly archive-owned resource from a stale or already-released loose resource if duplicate unload is in scope.
- Clear or drain lifecycle records on manager destruction per the proven contract.

Delete or replace an eligible loose file after `Load`, then call `Unload` on the previously
loaded object. The stored origin and release behavior must not change when the name disappears.

### 6. Collect comparison evidence

Exercise the matched key with valid bytes, the same key with missing or malformed bytes,
and a generous set of keys that must never reach the loose probe. Observe actual route and
resource counts. Compare fallback against the original on an unchanged fixture.

Then exercise the same key across managers, concurrent requests, manager reset, and unload
races as supported. Keep untested concurrency surfaces explicitly unverified.

## Verification & Acceptance Gate

- [ ] Canonical equivalence and exact length matching are demonstrated at buffer boundaries.
- [ ] Ineligible names cannot reach loose I/O; anchored containment is checked on the selected file.
- [ ] Every negative case in the matrix has the expected route and observable side effects.
- [ ] Archive result/error semantics match under loose rejection and ordinary archive absence.
- [ ] Verified loose objects release exactly once by the same lifetime owner, even after deletion.
- [ ] Partial construction and failed registration leave no outstanding allocations or records.
- [ ] Per-manager and concurrency evidence is present, or the affected surface remains blocked.

Report policy revision, tested keys, observed route, allocator/refcount deltas, and gaps.
A single successful override does not prove safe fallback, ownership, or containment.

## Bundled Resources

- [Scheme B allowlist and negative-case matrix](references/scheme-b-allowlist-matrix.md)
- [Loose-file verification matrix template](templates/loose-file-verification-matrix.md)
