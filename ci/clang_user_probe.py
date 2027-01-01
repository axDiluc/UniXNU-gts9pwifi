#!/usr/bin/env python3
"""Compile-only arm64e user-space probe; no execution or device access."""
from pathlib import Path
import subprocess,tempfile
src=r"""#include <ptrauth.h>
struct Probe { int * __ptrauth(ptrauth_key_process_independent_data,1,ptrauth_string_discriminator("probe")) p; };
void store_null(struct Probe *p){p->p=0;}
int *read_ptr(const struct Probe *p){return p->p;}
"""
with tempfile.TemporaryDirectory() as t:
 d=Path(t);c=d/"probe.c";c.write_text(src)
 for fmt in ("ll","s"):
  out=d/("probe."+fmt)
  cmd=["xcrun","--sdk","macosx","clang","-target","arm64e-apple-macos27.3","-O1","-S"]
  if fmt=="ll":cmd+=["-emit-llvm"]
  p=subprocess.run(cmd+[str(c),"-o",str(out)],capture_output=True,text=True)
  print("ARM64E_USER_"+fmt.upper()+"_EXIT="+str(p.returncode))
  if p.returncode:
   print("USER_PROBE_ERROR="+(p.stderr.splitlines() or ["unknown"])[0].replace(str(c),"[probe.c]")[:250])
   raise SystemExit(p.returncode)
  print("USER_PROBE_BYTES="+str(out.stat().st_size))
