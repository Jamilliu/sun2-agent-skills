#!/usr/bin/env python3
"""Inspect exported tab-delimited tables; never open or modify an archive."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
import stat
import sys

MAX_BYTES = 64 * 1024 * 1024


def read_table(path, id_column, expected_width, header):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or getattr(info, "st_file_attributes", 0) & 0x400:
        raise ValueError("table must be an ordinary file, not a link or reparse point")
    if path.suffix.lower() == ".wpk" or info.st_size > MAX_BYTES:
        raise ValueError("archive or input larger than 64 MiB; export a bounded plain table")
    with path.open("rb") as handle:
        data = handle.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise ValueError("input larger than 64 MiB")
    text = data.decode("cp936", errors="strict")
    if "\x00" in text:
        raise ValueError("unexpected NUL in text table")
    rows, index, issues = [], defaultdict(list), []
    header_fields = None
    for number, line in enumerate(text.replace("\r\n", "\n").replace("\r", "\n").split("\n"), 1):
        if not line.strip() or line.lstrip().startswith(("//", "#")):
            continue
        fields = line.split("\t")
        if header and header_fields is None:
            header_fields = fields
            if expected_width is None:
                expected_width = len(fields)
            if len(fields) != expected_width:
                issues.append({"line": number, "issue": "header_column_width", "actual": len(fields)})
            continue
        if expected_width is None:
            expected_width = len(fields)
        if len(fields) != expected_width:
            issues.append({"line": number, "issue": "column_width", "actual": len(fields)})
        key = fields[id_column - 1].strip() if id_column <= len(fields) else ""
        row = {"line": number, "id": key, "fields": fields}
        rows.append(row)
        if not key:
            issues.append({"line": number, "issue": "missing_id"})
        else:
            index[key].append(row)
    if not rows:
        issues.append({"issue": "no_data_rows"})
    for key, group in index.items():
        if len(group) > 1:
            issues.append({"id": key, "issue": "duplicate_id", "lines": [row["line"] for row in group]})
    return {"rows": rows, "index": index, "issues": issues, "columns": expected_width,
            "header": header_fields}


def summary(table):
    return {"row_count": len(table["rows"]), "expected_columns": table["columns"],
            "header": table["header"], "issues": table["issues"]}


def diff(left, right):
    old, new = left["index"], right["index"]
    return {"added": sorted(new.keys() - old.keys()), "removed": sorted(old.keys() - new.keys()),
            "changed": [key for key in sorted(old.keys() & new.keys())
                        if old[key][0]["fields"] != new[key][0]["fields"]],
            "header_changed": left["header"] != right["header"]}


def positive(value):
    number = int(value)
    if number < 1:
        raise argparse.ArgumentTypeError("must be positive")
    return number


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("table", type=Path)
    parser.add_argument("--search", help="case-insensitive substring anywhere in a row")
    parser.add_argument("--id", help="exact ID (outer whitespace removed, leading zeroes preserved)")
    parser.add_argument("--diff", type=Path, metavar="CANDIDATE", help="compare by unique textual ID")
    parser.add_argument("--id-column", type=positive, default=1, help="1-based ID column (default: 1)")
    parser.add_argument("--columns", type=positive, help="expected column count; otherwise inferred")
    parser.add_argument("--header", action="store_true", help="first non-comment row is a header")
    parser.add_argument("--max-matches", type=positive, default=100, help="cap displayed search matches")
    args = parser.parse_args()
    try:
        table = read_table(args.table, args.id_column, args.columns, args.header)
        out = summary(table)
        if args.id is not None or args.search is not None:
            needle = args.search.casefold() if args.search is not None else None
            matches = [row for row in table["rows"]
                       if (args.id is None or row["id"] == args.id.strip())
                       and (needle is None or any(needle in item.casefold() for item in row["fields"]))]
            out.update(match_count=len(matches), matches=matches[:args.max_matches],
                       matches_truncated=len(matches) > args.max_matches)
        passed = not table["issues"]
        if args.diff is not None:
            other = read_table(args.diff, args.id_column, table["columns"], args.header)
            out["candidate"] = summary(other)
            passed = passed and not other["issues"]
            out["diff"] = diff(table, other) if passed else None
        out["ok"] = passed
        print(json.dumps(out, indent=2))
        return 0 if passed else 1
    except (OSError, UnicodeError, ValueError) as exc:
        print(json.dumps({"ok": False, "error": str(exc)}), file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
