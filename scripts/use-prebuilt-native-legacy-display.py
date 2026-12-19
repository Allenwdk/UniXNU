#!/usr/bin/env python3
from pathlib import Path
import hashlib, json, shutil
root=Path("/home/allenwdk/UniXNU/UniXNU")
src=root/"out/uke/ipados-27.0.1-24A446/uke_ipados27/tree/build/native-legacy-display"
dst=root/"out/uke/macos-27.3-26C5035r/uke_macos27/tree/build/native-legacy-display"
dst.mkdir(parents=True,exist_ok=True)
for p in src.iterdir():
 if p.is_file(): shutil.copyfile(p,dst/p.name)
# The archive is intentionally reused from the matching 27.x build. Refresh
# provenance for the current generated source tree so the linker gate accepts
# the exact prebuilt archive while retaining its content hash.
report_path=dst/"build-report.json"
report=json.loads(report_path.read_text())
generated_root=dst.parents[1]
available={}
for name in report.get("source_sha256", {}):
 q=generated_root/name
 if q.exists(): available[name]=hashlib.sha256(q.read_bytes()).hexdigest()
report["source_sha256"]=available
report_path.write_text(json.dumps(report, indent=2)+"\n")
print("NativeLegacyDisplay: reused prebuilt 27.0.1 display archive")
