#!/usr/bin/env python3
"""Read-only integrity checks for ordinary i386 PE32 executable images."""

import argparse
from collections import Counter
import json
import mmap
from pathlib import Path
import struct
import sys

I386 = 0x014C
PE32 = 0x010B
WRITABLE = 0x80000000
EXECUTABLE = 0x20000000
HIGHLOW = 3
RELOC_WIDTH = {1: 2, 2: 2, HIGHLOW: 4, 4: 2}
MAX_RVA = 1 << 32


class InvalidPE(ValueError):
    """The selected profile cannot safely interpret the image."""


def require(condition, message):
    if not condition:
        raise InvalidPE(message)


def aligned(value, alignment):
    return (value + alignment - 1) // alignment * alignment


def power_of_two(value):
    return value > 0 and not value & (value - 1)


def image_checksum(data, checksum_offset):
    """Fold little-endian 16-bit words, treating the checksum field as zero."""
    sum_words = 0
    for start, stop in ((0, checksum_offset), (checksum_offset + 4, len(data))):
        # A malformed image can have an odd NT header offset; parse() rejects it.
        even_stop = stop - ((stop - start) % 2)
        for offset in range(start, even_stop, 1 << 20):
            chunk = data[offset:min(offset + (1 << 20), even_stop)]
            sum_words += sum(word for (word,) in struct.iter_unpack('<H', chunk))
            sum_words = (sum_words & 0xffff) + (sum_words >> 16)
        if even_stop != stop:
            sum_words += data[even_stop]
    while sum_words >> 16:
        sum_words = (sum_words & 0xffff) + (sum_words >> 16)
    return (sum_words + len(data)) & 0xffffffff


