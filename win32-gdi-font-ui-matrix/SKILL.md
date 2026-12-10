---
name: win32-gdi-font-ui-matrix
description: "Audit Win32 GDI and D3DX font scaling and fixed-pixel UI clipping without an interactive app: compare LOGFONTA/W, DrawTextA/W vs DT_NOCLIP, and DPI/resolution/CJK matrices with PNG contact sheets. 无界面复核字体参数、多字节文字、分辨率与 DPI、固定框裁剪和透明度损失。"
---

# Win32 GDI Font / UI Matrix

## 1. Purpose & when to trigger

Use this skill for Win32 font growth, text clipping, narrow fixed-pixel controls,
non-Latin localization regressions, or a review of a native `LOGFONT` adjustment.
It separates the requested font, resolved font, rasterized ink, and host UI geometry.

- Trigger on `DrawTextA/W`, `DT_NOCLIP`, GDI, D3DX font metrics, ACP, or DPI matrices.
- Use the helper for offscreen GDI evidence; use an already authorized native harness for D3DX.
- Use a separate approved visual test for actual runtime placement, clipping, and compositing.
- Do not use an offscreen pass as a substitute for integrated or GPU evidence.

## 2. Non-negotiable rules / invariants

- No GUI application launch is needed for the offscreen matrix.
- Preserve the full `LOGFONTA` or `LOGFONTW` structure except for explicitly authorized fields.
- Never borrow face-name bytes, `lfQuality`, `lfPitchAndFamily`, or other field bits for unrelated flags.
- Preserve signed height semantics, width behavior, charset, precision, font weight, and fallback policy.
- Form A counts encoded bytes; form W counts UTF-16 code units, not Python characters.
- Do not silently replace unencodable glyphs or equate host font substitution with the requested face.
- Compare normal flags and `DT_NOCLIP` on the same padded canvas, at the same placement.
- `DT_NOCLIP` is a diagnostic, not permission to ship text that escapes its control.
- Extents, GDI proxy ink, and verified D3DX alpha are different evidence classes.
- Keep input artifacts read-only and place report outputs in a new evidence directory.

## 3. Workflow

### Step 1 — Pin renderer, inputs and constraints

1. Identify GDI A/W, D3DX font, or another renderer; identify the exact draw API and caller flags.
2. Record original and proposed field bytes, process ACP, font versions if available, and intended scale.
3. Record whether design rectangles use physical pixels, DPI-scaled coordinates, or app layout coordinates.
4. Mark which requests are fixed-height and which scale; avoid applying OS and app scales twice.
5. Separate text source, rendering configuration, and geometry modifications so failures can be attributed.
6. Establish per-control acceptance tolerances and expected behavior for wrapping, truncation, or ellipsis.

### Step 2 — Build a representative matrix

1. Use shortest and longest labels, CJK or other multi-byte samples, digits, punctuation, and mixed text.
2. Include spaces, prefix markers, line breaks, and multiline behavior when used by the real draw path.
3. Cover at least the lowest supported surface, default surface, target surface, and one larger profile.
4. Cross supported DPI values with both fixed and auto-sized controls, avoiding redundant combinations.
5. Include minimum-fit, just-below-fit, padded, vertically tight, and centered/right-edge rectangles.
6. Record explicit absolute box coordinates for each profile; split specs when layouts use different boxes.
7. Treat font substitution and host ACP incompatibility as coverage issues to resolve explicitly.

### Step 3 — Acquire normal and unclipped evidence

1. Use a memory DC and top-down 32-bit DIB for GDI; no window handle is needed.
2. Check complete `GetObject` readback for the intended request and record the separately resolved face.
3. Render white on black, flush, and inspect both identical box/flag renders with only clipping varied.
4. Check that the diagnostic draw did not touch the outer canvas. Increase padding or mark inconclusive.
5. Record requested height, resolved face, extent, relative ink bounds, and per-pixel lost/gained mass.
6. Keep pixels untranslated between the pair. A crop of each box independently can conceal movement.
7. Use PNG contact sheets as a review aid; use the raw-resolved JSON metrics for thresholds.

```sh
python scripts/gdi_font_measure.py matrix.json --output metrics.json --contact-sheet contact.png
```

The tool uses `DrawTextW` by default. To replay `DrawTextA`, select `api: A`
and declare the host `code_page`; it refuses a mismatch or encoding round-trip failure.
The GDI measure reads green-channel intensity as coverage; the DIB's fourth byte is not valid alpha.

### Step 4 — Compare and classify

1. Compare old and new rows using exact font/label/layout/profile identifiers.
2. Compare intended font size or advance scaling separately from the mass lost at the clipping boundary.
3. Treat a simultaneous gain and loss as possible placement/layout change, not simple removed ink.
4. Inspect controls with ellipsis or wrapping; adjusting the requested rectangle can change layout itself.
5. Inspect cases with zero reference pixels, exhausted padding, or a fallback face before drawing conclusions.
6. Confirm loss is evaluated per row and not hidden by matrix-wide averages.
7. Compare screenshots only when scales, device state, viewport, and reference treatment are equivalent.

### Step 5 — Verify D3DX and choose a correction

1. If D3DX is the actual renderer, replay the same requests using a separately authorized offscreen harness.
2. Keep clear color, blend state, sprite transform, target format, and sampling equal between paired draws.
3. Measure alpha only if target format and blend-state evidence establish what those values mean.
4. Prefer a scoped box/layout adjustment, supported shorter strings, or an explicit local size policy.
5. Keep reference flags diagnostic only. Do not loosen global clipping to hide a localized failure.
6. Re-run the affected matrix and adjacent unaffected profiles after each correction.
7. State which renderer/path was actually exercised and what the matrix cannot establish.

### Step 6 ? Prepare a reproducible receipt

1. Pin the JSON matrix, the input field bytes, and the helper version by digest or revision.
2. Record host locale, ACP, selected fonts, and whether device DPI was modeled or observed.
3. Report worst cases by label and box, including a comfortably fitting baseline comparator.
4. Distinguish measured excessive clipping, inconclusive coverage, and an unavailable renderer.
5. Attach unclipped comparisons beside clipped samples, using the same crop and scale for each pair.
6. State what still needs native renderer or live placement evidence before an integrated verdict.

## 4. Verification & acceptance gate

- [ ] Complete original/candidate `LOGFONT` field comparison or explicit limitation is recorded.
- [ ] Font face/fallback and process ACP are observed and meet the selected evidence scope.
- [ ] Baseline and candidate use matched text and rectangles across resolution, DPI, and layout modes.
- [ ] Normal and diagnostic share origin, canvas, font, box, and text flags except `DT_NOCLIP`.
- [ ] Inconclusive/zero diagnostic coverage is not counted as no clipping.
- [ ] Per-control thresholds and exceptions were declared, not selected after seeing results.
- [ ] Unchanged neighboring controls, other locales, and repeated requests have appropriate coverage.
- [ ] Contact sheet panels and metrics rows can be traced to exact inputs.
- [ ] Live runtime, real GPU, and compositing claims are withheld unless separately measured.

The helper's `PASS` means the rows were measured, not that their clipping ratios meet policy.
A Windows system with substituted fonts can produce valid measurements for the wrong face.
Static rectangle calculations are geometry evidence, not proof of actual text placement.
For runtime sign-off combine scoped matrix evidence with authoritative renderer witnesses.

## 5. Bundled resources

- [GDI font measurement CLI](scripts/gdi_font_measure.py) — stdlib ctypes worker, JSON and optional PNG.
- [Font and UI matrix checklist](references/font-ui-matrix-checklist.md) — input schema, field cautions, and coverage boundaries.
