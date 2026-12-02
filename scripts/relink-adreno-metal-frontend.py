#!/usr/bin/env python3
"""Relink an iPadOS 27 frontend with a recorded, unchanged Rust bridge and Turnip.

--baseline is an existing adreno-metal-plugin27 build directory. Its sibling
adreno-metal-bridge/ios27 must retain the archive and complete source manifest.
Outputs remain under --output; the baseline is preserved for rollback.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--baseline', required=True, type=Path)
parser.add_argument('--output', required=True, type=Path)
args = parser.parse_args()
baseline, output = args.baseline.resolve(), args.output.resolve()
if output.exists():
    parser.error('output already exists; choose a new directory')
sdk = subprocess.check_output(['xcrun', '--sdk', 'iphoneos', '--show-sdk-path'], text=True).strip()
if not Path(sdk).is_dir():
    parser.error('xcrun did not resolve an iPhoneOS SDK directory')
bridge = baseline.parent / 'adreno-metal-bridge/ios27/libadreno_metal_bridge.a'
record = json.loads(bridge.with_suffix('.a.json').read_text())
identity = record['identity']
manifest = json.loads((baseline / 'NativeAdrenoMetal.bundle/gpu-build.json').read_text())
if identity['target'] != 'ios27' or identity['runtime'] != manifest['runtime']:
    parser.error('baseline bridge target/runtime differs from its plugin')
for name, expected in identity['inputs'].items():
    if name.startswith('drivers/AdrenoMetal/'):
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != expected:
            parser.error('Rust bridge source changed: ' + name)
old_component = identity['component']
abi = 'bridge/NativeMetalObjects.h'
old_header = subprocess.check_output(['git', '-C', ROOT / 'drivers/AdrenoMetal', 'show', old_component + ':' + abi])
if old_header != (ROOT / 'drivers/AdrenoMetal' / abi).read_bytes():
    parser.error('C bridge ABI changed; rebuild the Rust bridge')
with bridge.open('rb') as stream:
    if hashlib.file_digest(stream, 'sha256').hexdigest() != record['sha256']:
        parser.error('baseline Rust archive differs from its recorded SHA-256')

output.mkdir(parents=True)
bundle = output / 'NativeAdrenoMetal.bundle'
shutil.copytree(baseline / bundle.name, bundle)
component = subprocess.check_output(['git', '-C', ROOT / 'drivers/AdrenoMetal', 'rev-parse', 'HEAD'], text=True).strip()
source_hash = hashlib.sha256()
for path in sorted((ROOT / 'drivers/AdrenoMetal').rglob('*')):
    if path.is_file() and '.git' not in path.parts and path.relative_to(ROOT / 'drivers/AdrenoMetal').parts[0] != 'tools' and path.suffix in ('.h', '.mm', '.cpp', '.rs', '.patch'):
        source_hash.update(str(path.relative_to(ROOT / 'drivers/AdrenoMetal')).encode())
        source_hash.update(path.read_bytes())
manifest.update(component=component, bridge_component=old_component, metal_source_sha256=source_hash.hexdigest())
(bundle / 'gpu-build.json').write_text(json.dumps(manifest, indent=2) + '\n')

base = ['-target', 'arm64e-apple-ios27.0', '-isysroot', sdk, '-O2', '-g', '-Wall', '-Wextra', '-Werror', '-fstack-protector-strong']
renames = {'_pthread_create': '_nmb_pac_pthread_create', '__tlv_atexit': '_nmb_pac_tlv_atexit',
           '_atexit': '_nmb_pac_atexit', '___cxa_atexit': '_nmb_pac_cxa_atexit',
           '__dyld_register_func_for_add_image': '_nmb_pac_dyld_register_func_for_add_image',
           '__Unwind_Backtrace': '_nmb_pac_Unwind_Backtrace', '_dlsym': '_nmb_pac_dlsym'}
pac_bridge = output / 'libadreno_metal_bridge_pac.a'
subprocess.run(['llvm-objcopy', *[f'--redefine-sym={a}={b}' for a, b in renames.items()], bridge, pac_bridge], check=True)
boundary, pm4 = output / 'RustPacBoundary.o', output / 'AdrenoPM4.o'
subprocess.run(['xcrun', 'clang', *base, '-std=c11', '-I', ROOT / '.cache/mesa-work/include', '-c',
                ROOT / 'drivers/AdrenoMetal/bridge/RustPacBoundary.c', '-o', boundary], check=True)
subprocess.run(['xcrun', 'clang', *base, '-std=c11', '-c', ROOT / 'kits/AdrenoPM4/AdrenoPM4.c', '-o', pm4], check=True)
exe, link_map = bundle / 'NativeAdrenoMetal', output / 'NativeAdrenoMetal.map'
prime_list = baseline.parent / 'prime-list.txt'
prime = [f'-Wl,-sectcreate,__DATA,__primelist,{prime_list}'] if prime_list.is_file() else []
subprocess.run(['xcrun', 'clang++', *base, '-std=c++17', '-fobjc-arc', '-Wno-deprecated-declarations', '-bundle',
                '-DNATIVE_METAL_BUILD_ID="' + source_hash.hexdigest() + '"',
                '-I', ROOT / 'drivers/Adreno740', '-I', ROOT / 'kits/AdrenoPM4', '-I', ROOT / '.cache/mesa-work/include',
                '-I', baseline.parent / 'turnip-smoke', ROOT / 'drivers/AdrenoMetal/NativeAdrenoMetalPlugin.mm',
                ROOT / 'drivers/AdrenoMetal/NativeBridgeMetalFrontend.mm', pm4, pac_bridge, boundary,
                '-Wl,-map,' + str(link_map), '-Wl,-dead_strip', *prime, '-lobjc', '-framework', 'Foundation',
                '-framework', 'Metal', '-framework', 'IOSurface', '-o', exe], check=True)
subprocess.run(['python3', ROOT / 'scripts/rust-pac-rewrite.py', exe, link_map, pac_bridge.name], check=True)
subprocess.run(['strip', '-x', exe], check=True)
symbols = bundle / 'NativeAdrenoMetal.dSYM'
if symbols.exists():
    shutil.move(symbols, output / symbols.name)
subprocess.run(['codesign', '--force', '--sign', '-', '--pagesize', '4096', '--identifier', 'org.blu-sharky.NativeAdrenoMetal', bundle], check=True)
subprocess.run(['codesign', '--verify', '--strict', bundle], check=True)
detail = subprocess.run(['codesign', '--display', '--verbose=4', bundle], capture_output=True, text=True, check=True).stderr
cdhash = re.search(r'^CDHash=([a-f0-9]{40})$', detail, re.M)[1]
assert re.search(r'^Page size=4096$', detail, re.M)
trust = json.loads((baseline / 'trust.json').read_text())
trust.update(cdhash=cdhash, executable_bytes=exe.stat().st_size)
(output / 'trust.json').write_text(json.dumps(trust, indent=2) + '\n')
report = {'component': component, 'bridge_component': old_component, 'runtime': manifest['runtime'],
          'bridge_sha256': record['sha256'], 'plugin_cdhash': cdhash, 'baseline': str(baseline), 'sdk': sdk,
          'turnip_unchanged': (bundle / 'libvulkan_freedreno.dylib').read_bytes() == (baseline / 'NativeAdrenoMetal.bundle/libvulkan_freedreno.dylib').read_bytes()}
(output / 'relink.json').write_text(json.dumps(report, indent=2) + '\n')
print('PASS: frontend relinked; runtime', manifest['runtime'], 'CDHash', cdhash)
