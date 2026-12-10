#!/usr/bin/env python3
"""Read-only stage inventory verification using a declared byte manifest."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path

DIGEST = re.compile(r"[0-9a-fA-F]{64}\Z")
DEVICE = re.compile(r"(?:con|prn|aux|nul|conin\$|conout\$|com[1-9¹²³]|lpt[1-9¹²³])\Z", re.I)
BLOCK = 1024 * 1024
MANIFEST_CAP = 32 * BLOCK


def fail_duplicate_keys(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError(f"duplicate JSON key: {key!r}")
        obj[key] = value
    return obj


def invalid_constant(value):
    raise ValueError(f"non-JSON constant: {value}")


def portable_path(raw):
    if not isinstance(raw, str) or not raw:
        raise ValueError("path must be a nonempty string")
    parts = raw.replace("\\", "/").split("/")
    for part in parts:
        if (
            not part or part in (".", "..") or part.endswith((".", " "))
            or any(ch in '<>:"|?*' or ord(ch) < 32 or 0xD800 <= ord(ch) <= 0xDFFF for ch in part)
            or DEVICE.fullmatch(part.split(".", 1)[0].rstrip(" "))
        ):
            raise ValueError(f"non-portable relative path: {raw!r}")
    return "/".join(parts)


def check_alias(name, spellings):
    """Reject conflicting Windows spellings of any prefix, not just leaves."""
    parts = name.split("/")
    for length in range(1, len(parts) + 1):
        prefix = "/".join(parts[:length])
        previous = spellings.setdefault(prefix.casefold(), prefix)
        if previous != prefix:
            raise ValueError(f"case-folding collision: {previous!r} and {prefix!r}")


def key(st):
    # Windows Python versions/API paths disagree on whether ctime is birth or change time.
    clock = getattr(st, "st_birthtime_ns", 0) if os.name == "nt" else st.st_ctime_ns
    return st.st_dev, st.st_ino, st.st_mode, st.st_size, st.st_mtime_ns, clock


def reparse(st):
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, "st_file_attributes", 0) & 0x400)


def checked_local_path(path):
    full = Path(os.path.abspath(path))
    if str(full).startswith("\\\\"):
        raise ValueError("UNC and Windows device paths are not supported")
    if os.name == "nt":
        import ctypes

        # Reject remote/mapped drives before querying their filesystem paths.
        drive_type = ctypes.WinDLL("kernel32").GetDriveTypeW
        drive_type.argtypes = [ctypes.c_wchar_p]
        drive_type.restype = ctypes.c_uint
        if drive_type(full.anchor) not in (2, 3, 5, 6):
            raise ValueError("only a recognized local volume is supported")
    for item in [*reversed(full.parents), full]:
        if reparse(item.lstat()):
            raise ValueError(f"symlink or reparse point in input path: {item}")
    return full


def stable_read(path, before, consume):
    # O_NOFOLLOW closes the final-component race on platforms that offer it.
    flags = os.O_RDONLY | getattr(os, "O_BINARY", 0) | getattr(os, "O_NOFOLLOW", 0)
    if not stat.S_ISREG(before.st_mode) or reparse(before):
        raise ValueError("not a regular file")
    if key(path.lstat()) != key(before):
        raise ValueError("changed since inventory")
    with os.fdopen(os.open(path, flags), "rb") as stream:
        if key(os.fstat(stream.fileno())) != key(before):
            raise ValueError("file identity changed before read")
        result = consume(stream)
        if key(os.fstat(stream.fileno())) != key(before) or key(path.lstat()) != key(before):
            raise ValueError("file changed during read")
        return result


def load_manifest(path):
    before = path.lstat()
    if before.st_size > MANIFEST_CAP:
        raise ValueError("manifest exceeds 32 MiB")
    raw = stable_read(path, before, lambda stream: stream.read(MANIFEST_CAP + 1))
    if len(raw) > MANIFEST_CAP:
        raise ValueError("manifest exceeds 32 MiB")
    obj = json.loads(raw.decode("utf-8-sig"), object_pairs_hook=fail_duplicate_keys,
                     parse_constant=invalid_constant)
    if isinstance(obj, dict) and "files" in obj:
        rows = obj["files"]
    else:
        rows = obj
    if isinstance(rows, list):
        shape = "list"
        entries = [(None, entry) for entry in rows]
    elif isinstance(rows, dict):
        shape = "map"
        entries = list(rows.items())
    else:
        raise ValueError("manifest files must be an array or an object keyed by path")
    files, spellings, logical, logical_spellings = {}, {}, set(), {}
    for name, entry in entries:
        if not isinstance(entry, dict):
            raise ValueError("file entry must be an object")
        if name is None:
            name = portable_path(entry.get("path"))
        else:
            name = portable_path(name)
            if "path" in entry and portable_path(entry["path"]) != name:
                raise ValueError(f"map key and entry path disagree: {name!r}")
        check_alias(name, logical_spellings)
        if name in logical:
            raise ValueError(f"duplicate logical path: {name!r}")
        logical.add(name)
        local = portable_path(entry.get("payloadPath", name))
        size, digest = entry.get("size"), entry.get("sha256")
        if type(size) is not int or size < 0:
            raise ValueError(f"expected a nonnegative integer byte size: {local!r}")
        if not isinstance(digest, str) or not DIGEST.fullmatch(digest):
            raise ValueError(f"expected a 64-digit SHA-256: {local!r}")
        check_alias(local, spellings)
        if local in files:
            raise ValueError(f"duplicate physical path: {local!r}")
        files[local] = (size, digest.lower())
    for name in files:
        if any(p.as_posix() in files for p in Path(name).parents if p != Path(".")):
            raise ValueError(f"file/directory path conflict: {name!r}")
    return files, shape, hashlib.sha256(raw).hexdigest(), before


def inventory(stage):
    files, nodes, notices, spellings = {}, {}, [], {}
    pending = [(stage, "")]
    while pending:
        directory, prefix = pending.pop()
        stamp = directory.lstat()
        if reparse(stamp) or not stat.S_ISDIR(stamp.st_mode):
            raise ValueError(f"directory changed type while scanning: {prefix or '.'}")
        nodes[prefix] = key(stamp)
        for child in sorted(directory.iterdir(), key=lambda p: p.name):
            name = f"{prefix}/{child.name}" if prefix else child.name
            checked = portable_path(name)
            if checked != name:
                raise ValueError(f"filesystem name is not portable: {name!r}")
            check_alias(name, spellings)
            info = child.lstat()
            if reparse(info):
                notices.append({"kind": "unsafe-node", "path": name})
                nodes[name] = key(info)
            elif stat.S_ISDIR(info.st_mode):
                pending.append((child, name))
            elif stat.S_ISREG(info.st_mode):
                files[name] = (child, info)
                nodes[name] = key(info)
            else:
                notices.append({"kind": "non-regular", "path": name})
                nodes[name] = key(info)
        if key(directory.lstat()) != key(stamp):
            raise ValueError(f"directory modified during scan: {prefix or '.'}")
    return files, nodes, notices


def digest_stream(stream):
    digest = hashlib.sha256()
    count = 0
    while chunk := stream.read(BLOCK):
        digest.update(chunk)
        count += len(chunk)
    return count, digest.hexdigest()


def audit(stage, manifest):
    stage = checked_local_path(stage)
    manifest = checked_local_path(manifest if manifest else stage / "stage-manifest.json")
    expected, shape, manifest_sha, manifest_stat = load_manifest(manifest)
    found, stamps, issues = inventory(stage)
    inside = manifest.is_relative_to(stage)
    if inside:
        name = manifest.relative_to(stage).as_posix()
        if name in expected:
            raise ValueError("manifest cannot list itself as payload")
        found.pop(name, None)
    for name in sorted(expected.keys() - found.keys()):
        issues.append({"kind": "missing", "path": name})
    for name in sorted(found.keys() - expected.keys()):
        issues.append({"kind": "unexpected", "path": name})
    matched = 0
    for name in sorted(found.keys() & expected.keys()):
        path, before = found[name]
        want_size, want_sha = expected[name]
        try:
            size, sha = stable_read(path, before, digest_stream)
        except (OSError, ValueError) as exc:
            issues.append({"kind": "unreadable-or-changed", "path": name,
                           "detail": str(exc)})
            continue
        if size != want_size:
            issues.append({"kind": "size", "path": name, "expected": want_size, "actual": size})
        if sha != want_sha:
            issues.append({"kind": "sha256", "path": name, "expected": want_sha, "actual": sha})
        matched += int((size, sha) == (want_size, want_sha))
    _, after, _ = inventory(stage)
    if after != stamps or key(manifest.lstat()) != key(manifest_stat):
        issues.append({"kind": "changed-during-audit", "path": "."})
    issues.sort(key=lambda item: (item["path"], item["kind"]))
    return {"status": "BLOCK" if issues else "PASS", "manifest_shape": shape,
            "manifest_sha256": manifest_sha, "expected": len(expected), "present": len(found),
            "matched": matched, "issues": issues}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path, help="immutable, quiescent stage directory")
    parser.add_argument("--manifest", type=Path, help="default: STAGE/stage-manifest.json")
    parser.add_argument("--json", action="store_true", help="write structured results to stdout")
    args = parser.parse_args(argv)
    try:
        result = audit(args.stage, args.manifest)
    except (OSError, ValueError, RecursionError) as exc:
        result = {"status": "BLOCK", "issues": [{"kind": "invalid-input", "detail": str(exc)}]}
        code = 2
    else:
        code = int(result["status"] != "PASS")
    if args.json:
        print(json.dumps(result, sort_keys=True))
    else:
        if "expected" in result:
            print(f'{result["status"]}: {result["matched"]}/{result["expected"]} matched; '
                  f'{result["present"]} files present; manifest SHA-256 {result["manifest_sha256"]}')
        else:
            print(result["status"])
        for issue in result["issues"]:
            print(json.dumps(issue, sort_keys=True))
    return code


if __name__ == "__main__":
    sys.exit(main())
