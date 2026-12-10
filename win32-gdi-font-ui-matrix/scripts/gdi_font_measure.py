#!/usr/bin/env python3
"""Measure Win32 DrawText clipping on offscreen DIBs; no window or app launch."""

from __future__ import annotations

import argparse
import ctypes as C
from ctypes import wintypes as W
import json
import os
from pathlib import Path
import struct
import sys
import zlib

MAX_SPEC = 1024 * 1024
MAX_CASES = 512
MAX_PIXELS = 4 * 1024 * 1024
FLAGS = {
    "center": 0x0001, "right": 0x0002, "vcenter": 0x0004, "bottom": 0x0008,
    "wordbreak": 0x0010, "singleline": 0x0020, "expandtabs": 0x0040,
    "externalleading": 0x0200, "noprefix": 0x0800, "endellipsis": 0x8000,
    "wordellipsis": 0x40000, "pathellipsis": 0x4000, "rtlreading": 0x20000,
}
BASE_FLAGS = ["singleline", "noprefix"]
DT_NOCLIP = 0x0100
DT_CALCRECT = 0x0400
LONG_FIELDS = ("height", "width", "escapement", "orientation", "weight")
BYTE_FIELDS = ("italic", "underline", "strikeout", "charset", "out_precision", "clip_precision", "quality", "pitch_and_family")
DEFAULTS = {"weight": 400, "charset": 1, "quality": 4}


class LogFont(C.Structure):
    _fields_ = [(name, W.LONG) for name in LONG_FIELDS] + [(name, W.BYTE) for name in BYTE_FIELDS] + [("face", C.c_wchar * 32)]


class BitmapInfo(C.Structure):
    _fields_ = [("size", W.DWORD), ("width", W.LONG), ("height", W.LONG),
                ("planes", W.WORD), ("bit_count", W.WORD), ("compression", W.DWORD),
                ("size_image", W.DWORD), ("xppm", W.LONG), ("yppm", W.LONG),
                ("clr_used", W.DWORD), ("clr_important", W.DWORD), ("color", W.DWORD)]


def integer(value, name, low, high):
    if type(value) is not int or not low <= value <= high:
        raise ValueError(f"{name} must be an integer in [{low}, {high}]")
    return value


def string(value, name, max_units):
    if not isinstance(value, str) or not value or "\0" in value:
        raise ValueError(f"{name} must be nonempty text without NUL")
    if len(value.encode("utf-16-le")) // 2 > max_units:
        raise ValueError(f"{name} exceeds {max_units} UTF-16 units")
    return value


