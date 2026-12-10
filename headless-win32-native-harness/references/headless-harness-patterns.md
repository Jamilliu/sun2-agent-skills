# Headless Win32 Harness Patterns

## Evidence lanes

| Lane | Can establish | Cannot establish |
| --- | --- | --- |
| Read-only PE inspection | Declared machine, exports, imports, placement | Initialization and runtime execution |
| ABI-matched isolated worker | Observed selected calls for pinned inputs | All callers, real services or normal entry path |
| Stubbed integration | Behavior under recorded dependency responses | Correct behavior under actual dependency semantics |
| D3D9 reference/offscreen | Pixels observed from the chosen device, inputs and readback | Actual hardware, composition, DPI, or interactive lifecycle |

The worker is a process isolation boundary for faults, not an automatic security sandbox.
Use operating-system controls separately to constrain what approved native code can reach.
Do not execute unknown/untrusted binaries in an ordinary worker to discover what they do.

## Native loading and call edges

Use an absolute, reviewed DLL path with `LoadLibraryExW` and explicit `LOAD_LIBRARY_SEARCH_*`
flags appropriate to the installed Windows version. For example, scope the load to a controlled
DLL directory and the system directory when that exactly matches the dependency plan. Treat an
unsupported safe search configuration as a blocked probe, not a reason to use ambient lookup.
`DLL_PROCESS_ATTACH` and imported dependencies can run before `GetProcAddress` is ever invoked.
A successful load therefore establishes more than passive mapping and less than a safe callable ABI.

A typical controller launches one bitness-matched worker per independent case. The worker checks
pointer width, resolves an approved symbol with explicit ctypes prototypes, validates input lengths
and structures before entering native code, and returns bounded JSON status with recorded environment
and versions. A timeout or access violation is a separate outcome from a clean function error.
No absolute native pointers, handles, or native-owned buffer lifetimes cross process boundaries.

For Microsoft x86 calling conventions, `ctypes.CFUNCTYPE` and `ctypes.WINFUNCTYPE` express `cdecl`
and `stdcall`, respectively. They are not automatic adapters for C++ member functions or compiler-
specific register conventions. Use a small compiled adapter matched to the actual compiler ABI;
keep it out of process when controlling from a differently sized interpreter. Test null/error returns,
structure packing and `sizeof`, callback lifetime, and who frees each returned object. Check exact
symbol ownership where a forwarder redirects resolution to another image.

## Dependency substitution

- Replace clock and RNG by predetermined, versioned responses when the function needs them.
- Model singleton lifecycle, initialization status and destruction order, not just a non-null pointer.
- Record what the substitute returns for normal, null, and failure cases; fail on unexpected calls.
- Prove the worker had no access to real network/service endpoints independently of the stub trace.
- For unreviewed service calls, missing dependency support, UI creation, or uncertain process teardown,
  stop and record which part of the intended behavior has no evidence.

## Offscreen rendering checklist

- Record D3D9 version, device type and capability flags, vertex/pixel path, and exact D3DX9 component observed.
- Maintain explicit device/resource creation, clear, render, readback, and release order.
- Match the source surface and readback destination formats and dimensions; account for pitch and alignment.
- Use a non-multisampled compatible surface for direct render-target readback, or explicitly account for resolution/conversion steps.
- Define how alpha is written, blended and read; premultiplication rules and color channels can affect interpretation.
- Save deterministic metrics and bounded representative data; record image transforms, comparison masks and tolerances.
- A reference device can be absent; do not install one or silently substitute hardware to obtain an apparent pass.
- If a minimal unshown window is required, use it only with explicit scope and initialization approval. Otherwise choose a static or nondevice probe.
