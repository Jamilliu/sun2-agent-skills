# Scheme B Allowlist and Negative-Case Matrix

Use disposable fixtures. The example eligible key is `ui\labels.txt`; the configured loose
location is an operator-selected path under the pinned loose root. All example paths are synthetic.
`Archive` means forward the **original** request as-is, subject to the original routine's ABI contract.
`Loose probe` includes any filesystem access for override resolution, not only completed reads.

| Case | Fixture or input | Loose probe | Required result |
| --- | --- | --- | --- |
| Exact key | `ui\labels.txt` with a valid bounded NUL | Yes | Loose object fully validated and registered |
| Canonical alias | `UI/LaBeLs.TxT` | Yes | Same mapping and limits |
| Trailing buffer data | NUL after full key and nonzero bytes after NUL | Yes | Valid C key only when the defined ABI treats first NUL as terminator |
| Missing NUL | Key fills readable extent | No | No overread; original behavior under its own preconditions |
| Boundary NUL | NUL exactly at last permitted byte, then one byte beyond | First only, if otherwise eligible | No off-by-one or speculative read |
| Prefix | `ui\labels` | No | Archive |
| Suffix | `ui\labels.txt.bak` | No | Archive |
| Superstring | `subdir\ui\labels.txt` | No | Archive |
| Traversal | `ui\..\ui\labels.txt` | No | Archive |
| Ambiguous component | `.`, empty component, trailing dot or space | No | Archive |
| Absolute/namespace | Rooted, drive-relative, drive-rooted, UNC, extended or device path | No | Archive |
| Device/stream | Reserved device component or colon/stream syntax | No | Archive |
| Alias not in contract | Percent encodings, non-ASCII, alternate short names | No | Archive |
| Duplicate configuration | Two rules normalize to the same key | No | Reject override configuration |
| Missing loose | Eligible path absent | Attempt | Archive, no ownership record |
| Access denied or busy | Open denied or sharing conflict | Attempt | Archive, no ownership record |
| Wrong type | Directory or other non-regular object | Attempt | Archive, no object published |
| Containment fault | Reparse point or final path outside pinned root | Attempt, no external content read | Archive, no object published |
| Corrupt parse | Wrong magic, invalid length, short read, truncation | Attempt | Archive, temporary buffers released |
| Excess size | Below/at/above configured limit | Attempt | Limit enforced before unbounded allocation |
| Allocation failure | Fail each construction milestone | Attempt | Archive, cleanup balances every acquisition |
| Registration failure | Duplicate or unavailable owner record | Attempt | Archive, loose object destroyed before fallback |
| Original missing | Both loose and archived candidates missing | Attempt | Original failure shape and status |
| Delete before unload | Remove selected file after load | None on unload | Stored loose owner frees exactly once |
| Replace before unload | Write new fixture after load | None on unload | Existing object is not reclassified |
| Manager independence | Two live managers, same requested key | As applicable | Records isolated; one shutdown does not free the other |
| Re-entry and race | Interleave load/unload/shutdown via controlled barriers | As applicable | No deadlock, leak, invalid delegate, or double free |

## Component and lifetime boundaries

Treat normalization as a comparison operation, not a path resolution operation. Eligibility
does not itself authorize a late-bound filesystem path. Associate each approved key with
trusted relative components and revalidate any dynamic configuration before use.

Distinguish an invalid caller pointer from an ordinary nonmatching key. A wrapper may only
probe memory inside its proven ABI contract; do not repair an invalid pointer by feeding it
through an unsafe original call. The unavailable-body path should preserve the documented
caller behavior, without claiming unsafe caller input can always be recovered.

Suggested ownership trace fields: monotonic event number, manager generation, opaque resource
identity, origin, previous/new state, release routine class, observed refcount delta, fallback
classification. Do not record raw pointer values in portable evidence unless essential to the
review. Sample counts at steady state and after full shutdown.
