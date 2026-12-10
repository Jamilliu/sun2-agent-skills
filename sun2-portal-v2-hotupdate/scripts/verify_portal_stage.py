#!/usr/bin/env python3
"""Verify one local Portal v2 full-file stage; never publish or contact a host."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

MANIFEST = "stage-manifest.json"
MAX_MANIFEST = 8 * 1024 * 1024
MAX_ENTRIES = 100_000
FORBIDDEN_SUFFIXES = {".wpk", ".pdb", ".tmp", ".part", ".log", ".bak", ".old", ".local",
                      ".key", ".pem", ".pfx", ".p12", ".ppk", ".kdbx", ".sql", ".dmp",
                      ".zip", ".7z", ".rar", ".tar", ".gz"}
FORBIDDEN_PARTS = {".git", ".svn", ".ssh", ".aws", ".env", "credentials", "secrets",
                   "id_rsa", "id_ed25519", "thumbs.db", ".ds_store"}
RESERVED = re.compile(r"(?i)^(?:con|prn|aux|nul|com[1-9¹²³]|lpt[1-9¹²³])(?:\.|$)")
PATH_PART = re.compile(r"[A-Za-z0-9_.][A-Za-z0-9_. -]{0,159}\Z")
HEX_DIGEST = re.compile(r"[0-9a-fA-F]{64}\Z")
CREDENTIAL = re.compile(rb"""(?ix)
    -----BEGIN\ [A-Z\ ]*PRIVATE\ KEY-----
    | \b(?:https?|ssh|ftp)://[^\s/@]+:[^\s/@]+@
    | \b(?:gh[pousr]_[A-Za-z0-9]{25,}|github_pat_[A-Za-z0-9_]{35,}|(?:AKIA|ASIA)[A-Z0-9]{16}|
      sk-(?:proj-|live-|test-)?[A-Za-z0-9_-]{24,}|xox[baprs]-[A-Za-z0-9-]{15,}|
      eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,})\b
    | \bBearer\s+[A-Za-z0-9_./+\-=]{16,}
    | (?:\b|[\"'])(?:password|passwd|pwd|api[_-]?key|access[_-]?token|admin[_-]?token|
      db[_-]?password|client[_-]?secret|authorization|connection[_-]?string)[\"']?\s*[:=]\s*
      [\"']? (?!<|\$\{|%[A-Z_]+%|null\b) [^\s<>\"';,}{]+""")


def check_path(raw):
    if not isinstance(raw, str) or not raw or len(raw) > 512:
        raise ValueError("invalid or overlong stage path")
    parts = raw.split("/")
    for part in parts:
        folded = part.casefold()
        if (not PATH_PART.fullmatch(part) or part in {".", ".."} or part.endswith((".", " "))
                or RESERVED.match(part) or "~" in part or len(parts) > 32):
            raise ValueError("unsafe stage path (use bounded slash-separated relative paths)")
        if (folded in FORBIDDEN_PARTS or folded.startswith((".env.", "credentials.", "secrets."))
                or re.search(r"(?:^|[-_.])(?:passwords?|credentials?|secrets?|tokens?)(?:[-_.]|$)", folded)
                or Path(folded).suffix in FORBIDDEN_SUFFIXES):
            raise ValueError("forbidden stage file or directory name")
    return raw


def metadata(path, directory=False):
    info = path.lstat()
    is_kind = stat.S_ISDIR if directory else stat.S_ISREG
    if not is_kind(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
        raise ValueError("links, reparse points and special files are not allowed")
    if not directory and info.st_nlink > 1:
        raise ValueError("stage files must not have hard-link aliases")
    return info


def identity(st):
    # Windows path and descriptor creation timestamps may differ in precision.
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns


def read_verified(path, capture=False):
    before = metadata(path)
    digest, tail, count, secret_hit = hashlib.sha256(), b"", 0, False
    buffer = bytearray() if capture else None
    if capture and before.st_size > MAX_MANIFEST:
        raise ValueError("manifest exceeds 8 MiB")
    with path.open("rb") as stream:
        if identity(before) != identity(os.fstat(stream.fileno())):
            raise ValueError("stage changed while opening a file")
        while chunk := stream.read(1024 * 1024):
            digest.update(chunk)
            count += len(chunk)
            if capture:
                if count > MAX_MANIFEST:
                    raise ValueError("manifest exceeds 8 MiB")
                buffer.extend(chunk)
            combined = tail + chunk
            # Scan byte text and simple UTF-16 ASCII representations without logging matches.
            if CREDENTIAL.search(combined) or (b"\0" in combined and CREDENTIAL.search(combined.replace(b"\0", b""))):
                secret_hit = True
            tail = combined[-4096:]
        if identity(before) != identity(os.fstat(stream.fileno())):
            raise ValueError("stage changed while reading a file")
    if identity(before) != identity(metadata(path)) or count != before.st_size:
        raise ValueError("stage changed while verifying a file")
    if secret_hit:
        raise ValueError("possible credential material (match withheld)")
    return count, digest.hexdigest(), buffer


def unique_fields(pairs):
    out, seen = {}, set()
    for name, value in pairs:
        folded = name.casefold()
        if folded in seen:
            raise ValueError("duplicate or case-colliding JSON object key")
        seen.add(folded)
        out[name] = value
    return out


def require_spelling(obj, keys):
    canonical = {key.casefold(): key for key in keys}
    if any(key.casefold() in canonical and key != canonical[key.casefold()] for key in obj):
        raise ValueError("noncanonical manifest field spelling")


def forbidden_constant(_value):
    raise ValueError("JSON contains a non-standard constant")


def declarations(manifest):
    if type(manifest) is not dict:
        raise ValueError("manifest must be a JSON object")
    require_spelling(manifest, ("files", "referenceWpkEntries", "wpkEntries", "fileDeltas", "assets"))
    for key in ("wpkEntries", "fileDeltas", "assets"):
        if manifest.get(key, []) != []:
            raise ValueError("only full-file releases are supported; delta, archive and asset lanes must be empty")
    rows = manifest.get("files")
    refs = manifest.get("referenceWpkEntries", [])
    if not isinstance(rows, list) or not rows or not isinstance(refs, list) or len(rows) + len(refs) > MAX_ENTRIES:
        raise ValueError("expected a non-empty files list and an optional bounded referenceWpkEntries list")
    outputs, targets, namespaces, physical = [], set(), {}, {MANIFEST.casefold()}
    for group, reference in ((rows, False), (refs, True)):
        for entry in group:
            if type(entry) is not dict:
                raise ValueError("stage record must be an object")
            require_spelling(entry, ("path", "payloadPath", "relativeUrl", "size", "sha256"))
            target = check_path(entry.get("path"))
            relative = check_path(entry.get("payloadPath", target))
            if reference:
                if relative != "wpk-entries/" + target or "relativeUrl" in entry:
                    raise ValueError("historical reference must be under wpk-entries/ and must not be publishable")
            else:
                if (target.casefold() in targets or target.casefold() == MANIFEST.casefold()
                        or target.casefold().startswith("wpk-entries/") or relative.casefold().startswith("wpk-entries/")):
                    raise ValueError("duplicate or reserved published target")
                targets.add(target.casefold())
                parts = target.split("/")
                for i in range(1, len(parts) + 1):
                    prefix = "/".join(parts[:i])
                    if namespaces.setdefault(prefix.casefold(), prefix) != prefix:
                        raise ValueError("case-colliding published directory or file names")
                if "relativeUrl" in entry and check_path(entry["relativeUrl"]) != target:
                    raise ValueError("relativeUrl must exactly equal the release target path")
            if relative.casefold() in physical:
                raise ValueError("duplicate or reserved physical payload")
            physical.add(relative.casefold())
            size, digest = entry.get("size"), entry.get("sha256")
            if type(size) is not int or not 0 <= size <= (1 << 63) - 1:
                raise ValueError("invalid record size")
            if not isinstance(digest, str) or not HEX_DIGEST.fullmatch(digest):
                raise ValueError("invalid record SHA-256")
            outputs.append((relative, size, digest.lower()))
    for target in targets:
        parts = target.split("/")
        if any("/".join(parts[:i]) in targets for i in range(1, len(parts))):
            raise ValueError("published file and directory paths collide")
    return outputs, len(rows), len(refs)


def inventory(root):
    files, seen, todo = set(), set(), [root]
    while todo:
        directory = todo.pop()
        metadata(directory, directory=True)
        with os.scandir(directory) as entries:
            for entry in entries:
                path = Path(entry.path)
                rel = check_path(path.relative_to(root).as_posix())
                if rel.casefold() in seen or len(seen) >= MAX_ENTRIES + 1:
                    raise ValueError("case-colliding entries or stage inventory too large")
                seen.add(rel.casefold())
                if entry.is_dir(follow_symlinks=False):
                    metadata(path, directory=True)
                    todo.append(path)
                else:
                    metadata(path)
                    files.add(rel)
    return files


def verify(root):
    # Do not resolve away links. Check the root and each ancestor on the given path.
    root = root.absolute()
    if ".." in root.parts:
        raise ValueError("stage root must not contain parent traversal")
    for ancestor in (*reversed(root.parents), root):
        metadata(ancestor, directory=True)
    files = inventory(root)
    _, manifest_hash, data = read_verified(root / MANIFEST, capture=True)
    manifest = json.loads(data.decode("utf-8-sig"), object_pairs_hook=unique_fields,
                          parse_constant=forbidden_constant)
    rows, publish_count, reference_count = declarations(manifest)
    expected = {MANIFEST, *(path for path, _, _ in rows)}
    missing, extra = sorted(expected - files), sorted(files - expected)
    mismatched, rejected, total = [], [], 0
    for path, size, digest in rows:
        if path not in files:
            continue
        actual = root / path
        try:
            for parent in actual.relative_to(root).parents:
                metadata(root / parent, directory=True)
            observed_size, observed_digest, _ = read_verified(actual)
        except (ValueError, OSError):
            rejected.append(path)
            continue
        total += observed_size
        if (observed_size, observed_digest) != (size, digest):
            mismatched.append(path)
    _, end_hash, _ = read_verified(root / MANIFEST, capture=True)
    if inventory(root) != files or manifest_hash != end_hash:
        raise ValueError("stage changed during validation")
    return {"ok": not (missing or extra or mismatched or rejected), "manifest_sha256": manifest_hash,
            "published_files": publish_count, "reference_files": reference_count, "bytes_read": total,
            "missing": missing, "unexpected": extra, "mismatched": mismatched, "rejected": rejected}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path, help="local directory containing stage-manifest.json and payloads")
    args = parser.parse_args()
    try:
        result = verify(args.stage)
    except (ValueError, UnicodeError, RecursionError) as exc:
        result = {"ok": False, "error": str(exc)}
    except OSError:
        result = {"ok": False, "error": "stage or a required input could not be read"}
    print(json.dumps(result, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
