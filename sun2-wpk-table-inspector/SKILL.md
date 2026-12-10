---
name: sun2-wpk-table-inspector
description: "Inspect SUN2 1601/E8.5 WPK members and exported CP936/GBK tables read-only: Notice.txt, effectResource2.txt, ItemInfo*, SetItemOptionInfo.txt, StringTable*, Sun_Font.wft and .ewz dependencies. Use to compare archive vs loose data, resolve IDs, or trace StartScene vs Effect.dll. 用于只读核验包成员、国标码表、效果依赖及冷启动与运行期来源。"
---

# SUN2 WPK/table inspector

## 1. Purpose & when to trigger

Use when a published SUN2 client loads a different table than a staged build,
when a new ID is absent or resolved to the wrong asset, or when an audit needs
an offline archive-versus-loose control.

- `Notice.txt`: separate client guide conditions from the server's notice input.
- `effectResource2.txt`: prove whether the cold or reload path consumed the table.
- `ItemInfo*.txt` and `SetItemOptionInfo.txt`: follow item → set option → effect ID.
- `StringTable*.txt`: inspect exported rows; use the UI skill for runtime edits.
- `Sun_Font.wft`: check binary member identity, not merely filename or length.
- `.ewz`: distinguish archive presence, dependency closure and visible rendering.

The bundled CLI reads exported plain tables. It does not parse a WPK container,
validate game schema semantics, extract a native archive member or simulate loading.

## 2. Non-negotiable rules / invariants

- Never write to `Data/Resource.wpk`, replace members in place, or compact it.
- Do not edit active clients, test environments, stage trees or source exports.
- Any extraction outputs go to a new, disposable directory outside those trees.
- Do not launch the game or launcher. Do not contact production or read credentials.
- Pin exact input byte identities. A matching length or filename is insufficient.
- Use strict CP936 decoding for text known to be CP936; never replace bad bytes.
- Keep tabs, empty cells, leading zeroes and comments meaningful to the schema.
- Archive member names are logical paths, not authorization to write host paths.
- Preserve client/server namespace separation. A similarly named table is not a match.
- Addresses in the reference belong to historical pinned binaries, not patterns.
- Do not claim a headless parser or static readback proves live use or GPU output.

## 3. Workflow

### Step 1 — Freeze the question and baseline

1. Record target build family, binary hashes, loader path and the symptom.
2. Identify the exact loose root, archive file and member spelling requested.
3. Record expected source for stock, staged and fallback scenarios separately.
4. Compare the archive size and streaming SHA-256 to the input receipt.
5. If the working directory or selected archive cannot be proved, mark source unknown.

### Step 2 — Inspect the member offline

1. Use an already-verified read-only decoder or an isolated headless archive witness.
2. Start from an explicit archive and a bounded member list; avoid bulk extraction.
3. Compare original member name, size and bytes against the expected inventory.
4. If extracting, treat paths as untrusted and write only under the disposable root.
5. Record read method, member length, SHA-256, and whether data were decoded.
6. Preserve the distinction between original archive, backup and staged loose file.

For the pinned 1601/E8.5 `Data/Resource.wpk`, the archived `Sun_Font.wft` is
701 B; a historical backup archive yielded a different 576 B fallback. A staged
loose candidate can also be 701 B. Verify digest and source before asserting which
version was actually accepted.

### Step 3 — Inspect exported text tables

1. Verify delimiter and header conventions from real parser or export receipts.
2. Declare the one-based ID column and expected width whenever known.
3. Run structure validation before trusting any lookup or diff.
4. Use exact ID lookup for joins; use substring search only to find candidates.
5. Investigate duplicate or missing IDs and any width differences before comparing.
6. Treat schema-legal reserved rows or continuation rows separately; do not silently
   reinterpret anomalies as valid under the CLI's simple unique-ID model.

```powershell
python .\scripts\inspect_sun2_table.py <BASE_TABLE> --columns 5 --id 0042
python .\scripts\inspect_sun2_table.py <BASE_TABLE> --search "效果" --max-matches 20
python .\scripts\inspect_sun2_table.py <BASE_TABLE> --diff <CANDIDATE_TABLE> --header
```

Run from this skill's folder and replace angle-bracketed placeholders with quoted
local paths. A clean miss or a valid diff with changes still exits zero; inspect
`match_count` or `diff` when presence/equality is an acceptance requirement.

### Step 4 — Trace each consumer separately

1. Start from the retail cold `Sungame.exe` `StartScene` chain, not a reload test.
2. Resolve which effect table ordinal can run under each quality setting.
3. Follow table open and parse through the per-row DLL registration call.
4. Separately inspect `Effect.dll` list/reload entry and its unload ownership.
5. Exercise accepted loose bytes, missing file, malformed file, and stock fallback.
6. A success return without the new IDs is not proof the intended source was read.
7. For notices, record client rule ID and book/UI ID separately from server notices.

### Step 5 — Prove the dependency edge, not just its filename

1. Resolve the exact table row, effect identifier and `.ewz` logical path.
2. Resolve texture or dependent names from parsed elements; string scans are leads.
3. Check every dependency against the same pinned archive or approved loose inputs.
4. Verify each path's consumer, condition and fallback without changing the archive.
5. Report parser registration, engine consumption and rendering as separate findings.

### Step 6 — Hand off a reproducible read-only record

For each finding, provide build hash, reader mode, source path/member, encoding,
row ID/ordinal, actual bytes or digest, expected bytes or digest, and conclusion.
Keep extracted data, sensitive paths and arbitrary row content out of public notes.
Retain only the minimal evidence needed to reproduce the finding offline.

## 4. Verification & acceptance gate

| Gate | Required evidence |
| --- | --- |
| Archive immutable | Matching before/after size and SHA-256; no write action |
| Input provenance | Exact source class: stock member, backup, staged loose or server copy |
| Table structure | Strict decode, expected width, unambiguous ID or documented schema exception |
| Effective source | Cold/reload distinction plus source marker and expected observed IDs |
| Asset closure | Parsed dependency list and identity of resolved members |
| Evidence boundary | Separate applied/native/visual/live claims; list unknowns |

Block if a baseline is unpinned, an asserted fallback is the backup instead of
release data, or observed IDs contradict the claimed source. If evidence proves
only extraction or structure, say so and route behavioral verification separately.

## 5. Bundled resources

- [Table inspector CLI](scripts/inspect_sun2_table.py) — strict read-only CP936 lookup and diff.
- [Client tables and WPK notes](references/sun2-client-tables-and-wpk.md) — verified baseline identities, address provenance and traps.
