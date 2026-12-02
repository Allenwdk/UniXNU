from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest


REWRITER = Path(__file__).resolve().parents[2] / 'scripts/rust-pac-rewrite.py'


class RustPacRewriteTests(unittest.TestCase):
    def test_preserves_local_dispatch_but_rewrites_indirect_calls(self):
        # First table is the exact instruction sequence from the Uke compute
        # planner. Second uses byte offsets and an interleaved MOV-immediate.
        cases = {
            0x100: [0x10000089, 0x7868796a, 0x8b0a0929, 0xd61f0120, 0xd65f03c0],
            0x120: [0x1000008a, 0x3868692b, 0x8b0b094a, 0x528005f1, 0xd61f0140, 0xd65f03c0],
            0x140: [0xd63f0120, 0xd61f0140, 0xd61f03c0],
            # Same register sequence with ADR pointing outside this function.
            0x160: [0x10000409, 0x7868796a, 0x8b0a0929, 0xd61f0120],
        }
        data = bytearray(0x400)
        struct.pack_into('<I', data, 16, 2)
        struct.pack_into('<II16sQQQ', data, 32, 0x19, 72, b'__TEXT', 0, len(data), 0)
        struct.pack_into('<II16s', data, 104, 0x1b, 24, b'linker-uuid')
        symbols = []
        for address, words in cases.items():
            struct.pack_into(f'<{len(words)}I', data, address, *words)
            symbols.append(f'{address:#x} {4 * len(words):#x} [ 1] _function_{address:x}')
        symbols.extend(f'{0x200 + 4 * i:#x} 0x4 [ 2] _nmb_pac_call_x{i}' for i in range(30))
        linkmap = ('# Object files:\n[ 1] libfixture.a(member.o)\n[ 2] trampoline.o\n'
                   '# Sections:\n0x100 0x300 __TEXT __text\n# Symbols:\n' + '\n'.join(symbols))
        with tempfile.TemporaryDirectory() as directory:
            image = Path(directory) / 'bundle'
            mapping = Path(directory) / 'bundle.map'
            image.write_bytes(data)
            mapping.write_text(linkmap)
            result = subprocess.run([sys.executable, REWRITER, image, mapping, 'libfixture.a', '--retag-uuid'],
                                    check=True, capture_output=True, text=True)
            patched = image.read_bytes()
        self.assertIn('2 local jump tables', result.stdout)
        self.assertNotEqual(patched[112:128], data[112:128])
        for address in (0x100, 0x120):
            end = address + 4 * len(cases[address])
            self.assertEqual(patched[address:end], data[address:end])
        self.assertEqual(patched[0x148:0x14c], data[0x148:0x14c])
        for pc, register, opcode in ((0x140, 9, 0x94000000),
                                    (0x144, 10, 0x14000000),
                                    (0x16c, 9, 0x14000000)):
            self.assertEqual(struct.unpack_from('<I', patched, pc)[0],
                             opcode | ((0x200 + 4 * register - pc) // 4))


if __name__ == '__main__':
    unittest.main()