def unique_json(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key: {key!r}")
        obj[key] = value
    return obj


def reject_constant(value):
    raise ValueError(f"non-JSON constant: {value}")


def keys(obj, allowed, required, label):
    if not isinstance(obj, dict) or obj.keys() - set(allowed) or set(required) - obj.keys():
        raise ValueError(f"{label}: expected required fields {tuple(required)}, allowed {tuple(allowed)}")


def rows(obj, label):
    values = obj[label]
    if not isinstance(values, list) or not 1 <= len(values) <= MAX_CASES:
        raise ValueError(f"{label} must be a nonempty array with at most {MAX_CASES} entries")
    return values


def check_ids(items, label):
    ids = [string(item.get("id"), f"{label}.id", 72) for item in items]
    if len(set(ids)) != len(ids):
        raise ValueError(f"duplicate {label}.id")


def load_spec(path):
    with path.open("rb") as file:
        raw = file.read(MAX_SPEC + 1)
    if len(raw) > MAX_SPEC:
        raise ValueError("spec exceeds 1 MiB")
    spec = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=unique_json, parse_constant=reject_constant)
    required = ("fonts", "resolutions", "strings", "boxes")
    keys(spec, (*required, "api", "code_page", "flags"), required, "spec")
    fonts, resolutions, strings, boxes = (rows(spec, label) for label in required)
    case_count = len(fonts) * len(resolutions) * len(strings) * len(boxes)
    if case_count > MAX_CASES:
        raise ValueError(f"matrix would generate {case_count} cases (maximum {MAX_CASES})")
    api = spec.get("api", "W")
    if api not in ("A", "W"):
        raise ValueError("api must be A or W")
    code_page = spec.get("code_page")
    if api == "A":
        integer(code_page, "code_page", 1, 65535)
    elif "code_page" in spec:
        raise ValueError("code_page only applies to api A")
    flags = spec.get("flags", BASE_FLAGS)
    if not isinstance(flags, list) or any(not isinstance(x, str) or x not in FLAGS for x in flags) or len(set(flags)) != len(flags):
        raise ValueError("flags must be a list of unique supported flag names")
    for incompatible in (("center", "right"), ("vcenter", "bottom"), ("singleline", "wordbreak"),
                         ("endellipsis", "wordellipsis", "pathellipsis")):
        if sum(x in flags for x in incompatible) > 1:
            raise ValueError(f"incompatible flags: {incompatible}")
    if any(x in flags for x in ("vcenter", "bottom")) and "singleline" not in flags:
        raise ValueError("vcenter and bottom require singleline")
    for font in fonts:
        keys(font, ("id", "face", "scale_with_dpi", *LONG_FIELDS, *BYTE_FIELDS), ("id", "face", "height"), "font")
        string(font["face"], "font.face", 31)
        integer(font["height"], "font.height", -512, 512)
        if font["height"] == 0:
            raise ValueError("font.height cannot be zero")
        integer(font.get("width", 0), "font.width", 0, 512)
        integer(font.get("weight", 400), "font.weight", 0, 1000)
        # Rotated placement needs different canvas bounds and is outside this model.
        for field in ("escapement", "orientation"):
            integer(font.get(field, 0), f"font.{field}", 0, 0)
        for field in BYTE_FIELDS:
            integer(font.get(field, DEFAULTS.get(field, 0)), f"font.{field}", 0,
                    1 if field in ("italic", "underline", "strikeout") else 255)
        if type(font.get("scale_with_dpi", True)) is not bool:
            raise ValueError("font.scale_with_dpi must be Boolean")
    for resolution in resolutions:
        keys(resolution, ("id", "width", "height", "dpi"), ("width", "height", "dpi"), "resolution")
        integer(resolution["width"], "resolution.width", 1, 16384)
        integer(resolution["height"], "resolution.height", 1, 16384)
        integer(resolution["dpi"], "resolution.dpi", 48, 480)
        resolution.setdefault("id", f"{resolution['width']}x{resolution['height']}@{resolution['dpi']}")
    for row in strings:
        keys(row, ("id", "text"), ("id", "text"), "string")
        string(row["text"], "string.text", 1024)
        if not any(not ch.isspace() for ch in row["text"]):
            raise ValueError("string.text must contain non-whitespace characters")
    bounds = ("left", "top", "right", "bottom")
    for box in boxes:
        keys(box, ("id", *bounds), ("id", *bounds), "box")
        for field in bounds:
            integer(box[field], f"box.{field}", 0, 16384)
        if box["right"] <= box["left"] or box["bottom"] <= box["top"]:
            raise ValueError("box must have positive width and height")
        if any(box["right"] > res["width"] or box["bottom"] > res["height"] for res in resolutions):
            raise ValueError("each box must fit every resolution; split different layouts into specs")
    for items, label in zip((fonts, resolutions, strings, boxes), required):
        check_ids(items, label)
    return spec, api, code_page, flags, case_count


