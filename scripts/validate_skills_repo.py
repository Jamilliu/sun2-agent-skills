#!/usr/bin/env python3
"""Validate the local skills repository using Git, stdlib and disposable fixtures."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import struct
import subprocess
import sys
import tempfile
from urllib.parse import unquote, urlsplit

ROOT = Path(__file__).resolve().parent.parent
GENERAL = ("pe-x86-binary-patching", "win32-safe-loose-file-loader", "headless-win32-native-harness",
           "adversarial-release-signoff", "win32-gdi-font-ui-matrix")
PROJECT = ("sun2-wpk-table-inspector", "sun2-iwz-ui-patching", "sun2-vc9-server-build",
           "sun2-prod-deploy-huorong-safe", "sun2-portal-v2-hotupdate")
ENTRYPOINTS = (
    f"{GENERAL[0]}/scripts/verify_pe_integrity.py", f"{GENERAL[0]}/scripts/verify_dual_build.py",
    f"{GENERAL[3]}/scripts/audit_stage_manifest.py", f"{GENERAL[4]}/scripts/gdi_font_measure.py",
    f"{PROJECT[0]}/scripts/inspect_sun2_table.py", f"{PROJECT[4]}/scripts/verify_portal_stage.py",
)
DOMAIN = re.compile(r"sun2|sungame|wpk|iwz|huorong|3drendererd3d|newsun", re.I)
BLOCKED_ADDRESS = ".".join(str(n) for n in (42, 193, 195, 74))
SECRET_PATTERNS = {
    "private key": r"-----BEGIN (?:[A-Z0-9]+ )*PRIVATE KEY-----",
    "credential in URL": r"\b(?:https?|ssh|ftp)://[^\s/@:<>]+:[^\s/@<>]+@",
    "known key/token form": r"\b(?:gh[pousr]_[A-Za-z0-9]{25,}|github_pat_[A-Za-z0-9_]{35,}|(?:AKIA|ASIA)[A-Z0-9]{16}|sk-(?:proj-|live-|test-)?[A-Za-z0-9_-]{24,}|xox[baprs]-[A-Za-z0-9-]{15,}|eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,})\b",
    "credential assignment": r"(?:\b|[\"'])(?:password|passwd|pwd|api[_-]?key|access[_-]?token|admin[_-]?token|client[_-]?secret|db[_-]?password)[\"']?\s*[:=]\s*[\"']?(?![<${%\"'`]|null\b|none\b)[A-Za-z0-9_./+=!@#$%^&*:-]{4,}(?=[\"';,}\s]|$)",
    "bearer authorization": r"\bBearer\s+[A-Za-z0-9_./+\-=]{16,}",
    "connection string": r"(?:^|[\s;\"'])(?:server|data source|address|host)\s*=\s*[^;<>\r\n]{1,256};\s*(?:database|initial catalog|uid|user id|pwd|password|integrated security)\s*=",
    "email address (review for PII)": r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b",
    "account data literal": r"[\"'](?:player[_-]?(?:account|email|phone)|account[_-]?(?:name|email|phone))[\"']\s*:\s*[\"'][A-Z0-9][A-Z0-9_ .@+-]{2,}[\"']",
}
SENSITIVE_PATH = re.compile(r"(?i)(?:^|/)(?:\.env(?:\..*)?|id_rsa|id_ed25519|credentials(?:\.[^/]*)?|secrets(?:\.[^/]*)?)$|\.(?:pem|ppk|pfx|p12|key|kdbx)$")
NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*\Z")
LINK = re.compile(r'!?\[[^\]\n]*\]\(\s*(<[^>\n]+>|[^\s()]+)(?:\s+"[^"]*")?\s*\)|^ {0,3}\[[^\]\n]+\]:\s*(<[^>\n]+>|\S+)', re.M)
PY_ENV = {**os.environ, "PYTHONUTF8": "1", "PYTHONDONTWRITEBYTECODE": "1"}


def execute(args, cwd=ROOT):
    return subprocess.run(args, cwd=cwd, env=PY_ENV, capture_output=True, timeout=60, check=False)


def git_bytes(*args):
    proc = execute(["git", "--no-optional-locks", *args])
    if proc.returncode:
        raise ValueError(f"Git inventory failed: {proc.stderr.decode('utf-8', 'replace').strip()}")
    return proc.stdout


def check(condition, problem):
    if not condition:
        raise ValueError(problem)


def path_inventory():
    root = Path(git_bytes("rev-parse", "--show-toplevel").decode("utf-8").strip()).resolve()
    check(root == ROOT, "validator must run from its own Git checkout")
    def names(*flags):
        return set(git_bytes("ls-files", "-z", *flags).decode("utf-8").rstrip("\0").split("\0")) - {""}
    indexed = names("--cached")
    return sorted(indexed | names("--others", "--exclude-standard")), indexed


def read_regular(rel):
    path = ROOT / rel
    check(path.resolve().is_relative_to(ROOT), f"{rel}: resolves outside repository")
    for parent in (path, *path.parents):
        if parent == ROOT:
            break
        entry = parent.lstat()
        check(not stat.S_ISLNK(entry.st_mode) and not (getattr(entry, "st_file_attributes", 0) & 0x400),
              f"{rel}: link or reparse point")
        if parent == path:
            check(stat.S_ISREG(entry.st_mode), f"{rel}: not an ordinary file")
            check(entry.st_size <= 8 * 1024 * 1024, f"{rel}: file exceeds review budget")
    return path.read_bytes()


def structure(paths):
    exact = set(paths)
    names = {file.split("/", 1)[0] for file in paths if file.count("/") == 1 and file.endswith("/SKILL.md")}
    check(names == set(GENERAL + PROJECT), f"unexpected/missing skill names: {sorted(names ^ set(GENERAL + PROJECT))}")
    check(set(ENTRYPOINTS).issubset(exact), "one or more requested CLI entry points are missing")
    counts = []
    docs = ["README.md", *(name + "/SKILL.md" for name in GENERAL + PROJECT)]
    check(set(docs + ["templates/sun2-AGENTS.md", ".gitignore"]).issubset(exact), "required docs missing")
    for rel in docs:
        text = read_regular(rel).decode("utf-8")
        lines = text.splitlines()
        if rel != "README.md":
            folder = rel.split("/")[0]
            check(120 <= len(lines) <= 240, f"{rel}: expected 120–240 lines (hard cap 300), got {len(lines)}")
            # Repository schema: YAML plain name + JSON double-quoted description (valid YAML 1.2).
            check(lines[0] == "---" and lines[3] == "---" and lines[1].startswith("name: ")
                  and lines[2].startswith("description: "), f"{rel}: malformed YAML frontmatter")
            name = lines[1][len("name: "):]
            desc = json.loads(lines[2][len("description: "):])
            check(NAME.fullmatch(name) and name == folder, f"{rel}: bad YAML name")
            check(isinstance(desc, str) and 0 < len(desc.strip()) <= 1024
                  and re.search(r"[\u3400-\u9fff]", desc) and re.search(r"[A-Za-z]", desc),
                  f"{rel}: description must be nonempty, bilingual and at most 1024 characters")
            counts.append(f"{folder}={len(lines)}")
        clean = re.sub(r"(?ms)^ {0,3}(`{3,}|~{3,})[^\n]*\n.*?^ {0,3}\1\s*$", "", text)
        for match in LINK.finditer(clean):
            raw = (match.group(1) or match.group(2)).strip("<>")
            url = urlsplit(raw)
            if url.scheme or url.netloc or not url.path:
                continue
            target = (ROOT / rel).parent / unquote(url.path)
            check(target.resolve().is_relative_to(ROOT) and target.is_file()
                  and target.resolve().relative_to(ROOT).as_posix() in exact,
                  f"{rel}: relative link does not reference a repository file: {raw}")
    return "10/10 skills; README/SKILL links resolve; lines: " + ", ".join(counts)


def scan(paths, indexed):
    patterns = [(label, re.compile(regex, re.I | re.M)) for label, regex in SECRET_PATTERNS.items()]
    issues = []
    for rel in paths:
        if SENSITIVE_PATH.search(rel):
            issues.append(f"{rel}: sensitive filename")
        worktree = read_regular(rel)
        inputs = [("worktree", worktree)]
        if rel in indexed:
            staged = git_bytes("cat-file", "blob", ":" + rel)
            if staged != worktree:
                inputs.append(("index", staged))
        for source, data in inputs:
            text = data.decode("utf-8", errors="strict")
            if "\x00" in text:
                issues.append(f"{source}:{rel}: binary/NUL content is outside the repository text profile")
            if BLOCKED_ADDRESS in text or BLOCKED_ADDRESS in rel:
                issues.append(f"{source}:{rel}: blocked literal address (value withheld)")
            for label, regex in patterns:
                match = regex.search(text)
                if match:
                    issues.append(f"{source}:{rel}:{text.count(chr(10), 0, match.start()) + 1}: {label} (value withheld)")
            if rel.split("/")[0] in GENERAL and (DOMAIN.search(rel) or DOMAIN.search(text)):
                issues.append(f"{source}:{rel}: project-domain term in general skill")
    check(not issues, "; ".join(issues))
    return f"{len(paths)} files ({len(indexed)} indexed); 0 secret/PII indicators, blocked IPs or general-skill domain leaks"


def cli(script, *args, code=0, parse=True):
    result = execute([sys.executable, str(ROOT / script), *(str(x) for x in args)])
    check(result.returncode == code,
          f"{script} expected exit {code}, got {result.returncode}; stdout={result.stdout[:700]!r}; stderr={result.stderr[:700]!r}")
    return json.loads(result.stdout) if parse else result


def python_checks(paths, scratch):
    sources = [p for p in paths if p.endswith(".py")]
    check(sources, "no Python scripts found")
    # `py_compile` writes __pycache__; compile exact byte copies to keep the checkout untouched.
    copies = []
    for i, source in enumerate(sources):
        copy = scratch / f"source_{i}.py"
        copy.write_bytes(read_regular(source))
        copies.append(str(copy))
    compiled = execute([sys.executable, "-m", "py_compile", *copies], cwd=scratch)
    check(compiled.returncode == 0, f"py_compile failed ({sources}): {compiled.stderr!r}")
    for source in sources:
        proc = cli(source, "--help", parse=False)
        check(b"usage:" in proc.stdout.lower(), f"{source}: --help lacks usage")
    return f"py_compile {len(sources)}/{len(sources)}; --help {len(sources)}/{len(sources)}"


def pe_image(rwx=False, reloc=False):
    data = bytearray(0x600 if reloc else 0x400)
    data[:2] = b"MZ"
    struct.pack_into("<I", data, 0x3C, 0x80)
    data[0x80:0x84] = b"PE\0\0"
    struct.pack_into("<HHIIIHH", data, 0x84, 0x14C, 2 if reloc else 1, 0, 0, 0, 224, 0x0102)
    opt = 0x98
    struct.pack_into("<H", data, opt, 0x10B)
    struct.pack_into("<II", data, opt + 32, 0x1000, 0x200)
    struct.pack_into("<II", data, opt + 56, 0x3000 if reloc else 0x2000, 0x200)
    struct.pack_into("<I", data, opt + 92, 16)
    section = opt + 224
    struct.pack_into("<8sIIIIIIHHI", data, section, b".text", 1, 0x1000, 0x200, 0x200,
                     0, 0, 0, 0, 0xE0000020 if rwx else 0x60000020)
    data[0x200] = 0xC3
    if reloc:
        struct.pack_into("<II", data, opt + 96 + 5 * 8, 0x2000, 12)
        struct.pack_into("<8sIIIIIIHHI", data, section + 40, b".reloc", 12, 0x2000, 0x200, 0x400,
                         0, 0, 0, 0, 0x42000040)
        struct.pack_into("<IIHH", data, 0x400, 0x1000, 12, 0x3004, 0)
    checksum = sum(int.from_bytes(data[i:i + 2], "little") for i in range(0, len(data), 2))
    while checksum > 0xFFFF:
        checksum = (checksum & 0xFFFF) + (checksum >> 16)
    struct.pack_into("<I", data, opt + 64, checksum + len(data))
    return data


def json_file(path, data):
    path.write_text(json.dumps(data), encoding="utf-8")


def smoke(scratch):
    pe, dual, audit, gdi, table, portal = ENTRYPOINTS
    good, bad, rel = (scratch / n for n in ("good.exe", "rwx.exe", "reloc.exe"))
    good.write_bytes(pe_image())
    bad.write_bytes(pe_image(rwx=True))
    rel.write_bytes(pe_image(reloc=True))
    obs = cli(pe, good, "--baseline", good, "--format", "json")
    check(obs["ok"] and obs["image"]["section_table_slack"] == 96, "positive PE layout")
    check(not cli(pe, bad, "--format", "json", code=1)["ok"], "reject writable/executable PE")
    check(not cli(pe, rel, "--baseline", good, "--format", "json", code=1)["ok"], "reject new HIGHLOW")
    message = ["PE32: valid/slack=96, RWX and added HIGHLOW rejected"]

    a, b = (scratch / n for n in ("build-a", "build-b"))
    a.mkdir(); b.mkdir()
    (a / "part.bin").write_bytes(b"abc")
    (b / "part.bin").write_bytes(b"abc")
    check(cli(dual, a, b, "--format", "json")["ok"], "positive dual-build")
    (a / "missing.bin").write_bytes(b"a")
    (b / "extra.bin").write_bytes(b"b")
    (b / "part.bin").write_bytes(b"abd")
    out = cli(dual, a, b, "--format", "json", code=1)
    check(not out["ok"] and all(out[key] for key in ("missing", "extra", "mismatched")), "dual-build negative coverage")
    message.append("Dual build: exact match; missing/extra/same-size mismatch detected")

    stage = scratch / "stage"
    stage.mkdir()
    payload = stage / "part.bin"
    payload.write_bytes(b"abc")
    manifest = stage / "stage-manifest.json"
    record = {"size": 3, "sha256": hashlib.sha256(b"abc").hexdigest()}
    json_file(manifest, {"files": {"part.bin": record}})
    check(cli(audit, stage, "--json")["status"] == "PASS", "keyed manifest shape")
    list_manifest = {"files": [{"path": "part.bin", **record}]}
    json_file(manifest, list_manifest)
    check(cli(audit, stage, "--json")["status"] == "PASS", "list manifest shape")
    check(cli(portal, stage)["ok"], "positive Portal stage")
    payload.write_bytes(b"abd")
    check(cli(audit, stage, "--json", code=1)["status"] == "BLOCK", "manifest digest mismatch")
    check(cli(portal, stage, code=1)["mismatched"] == ["part.bin"], "Portal digest mismatch")
    payload.write_bytes(b"abc")
    (stage / "extra.bin").write_bytes(b"x")
    check(cli(audit, stage, "--json", code=1)["status"] == "BLOCK", "manifest unexpected file")
    check(cli(portal, stage, code=1)["unexpected"] == ["extra.bin"], "Portal extra file")
    (stage / "extra.bin").unlink()
    json_file(manifest, {"files": [{"path": "../escape.bin", **record}]})
    check(cli(audit, stage, "--json", code=2)["status"] == "BLOCK", "manifest traversal")
    cli(portal, stage, code=1)
    json_file(manifest, list_manifest)
    (stage / "Resource.wpk").write_bytes(b"")  # Temporary name-only rejection fixture, not a real archive.
    cli(portal, stage, code=1)
    (stage / "Resource.wpk").unlink()
    json_file(manifest, {**list_manifest, "WpkEntries": [{"path": "test.bin"}]})
    cli(portal, stage, code=1)
    json_file(manifest, {"files": [{"path": "Data/a.bin", "payloadPath": "part.bin", **record},
                                    {"path": "data/b.bin", "payloadPath": "other.bin", **record}]})
    check("case-colliding" in cli(portal, stage, code=1)["error"], "Portal target spelling ambiguity")
    for dummy in (b"pass" + b"word=" + b"fixture-only\n", b"gh" + b"p_" + b"a" * 36):
        payload.write_bytes(dummy)
        json_file(manifest, {"files": [{"path": "part.bin", "size": len(dummy),
                                         "sha256": hashlib.sha256(dummy).hexdigest()}]})
        check(cli(portal, stage, code=1)["rejected"] == ["part.bin"], "Portal credential-like content blocked")
    message += ["Stage auditor: list/map PASS; wrong hash, extra file and traversal blocked",
                "Portal stage: PASS; hash, extra, traversal, archive, casing and credential negatives blocked"]

    old, new = scratch / "base.txt", scratch / "candidate.txt"
    old.write_bytes("ID\tText\n001\t国标字体\n002\t原值\n".encode("cp936"))
    new.write_bytes("ID\tText\n001\t国标字体\n002\t新值\n003\t新增\n".encode("cp936"))
    out = cli(table, old, "--header", "--id", "001", "--search", "字体", "--diff", new)
    check(out["ok"] and out["match_count"] == 1 and out["diff"]["added"] == ["003"]
          and out["diff"]["changed"] == ["002"], "CP936 lookup or diff")
    new.write_bytes(b"001\ta\n001\n")
    out = cli(table, new, "--columns", 2, code=1)
    check({item["issue"] for item in out["issues"]} == {"duplicate_id", "column_width"}, "bad table shape")
    new.write_bytes(b"001\t\x81")
    cli(table, new, code=2, parse=False)
    message.append("CP936 table: lookup/search/diff PASS; duplicates, width and bad encoding rejected")

    spec, png = scratch / "matrix.json", scratch / "sheet.png"
    json_file(spec, {"fonts": [{"id": "body", "face": "Arial", "height": -16}],
                     "resolutions": [{"width": 640, "height": 480, "dpi": 96}],
                     "strings": [{"id": "sample", "text": "Wide clipping sample"}],
                     "boxes": [{"id": "narrow", "left": 10, "top": 10, "right": 42, "bottom": 34},
                               {"id": "wide", "left": 10, "top": 10, "right": 450, "bottom": 70}]})
    if os.name == "nt":
        out = cli(gdi, spec, "--contact-sheet", png)
        check(out["status"] == "PASS" and len(out["measurements"]) == 2
              and 0 < out["measurements"][0]["lost_fraction_of_diagnostic"] <= 1
              and out["measurements"][1]["lost_fraction_of_diagnostic"] == 0
              and png.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"), "GDI JSON/PNG smoke")
        message.append("GDI: native Windows offscreen narrow/wide clipping contrast + PNG PASS")
    else:
        out = cli(gdi, spec, code=2, parse=False)
        check(b"Windows" in out.stderr + out.stdout, "expected a clear Windows-only diagnostic")
        message.append("GDI: clear Windows-only error verified; native path not exercised")
    return message


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.parse_args()
    try:
        paths, indexed = path_inventory()
        print("PASS structure: " + structure(paths), flush=True)
        print("PASS scan: " + scan(paths, indexed), flush=True)
        with tempfile.TemporaryDirectory(prefix="skills-repo-validation-") as tmp:
            scratch = Path(tmp).resolve()
            check(not scratch.is_relative_to(ROOT), "configure an external temporary directory")
            print("PASS Python: " + python_checks(paths, scratch), flush=True)
            for result in smoke(scratch):
                print("PASS smoke: " + result, flush=True)
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    print("100% PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
