#!/usr/bin/env python3
"""Compare independent build trees by exact relative path, size and SHA-256."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import sys

CHUNK = 1024 * 1024


def is_link(info):
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, 'st_file_attributes', 0) & 0x0400  # FILE_ATTRIBUTE_REPARSE_POINT
    )


def stamp(info):
    # On Windows, ctime is a creation-time alias and path stats can report
    # different values from handle stats on an otherwise unchanged file.
    change_time = None if os.name == 'nt' else info.st_ctime_ns
    return info.st_dev, info.st_ino, info.st_mode, info.st_size, info.st_mtime_ns, change_time


def digest_file(path, expected):
    with path.open('rb') as handle:
        before = os.fstat(handle.fileno())
        if not stat.S_ISREG(before.st_mode) or stamp(before) != stamp(expected):
            raise OSError('not the regular file seen during traversal')
        digest = sha256()
        count = 0
        for chunk in iter(lambda: handle.read(CHUNK), b''):
            count += len(chunk)
            digest.update(chunk)
        after = os.fstat(handle.fileno())
    observed = path.lstat()
    if count != before.st_size or stamp(after) != stamp(before) or is_link(observed) or stamp(observed) != stamp(before):
        raise OSError('file changed during hashing')
    return {'size': count, 'sha256': digest.hexdigest()}


def checked_root(path):
    info = path.lstat()
    if is_link(info) or not stat.S_ISDIR(info.st_mode):
        raise OSError('build root must be a real directory, not a link or reparse point')
    return path.resolve(strict=True)


def snapshot(root, label):
    files, errors = {}, []
    pending = [root]
    while pending:
        directory = pending.pop()
        try:
            info = directory.lstat()
            if is_link(info) or not stat.S_ISDIR(info.st_mode):
                raise OSError('directory changed or is a link/reparse point')
            with os.scandir(directory) as items:
                entries = sorted(items, key=lambda item: item.name)
            for entry in entries:
                path = Path(entry.path)
                rel = path.relative_to(root).as_posix()
                try:
                    st = path.lstat()
                    if is_link(st):
                        raise OSError('links/reparse points are not allowed')
                    if stat.S_ISDIR(st.st_mode):
                        pending.append(path)
                    elif stat.S_ISREG(st.st_mode):
                        files[rel] = digest_file(path, st)
                    else:
                        raise OSError('non-regular file')
                except OSError as exc:
                    errors.append(f'{label}: {rel!r}: {exc}')
            after = directory.lstat()
            if is_link(after) or stamp(info) != stamp(after):
                raise OSError('directory changed during enumeration')
        except OSError as exc:
            errors.append(f'{label}: {directory.relative_to(root).as_posix()!r}: {exc}')
    return files, sorted(errors)


def compare(path_a, path_b):
    result = dict(ok=False, files_a=0, files_b=0, identical=0, missing=[], extra=[], mismatched=[], errors=[])
    try:
        a, b = checked_root(path_a), checked_root(path_b)
        if a.samefile(b) or a in b.parents or b in a.parents:
            raise OSError('build roots must be distinct and non-nested')
    except (OSError, RuntimeError, ValueError) as exc:
        result['errors'].append(str(exc))
        return result
    left, left_errors = snapshot(a, 'build-a')
    right, right_errors = snapshot(b, 'build-b')
    result.update(files_a=len(left), files_b=len(right), errors=left_errors + right_errors,
                  missing=sorted(left.keys() - right.keys()), extra=sorted(right.keys() - left.keys()))
    for path in sorted(left.keys() & right.keys()):
        if left[path] == right[path]:
            result['identical'] += 1
        else:
            result['mismatched'].append(dict(path=path, build_a=left[path], build_b=right[path]))
    result['ok'] = not any(result[key] for key in ('missing', 'extra', 'mismatched', 'errors'))
    return result


def print_table(result):
    print(f"Build A: {result['files_a']} files | Build B: {result['files_b']} files | "
          f"Identical: {result['identical']}")
    for path in result['missing']:
        print(f'MISSING in build B: {path!r}')
    for path in result['extra']:
        print(f'EXTRA in build B: {path!r}')
    for item in result['mismatched']:
        a, b = item['build_a'], item['build_b']
        print(f"MISMATCH {item['path']!r}: A {a['size']} bytes {a['sha256']}; "
              f"B {b['size']} bytes {b['sha256']}")
    for error in result['errors']:
        print(f'ERROR: {error}')
    print('PASS' if result['ok'] else 'FAIL')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build_a', type=Path, help='first independently produced directory')
    parser.add_argument('build_b', type=Path, help='second independently produced directory')
    parser.add_argument('--format', choices=('table', 'json'), default='table', help='output format (default: table)')
    args = parser.parse_args(argv)
    result = compare(args.build_a, args.build_b)
    if args.format == 'json':
        print(json.dumps(result, indent=2))
    else:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(errors='backslashreplace')
        print_table(result)
    return 0 if result['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
