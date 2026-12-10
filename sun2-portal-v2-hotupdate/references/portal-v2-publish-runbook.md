# Portal v2 full-file publish runbook

## Authority and identity boundaries

Local seal → independent review → expected request files → operator receipt →
effective public manifest → updater replay. Internal publishing and public
readback are different authorities. This repo neither contacts production nor
provides an automated publisher. In separately authorized operator tooling,
configure the endpoint as `<PORTAL_BASE_URL>` and load `<ADMIN_TOKEN>` from an
approved provider; never substitute live values into the skill or evidence log.

## Local stage schema

```json
{
  "schemaVersion": 1,
  "files": [{"path": "Data/Example.txt", "payloadPath": "Data/Example.txt", "size": 0, "sha256": "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"}],
  "fileDeltas": [],
  "wpkEntries": [],
  "referenceWpkEntries": []
}
```

- Place the exact `stage-manifest.json` in the stage root. Paths are case-exact
  slash-separated Windows-safe ASCII relative names; no links or junctions.
- `path` is the client target; `payloadPath` defaults to `path`. If supplied,
  `relativeUrl` must match `path` exactly. Neither field accepts arbitrary URLs.
- `referenceWpkEntries` is optional, read-only historical evidence. Its physical
  location must be `wpk-entries/<path>`, and it cannot declare `relativeUrl`.
  Verification includes its bytes but excludes it from `published_files`.
- In this lane all of `fileDeltas`, `wpkEntries` and `assets` must be absent or
  empty. The archive container never belongs in the stage.
- The verifier rejects extra files, ambiguous names, links, unapproved archive and
  debug formats, and common credential indicators. This is a heuristic secret
  screen, not a secret scanner for opaque, encrypted or arbitrarily encoded data.
- Verify an isolated/quiescent stage. Before/after identity and inventory checks
  detect common concurrent edits; they are not a transactional filesystem seal.
- Exit `0` means local invariants passed; `1` means rejected, unreadable or differs;
  `2` is usage error. No request construction or client replay is performed.

## Historical replay example (prelaunch Wave 3 R3)

Public `Files` held eleven full-file entries (including a carried 64 B marker).
There were no archive entries, deltas or extra assets. The v2 wire response did
not contain the admin `previousReleaseId` / `assets` fields; their evidence came
from controlled history and request/stage review. The actual historical updater
probe reused pinned launcher libraries (`TlsPolicy` and `PatchUpdater.ApplyAsync`)
without launching the interactive launcher.

| Replay | Payload GETs | Read bytes | Written files |
| --- | ---: | ---: | ---: |
| A: clean v0.2 → Wave 3, first | 10 | 13,327,271 | 10 |
| A: second | 0 | 0 | 0 |
| B: Wave 2 → Wave 3, first | 2 | 8,567,543 | 2 |
| B: second | 0 | 0 | 0 |

Do not reuse these numbers for a new candidate. Derive expectations from the
fresh and incremental snapshots and distinguish patch traffic from the manifest
GET. In the cited receipt, all eleven final hashes matched; WPK and marker
size/hash/mtime were unchanged; no `.part` remained. The expected v2 manifest
returned `200`; a request without the v2 header returned `426`
(`launcherUpgradeRequired`). That was a historical observation, not a live probe.

## Rollback and report checklist

- Pin receipt ID/previous ID, manifest SHA-256 and exact previous payload inventory.
- Rehearse that receding file versions are actually accepted by the updater.
- If the update adds paths, prove rollback cleanup behavior separately.
- Preserve public/privileged scope distinctions and avoid leaking request headers.
- On ambiguous publish: reconcile current state before attempting another action.
- Record all four replay rows including baseline, request counts, bytes, writes,
  final hash coverage and cleanup. Record counterexamples instead of suppressing them.
- Evidence sources: prelaunch `CLIENT-WAVE2-HOTUPDATE-RECEIPT.md`,
  `CLIENT-WAVE3-HOTUPDATE-RECEIPT.md`, and Wave 3 `stage-manifest.json`
  (schema and historical reference split). None were changed to create this skill.
