---
name: sun2-iwz-ui-patching
description: "Inspect and patch SUN2 1601/E8.5 IWZ dialogs and existing CP936 StringTable values offline. Trigger for Character Info 2, dialogs 0434–0437, the mi17 M1 lock, Auto-Hunt clipping, or native layout/load/rollback evidence. 适用于 SUN2 `.iwz` 布局、现存文案原位缩短、字体裁切、界面回退与离线验收。"
---

# SUN2 IWZ UI patching

## 1. Purpose & When to Trigger

- Trace a visual defect to asset geometry, string lookup, font metrics, or the behavior that opens a dialog.
- Cover SUN2 1601/E8.5 builds only after checking artifact identity; nearby client revisions may look identical in a screenshot while using another layout or ABI.
- Use for Character Info 2 (`0421`), guide dialogs `0434`–`0437`, and Auto-Hunt caption overflow.
- Do not treat this as instructions to repack WPK, run the game, change server-side semantics, or publish a client update.

## 2. Non-Negotiable Rules / Invariants

- `Data/Resource.wpk` is immutable. Read a pinned member from it; write a candidate only under a new, isolated output root.
- Never modify existing Wave 3/4 builds, frozen stages, or active `test-env` files.
- Do not launch `Sungame.exe` or `newSun.Launcher.exe` to test a candidate. Keep review offline and use sanitized fixtures.
- Use an exact-path allowlist for loose `.iwz` candidates. Missing, malformed, or untrusted candidates should leave the original resource usable.
- For runtime text normalization, restrict writes to an allowlist of existing keys with exact old bytes and a verified native ownership boundary.
- Preserve map node count, existing pair identity, byte buffer pointer, capacity, and adjacent storage. Never use insert-on-miss APIs.
- Measure lengths in strict CP936 bytes excluding the final NUL; prove that storage and any downstream copy include room for one terminator.
- Treat source-language identification, executable/module identity, and a safe load phase as independent guards. Any failed guard results in no write.
- Keep `mi17` geometry/`LOGFONTA` at the locked M1 behavior in the approved matrix. A readability gain elsewhere is not permission to enlarge it.
- Keep layout edits independent from quest, network, character-data, or server transaction semantics.

## 3. Workflow

### Step 1 — Pin and trace the retail baseline

1. Record archive/member byte count and SHA-256, loaded module SHA-256, build profile, language and rendering settings.
2. Verify file number, internal dialog ID and control ID separately. Do not infer one from the other.
3. Dump the baseline controls read-only: geometry, control types, fonts and style, caption IDs, texture references and hierarchy/order.
4. Trace the actual consumer from startup or dialog open to control initialization and renderer. Distinguish dynamic labels from IWZ literals and integer caption IDs.
5. Record negative controls (another language, non-target dialogs, empty or default values) before any patch.
6. Keep hash/offset bindings in a reviewable receipt. An observed virtual address is evidence only for its exact module build and mapped base.

### Step 2 — Choose the lowest-impact edit

| Outcome needed | Candidate change | Do not conflate it with |
| --- | --- | --- |
| Existing caption is too long | Shorten verified CP936 bytes in the existing value | Editing IWZ geometry or installing a whole table |
| Control dimensions, count, alignment or asset references are wrong | Change the bounded IWZ record(s) in an isolated copy | Re-encoding all strings or regenerating unrelated records |
| Font scaling causes sprite clipping | Keep or restore the locked M1 behavior for `mi17` | Claiming alternate diagnostic flags are a production fix |
| Correct controls open at the wrong time | Locate state/dispatch behavior and test it separately | Fixing a window lifecycle with reflow or retitling |

- If text must grow, move or change meaning, do not force an in-place edit. Reconsider localization or a versioned layout change with independent acceptance.
- For a Caption ID used by multiple controls, review all known consumers and treat dynamic consumer coverage as unknown.
- If a lock or ABI guard cannot be tested, stop at read-only diagnosis rather than writing raw bytes into an inferred object.

### Step 3 — Normalize CP936 in-place when appropriate

1. Establish the load lifecycle and the owning thread/container. For the historical startup bridge, verify the approved call site, mode, exact filename and module build.
2. Build the allowlist as `(key, exact old CP936 bytes, new CP936 bytes)`; reject malformed encoding, embedded NUL or incompatible byte lengths.
3. Resolve each key by a bounded read-only native lookup. Capture the current object, storage kind, pointer, length, capacity and exact bytes including NUL.
4. Re-lookup and re-read immediately before assignment. If the container, pair, bytes or scope changed, skip; never recover by insertion or by probing untrusted pointers.
5. Call the observed native existing-value assignment only under its verified ABI and owner. Use a distinct source buffer and pre-prove the no-growth path.
6. Read back value and storage postconditions and preserve all non-target keys. Second application should be an exact zero-write no-op.
7. Report whether updates are independently gated or atomic as a group; do not claim a batch transaction unless implemented and tested.

