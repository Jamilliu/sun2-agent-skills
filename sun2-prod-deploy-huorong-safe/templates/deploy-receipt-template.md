# SUN2 deployment / read-only receipt

- **Operation:** `<PLAN_ONLY | READ_ONLY | APPLY | ROLLBACK>`
- **Disposition:** `<NOT RUN | OBSERVED | DEPLOYED | ROLLED BACK | BLOCK>`
- **Change / scope ID:** `<CHANGE_ID>`
- **Host alias / role:** `<PROD_HOST>` / `<ROLE_SCOPE>`
- **Operator / reviewer aliases:** `<OPERATOR_ROLE>` / `<REVIEWER_ROLE>`
- **Approval and UTC window:** `<AUTHORITY_REF>` / `<START_UTC>` – `<END_UTC>`
- **Manifest SHA-256 / independent sign-off:** `<MANIFEST_SHA256>` / `<SIGNOFF_REF>`
- **Unchanged scope / explicit exclusions:** `<SCOPE>`

Do not record credentials, host keys, host addresses, account/user identifiers, customer data, raw SQL or raw unredacted logs. Use aliases and safe evidence identifiers. A read-only receipt leaves all apply and rollback rows `not run`.

## Artifact binding

| Approved relative destination | Prior bytes / SHA-256 | Backup readback bytes / SHA-256 | Candidate / staged bytes / SHA-256 | Final or restored bytes / SHA-256 | Evidence |
| --- | --- | --- | --- | --- | --- |
| `<TARGET_PATH>` | `<PRIOR>` | `<BACKUP>` | `<CANDIDATE>` / `<STAGED>` | `<POSTIMAGE>` | `<EVIDENCE_REF>` |

## Preflight and timeline

| UTC | Gate | Result / redacted evidence |
| --- | --- | --- |
| `<UTC>` | Scope, existing task state, lock and backup verified | `<RESULT>` |
| `<UTC>` | Required aggregate player sample fresh and zero | `<RESULT>` |
| `<UTC>` | Approved staging bytes and security posture verified | `<RESULT>` |
| `<UTC>` | Approved processes stopped / old images unmapped | `<RESULT>` |
| `<UTC>` | Replacements / partial-change tracking | `<RESULT>` |
| `<UTC>` | Expected Agent owns TCP 55901 | `<RESULT>` |
| `<UTC>` | Field and Battle registered after Agent readiness | `<RESULT>` |
| `<UTC>` | External TCP 20002 confirmed after downstream readiness | `<RESULT>` |
| `<UTC>` | Postimage/restore readback; owned `.payload` paths absent | `<RESULT>` |

## Stability and exclusions

| Check | Preflight | Sample 1 UTC | Sample 2 UTC | Evidence / limits |
| --- | --- | --- | --- | --- |
| Expected task states and process identities | `<STATUS>` | `<STATUS>` | `<STATUS>` | `<REF>` |
| Listener + two-sided dependency ownership | `<STATUS>` | `<STATUS>` | `<STATUS>` | `<REF>` |
| Authorized public service health | `<STATUS>` | `<STATUS>` | `<STATUS>` | `<REF>` |
| Application/role/WER delta vs watermark | `<BASELINE_REF>` | `<STATUS>` | `<STATUS>` | `<REF>` |
| Security state, no new tasks/helpers, unrelated scope unchanged | `<STATUS>` | `<STATUS>` | `<STATUS>` | `<REF>` |

- **Player SQL mutation:** `<NONE | UNKNOWN; EXPLAIN>`
- **Unverified surfaces / not run:** `<SQL COMMIT, REAL LOGIN/GAMEPLAY, OTHER>`

## Recovery (if invoked)

- Trigger UTC / failed gate: `<TRIGGER>`
- Applied files at trigger / approved restoration scope: `<PATHS>`
- Backup bindings and restored readback: `<EVIDENCE_REF>`
- Restored task/dependency/public health evidence: `<EVIDENCE_REF>`
- Cleanup / remaining safe evidence: `<RESULT>`
- Recovery status / accepted owner handoff: `<RESULT>`
