#!/usr/bin/env python3
from pathlib import Path
import os,re,signal,subprocess,sys,tempfile
u=Path(sys.argv[1]);d=Path(sys.argv[2])
cmd=["./unixnu","build","kernel","--skip-prelink","--os","macos-27.3-26C5035r","-D",str(d),"-j","3"]
with tempfile.TemporaryFile(mode="w+b") as log:
 # This diagnostic is intentionally not a boot or hardware qualification.
 env={**os.environ, "UNIXNU_OUT":str((u/"out").resolve()), "UNIXNU_X810_MINIMAL_DIAGNOSTIC":"1", "UNIXNU_X810_ARMCPU_HELPER":str((d/"ci/prepare_armcpu_x810.py").resolve()), **{key:"0" for key in (
  "XNU_NATIVE_ADRENO","XNU_NATIVE_OFFLINE_GPU","XNU_NATIVE_LEGACY_DISPLAY",
  "XNU_NATIVE_MOBILE_DISPLAY","XNU_NATIVE_UFS","XNU_ADRENO_FIRMWARE_PROBE",
  "XNU_ADRENO_PM4_PROBE","XNU_SMMU4K_PROBE","XNU_CONSTANT_UPLOADS_PROBE")}}
 p=subprocess.Popen(cmd,cwd=u,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
 try:rc=p.wait(timeout=2700)
 except subprocess.TimeoutExpired:
  os.killpg(p.pid,signal.SIGTERM)
  try:p.wait(timeout=15)
  except subprocess.TimeoutExpired:os.killpg(p.pid,signal.SIGKILL);p.wait()
  rc=124
 log.seek(0);lines=log.read().decode("utf-8","replace").splitlines()

# Report only public patch names and a short revision, never raw runner paths.
revisions=[m.group(1) for line in lines if (m:=re.fullmatch(r"== kernel: prepare XNU ([0-9a-f]{12})",line.strip()))]
patches=[m.group(1) for line in lines if (m:=re.fullmatch(r"== kernel: patch ([A-Za-z0-9_.-]+[.]patch)",line.strip()))]
if revisions:print("XNU_PREPARE_REVISION="+revisions[-1])
if patches and rc:print("XNU_LAST_PATCH="+patches[-1])
if revisions and revisions[-1]!="ac9718fb1af6":
 print("XNU_SOURCE_MISMATCH=1")
 rc=1

print("KERNEL_BUILD_EXIT="+str(rc))
# Prefer the full kernel log: upstream only echoes its last 100 lines on failure.
if rc:
 from link_diagnostics import report as report_link_symbols
 logdir=(u/"out"/"gts9pwifi"/"macos-27.3-26C5035r"/"gts9pwifi_macos_candidate"/"logs").resolve()
 root=(u/"out").resolve()
 log_found=False
 if root.is_relative_to(u.resolve()) and logdir.is_relative_to(root):
  for filename,stage in (("kernel.log","kernel"),("kernel-bootstrap.log","bootstrap")):
   path=logdir/filename
   if path.is_file() and path.resolve().is_relative_to(root):
    log_found=True
    with path.open(encoding="utf-8",errors="replace") as stream:
     report_link_symbols(stream,stage=stage)
    break
 if not log_found:report_link_symbols(lines,stage="captured")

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