def parse(data):
    n = len(data)

    def read(fmt, offset):
        require(0 <= offset <= n - struct.calcsize(fmt), f'truncated field at file offset 0x{offset:x}')
        return struct.unpack_from(fmt, data, offset)

    require(n >= 0x40 and data[:2] == b'MZ', 'missing or truncated DOS header')
    nt = read('<I', 0x3c)[0]
    require(nt >= 0x40 and nt % 4 == 0 and nt + 24 <= n and data[nt:nt+4] == b'PE\0\0',
            'invalid NT header offset or signature')
    machine, count, _, _, _, optional_size, characteristics = read('<HHIIIHH', nt + 4)
    require(machine == I386, 'unsupported machine (expected i386)')
    require(1 <= count <= 96, 'section count is outside the supported Windows image range (1–96)')
    optional = nt + 24
    start = optional + optional_size
    end = start + 40 * count
    require(optional_size >= 96 and end <= n and read('<H', optional)[0] == PE32,
            'truncated section table or missing PE32 optional header')
    section_align, file_align = read('<II', optional + 32)
    size_image, size_headers, checksum = read('<III', optional + 56)
    directory_count = read('<I', optional + 92)[0]
    require(directory_count <= (optional_size - 96) // 8, 'data directories extend beyond optional header')
    require(power_of_two(section_align) and power_of_two(file_align) and section_align >= file_align,
            'invalid section/file alignment')
    require(section_align == file_align if section_align < 4096 else 512 <= file_align <= 65536,
            'invalid file alignment for this section alignment')
    require(end <= size_headers <= n and size_headers % file_align == 0,
            'SizeOfHeaders is unaligned, truncated, or does not cover the section table')
    sections = []
    mapped = []
    raw_ranges = []
    issues = []
    header_extent = aligned(size_headers, section_align)
    expected_image = header_extent
    for i in range(count):
        offset = start + i * 40
        name_bytes, vs, va, rs, ra, _, _, _, _, flags = read('<8sIIIIIIHHI', offset)
        name = name_bytes.split(b'\0', 1)[0].decode('ascii', errors='backslashreplace')
        label = f'section {i} ({name!r})'
        require(va >= header_extent and va % section_align == 0, f'{label}: invalid virtual address')
        if rs:
            require(ra >= size_headers and ra % file_align == 0 and rs % file_align == 0 and ra + rs <= n,
                    f'{label}: invalid or truncated raw range')
            require(section_align >= 4096 or ra == va, f'{label}: low alignment requires equal raw offset and RVA')
            raw_ranges.append((ra, ra + rs, label))
        if max(vs, rs):
            mapped_end = aligned(va + max(vs, rs), section_align)
            require(mapped_end < MAX_RVA, f'{label}: virtual extent exceeds PE32 image range')
            mapped.append((va, mapped_end, label))
            expected_image = max(expected_image, mapped_end)
        executable = bool(flags & EXECUTABLE)
        writable = bool(flags & WRITABLE)
        if executable and writable:
            issues.append(f'{label}: both executable and writable')
        sections.append(dict(index=i, name=name, virtual_address=va, virtual_size=vs,
                             raw_offset=ra, raw_size=rs, flags=f'0x{flags:08x}',
                             executable=executable, writable=writable))
    for intervals in (sorted(raw_ranges), sorted(mapped)):
        for previous, current in zip(intervals, intervals[1:]):
            require(previous[1] <= current[0], f'overlapping ranges: {previous[2]} and {current[2]}')
    first_raw = min((start for start, _, _ in raw_ranges), default=None)
    header_limit = min(size_headers, first_raw) if first_raw is not None else size_headers
    if size_image != expected_image:
        issues.append(f'SizeOfImage is 0x{size_image:x}; expected 0x{expected_image:x}')
    computed = image_checksum(data, optional + 64)
    if checksum != computed:
        issues.append(f'checksum is 0x{checksum:08x}; expected 0x{computed:08x}')

    backing = [(0, size_headers, 0)] + [
        (s['virtual_address'], s['virtual_address'] + s['raw_size'], s['raw_offset'])
        for s in sections if s['raw_size']
    ]

    def raw_offset(rva, length):
        for low, high, raw in backing:
            if low <= rva and rva + length <= high:
                return raw + rva - low
        raise InvalidPE('relocation directory is not fully file-backed in one mapped range')

    relocs = Counter()
    if directory_count > 5:
        reloc_rva, reloc_size = read('<II', optional + 96 + 5 * 8)
        require(bool(reloc_rva) == bool(reloc_size), 'incomplete relocation directory declaration')
        if reloc_size:
            require(not characteristics & 0x0001, 'relocations declared despite RELOCS_STRIPPED flag')
            cursor = raw_offset(reloc_rva, reloc_size)
            limit = cursor + reloc_size
            while cursor < limit:
                require(limit - cursor >= 8, 'truncated relocation block header')
                page, size_block = read('<II', cursor)
                require(page % 4096 == 0 and page < expected_image and 8 <= size_block <= limit - cursor
                        and size_block % 4 == 0, 'invalid relocation page or block size')
                pos = cursor + 8
                while pos < cursor + size_block:
                    entry = read('<H', pos)[0]
                    pos += 2
                    kind, within = entry >> 12, entry & 0xfff
                    if kind == 0:  # ABSOLUTE is a padding slot, not a fixup.
                        continue
                    require(kind in RELOC_WIDTH, f'unsupported i386 relocation type {kind}')
                    rva = page + within
                    width = RELOC_WIDTH[kind]
                    require(rva + width <= size_headers or any(
                        low <= rva and rva + width <= high for low, high, _ in mapped),
                        f'relocation target 0x{rva:x} is not mapped')
                    if kind == 4:  # HIGHADJ consumes a second, signed addend slot.
                        require(pos < cursor + size_block, 'HIGHADJ relocation lacks its addend slot')
                        pos += 2
                    relocs[kind, rva] += 1
                cursor += size_block

    summary = dict(file_size=n, section_count=count, sections=sections,
                   section_table_end=end, first_raw_offset=first_raw,
                   section_table_slack=(first_raw - end) if first_raw is not None else None,
                   writable_header_budget=header_limit - end,
                   size_of_headers=size_headers, size_of_image=size_image,
                   expected_size_of_image=expected_image, checksum=checksum,
                   computed_checksum=computed, base_relocation_count=sum(relocs.values()),
                   highlow_count=sum(v for (kind, _), v in relocs.items() if kind == HIGHLOW),
                   issues=issues)
    return summary, relocs


def inspect(path):
    with path.open('rb') as f:
        if not f.seek(0, 2):
            raise InvalidPE('empty image')
        with mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
            return parse(data)


def report(image_path, baseline_path):
    result = dict(ok=False, image=None, baseline=None, comparison=None, issues=[])
    parsed = {}
    for key, path in (('image', image_path), ('baseline', baseline_path)):
        if path is None:
            continue
        try:
            summary, relocs = inspect(path)
        except (OSError, ValueError, OverflowError) as exc:
            result['issues'].append(f'{key} {str(path)!r}: {exc}')
            continue
        summary['path'] = str(path)
        result[key] = summary
        parsed[key] = relocs
    if result['image'] is not None:
        result['issues'].extend(result['image']['issues'])
    if 'image' in parsed and 'baseline' in parsed:
        image, baseline = result['image'], result['baseline']
        added = parsed['image'] - parsed['baseline']
        highlow = [dict(rva=f'0x{rva:08x}', count=occurrences)
                   for (kind, rva), occurrences in sorted(added.items()) if kind == HIGHLOW]
        result['comparison'] = dict(
            section_count_delta=image['section_count'] - baseline['section_count'],
            base_relocation_count_delta=image['base_relocation_count'] - baseline['base_relocation_count'],
            highlow_count_delta=image['highlow_count'] - baseline['highlow_count'],
            added_highlow=highlow)
        if highlow:
            result['issues'].append(f'{sum(entry["count"] for entry in highlow)} new HIGHLOW relocation(s)')
    result['ok'] = not result['issues']
    return result


def print_table(result):
    for key in ('image', 'baseline'):
        item = result[key]
        if item is None:
            continue
        print(f'{key.upper()}: {item["path"]}')
        print(f"  Sections       : {item['section_count']}")
        print(f"  Raw-offset slack / declared header budget: {item['section_table_slack']} / {item['writable_header_budget']} bytes")
        print(f"  SizeOfImage    : 0x{item['size_of_image']:x} (expected 0x{item['expected_size_of_image']:x})")
        print(f"  PE checksum    : 0x{item['checksum']:08x} (computed 0x{item['computed_checksum']:08x})")
        print(f"  Relocations    : {item['base_relocation_count']} ({item['highlow_count']} HIGHLOW)")
        for section in item['sections']:
            print(f"    {section['index']:2}  {section['name']!r:12}  {section['flags']}  "
                  f"W={int(section['writable'])} X={int(section['executable'])}")
        if key == 'baseline':
            for issue in item['issues']:
                print(f'  BASELINE NOTE: {issue}')
    if result['comparison'] is not None:
        comparison = result['comparison']
        print(f"DELTA: sections {comparison['section_count_delta']:+d}; "
              f"relocations {comparison['base_relocation_count_delta']:+d}; "
              f"HIGHLOW {comparison['highlow_count_delta']:+d}")
        for item in comparison['added_highlow']:
            print(f"  Added HIGHLOW at {item['rva']}: {item['count']}")
    for issue in result['issues']:
        print(f'FAIL: {issue}')
    print('PASS' if result['ok'] else 'FAIL')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('image', type=Path, help='candidate executable image (read-only)')
    parser.add_argument('--baseline', type=Path, help='baseline image for section and relocation comparison')
    parser.add_argument('--format', choices=('table', 'json'), default='table', help='output format (default: table)')
    args = parser.parse_args(argv)
    result = report(args.image, args.baseline)
    if args.format == 'json':
        print(json.dumps(result, indent=2))
    else:
        if hasattr(sys.stdout, 'reconfigure'):
            sys.stdout.reconfigure(errors='backslashreplace')
        print_table(result)
    return 0 if result['ok'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
