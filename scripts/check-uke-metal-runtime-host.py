#!/usr/bin/env python3
"""Test the exact Uke runtime with separate consumer-contract test fixtures."""
from pathlib import Path
import hashlib,json,os,re,subprocess,sys

ROOT=Path(__file__).resolve().parents[1]
PIN=json.loads((ROOT/'scripts/data/gpu-metal-vulkan-inputs.json').read_text())['translator']['commit']
recipe=(ROOT/'scripts/build-adreno-metal-bridge.py').read_text().split('if PATCHES:')[0]
PATCHES=[ROOT/'drivers/AdrenoMetal/bridge/patches'/name for name in re.findall(r"    '([^']+\.patch)',",recipe)]
CONTRACT=ROOT/'tests/patches/metal-runtime-consumer-contract.patch'
identity=hashlib.sha256(PIN.encode()+b''.join(p.read_bytes() for p in [*PATCHES,CONTRACT])).hexdigest()[:16]
source=ROOT/'.cache/gpu-reference'/('metal2vulkan-uke-tests-'+identity)
base=ROOT/'.cache/gpu-reference/metal2vulkan'
if not source.exists():
    subprocess.run(['git','clone','--shared','--no-checkout',str(base.resolve()),str(source)],check=True)
    subprocess.run(['git','-C',str(source),'checkout','--detach',PIN],check=True)
    for patch in [*PATCHES,CONTRACT]:
        subprocess.run(['git','-C',str(source),'apply',str(patch)],check=True)
# The fixture patch may update tests and their reference documentation only.
contract_paths=re.findall(r'^diff --git a/(\S+) b/\1$',CONTRACT.read_text(),re.M)
assert all('/src/tests/' in p or p.endswith(('/README.md','/runtime-floor.json')) for p in contract_paths)
output=ROOT/'build/uke-metal-runtime-host';output.mkdir(parents=True,exist_ok=True)
command=['cargo','+1.98.0','nextest','run','--manifest-path',str(source/'crates/metal2vulkan-runtime/Cargo.toml'),
         '--lib','--target-dir',str(ROOT/'build/upstream-seven-runtime-tests')]
log=output/'runtime-tests.log'
with log.open('w') as stream:
    result=subprocess.run(command,env=dict(os.environ,CARGO_BUILD_JOBS='2'),stdout=stream,stderr=subprocess.STDOUT)
report=dict(translator=PIN,fixture_identity=identity,production_patches=[p.name for p in PATCHES],
            contract_sha256=hashlib.sha256(CONTRACT.read_bytes()).hexdigest(),source=str(source),
            passed=result.returncode==0,exit_code=result.returncode)
(output/'report.json').write_text(json.dumps(report,indent=2)+'\n')
print(log.read_text()[-2500:])
sys.exit(result.returncode)
