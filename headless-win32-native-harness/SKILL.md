---
name: headless-win32-native-harness
description: "Verify authorized Win32 DLL/EXE components in isolated headless workers: PE machine discovery, LoadLibraryExW/GetProcAddress, x86 calling conventions, deterministic stubs, and D3D9/D3DX9 offscreen evidence. 当需要无交互窗口验证 Win32 原生 DLL/EXE、32 位调用约定、单例替身或离屏渲染时触发。"
---

# Headless Win32 Native Harness

## Purpose & When to Trigger

Use when an authorized native Win32 component needs repeatable runtime evidence
without running its normal interactive application. Typical targets are a narrow DLL export,
a source-built adapter around an EXE component, or a headless rendering path.

First ask what the test can prove. Static results may suffice for a file-format or ABI survey.
An export call, reference device, and real application session are different evidence classes.

## Non-Negotiable Rules / Invariants

- Do not run an unreviewed executable, interactive launcher, or normal application entry point.
- Treat DLL initialization and dependency loading as native code execution, not passive inspection.
- Load only reviewed local artifacts with a known dependency and initialization profile.
- Match worker bitness to the target; a 64-bit interpreter cannot load a 32-bit DLL.
- Never guess a signature from its export name; confirm the call ABI and result ownership.
- Use controlled fixtures, a denied-by-default external I/O profile, and an isolated child process.
- Use no real network or service connections to bootstrap test state.
- Bound elapsed time, output, memory, and cleanup; prove the worker exited.
- Label static, stubbed, offscreen, and real-runtime results separately.

## Workflow

### 1. Define the claim and choose a probe

1. Pin the artifact digest, PE machine, build identity, and exact module set under test.
2. Separate pure inspections (headers, exports, imports) from executable probes.
3. Specify the smallest input and observation that answer the question.
4. Select a positive case, a negative case, and observation criteria before running the harness.
5. Decide which initialization behaviors and dependencies are permitted in isolation.
6. If requirements include a production GPU, real display stack, or live service, mark that lane unverified here.

Prefer a purpose-built DLL or C ABI adapter. An EXE mapped for reading is never assumed
initialized or suitable for export calls; use a reviewed component build or stay static.

### 2. Create a bitness-matched worker

- Confirm the worker pointer width at startup and compare it with the recorded PE machine.
- For a 32-bit image on a 64-bit controller, start an explicit 32-bit interpreter or native worker.
- Avoid sharing native pointers over IPC; return bounded typed projections and artifact IDs only.
- Assign a unique local scratch directory with copied fixtures and a fixed working directory.
- Restrict inherited handles, environment, dependency resolution, and filesystem access.
- Block external network in the actual containment boundary, not solely in stubs.
- Set a timeout and distinguish target errors, worker crashes, missing dependencies, and cleanup failures.

If a loader initializer can create UI or perform disallowed I/O, do not execute the image.
A hidden window is not permission to exercise an otherwise interactive entry point.

### 3. Load and resolve carefully

1. Use a verified absolute path and a scoped dependency search policy with `LoadLibraryExW`.
2. Validate the dependency set; do not fall back to process PATH/current-directory DLL discovery.
3. Check the returned handle and capture the Win32 error separately from the method result.
4. Resolve a reviewed exact export name or known ordinal with `GetProcAddress`; verify the actual owner for forwarded exports.
5. Confirm the live module mapping corresponds to the approved image before use.
6. Manage module lifetime explicitly; no callback, object, or worker thread may outlive its code.

A data/resource mapping or `DONT_RESOLVE_DLL_REFERENCES` is not a valid execution context.
Do not call an address obtained from such a mapping. Stay static when initialization cannot be made safe.

### 4. Make ABI and dependency behavior explicit

- For `cdecl`, use the matching caller-cleanup binding and declare every argument/result width.
- For `stdcall`, use the matching binding and account for stack arguments and nonvolatile state.
- For x86 `thiscall`, prefer a reviewed typed native adapter that supplies the receiver as required by the compiler.
- Verify signedness, struct packing, out parameters, return encodings, and allocator boundaries.
- Give buffers and callbacks lifetime through all native observation and completion points.
- Set `argtypes` and `restype` on `ctypes` calls; defaults are not proof of type correctness.
- Treat faults as failed cases; capture output from the isolated worker and do not retry unknown signatures.

Initialize or stub singleton, clock, random, asset, and service dependencies explicitly.
Record each replaced behavior and test reset, repeated calls, failure paths, and callback re-entry
where the contract permits them. Unknown dependencies fail closed rather than punching a hole in containment.

### 5. Use offscreen rendering only where justified

- Choose the minimal exact D3D9/D3DX9 initialization and the intended device class.
- Distinguish `REF`, software/offscreen fallback, and actual hardware device evidence.
- Pin texture/render-target format, dimensions, alpha state, render path, and fonts where relevant.
- Initialize surfaces to a known state, execute the exact API path, and read back the supported resource.
- Compare dimensions, pitch-aware pixel regions, alpha bounds, and deterministic images or declared tolerance.
- Record whether driver, runtime, reference component, font, or readback prerequisites are missing.

Some D3D9 device initialization requires a window handle even when no window is shown.
If that is disallowed or unsupported, stop or choose a nondevice test; do not launch an app or claim a render.

### 6. Close down and record what ran

Release native resources in ownership order before unloading the image.
Collect only bounded evidence and validate expected worker exit and scratch cleanup.
Record every test lane that was skipped, blocked, or merely simulated.

Before the next case, restart any worker with unrecoverable module or singleton state.
Keep case manifests with the outputs so a clean run can be reconstructed later.
If results differ across repeated runs, report the observed drift and isolate its source;
do not collapse results into a majority pass or increase tolerance after seeing the output.

## Verification & Acceptance Gate

- [ ] The artifact, dependency digests, worker bitness, and exact callable interface are recorded.
- [ ] Initialization and containment are appropriate for executing the selected component.
- [ ] Positive, negative, fault/timeout, and cleanup behavior are distinguished.
- [ ] Stubbed behaviors are enumerated and do not silently satisfy external integration claims.
- [ ] Any rendering record states API/device, parameters, readback method, and observed metric.
- [ ] Native resources are released and worker exit is observed; failures are reported as failures.
- [ ] Runtime claims are no broader than the evidence class and version tested.

Report the worker path/version, observed or skipped cases, evidence class, and unresolved
integration, display, dependency, or real-runtime surfaces. Make missing mandatory evidence blocking.

## Bundled Resources

- [Headless harness patterns and ABI notes](references/headless-harness-patterns.md)
- [Harness report template](templates/harness-report-template.md)
