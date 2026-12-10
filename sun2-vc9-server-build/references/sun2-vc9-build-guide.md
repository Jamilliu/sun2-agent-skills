# SUN2 VC9 build guide

## Historical profile and provenance

The historical Wave 4 server builder `build-exe-effect/build_wave4_server_r2.py` set VC9 RTM x86, `SelfHosted1601|Win32`, EG4 content epoch 1 and Batch 1; the scoped server products were `AgentServer_d.exe` and `GameDBProxy_d.exe`. Its `VCBuild.exe /rebuild /useenv /nocolor /logcommands` invocation set `VCLinkerTool.LinkIncremental=1` (`/INCREMENTAL:NO`) on copied projects and built dependent libraries first. This is a reusable pattern, not a command to rerun that historical script against its existing output root. For a wider approved build, verify the role mapping independently; the Wave 2 record notes a shared GameServer image delivered under FieldServer and BattleServer names, which is not a rule for all profiles.

In a clean, approved `cmd.exe` x86 build worker, initialize the installed legacy toolset with `call "<VC9_VC_DIR>\bin\vcvars32.bat"` (or the corresponding pinned installation initializer). Keep VCBuild in that same process environment: running the batch file in a child shell and going back to an uninitialized parent does not preserve its settings.

In an approved VS 2008 x86 command shell, confirm tool resolution with `where cl`, `where link`, `where VCBuild`, then verify the tool banners. A typical offline invocation from an isolated shadow project directory is `VCBuild.exe /rebuild /useenv /nocolor /logcommands "<SHADOW_VCPROJ>" "SelfHosted1601|Win32"`. With an extracted toolset, resolve the binary explicitly; historical tools were under a `Vc7` directory despite being VC9. Verify the version, not the directory spelling. Preserve a generated project diff showing effective compiler options, include/library search order, outputs, `/MAP` and non-incremental linking. Different project settings may generate different executable names or omit a symbol that exists in another branch.

The Wave 4 Track B audit found `_KOREA` and `NATION_BUILD_VERSION=16001` in its SelfHosted1601 profile. The guide/option features were enabled there; `_NA_004517_20120312_GAME_OPTION_TRANSACTION` was not enabled by the `_KOREA` branch. Do not globally toggle that transaction macro merely to change a single option subtype. Existing linked `UPDATE_ACK` logic alone did not prevent the legacy immediate response. Inspect actual configuration, the exact switch path, and error behavior.

## Observed GameOption framing and proof limits

| Shape | Historical meaning | Gate |
| --- | --- | --- |
| Old LOAD (6 B) | Existing clear CG frame; old handlers did not consume an optional suffix on the observed baseline. | Keep exact legacy semantics and replay actual baseline executable. |
| Candidate correlated LOAD (14 B) | Extends the old frame with an 8 B correlation trailer; candidate replies extend the legacy form by 12 B. | Establish supported connection and independently verify length, sequence, message kind and generation. |
| Correlation magic | `0x5734434F` as a little-endian integer emits `4F 43 34 57`; do not read the mnemonic as byte order. | Verify actual replay bytes and reject malformed/inconsistent trailers. |
| Naked `B5:F2` | Historical old-server acceptance/attempted forwarding when an eligible legacy request is pending. | Never label it committed SQL. |
| Commit-aware `B5:F2` | The proposed paired path responds only after matchable AD success, successful DB terminal status and commit, and updates Agent cache accordingly. | Assert no `F2` on failure and separately produce isolated DB committed readback before claiming storage. |
| Failure `98` | Tested NAK in the candidate failure/transaction paths. | Preserve dirty/previous committed state and test only bounded, contract-safe recovery. |

`AD_ETC_GAMEOPTION_*` is a private Agent/DatabaseProxy boundary in the inspected source. A private struct change requires a matched pair; do not infer that hot mixing works. Check current agent route ownership, authorized user/character, DBUnit generation and identity used to correlate the terminating reply. DBUser's current Field pointer is not the Agent authorization key. Do not use the client runtime object key as a DB `CharGuid`; historical compiled/retail replay showed cached role data might contain a zero or stale value.

## Failure matrix for a commit-aware change

| Condition | Expected invariant |
| --- | --- |
| Request absent or rejected before send | No fabricated success; keep retryable state within approved policy. |
| DB user missing, ownership check fails, AD send rejected | No cache advancement or success ACK. |
| Nonzero stored procedure result, malformed results, late ODBC failure, or commit rejected | No promotion and no success ACK; distinguish rollback proven from rollback unknown. |
| Wrong sequence, wrong reply kind, wrong route/role/DBUnit generation | Not credited to the pending request. |
| Legitimate matched post-commit ACK | Candidate advances the exact version once; changes accumulated meanwhile remain pending. |
| First capability request silent | Do not reuse a legacy anonymous in-flight slot on the same connection simply because the client timed out. |
| AD accepts but same live connection never returns terminal status | Keep ownership/write barrier safe. Surface unresolved commit state; recovery requires authoritative result reconciliation, not guessing. |

Historical local sources: Wave 4 `audit/TRACK-B-GUIDE-SERVER-DB.md`, `build-exe-effect/WAVE4-R2-BUILD-REPORT.md` and `build-exe-effect/WAVE4-R2-GUIDE-NOTES.md`; Wave 2 `SERVER-WAVE2-FIXES.md`. The Wave 4 R2 record shows 36 compiled x86 handler cases, controlled ODBC substitution and a client/server byte relay via local fixture pipes (no socket). It explicitly lacks real SQL persistence proof, independent first-packet role identity, reliable first-time silent capability determination, and a terminal-loss recovery guarantee. It is a **historical BLOCK**, not a current authorization or a product release.

## Stage receipt fields

Include source/baseline hashes, tool versions, complete effective configuration, independent compile/log digests, exact candidate and rollback manifests, checked MAP symbols with source Evidence identifiers, wire compatibility rows and any unresolved release claims. Keep private paths, logs with identity fields, and debug files outside publish payloads.