class Gdi:
    def __init__(self, api, code_page):
        gdi = C.WinDLL("gdi32", use_last_error=True)
        user = C.WinDLL("user32", use_last_error=True)
        kernel = C.WinDLL("kernel32", use_last_error=True)
        char_pointer = W.LPCSTR if api == "A" else W.LPCWSTR
        self.api = api
        self.code_page = self.bind(kernel, "GetACP", W.UINT)()
        if api == "A" and code_page != self.code_page:
            raise ValueError(f"DrawTextA uses the process ACP ({self.code_page}); requested {code_page}. Use a matching host or api W.")
        self.dc = self.bind(gdi, "CreateCompatibleDC", W.HDC, W.HDC)
        self.delete_dc = self.bind(gdi, "DeleteDC", W.BOOL, W.HDC)
        self.font = self.bind(gdi, "CreateFontIndirectW", W.HANDLE, C.POINTER(LogFont))
        self.object = self.bind(gdi, "GetObjectW", C.c_int, W.HANDLE, C.c_int, C.c_void_p)
        self.dib = self.bind(gdi, "CreateDIBSection", W.HANDLE, W.HDC, C.POINTER(BitmapInfo), W.UINT, C.POINTER(C.c_void_p), W.HANDLE, W.DWORD)
        self.select = self.bind(gdi, "SelectObject", W.HANDLE, W.HDC, W.HANDLE)
        self.delete = self.bind(gdi, "DeleteObject", W.BOOL, W.HANDLE)
        self.text_color = self.bind(gdi, "SetTextColor", W.DWORD, W.HDC, W.DWORD)
        self.bg_mode = self.bind(gdi, "SetBkMode", C.c_int, W.HDC, C.c_int)
        self.flush = self.bind(gdi, "GdiFlush", W.BOOL)
        self.face = self.bind(gdi, "GetTextFaceW", C.c_int, W.HDC, C.c_int, W.LPWSTR)
        self.draw = self.bind(user, "DrawText" + api, C.c_int, W.HDC, char_pointer, C.c_int, C.POINTER(W.RECT), W.UINT)
        self.extent = self.bind(gdi, "GetTextExtentPoint32" + api, W.BOOL, W.HDC, char_pointer, C.c_int, C.POINTER(W.SIZE))

    @staticmethod
    def bind(dll, name, result, *args):
        fn = getattr(dll, name)
        fn.restype, fn.argtypes = result, args
        return fn

    def text(self, value):
        if self.api == "A":
            raw = value.encode("mbcs", errors="strict")
            if raw.decode("mbcs", errors="strict") != value:
                raise ValueError("text does not round-trip through the process ACP")
            return raw, len(raw)
        return value, len(value.encode("utf-16-le")) // 2


def require(ok, name):
    if not ok:
        raise OSError(f"Win32 call failed: {name}")


def selected(handle):
    return handle not in (None, 0, C.c_void_p(-1).value)


def scaled(value, dpi):
    rounded = (abs(value) * dpi + 48) // 96
    return -rounded if value < 0 else rounded


def make_font(font, dpi):
    lf = LogFont()
    for field in (*LONG_FIELDS, *BYTE_FIELDS):
        value = font.get(field, DEFAULTS.get(field, 0))
        if font.get("scale_with_dpi", True) and field in ("height", "width"):
            value = scaled(value, dpi)
        setattr(lf, field, value)
    lf.face = font["face"]
    return lf


