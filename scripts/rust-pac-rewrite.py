#!/usr/bin/env python3
"""Route the indirect branches of the linked Rust code of an arm64e image through the stripping trampolines.

  rust-pac-rewrite.py IMAGE MAP ARCHIVE_NAME [--retag-uuid]

rustc's arm64e code calls function pointers with a plain blr/br, which faults on the signed pointers the rest of an arm64e process hands
out (drivers/AdrenoMetal/bridge/RustPacBoundary.c). Rewrite indirect calls and tail calls
inside ARCHIVE_NAME to the stripping trampolines before signing. LLVM jump-table branches stay
within the function and must preserve its live registers, including x16."""
import hashlib
import re
import struct
import sys
from pathlib import Path

if len(sys.argv) not in (4, 5) or (len(sys.argv) == 5 and sys.argv[4] != '--retag-uuid'):
    sys.exit(__doc__)
image, link_map, archive = Path(sys.argv[1]), Path(sys.argv[2]).read_text(errors='replace'), sys.argv[3]
data = bytearray(image.read_bytes())

files, text, symbols, part = set(), None, [], None
for line in link_map.splitlines():
    if line.startswith('# Object files:'): part = 'files'; continue
    if line.startswith('# Sections:'): part = 'sections'; continue
    if line.startswith('# Symbols:'): part = 'symbols'; continue
    if line.startswith('# Dead Stripped'): part = None; continue
    if line.startswith('#') or not line.strip(): continue
    if part == 'files':
        m = re.match(r'\[\s*(\d+)\]\s+(.*)$', line)
        if m and archive in m.group(2): files.add(int(m.group(1)))
    elif part == 'sections':
        f = line.split()
        if len(f) >= 4 and f[2] == '__TEXT' and f[3] == '__text': text = (int(f[0], 16), int(f[1], 16))
    elif part == 'symbols':
        m = re.match(r'(0x[0-9A-Fa-f]+)\s+(0x[0-9A-Fa-f]+)\s+\[\s*(\d+)\]\s+(.*)$', line)
        if m: symbols.append((int(m.group(1), 16), int(m.group(2), 16), int(m.group(3)), m.group(4)))
if not files or not text:
    sys.exit('the map names no object of %s or no __TEXT,__text' % archive)
tramp = {}
for address, size, index, name in symbols:
    m = re.fullmatch(r'_nmb_pac_call_x(\d+)', name)
    if m: tramp[int(m.group(1))] = address
if sorted(tramp) != list(range(30)):
    sys.exit('trampolines missing: %s' % sorted(set(range(30)) - set(tramp)))

# __TEXT segment: virtual address to file offset.
ncmds = struct.unpack_from('<I', data, 16)[0]
at, segment, uuid_offset = 32, None, None
for _ in range(ncmds):
    cmd, size = struct.unpack_from('<II', data, at)
    if cmd == 0x19 and data[at + 8:at + 24].rstrip(b'\0') == b'__TEXT':
        vmaddr, vmsize, fileoff = struct.unpack_from('<QQQ', data, at + 24)
        segment = (vmaddr, vmsize, fileoff)
    if cmd == 0x1b and size == 24:  # LC_UUID
        uuid_offset = at + 8
    at += size
vmaddr, vmsize, fileoff = segment
lo, hi = text[0], text[0] + text[1]
def instruction(pc):
    return struct.unpack_from('<I', data, pc - vmaddr + fileoff)[0]


def local_jump_table(pc, reg, start, end):
    # LLVM materializes an in-function ADR label, loads a table offset with
    # a register-indexed load, then adds the offset to the label and branches.
    # Scheduling may place a MOV-immediate to another register before BR.
    add_pc = pc - 4
    if add_pc < start:
        return False
    previous = instruction(add_pc)
    if (previous & 0x7f800000) == 0x52800000 and (previous & 31) != reg:
        add_pc -= 4
    if add_pc - 8 < start:
        return False
    add = instruction(add_pc)
    if add & 0xffe0001f != (0x8b000000 | reg):
        return False
    base = (add >> 5) & 31
    offset = (add >> 16) & 31
    if base == offset or 31 in (base, offset):
        return False
    load = instruction(add_pc - 4)
    load_kind = load & 0xffe00c00
    shift = (add >> 10) & 63
    if (load & 31) != offset or (load_kind, shift) not in (
            (0x38600800, 2),  # LDRB, instruction units
            (0x78600800, 2),  # LDRH, instruction units
            (0xb8a00800, 0),  # LDRSW, byte units
    ):
        return False
    adr_pc = add_pc - 8
    adr = instruction(adr_pc)
    if adr & 0x9f00001f != (0x10000000 | base):
        return False
    displacement = ((adr >> 5) & 0x7ffff) << 2 | ((adr >> 29) & 3)
    if displacement & 0x100000:
        displacement -= 0x200000
    label = adr_pc + displacement
    return start <= label < end and label % 4 == 0


counts = {'blr': 0, 'br': 0, 'x30': 0, 'local': 0}
for address, size, index, name in symbols:
    if index not in files or not lo <= address < hi:
        continue
    for pc in range(address, min(address + size, hi), 4):
        off = pc - vmaddr + fileoff
        word = struct.unpack_from('<I', data, off)[0]
        kind = {0xD63F0000: 'blr', 0xD61F0000: 'br'}.get(word & 0xFFFFFC1F)
        if not kind:
            continue
        reg = (word >> 5) & 31
        if reg == 30:
            counts['x30'] += 1
            continue
        if kind == 'br' and local_jump_table(pc, reg, address, min(address + size, hi)):
            counts['local'] += 1
            continue
        delta = (tramp[reg] - pc) >> 2
        if not -(1 << 25) <= delta < (1 << 25):
            sys.exit('trampoline out of branch range at %#x' % pc)
        struct.pack_into('<I', data, off, (0x94000000 if kind == 'blr' else 0x14000000) | (delta & 0x3FFFFFF))
        counts[kind] += 1
if len(sys.argv) == 5:
    if uuid_offset is None:
        sys.exit('cannot identify the rewritten image without an LC_UUID')
    # The linker UUID predates this pass. Include final code so a rewrite-only
    # change gets a distinct identity in on-device unified logs.
    digest = hashlib.sha256(data[uuid_offset:uuid_offset + 16])
    digest.update(memoryview(data)[lo - vmaddr + fileoff:hi - vmaddr + fileoff])
    identity = bytearray(digest.digest()[:16])
    identity[6] = (identity[6] & 0x0f) | 0x80  # UUID version 8
    identity[8] = (identity[8] & 0x3f) | 0x80  # RFC 9562 variant
    data[uuid_offset:uuid_offset + 16] = identity
image.write_bytes(data)
print('PASS: Rust indirect branches routed through the PAC trampolines: %d blr, %d br, '
      '%d local jump tables and %d x30 left (%d objects)'
      % (counts['blr'], counts['br'], counts['local'], counts['x30'], len(files)))
