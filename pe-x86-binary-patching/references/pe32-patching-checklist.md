# PE32 Patching Checklist

## Identify what each address means

| Coordinate | Definition | Common failure |
| --- | --- | --- |
| File offset | Byte position in the file being reviewed | Confusing a virtual address with `.seek()` position |
| RVA | Image-relative virtual address | Assuming a section is densely file-backed through its full virtual extent |
| Preferred VA | Preferred image base + RVA | Assuming this is the process address under relocation |
| Runtime VA | Observed module base + RVA | Reusing an observation from another process/context |

The certificate-table directory stores a **file offset**, not an RVA. Do not extend raw
ranges across a certificate, debug data, or overlay without a separate ownership review.
Check imports, exports, delay imports, relocations, TLS, load config, and signatures for
unexpected changes, independently of the section parser. The helper does not audit those
structures except base relocations.

## Layout calculations

1. Use little-endian `e_lfanew` at `0x3c`; confirm the NT signature and i386/PE32 profile.
2. Derive the table start from the actual COFF optional-header size, not a fixed magic offset.
3. The first raw offset is the minimum `PointerToRawData` among sections with nonzero raw size.
4. Raw slack equals first raw offset minus table end; it is unknown if there are no nonempty raw ranges.
5. Use `min(SizeOfHeaders, first_raw_offset)` as the budget boundary when raw data exists, else `SizeOfHeaders`.
6. Confirm that the proposed bytes are unused even when the arithmetic reports enough room.
7. Verify alignment, non-overlap, and nonwrapping file/virtual ranges before reviewing behavior.
8. For the conventional mapped layout checked by the helper, take the maximum of aligned headers and
   section ends aligned from `VirtualAddress + max(VirtualSize, SizeOfRawData)`.
9. Compare computed `SizeOfImage` to the declared value; unsupported layouts require separate analysis.
10. Check new section permission bits, not just names. A writable or executable section need not be readable by its header declaration, so review intended read permission as well.

Illustrative calculation: a section table ending at `0x1b8` with `SizeOfHeaders = 0x200` and
first raw offset `0x400` has `0x248` bytes of physical slack, but only `0x48` bytes in the
declared header span. At most one 40-byte entry fits without another layout change.

## Calling-convention review

| Boundary | Verify |
| --- | --- |
| Caller | All call sites, argument order/width, extension, register/stack split, stack alignment |
| Callee | Preserved registers, relevant flags and floating-point/vector state, exact return shape |
| Stack | Delta at each exit, cleanup owner, exception/early exits and callbacks |
| Data | Struct layout, neighboring fields, lifetime, ownership, allocator boundaries |
| Control flow | Complete instructions, entry edges, normal/error continuations, handling of relative operands |

For common Win32 compiler conventions, `EBX`, `EBP`, `ESI`, and `EDI` are usually nonvolatile and
`EAX`, `ECX`, `EDX` volatile across formal calls. A splice into existing code can have live volatile
registers, subregisters, and flags; inspect the concrete site rather than relying on ABI defaults.
For an indirect or exported method, prove the calling convention from authoritative symbols,
compiler documentation, and/or call-site disassembly before attempting a native call.
Never repurpose undocumented flag or padding bits as scratch state; other callers may read or overwrite them.

## Checksum and relocation semantics

The PE checksum folds little-endian 16-bit words with the checksum field treated as zero,
handles an odd last byte, and adds file length. The tool checks the declared value even for an
image that a specific Windows loader might accept without a checksum. A baseline checksum of
zero or a baseline writable+executable section is displayed as a **baseline note**, not a claim that
it passed candidate policy. Invalid baseline structure blocks the comparison. The checksum is
not a signature or a proof of origin.

Relocation entries are interpreted by type and RVA. `ABSOLUTE` padding does not count;
`HIGHADJ` uses a following addend slot. New `HIGHLOW` is a multiset difference on `(type, RVA)`:
a removal at one RVA and addition at another is flagged even if total counts are equal.
Other changes, including removed relocations and non-`HIGHLOW` additions, still require review.
An absent relocation directory does not establish that new code is position independent.

## Acceptance record

Record immutable input identity; output identities; tool/option versions; scope of permissible
byte changes; intended raw/virtual additions; section permissions; `SizeOfImage`; checksum;
relocation counts and differences; ABI and static disassembly reviews; and runtime tests or gaps.
The dual-build tool compares relative paths literally and includes dotfiles, but ignores empty
folders and filesystem metadata other than inputs required to read stable files. Both tools assume
quiescent, locally trusted inputs and are not a sandbox for adversarial concurrent writers.
Separately prove nonempty output and independent builds; equality is not provenance.