def measure(g, font, resolution, row, box, flags):
    text, units = g.text(row["text"])
    lf = make_font(font, resolution["dpi"])
    dc = g.dc(None)
    require(dc, "CreateCompatibleDC")
    hfont = bitmap = old_font = old_bitmap = None
    try:
        hfont = g.font(C.byref(lf))
        require(hfont, "CreateFontIndirectW")
        old_font = g.select(dc, hfont)
        require(selected(old_font), "SelectObject(font)")
        readback = LogFont()
        require(g.object(hfont, C.sizeof(readback), C.byref(readback)) == C.sizeof(readback), "GetObjectW(LOGFONTW)")
        if bytes(lf) != bytes(readback):
            raise ValueError("LOGFONTW readback differs from exact request")
        observed_face = C.create_unicode_buffer(128)
        require(g.face(dc, len(observed_face), observed_face), "GetTextFaceW")
        ext = W.SIZE()
        require(g.extent(dc, text, units, C.byref(ext)), "GetTextExtentPoint32")
        bw, bh = box["right"] - box["left"], box["bottom"] - box["top"]
        estimate = W.RECT(0, 0, bw, bh)
        probe_flags = flags & ~(FLAGS["vcenter"] | FLAGS["bottom"] | FLAGS["endellipsis"] | FLAGS["wordellipsis"] | FLAGS["pathellipsis"])
        require(g.draw(dc, text, units, C.byref(estimate), probe_flags | DT_CALCRECT), "DrawText(DT_CALCRECT)")
        layout_width = max(bw, estimate.right - estimate.left, ext.cx)
        layout_height = max(bh, estimate.bottom - estimate.top, ext.cy)
        margin = max(32, min(256, abs(lf.height)))
        # Pad both sides: centered/right-aligned overflow can grow leftward.
        px, py = layout_width - bw + margin, layout_height - bh + margin
        width, height = bw + 2 * px, bh + 2 * py
        if width * height > MAX_PIXELS:
            raise ValueError(f"offscreen canvas {width}x{height} exceeds {MAX_PIXELS} pixels")
        info = BitmapInfo(size=40, width=width, height=-height, planes=1, bit_count=32)
        bits = C.c_void_p()
        bitmap = g.dib(dc, C.byref(info), 0, C.byref(bits), None, 0)
        require(bitmap and bits.value, "CreateDIBSection")
        old_bitmap = g.select(dc, bitmap)
        require(selected(old_bitmap), "SelectObject(bitmap)")
        require(g.text_color(dc, 0xFFFFFF) != 0xFFFFFFFF, "SetTextColor")
        require(g.bg_mode(dc, 1), "SetBkMode(TRANSPARENT)")
        masks = []
        heights = []
        for mode in (0, DT_NOCLIP):
            C.memset(bits, 0, width * height * 4)
            rect = W.RECT(px, py, px + bw, py + bh)
            draw_height = g.draw(dc, text, units, C.byref(rect), flags | mode)
            require(draw_height, "DrawText")
            require(g.flush(), "GdiFlush")
            raw = C.string_at(bits, width * height * 4)
            # White-on-black green-channel intensity is a coverage proxy, never DIB alpha.
            masks.append(raw[1::4])
            heights.append(draw_height)
        clipped, reference = masks
        cbox, cn, cmass = ink(clipped, width, height, px, py)
        rbox, rn, rmass = ink(reference, width, height, px, py)
        reason = None
        if rn == 0:
            reason = "diagnostic-has-no-pixels"
        elif rbox[0] == -px or rbox[1] == -py or rbox[2] == width - px or rbox[3] == height - py:
            reason = "diagnostic-touches-canvas-edge"
        if clipped == reference:
            lost = gained = changed = 0
        else:
            lost = gained = changed = 0
            for actual, diagnostic in zip(clipped, reference):
                delta = diagnostic - actual
                if delta:
                    changed += 1
                    if delta > 0:
                        lost += delta
                    else:
                        gained -= delta
        observed = {"font": font["id"], "resolution": resolution["id"], "profile": resolution,
                    "string": row["id"], "box": box, "source_units": units,
                    "font_face_requested": lf.face, "font_face_selected": observed_face.value,
                    "logfontw": {field: getattr(readback, field) for field in (*LONG_FIELDS, *BYTE_FIELDS, "face")},
                    "logfontw_hex": bytes(readback).hex(), "extent_px": [ext.cx, ext.cy],
                    "draw_height_px": {"clipped": heights[0], "diagnostic": heights[1]},
                    "clipped": {"ink_bbox_relative_px": cbox, "ink_pixels": cn, "proxy_mass": cmass},
                    "diagnostic": {"ink_bbox_relative_px": rbox, "ink_pixels": rn, "proxy_mass": rmass},
                    "changed_pixels": changed, "lost_proxy_mass": lost, "gained_proxy_mass": gained,
                    "lost_fraction_of_diagnostic": None if reason else round(lost / rmass, 8),
                    "coverage": "inconclusive" if reason else "measured", "limitation": reason}
        return observed, (masks, width, height, px, py, bw, bh)
    finally:
        if selected(old_bitmap):
            g.select(dc, old_bitmap)
        if selected(old_font):
            g.select(dc, old_font)
        g.delete_dc(dc)
        if bitmap:
            g.delete(bitmap)
        if hfont:
            g.delete(hfont)


def ink(mask, width, height, px, py):
    left, top, right, bottom = width, height, 0, 0
    count = mass = 0
    for y in range(height):
        line = mask[y * width:(y + 1) * width]
        useful = line.strip(b"\0")
        if useful:
            left = min(left, width - len(line.lstrip(b"\0")))
            right = max(right, len(line.rstrip(b"\0")))
            top, bottom = min(top, y), y + 1
            count += len(useful) - useful.count(0)
            mass += sum(useful)
    return ([left - px, top - py, right - px, bottom - py] if count else None), count, mass


