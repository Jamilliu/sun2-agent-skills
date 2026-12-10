# Win32 font and UI matrix checklist

## Minimal measurement spec

```json
{
  "api": "W",
  "flags": ["singleline", "noprefix"],
  "fonts": [{"id": "body", "face": "Arial", "height": -16}],
  "resolutions": [
    {"id": "low", "width": 800, "height": 600, "dpi": 96},
    {"id": "high", "width": 1920, "height": 1080, "dpi": 144}
  ],
  "strings": [{"id": "label", "text": "Example 123"}],
  "boxes": [{"id": "label-box", "left": 8, "top": 12, "right": 64, "bottom": 36}]
}
```

- Input is strict UTF-8 JSON; unknown fields, duplicate keys and duplicate IDs fail closed.
- Cases are the Cartesian product, ordered by resolution, font, string, then box; at most 512 cases.
- Coordinates are exclusive-bottom/right physical pixels. The offscreen probe translates them to a padded canvas; it does not recreate a desktop or resize the boxes.
- Font height and optional width are 96-DPI logical requests, scaled by the declared DPI using integer nearest rounding; set `scale_with_dpi: false` for unscaled requests.
- Other fields: `weight`, `italic`, `underline`, `strikeout`, `charset`, `out_precision`, `clip_precision`, `quality`, `pitch_and_family`. Escapement and orientation must be zero for this tool's canvas model.
- The tool uses `CreateFontIndirectW` even for `DrawTextA`; evidence of an actual `LOGFONTA` field layout or font creation path requires separate capture.
- In `A` mode set numeric `code_page` to the process ACP, and use explicitly representable strings. For W mode omit `code_page`. Actual requested vs selected font is reported for both.
- Accepted flag names: `center`, `right`, `vcenter`, `bottom`, `wordbreak`, `singleline`, `expandtabs`, `externalleading`, `noprefix`, `endellipsis`, `wordellipsis`, `pathellipsis`, `rtlreading`.
- For incompatible flags or a failed metrics call, correct the inputs or record the unverified case. Do not substitute a different flag set without reporting it.

## Metrics and report limits

| Item | Interpretation |
|---|---|
| `extent_px` | `GetTextExtentPoint32A/W` result; not a draw bound |
| `ink_bbox_relative_px` | Measured nonzero coverage bounds relative to box origin; null for no ink |
| `proxy_mass` | Sum of green intensity for a white-on-black GDI draw; not transparency |
| `lost_proxy_mass` | Sum of positive pixelwise differences diagnostic minus clipped |
| `gained_proxy_mass` | Sum of positive pixelwise differences clipped minus diagnostic |
| `lost_fraction_of_diagnostic` | Lost / diagnostic mass; null if diagnostic has no ink or touches canvas edge |
| `coverage` | `measured` or `inconclusive`; not a policy verdict |

`--output` writes a new JSON file instead of stdout. `--contact-sheet` creates a new grayscale PNG, capped at 64 cases, with normal draw on the left and diagnostic on the right in JSON row order. `contact_sheet_row_index` and `contact_sheet_downsample_step` describe the visualization; step 1 means no downsampling. Inspect the original metrics for acceptance. The tool does not infer actual glyph fallback per character from the selected face name.

Exit `0` means measured coverage for all rows; `1` means at least one inconclusive row; `2` means invalid inputs, unsupported host, or a measurement/I/O failure. Do not equate measured coverage with a passing clipping threshold.

## Review worksheet

- Compare raw `LOGFONT` snapshots before any measurement; note every deliberately changed byte span.
- Record the source of every rectangle: observed draw call, static layout file, modeled geometry, or approximation.
- Isolate scale policy from typography variables: do not change font family, weight, quality, or charset in a height-only test.
- Add negative controls: too-short width, minimum height, a comfortably fitting box, and a no-change font.
- Record locale, installed font identity, process ACP, renderer, and effective coordinate transform.
- If actual draw flags include `DT_NOCLIP`, use a safe same-state comparison to isolate overflow into neighboring content.
- For D3DX readbacks, verify target alpha initialization and blending on a calibration patch before interpreting a difference as clipping.
- Capture independent evidence for build, native runtime hooks, offscreen replay, and final runtime UI; do not combine those scopes into one assertion.
