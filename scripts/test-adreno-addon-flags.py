#!/usr/bin/env python3
"""Check the actual plugin flag reader across persistent addon 1 -> 0 updates."""
from pathlib import Path
import shutil
import subprocess
import tempfile
core=Path(__file__).resolve().parents[1]
source=(core/'drivers/AdrenoMetal/NativeAdrenoMetalPlugin.mm').read_text()
a=source.index('static bool requestedFlag(');b=source.index('\n}',a)+2
function=source[a:b]
with tempfile.TemporaryDirectory(prefix='adreno-addon-flags-') as tmp:
    root=Path(tmp);cpp=root/'test.cpp';exe=root/'test'
    cpp.write_text('''#include <cstdio>
#include <initializer_list>
#include <cstring>
#include <cassert>
#include <unistd.h>
static bool requestedPath(const char *name,char *path,size_t size) {snprintf(path,size,"%s",name);return access(path,R_OK)==0;}
'''+function+'''
static void put(const char *name,const char *value) {FILE*f=fopen(name,"w");assert(f);fputs(value,f);fclose(f);}
int main() {
 for (const char* name:{"NativeAdrenoMetal.ds-feedback","NativeAdrenoMetal.ds-shared-disabled"}) {
  assert(!requestedFlag(name));put(name,"1\\n");assert(requestedFlag(name));
  put(name,"0\\n");assert(!requestedFlag(name));put(name,"");assert(!requestedFlag(name));
  put(name,"x\\n");assert(!requestedFlag(name));put(name,"1\\n");assert(requestedFlag(name));
 }
}
''')
    subprocess.run([shutil.which('clang++') or 'c++','-std=c++17','-Wall','-Wextra','-Werror',str(cpp),'-o',str(exe)],check=True)
    subprocess.run([str(exe)],cwd=root,check=True)
print('PASS: plugin addon flags read values; persistent 1 -> 0 updates reset both comparison switches')
