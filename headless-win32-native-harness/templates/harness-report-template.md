# Headless Native Harness Report

- Claim under test: `<value>`
- Artifact identity (version, SHA-256, PE machine): `<value>`
- Worker identity (version, architecture, pointer width, adapter digest): `<value>`
- Resolved modules and dependency search policy: `<value>`
- Loader initialization and I/O containment profile: `<value>`
- Symbol, verified prototype, calling convention and ownership: `<value>`
- Fixture identities and deterministic inputs: `<value>`
- Replaced dependencies, exact effects, and excluded behavior: `<value>`

Use `PASS`, `FAIL`, `BLOCKED`, or `NOT RUN`. A case with only partial observations is not a pass.

| Case | Evidence class | Expected outcome | Actual result or fault | Evidence ID | Status |
| --- | --- | --- | --- | --- | --- |
| Valid input | | | | | |
| Rejected input | | | | | |
| Dependency failure | | | | | |
| Repeat/reset | | | | | |
| Resource cleanup and worker exit | | | | | |

## Rendering (if exercised)

- API/runtime/device class and driver/reference version: `<value>`
- Target dimensions, format, pitch and alpha mode: `<value>`
- Fixture fonts, inputs, surface readback method and comparison tolerance: `<value>`
- Observed metrics, images and uncertainty: `<value>`

## Decision

- Exit, timeout, fault indicators, teardown and residual process check: `<value>`
- Unverified paths (real hardware, interactive UI, service, startup, omitted fixtures): `<value>`
- Acceptance restricted to the tested claim and evidence class: `<value>`
