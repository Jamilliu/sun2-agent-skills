# Loose-File Override Verification

- Candidate artifact/revision and digest: `<value>`
- Baseline artifact/revision and digest: `<value>`
- Approved mapping revision / canonical keys: `<value>`
- Pinned fixture root and containment mechanism: `<value>`
- Loader/unloader contract, allocation owner, and lifetime key: `<value>`
- Harness environment and concurrency support: `<value>`

Use `PASS`, `FAIL`, or `NOT RUN`; link raw evidence by case ID.

| ID | Fixture / input | Expected route and disposal | Observed route and disposal | Counts / evidence | Status |
| --- | --- | --- | --- | --- | --- |
| P1 | Exact allowed key + valid payload | Loose, then same-manager release | | | |
| P2 | ASCII case and separator variation | Same rule and owner | | | |
| N1 | Missing NUL / over-bound input | No overread; no loose I/O | | | |
| N2 | Prefix/suffix/nonallowlisted key | Original receives untouched arguments | | | |
| N3 | Traversal, namespace, reparse cases | No loose content outside root; original fallback | | | |
| N4 | Missing/unreadable/wrong type | Original fallback; no published record | | | |
| N5 | Malformed/oversized/short read | Original fallback; all temporary state reclaimed | | | |
| N6 | Loose registration or allocation fails | Original fallback; balanced cleanup | | | |
| N7 | No archived entry after fallback | Native error contract unchanged | | | |
| L1 | File removed/replaced after load | No unload re-probe; release original loose object | | | |
| L2 | Two managers and shutdown | Owners isolated; resources drained without double free | | | |
| L3 | Duplicate, re-entry, concurrent cleanup | Contract holds under controlled interleaving | | | |

- Outstanding handles, allocations and owner records after shutdown: `<value>`
- Unverified behavior and production-impact boundaries: `<value>`
- Acceptance decision and blockers: `<value>`