### Step 4 — Edit `.iwz` only when the layout requires it

1. Export a digest-bound member to an isolated candidate tree without rebuilding the archive.
2. Keep an inventory of every changed block, declared record length and offset relocation. Preserve unknown fields and trailing bytes unless the format contract proves a change is needed.
3. Validate texture, font, caption and sibling-control dependencies against the pinned archive; verify names using the consumer's encoding and case rules.
4. Send the complete candidate through the original native parser in a headless witness. An approximate parser accepting a record is not sufficient.
5. For an extended dialog, prepare controls off the visible live state, test rollback at partial initialization boundaries, and re-enter via the original resource when construction fails.
6. Reopen and destroy twice. Verify no stale scroll/hover/capture state or leaked handles from the failed attempt.

### Step 5 — Apply dialog-specific gates

- `0421`: keep the five original tabs and strict 49 rows in the approved extension. At 16 rows visible `firstRow` is 0 through 33; the last page is rows 34 through 49.
- `0421`: preserve the retail fallback (30 controls / 10 rows). Omitting `127/0` from the extended display does not change its original calculation.
- `0434` is the notice; `0435` is the story mini-window. Validate their open counts separately and include fade completion and forced hide.
- `0436` is the manual guide directory; `0437` restores an existing minimized mini-window. Test them independently of automatic notices.
- Do not change `mi17` to make `0434`/`0435` look larger; test normal sprite flags and an unclipped diagnostic counterpart.
- Auto-Hunt labels in `95_1_Battle.iwz` / `95_2_Support.iwz` use the ControlsDLL StringTable map; a caption-only fix does not need an IWZ edit.
- Include an intentionally clipped or overflowing predecessor to demonstrate the measurement detects regressions.

### Step 5a — Exercise handling and display separately

| Sample | Static/native check | What it cannot establish |
| --- | --- | --- |
| No valid loose file | Original member hash, parse success and original counts | Whether a later GPU frame looks correct |
| Alternate layout loads | Exact control identities, parsed dimensions, bindings and dependency resolutions | Behavior of untested widgets |
| Second open after failed init | One live owner and no references to destroyed controls | Full-client stability over long sessions |
| Current Chinese text from the map | Native consumer sees bounded bytes and the expected NUL | The rendered string fits a translated control in all states |
| Normal versus diagnostic sprite | Missing-glyph count, bottom margin and pixel/alpha loss | The exact final composited UI output |

Run first-open and reopen cases for the same input, plus a changed module base where relocatable harness evidence is part of the design.
Keep screenshots and contact sheets labeled with their origin: static reconstruction, offscreen GDI, native pre-composition sprite, or authorized real runtime capture.
A positive clipping control must fail the same metric that the candidate passes, under the same font/matrix conditions.

### Step 5b — Record a package no-op check

- Rehash the source member or use independently available full-archive readback when archive immutability is part of the gate.
- Report untouched siblings and changed output files separately; a count alone cannot show that the right resource changed.
- Scope each claim to the subset actually executed. A staged hash check is not native fallback coverage.

### Step 6 — Record a candidate, not a publication

1. Produce canonical relative paths, sizes and SHA-256 for exactly the approved deliverables.
2. Rebuild into a second independent output root and compare deliverable bytes if a product rebuild is needed.
3. Bind every native witness to the tested candidate and modules, not to the build folder name.
4. Document the mocks: graphics/texture APIs, timing, loads or transport boundaries and any native code not exercised.
5. Request independent sign-off on the frozen manifest and evidence. Leave GUI/GPU, integration and production behavior explicitly unverified unless independently supplied by authorized evidence.

## 4. Verification & Acceptance Gate

- **Asset:** original archive unchanged; candidate parsed to completion; intended controls changed, unchanged fields byte- or structure-equivalent.
- **Fallback:** file missing, malformed layout, module mismatch, or mid-init failure produces the approved retail readback and cleanup.
- **Text:** existing key only, full CP936 old-value match, exact NUL and copy bounds, same map size/pointer/capacity, zero heap activity in the proven assignment branch, no write on re-entry or identity change.
- **UI behavior:** row boundaries, wheel/page/thumb, tabs and reopen preserved; notice/mini/manual lifecycle asserted separately.
- **Measurement:** fixed resolution/FixUI/bank/reset matrix; font identity, bounds, missing glyphs, and normal versus diagnostic alpha difference recorded. GDI layout is not a D3DX sprite or a real GPU frame.
- **Stage:** independently verified byte-identical outputs and exact manifest; no source archive, generated code dumps, or unapproved DLLs.
- **Stop:** any contradictory receipt, non-reproducible baseline, unexpected scope growth, or unknown owner/ABI makes the patch `BLOCK`.

## 5. Bundled Resources

- [IWZ and UI guide](references/sun2-iwz-and-ui-guide.md) — historical dialog identifiers, checked text consumers, ABI notes, and witness matrix.
