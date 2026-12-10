# SUN2 1601/E8.5 IWZ and UI guide

## Scope and evidence lineage

These are historical retail/Wave 3/Wave 4 observations, synthesized from the local `design/CHARINFO2-MYSTIC-DESIGN.md`, `localization/HIGH-02-R2.md`, `audit/WAVE3-PHASE3C-SIGNOFF.md`, `audit/TRACK-A-SETS-AND-GUIDE-CLIENT.md`, `build-exe-effect/WAVE4-LOCALIZATION-NATIVE.md`, and `build-font/WAVE4-R2-BUILD-FONT-REPORT.md` records. They are build-specific, not guarantees about a differently hashed module. No referenced program or historical build script was run to author this guide.

## Dialog map

| Dialog | Retail file / observed size | Purpose | Regression boundary |
| --- | --- | --- | --- |
| `0421` | `40_2_Status_Window_01.iwz` / 4,626 B | Character Info 2 | Extension is 49 rows; fail back to original 30 controls / 10 rows. |
| `0434` | `43_4_Help.iwz` / 2,656 B | Automatic guide notice | Track notice opens separately from story opens; check natural fade and forced hide. |
| `0435` | `43_5_Tutorial.iwz` / 2,973 B | Story mini-window | For the tested notice 212, selecting view opens the story once; its 700 ms fade callback must not reopen or reset it. |
| `0436` | `43_6_Tutorial.iwz` / 3,705 B | Manual guide directory | The tree uses `TreeMenu_Library.txt`; retain manual story and ranking/awakening/evolution links. |
| `0437` | `43_7_Tutorial.iwz` / 584 B | Restore minimized mini-window | Reopens the existing `0435` state, not notice history; must not regenerate data or send a packet. |

Original guide members are under `Data/Interface/` inside the archive. `0434`/`0435` refer to `Dlg43_4.tga` / `Dlg43_5.tga` for fixed art; story art can be loaded from a `LibraryImage` subdirectory. Do not substitute a same-named asset from a different directory without proving resolution. The no-story notice 213 must not acquire a new manual guide entry as a side effect.

Character Info 2's reference layout is `536×443`, native tabs `C000/C003/C001/C002/C032`, two columns, 20 px row pitch and 16 full rows per page. At that pitch/viewport, `maxBegin=49−16=33`; for other viewports derive this bound from the actual drawable geometry, not the width or DPI label. In the strict profile, row #24 uses `173/6`, row #46 is NPC purchase expense, and no row #50 is appended. Retail `127/0` remains defined in the fallback and in calculations. The R3 phase 3 files show a native Win32/NTFS path and parser witness, not GUI acceptance.

## CP936 text and ownership

| Caption ID | IWZ / control | Observed CP936 bytes before → after (excludes NUL) |
| --- | --- | --- |
| `159572` | `95_1_Battle.iwz`, `S021` | `21 → 17` |
| `159612` | `95_2_Support.iwz`, `S006` | `18 → 12` |
| `159643` | `95_2_Support.iwz`, `S038` | `38 → 26` |

The historical Auto-Hunt IWZ records contain DWORD Caption IDs, not these literal strings. The retail static control initialization read `control+0x14` at the bound DLL address `0x10030109`, then found the existing pair in the ControlsDLL map and consumed the string at `pair+4`. The EXE `GetInterfaceString` wrapper reached the same map through a different call chain. Interposing on that wrapper alone would miss these static controls.

The historical exact load marker was mode `1`, `StringTable_InstantHelp.txt` and the bridge at `0x5DF31A` after original loading. This filename identifies a startup phase, not the source of the three captions. The captions were unique in the root Chinese `StringTable.txt`; a bounded scan found one static IWZ control reference each, not proof of absence of dynamic consumers. Preserve the original load invocation and register/stack contract. An apparent name match with changed bytes, a backup or an unverified mode is not a permit to edit.

Historical VC9 `std::string::assign` binding (retail ControlsDLL only, base `0x10000000`): address `0x10003DC4`, receiver in `ECX=pair+4`, stack parameters `source pointer`, `length excluding NUL`, callee `ret 8`. Pair length/capacity were at `+0x18/+0x1C`; `cap<16` used inline bytes, else the stored pointer referenced heap storage. These details are not a generic C++ ABI and must be re-derived and verified for each module. The production allowlist used observed heap no-growth cases; the isolated SSO probe was not permission to write to arbitrary inline values.

## Headless witness matrix

| Case | What to assert |
| --- | --- |
| Exact old bytes and approved build | Bounded native lookup and assign; NUL copied exactly; sentinel guards unchanged. |
| Unknown key, wrong mode, wrong filename, non-Chinese, wrong old bytes, or changed map/pair | No write; no insertion or layout fallback forced by the text bridge. |
| Embedded NUL, invalid CP936, overlong value or untrusted metadata | Reject before modifying; report encoding/length or guard failure. |
| Repeat on already normalized state | No second write; no new map node or allocation. |
| Auto-Hunt native parse/readback | Exercise both original IWZ parsers, original static-caption reads, and exact `18/13/27` B copies including NUL. |
| Control init failure | Fallback binds pinned 4,626 B retail `0421`; check unload, re-entry and backing object cleanup. |
| Guide lifecycle | Empty fixture yields two notices (212/213) but only one linked story; already-recorded fixture yields no auto notice. Test normal fade, force hide and manual paths separately. |
| `mi17` | Compare full locked M1 `LOGFONTA`, rectangles and normal vs diagnostic sprite alpha; include a known-loss positive control. |

Reported R2 font matrix: 8 configurations × 2 banks × 2 titles × 2 bases × initial/Reset = 128 normal/diagnostic pairs. For the tested `0434`/`0435` titles normal `0x05` was compared with diagnostic `0x105` (`DT_NOCLIP` bit added); recorded zero nonzero-alpha pixel loss, zero alpha-sum loss, zero missing glyphs, and a minimum +1 px bottom margin. This is native sprite evidence before GPU composition, not a guarantee about every string or resolution. Re-run on changed renderer/geometry instead of inheriting the numbers.