def tile_pair(surface, observed):
    masks, width, height, px, py, bw, bh = surface
    boxes = [item["ink_bbox_relative_px"] for item in (observed["clipped"], observed["diagnostic"]) if item["ink_bbox_relative_px"]]
    left = max(0, px + min([0] + [box[0] for box in boxes]) - 4)
    top = max(0, py + min([0] + [box[1] for box in boxes]) - 4)
    right = min(width, px + max([bw] + [box[2] for box in boxes]) + 4)
    bottom = min(height, py + max([bh] + [box[3] for box in boxes]) + 4)
    step = max(1, (right - left + 383) // 384, (bottom - top + 191) // 192)
    return [[mask[y * width + left:y * width + right:step] for y in range(top, bottom, step)]
            for mask in masks], step


def png_chunk(kind, data):
    return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))


def contact_sheet(tiles):
    panel = max(len(pair[0][0]) for pair in tiles)
    width = 2 * panel + 4
    rows = []
    for a, b in tiles:
        for left, right in zip(a, b):
            rows.append(b"\0" + left.ljust(panel, b"\0") + b"\x60" * 4 + right.ljust(panel, b"\0"))
        rows.extend([b"\0" + b"\x60" * width] * 4)
    header = struct.pack(">IIBBBBB", width, len(rows), 8, 0, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + png_chunk(b"IHDR", header) +
            png_chunk(b"tEXt", b"Description\0Left: clipped; right: DT_NOCLIP; rows in JSON matrix order") +
            png_chunk(b"IDAT", zlib.compress(b"".join(rows))) + png_chunk(b"IEND", b""))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", type=Path, help="UTF-8 JSON measurement matrix")
    parser.add_argument("--output", type=Path, help="create JSON instead of writing stdout; never overwrite")
    parser.add_argument("--contact-sheet", type=Path, help="create grayscale PNG for up to 64 cases; never overwrite")
    args = parser.parse_args(argv)
    try:
        if os.name != "nt":
            raise ValueError("Win32 GDI measurement requires Windows; no results were simulated")
        spec, api, code_page, names, count = load_spec(args.spec)
        if args.contact_sheet and count > 64:
            raise ValueError("contact sheet limited to 64 cases; split the matrix")
        outputs = [path for path in (args.output, args.contact_sheet) if path is not None]
        if any(os.path.lexists(path) for path in outputs) or len(set(p.resolve() for p in outputs)) != len(outputs):
            raise ValueError("output paths must be distinct and absent")
        gdi = Gdi(api, code_page)
        results, tiles = [], []
        flags = sum(FLAGS[name] for name in names)
        for res in spec["resolutions"]:
            for font in spec["fonts"]:
                for row in spec["strings"]:
                    for box in spec["boxes"]:
                        obs, surface = measure(gdi, font, res, row, box, flags)
                        if args.contact_sheet:
                            pair, step = tile_pair(surface, obs)
                            tiles.append(pair)
                            obs["contact_sheet_row_index"] = len(tiles) - 1
                            obs["contact_sheet_downsample_step"] = step
                        results.append(obs)
        incomplete = sum(item["coverage"] != "measured" for item in results)
        result = {"status": "INCONCLUSIVE" if incomplete else "PASS", "api": "DrawText" + api,
                  "process_acp": gdi.code_page, "flags": names, "case_count": count,
                  "inconclusive_cases": incomplete, "measurements": results,
                  "evidence_scope": "Offscreen GDI, green-channel coverage proxy; no app, D3DX, GPU or display-DPI evidence"}
        payload = (json.dumps(result, ensure_ascii=True, indent=2) + "\n").encode("utf-8")
        if args.contact_sheet:
            with args.contact_sheet.open("xb") as destination:
                destination.write(contact_sheet(tiles))
        if args.output:
            with args.output.open("xb") as destination:
                destination.write(payload)
        else:
            sys.stdout.write(payload.decode("ascii"))
        return int(bool(incomplete))
    except (OSError, ValueError, LookupError, RecursionError) as exc:
        print(f"gdi_font_measure: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
