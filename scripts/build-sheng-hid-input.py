#!/usr/bin/env python3
"""Qualify an owned offline HID source against the unchanged target IOHIDDevice."""
import hashlib,json,os,struct,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'build/sheng-hid-input';OUT.mkdir(exist_ok=True)
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kernel_target import ARCH, IOS_VERSION, TRIPLE
if ARCH != 'arm64' or IOS_VERSION.split('.')[0] != '17':
    # arm64e iPadOS 26+: compile the source driver against the public IOHIDFamily headers. The original IOHIDDevice
    # is linked, and every owned vtable entry's PAC diversity checked, by the device's legacy display builder.
    import importlib.util
    import shutil
    spec = importlib.util.spec_from_file_location('source_storage_headers', ROOT / 'scripts/prepare-storage-headers.py')
    headers = importlib.util.module_from_spec(spec); spec.loader.exec_module(headers)
    storage = (ROOT / 'refer/IOStorageFamily').resolve()
    hid_tree = (ROOT / 'refer/IOHIDFamily').resolve()
    report = headers.prepare(storage, subprocess.check_output(['git', '-C', str(storage), 'rev-parse', 'HEAD'], text=True).strip(),
                             OUT / 'headers')
    include = OUT / 'headers/include'
    for source_dir, relative in ((hid_tree / 'IOHIDFamily', 'IOKit/hid'),
                                 (hid_tree / 'IOHIDSystem/IOKit/hidsystem', 'IOKit/hidsystem')):
        destination = include / relative
        destination.mkdir(parents=True, exist_ok=True)
        for header in sorted(source_dir.glob('*.h')):
            shutil.copyfile(header, destination / header.name)
    # The public IOHIDFamily headers include <IOKit/graphics/IOGraphicsTypes.h> for the IOGraphics types, which
    # the xnu 12377 export headers no longer carry (and the Linux fakeroot never had). Only the named types are
    # needed here; no IOGraphics driver is built.
    graphics = include / 'IOKit/graphics'
    graphics.mkdir(parents=True, exist_ok=True)
    (graphics / 'IOGraphicsTypes.h').write_text('''// SPDX-License-Identifier: BSD-2-Clause-Patent
// Minimal kernel-build shim for the IOHIDFamily headers: the IOGraphics types they name, nothing else.
#pragma once
typedef struct { short x, y; } IOGPoint;
typedef struct { short minx, miny, maxx, maxy; } IOGBounds;
class IOGraphicsDevice;
''')
    sdk = Path(report['sdk']) / 'System/Library/Frameworks/Kernel.framework/Versions/A/Headers'
    record = json.loads((ROOT / 'build/xnu/ios-obj/DEVELOPMENT_ARM64_BCM2837/iokit/DEVELOPMENT/IOPlatformExpert.cpo.json')
                        .read_text().strip().rstrip(','))
    # Public IOHIDFamily sources ship the DriverKit declaration as IIG input.
    # Generate that declaration with the same tool XNU uses instead of requiring
    # a proprietary SDK header or substituting an ABI-empty stub.
    driverkit = include / 'HIDDriverKit'
    driverkit.mkdir(exist_ok=True)
    shutil.copyfile(hid_tree / 'IOHIDFamily/IOHIDDeviceTypes.h', driverkit / 'IOHIDDeviceTypes.h')
    prelude = driverkit / 'iig-kernel-types.h'
    prelude.write_text('#define KERNEL 1\n#include <stdint.h>\n#include <stddef.h>\n'
                       '#include <IOKit/IOTypes.h>\n#include <mach/port.h>\n'
                       '#include <HIDDriverKit/IOHIDDeviceTypes.h>\n#undef KERNEL\n')
    iig_includes, index = [], 0
    arguments = record['arguments']
    while index < len(arguments):
        if arguments[index] in ('-I', '-isystem', '-idirafter', '-isysroot'):
            path = Path(arguments[index + 1])
            path = path if path.is_absolute() else Path(record['directory']) / path
            iig_includes += [arguments[index], str(path)]
            index += 2
        elif arguments[index].startswith('-I'):
            iig_includes.append(arguments[index]); index += 1
        else:
            index += 1
    iig = os.environ.get('IIG')
    iig_command = ([iig] if iig else ['xcrun', 'iig']) + ['--def', str(hid_tree / 'HIDDriverKit/IOHIDDevice.iig'),
                   '--header', str(driverkit / 'IOHIDDevice.h'),
                   '--impl', str(driverkit / 'IOHIDDevice.iig.cpp'), '--framework-name', 'HIDDriverKit',
                   '--', '-x', 'c++', '-std=gnu++2b', '-D__IIG=1', '-DDRIVERKIT_PRIVATE=1',
                   '-DPRIVATE_WIFI_ONLY=1', '-D__LP64__=1', '-ffreestanding', '-I' + str(include),
                   *iig_includes, '-I' + str(ROOT / '.cache/fakeroot/usr/include'),
                   '-include', str(prelude)]
    (OUT / 'IOHIDDevice.iig.command.json').write_text(json.dumps(iig_command, indent=2) + '\n')
    subprocess.run(iig_command, cwd=record['directory'], check=True)
    source = ROOT / 'drivers/ShengHidInput/NativeHidInput.cpp'
    obj = OUT / 'NativeHidInput.o'
    command, arguments, index, replaced = [], record['arguments'], 0, False
    while index < len(arguments):
        value = arguments[index]
        if value == record['file']:
            command.append(str(source)); replaced = True
        elif value == '-o':
            command += ['-o', str(obj)]; index += 1
        elif value in ('-MF', '-MT', '-MQ', '-MJ'):
            index += 1
        elif value == '-Xclang' and arguments[index + 1].startswith('-W'):
            index += 1
        elif not value.startswith('-W'):
            command.append(value)
        index += 1
    if not replaced:
        raise SystemExit('Kernel compilation record does not contain its source argument')
    # The fileset places native code before a fixed data address in the stock collection.
    command += ['-Oz', '-Wall', '-Wextra', '-Werror', '-Wno-unused-parameter', '-Wno-c99-designator',
                '-Wno-reorder-init-list', '-Wno-deprecated-enum-enum-conversion', '-Wno-unnecessary-virtual-specifier',
                '-I', str(ROOT / '.cache/xnu-work/osfmk'), '-DNATIVE_HID_SOURCE_API=1',
                '-I', str(include), '-idirafter', str(sdk)]
    (OUT / 'NativeHidInput.command.json').write_text(json.dumps([str(part) for part in command], indent=2) + '\n')
    result = subprocess.run([str(part) for part in command], cwd=record['directory'], text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    (OUT / 'NativeHidInput.log').write_text(result.stdout)
    if result.returncode:
        raise SystemExit(result.stdout[-4000:])
    objcopy = shutil.which('llvm-objcopy') or '/opt/unixnu-linux/llvm/bin/llvm-objcopy'
    late = OUT / 'NativeHidInput.late.o'
    subprocess.run([objcopy, '--remove-section=__DATA,__mod_init_func',
                    '--globalize-symbol=__GLOBAL__sub_I_NativeHidInput.cpp', str(obj), str(late)], check=True)
    archive = OUT / 'libShengHidInput.a'
    archive.unlink(missing_ok=True)
    subprocess.run(['xcrun', 'ar', 'rcs', str(archive), str(late)], check=True)
    print(f'build-sheng-hid-input: {archive} (arm64e source only; the display builder binds the original class)')
    raise SystemExit(0)
sys.path.insert(0,str(ROOT/'kits/XnuPrelink'))
from native_prelink import macho,backed_offset,exports

def run(cmd,**kw):return subprocess.check_output([str(x) for x in cmd],timeout=90,**kw)
def require(value,why):
    if not value:raise SystemExit(why)
# The original reference candidate (v9) is the exact pinned carrier. If it is gone (build products are pruned), any later candidate
# built from the same original components is accepted: it must match its own plan and carry the same original IOHIDFamily
# instruction hash; every instruction/ABI check below still runs against it.
V9_SHA='df5d6ebda4d0cb2faea663e6bb393e6e12fcf9f52a197ffd58e6f75274a076ab'
HID_TEXT_SHA='7e4c5104814f2e773d5be13d092dec53ee44ba5a61a81264b229780406e86b72'
p=ROOT/'build/xnu-prelink/native-owner-ufs-cpu-desktop-v9-hid-init-candidate.macho'
if not p.exists():
    later=sorted((ROOT/'build/xnu-prelink').glob('native-owner-ufs-cpu-desktop-*-candidate.macho'),key=lambda f:f.stat().st_mtime)
    require(later,'No reference candidate available')
    p=later[-1]
b=p.read_bytes();plan=json.loads(p.with_suffix('.json').read_text());m=macho(b)
require(hashlib.sha256(b).hexdigest()==plan['candidate_sha256'],'Reference candidate matches its plan')
require(plan['candidate_sha256']==V9_SHA or plan['original_executable_sha256']['com.apple.iokit.IOHIDFamily']==HID_TEXT_SHA,'Exact original HID reference candidate')
def read(a,n):
    at=backed_offset(m['segments'],a,n,len(b));return b[at:at+n]
names={n:a for a,ns in exports(b,m).items() for n in ns}
e=next(e for e in plan['extents'] if e['module']=='com.apple.iokit.IOHIDFamily' and e['segment']=='__TEXT_EXEC')
require(hashlib.sha256(read(e['va'],e['size'])).hexdigest()==plan['original_executable_sha256']['com.apple.iokit.IOHIDFamily'],'Complete original HID instructions unchanged')
vptr=0xfffffff005d045c0;methods=struct.unpack('<207Q',read(vptr,207*8))
base=struct.unpack('<168Q',read(names['__ZTV9IOService']+16,168*8))
changed=[i for i in range(168) if methods[i]!=base[i]]
require(changed==[0,1,7,12,14,21,23,76,81,82,86,87,91,92,93,101,132,140],'Exact original HID native-base overrides')
require([i for i,a in enumerate(methods) if a==names['___cxa_pure_virtual']]==[180] and all(methods) and read(vptr+207*8,24)==bytes(24),'Exact original 207-slot abstract device')
# Original C2 calls the actual native IOService C2 through its existing thunk;
# its own vptr store and D2 tail-call remain unchanged.
require(read(0xfffffff004ad94f8,0x20)==bytes.fromhex('fd7bbfa9fd0300912bd90094489100f008011791080000f9fd7bc1a8c0035fd6'),'Original protected constructor and exact vptr store')
require(struct.unpack('<Q',read(0xfffffff005d00f10,8))[0]==names['__ZN9IOServiceC2EPK11OSMetaClass'],'Actual native protected constructor binding')
require(struct.unpack('<Q',read(0xfffffff005d00f18,8))[0]==names['__ZN9IOServiceD2Ev'],'Actual native protected destructor binding')
# Original start passes (self, provider) to slot 168, then (self, &descriptor)
# to pure slot 180 and checks the real returned status/descriptor.
require(read(0xfffffff004ad9aec,0x34)==bytes.fromhex('680240f908a142f9e00313aae10314aa00013fd6680240f9603d003608d142f9e1630091e00313aa00013fd6a02d0035e00f40f9'),'Original handleStart and report-descriptor ABI')
require(methods[181]==0xfffffff004add0c4 and read(0xfffffff004add110,28)==bytes.fromhex('680240f9081543f9e00313aae20316aae30315aae40314aa00013fd6'),'Original handleReport forwards timestamp, report, type and options')
header='''// Generated from the qualified original image; opaque private storage only.
#pragma once
#include <IOKit/IOService.h>
#include <IOKit/IOMemoryDescriptor.h>
class IOHIDDevice : public IOService {
 OSDeclareAbstractStructors(IOHIDDevice)
 unsigned char originalPrivate[0xd0-sizeof(IOService)];
public:
 using IOService::setProperty;
 IOReturn Dispatch(IORPC) override;
 void free() override;
 bool init(OSDictionary *properties=nullptr) override;
 bool setProperty(const OSSymbol *,OSObject *) override;
 bool willTerminate(IOService *,IOOptionBits) override;
 IOReturn configureReport(IOReportChannelList *,IOReportConfigureAction,void *,void *) override;
 IOReturn updateReport(IOReportChannelList *,IOReportUpdateAction,void *,void *) override;
 bool start(IOService *) override;
 void stop(IOService *) override;
 bool handleOpen(IOService *,IOOptionBits,void *) override;
 void handleClose(IOService *,IOOptionBits) override;
 bool handleIsOpen(const IOService *) const override;
 bool matchPropertyTable(OSDictionary *,SInt32 *) override;
 IOReturn message(UInt32,IOService *,void *) override;
 IOReturn newUserClient(task_t,void *,UInt32,OSDictionary *,IOUserClient **) override;
'''
for i in range(168,207):
    if i==171:header+=' virtual OSString *newTransportString() const;\n'
    elif i==173:header+=' virtual OSString *newProductString() const;\n'
    elif i==180:header+=' virtual IOReturn newReportDescriptor(IOMemoryDescriptor **) const=0;\n'
    elif i==181:header+=' virtual IOReturn handleReport(IOMemoryDescriptor *,unsigned,IOOptionBits);\n'
    else:header+=f' virtual __attribute__((deprecated("Unqualified prototype: never call from source"))) void opaque{i}();\n'
header+='};\nstatic_assert(sizeof(IOHIDDevice)==0xd0,"Original device instance size");\n'
(OUT/'OriginalHidDeviceABI.h').write_text(header)
print(run(['python3',ROOT/'scripts/build-arm-driver.py','NativeHidInput'],text=True),end='')
obj=OUT/'NativeHidInput.o';raw=obj.read_bytes();om=macho(raw)
st=next(p for c,p,_ in om['commands'] if c==2);sy,count,strings,_=struct.unpack_from('<4I',raw,st+8);symbols=[]
for i in range(count):
    ix,kind,section,_,va=struct.unpack_from('<IBBHQ',raw,sy+i*16)
    symbols.append((raw[strings+ix:raw.index(b'\0',strings+ix)].decode(),va,kind))
vt=next(va for name,va,_ in symbols if name=='__ZTV14NativeHidInput');relocations={}
for segment in om['segments']:
    for sec in segment['sections']:
        if sec['va']<=vt<sec['va']+sec['size']:
            ro,rc=struct.unpack_from('<2I',raw,sec['command_offset']+56)
            for i in range(rc):
                offset,bits=struct.unpack_from('<2I',raw,ro+i*8)
                if bits>>27&1 and bits>>28==0 and bits>>25&3==3:relocations[sec['va']+offset]=symbols[bits&0xffffff][0]
compiled=[relocations.get(vt+16+i*8) for i in range(207)]
require(all(compiled) and vt+16+207*8 not in relocations,'Compiled exact 207-slot vtable')
bindings={'__ZN11IOHIDDeviceC2EPK11OSMetaClass':0xfffffff004ad94f8,'__ZN11IOHIDDeviceD2Ev':0xfffffff004ad9518,'__ZN11IOHIDDevice10gMetaClassE':0xfffffff006ae6fa0,'__ZTV11IOHIDDevice':vptr-16}
owned=[]
for i,name in enumerate(compiled):
    if name.startswith(('__ZN14NativeHidInput','__ZNK14NativeHidInput')):owned.append(i)
    elif '11IOHIDDevice' in name:bindings[name]=methods[i]
    else:require(i<168 and names.get(name)==methods[i],'Actual inherited native method '+str(i))
require(owned==[0,1,7,14,86,87,111,171,173,180],'Only qualified HID methods overridden')
# This kernel compiler resolves qualified super calls through the original vtable.
undefined={n for n,_,k in symbols if k==1 and '11IOHIDDevice' in n}
require(undefined==set(bindings),'All and only actual original HID imports bound')
asm=OUT/'original-bindings.S';asm.write_text(''.join(f'.globl {n}\n.set {n}, {a:#x}\n' for n,a in sorted(bindings.items())))
sdk=run(['xcrun','--sdk','iphoneos','--show-sdk-path'],text=True).strip()
run(['xcrun','clang','-target',TRIPLE,'-isysroot',sdk,'-c',asm,'-o',OUT/'hid-original-bindings.o'])
llvm=Path(run(['brew','--prefix','llvm'],text=True).strip())/'bin';late=OUT/'NativeHidInput.late.o'
run([llvm/'llvm-objcopy','--remove-section=__DATA,__mod_init_func','--globalize-symbol=__GLOBAL__sub_I_NativeHidInput.cpp',obj,late])
def code(data,image):
    s=next(s for g in image['segments'] for s in g['sections'] if s['name']=='__text');return data[s['fileoff']:s['fileoff']+s['size']]
require(code(raw,om)==code(late.read_bytes(),macho(late.read_bytes())),'Owned code unchanged by deferred metaclass registration')
(OUT/'abi-audit.json').write_text(json.dumps({'reference_candidate_sha256':plan['candidate_sha256'],'original_text_sha256':plan['original_executable_sha256']['com.apple.iokit.IOHIDFamily'],'original_slots':207,'original_instance_size':208,'owned_slots':owned,'bindings':bindings,'runtime_qualified':False,'source_sha256':hashlib.sha256((ROOT/'drivers/ShengHidInput/NativeHidInput.cpp').read_bytes()).hexdigest()},indent=2)+'\n')
print('PASS: original HID instruction identity, base imports, call boundaries and exact owned vtable')
