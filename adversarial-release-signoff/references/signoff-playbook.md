# Independent sign-off playbook

## Stage manifest input contract

Run `python scripts/audit_stage_manifest.py <STAGE_DIR> --json` from this skill's directory.
Use `--manifest <FILE>` for a separately pinned manifest; a relative override is relative to the working directory.
The default is `<STAGE_DIR>/stage-manifest.json`. Wrapper `files` metadata outside the collection is not validated.

List form:

```json
{
  "files": [
    {"path": "app/fixture.bin", "size": 3, "sha256": "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"}
  ]
}
```

Path-keyed form:

```json
{
  "files": {
    "app/fixture.bin": {"size": 3, "sha256": "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"}
  }
}
```

The list or path-keyed object can also be used unwrapped. The example payload is three ASCII bytes `abc` (no newline).
Optional `payloadPath` overrides physical location; the logical path and filesystem path are separately validated.
The tool walks only regular files and directories. It excludes the selected manifest itself only when it is in the stage.
There is no exception for unrelated receipts or debug outputs. Store those elsewhere or declare them as deliberate payloads.

- Size is a nonnegative integer; digests are 64 hex digits; paths are normalized to `/`.
- Duplicate JSON keys, case aliases, unsafe names, links/reparse points, and path traversal fail closed.
- `0`: inventory and hashes match. `1`: observed mismatch or unsafe node. `2`: invalid/unreadable input or manifest.
- JSON includes status, manifest digest, expected/present/matched counts and stable path-ordered issues when inventory is available.
- The tool does not validate signatures, policy metadata, install behavior, ACLs, alternate streams, or empty directory declarations.
- Run on a trusted quiescent local snapshot. Repeated inventories and before/after checks detect ordinary races but are not an atomic snapshot or protection against a privileged concurrent writer.

## Evidence labels

| Label | Meaning | Appropriate claim |
|---|---|---|
| Observed | Directly acquired by this review from the identified stage or authorized test | Byte identity; exact outcome in this fixture |
| Corroborated | Independently reproduced or linked to pinned evidence | Same limited property in both sources |
| Inferred | Reasoning from code, metadata or a model | Likely path; no claim it ran |
| Not applicable | The precondition is absent and evidence establishes why | No corresponding path for this scope |
| Not verified | Required source, authority, or environment unavailable | Open coverage; never a pass |

## Probe examples

| Concern | Benign probe or inspection | Witness to retain |
|---|---|---|
| Byte seal | Change one byte in a copy; add an extra file; remove a listed file | Separate hash, unexpected and missing cases block |
| Bounds | Exact-fit, empty, and one-past limit | Result and unchanged output on rejected input |
| ABI | Read instructions around a changed call/return | Argument setup, cleanup, preserved registers |
| Fallback | Remove a fixture resource, or use a malformed fixture | Baseline behavior restored, partial state absent |
| Concurrency | Authorized isolated second invocation at a lifecycle boundary | Ownership or idempotence invariant in trace |
| Disconnect | Inject loss before and after the commit point in a fixture | Exactly one authoritative commit, or clean no-op |
| Rollback | Use an isolated copy and known restore inputs | Forward/restored hashes and behavioral comparator |

Stop if you need a wider permission envelope or a live system to complete a check.
A checklist with assertions but no receipts is not independent evidence.
