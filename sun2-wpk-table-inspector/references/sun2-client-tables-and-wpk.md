# SUN2 1601/E8.5 archive and table evidence

## Historical inputs, not universal release identifiers

| Artifact | Bytes | SHA-256 |
| --- | ---: | --- |
| Pinned `Data/Resource.wpk` | 5,303,039,375 | `b8fe1d34d8cc476e3b7eff692e073c7dfcdecec5da66a429357ee8ecda4a0c1c` |
| Official archived `Sun_Font.wft`, extracted via `CDiscAccess` | 701 | `a21f4e07f75fd030b851d20871de351eec83ee942d61141f3139cfb557f2343a` |
| Historical backup archive's `Sun_Font.wft` | 576 | `938dd9bf3dd2a557138984f91621f2938d7f4408b611e1926382c841a26d4bfd` |

The prelaunch Wave 3 readback retained the same 63,611-entry inventory. Wave 4
Phase 3 corrected the font fixture: the 576 B backup is not the official fallback.
The accepted loose M1 is also 701 B but different bytes; the R2 loader compared
against its embedded allowlisted bytes. Never derive identity from the length.

## Two effect consumers

- The pinned retail `StartScene` range `0x4B6E55–0x4B6ED2` walks four basenames
  from `0xB08378`; call at `0x4B6E92` reaches path building at `0x4B62AA`.
- The EXE's `CScriptRead::Create` path starts from `0x4B63CD → 0x9B554D`; the
  call at `0x9B5571` reaches the active-media reader at `0x9B4797`.
- Retail per-row registration uses the DLL's single-file `CEffectManager::Load`
  via `0x4B68BE → IAT 0xAFF104`; `0x4B68DC` classifies the result. This does not
  pass through the DLL's list/reload entry.
- The Wave 4 witness identifies the list entry at `Effect.dll` RVA `0xF7C8`.
  The R2 cold handoff is an optional separate DLL export. Do not substitute
  its tested single-file registration for the complete EXE path.
- The staged candidate had 1,862 rows versus 1,791 archived rows. A Phase 3
  alias failure returned success but loaded the 1,791-row fallback and none of
  the 71 additions. Record which slash/case spellings, archive-mode switch and
  quality groups exercised the intended reader. A retail spelling that works
  does not clear an explicit alias acceptance requirement.

These virtual addresses and RVAs are disassembly landmarks for the cited inputs;
check build identity, address space and original instructions before reusing them.
The R2 evidence combined native DLL execution and EXE emulation, not an actual
client launch; selected native functions crossing mocked boundaries do not upgrade
that evidence to whole-client behavior.

## Table correlation and format traps

| Input | Read-only check |
| --- | --- |
| Client `Data/Notice.txt` | Rule ID, condition, repeat semantics, notice type, related book ID; e.g. rule 212 and book 1015 are different namespaces |
| Server root `Notice.txt` | Broadcast input via World/Community paths; do not join by filename to the client rule table |
| `effectResource2.txt` | Ordinal, requested logical path, rows added/removed, exact IDs and `.ewz` paths; verify quality gating |
| `ItemInfo*.txt`, `SetItemOptionInfo.txt` | Pin the client/server schema and join only documented keys; don't infer behavior from a display name |
| `StringTable*.txt` | Validate CP936 byte lengths and key identity; text editor character counts do not give binary slot capacity |
| `Sun_Font.wft` | Binary member; verify slot/identity via bounded binary evidence, never decode as tab-delimited text |
| `.ewz` | Use a known parser to enumerate element/dependency fields; opaque or unhandled elements stay unknown |

The CLI skips blank lines and whole-line `#`/`//` comments, uses one numeric
column position (not numeric IDs), and reports a width mismatch rather than
padding. It does not understand custom quoting, table directives, space-delimited
exports or repeated-row schemas. A caller that needs these must select an explicit
schema-specific reader. Search and IDs are filters; diff considers entire tables.

## Local evidence trail

Source names for offline cross-checking: Wave 4 `audit/WAVE4-PHASE3-SIGNOFF.md`,
`audit/TRACK-A-SETS-AND-GUIDE-CLIENT.md`, `audit/TRACK-B-GUIDE-SERVER-DB.md`,
`build-font/WAVE4-R2-BUILD-FONT-REPORT.md`, and
`build-exe-effect/WAVE4-R2-EFFECT-EVIDENCE.md`; prelaunch `CLIENT-WAVE3-FIXES.md`.
Historical evidence is not evidence that today's installed package still matches.
