#!/usr/bin/env python3
"""Append SHA-256 owner entries to a trust bundle without changing its existing modules."""
import argparse
import struct
import uuid
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('input', type=Path)
parser.add_argument('output', type=Path)
parser.add_argument('cdhash', nargs='+')
parser.add_argument('--system-service',
                    help='One signed executable CDHash with the 24A446 owner system-service launch role')
args = parser.parse_args()
data = args.input.read_bytes()
count = struct.unpack_from('<I', data)[0]
starts = list(struct.unpack_from(f'<{count}I', data, 4)) + [len(data)]
modules = [data[starts[i]:starts[i + 1]] for i in range(count)]
hashes = sorted({bytes.fromhex(h) for h in args.cdhash})
assert all(len(h) == 20 for h in hashes), 'CDHashes are 20 bytes'
entries = {digest: bytes([2, 0, 0, 0]) for digest in hashes}
identity = 'org.unixnu.owner:' + ''.join(digest.hex() for digest in hashes)
if args.system_service:
    service = bytes.fromhex(args.system_service)
    if service not in entries:
        parser.error('the service CDHash must be included in this module')
    for module in modules:
        version, _, entry_count = struct.unpack_from('<I16sI', module)
        if version != 2 or len(module) != 24 * (entry_count + 1):
            parser.error('the system-service role requires a complete version-2 trust bundle')
        if any(module[at:at + 20] == service for at in range(24, len(module), 24)):
            parser.error('the service CDHash already has a launch role')
    # The existing 24A446 service policy uses role 5. Bundle and data hashes keep role 0.
    entries[service] = bytes([2, 0, 5, 0])
    identity += ':system-service:' + service.hex()
ident = uuid.uuid5(uuid.NAMESPACE_URL, identity).bytes
modules.append(struct.pack('<I16sI', 2, ident, len(hashes)) + b''.join(h + entries[h] for h in hashes))
cursor, offsets = 4 + 4 * len(modules), []
for m in modules:
    offsets.append(cursor)
    cursor += len(m)
args.output.write_bytes(struct.pack(f'<{len(modules) + 1}I', len(modules), *offsets) + b''.join(modules))
print(f'{args.output}: {count} -> {len(modules)} modules, last has {len(hashes)} hashes')
