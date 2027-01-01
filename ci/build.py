#!/usr/bin/env python3
from pathlib import Path
import os,re,signal,subprocess,sys,tempfile
u=Path(sys.argv[1]);d=Path(sys.argv[2])
cmd=["./unixnu","build","kernel","--skip-prelink","--os","macos-27.3-26C5035r","-D",str(d),"-j","3"]
with tempfile.TemporaryFile(mode="w+b") as log:
 p=subprocess.Popen(cmd,cwd=u,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
 try:rc=p.wait(timeout=2700)
 except subprocess.TimeoutExpired:
  os.killpg(p.pid,signal.SIGTERM)
  try:p.wait(timeout=15)
  except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
  rc=124
 log.seek(0);lines=log.read().decode("utf-8","replace").splitlines()
print("KERNEL_BUILD_EXIT="+str(rc))
shown=0
for idx,line in enumerate(lines):
 if re.search(r"(?:fatal )?error:|^Error:|^error:|unknown component|Build inputs missing|Traceback|No such file|^ld:|^unixnu:|^usage: unixnu",line,re.I):
  line=re.sub(r"https?://\S+","[url]",line)
  line=re.sub(r"(?:/Users/runner|/Applications|/Library|/private|/opt/homebrew)/[^\s:]+",lambda m:"[path]/"+m.group(0).rsplit("/",1)[-1],line)
  line=re.sub(r"(?i)(token|password|secret|authorization)[=: ]+\S+",r"\1=[redacted]",line)
  print("DIAGNOSTIC="+line[:350]);shown+=1
  if line.startswith("unixnu: Build inputs missing:"):
   for item in lines[idx+1:idx+101]:
    if not item.startswith("  "):break
    item=item.strip()
    if item.startswith("/"):item=item.rsplit("/",1)[-1]
    if not re.fullmatch(r"[A-Za-z0-9_.+-]+(?:/[A-Za-z0-9_.+-]+)*",item) or len(item)>180:item="[unrecognized]"
    print("MISSING_INPUT="+item)
  if shown==12:break
if rc and not shown:print("DIAGNOSTIC=No recognized compiler/linker diagnostic; raw log withheld.")
raise SystemExit(rc if 0<=rc<=125 else 1)