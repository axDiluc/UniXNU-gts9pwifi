#!/usr/bin/env python3
"""Configure a disposable public-source CI checkout. Never access a device."""
from pathlib import Path
import difflib,hashlib,shutil,subprocess,sys,tempfile,urllib.request
u,sheng,device=map(lambda p:Path(p).resolve(),sys.argv[1:4])
def replace(s,a,b):
 if s.count(a)!=1:raise RuntimeError("Unexpected public source marker: "+a[:80])
 return s.replace(a,b)
for name in ("fetch-sheng-dts.py","build-gop-legacy-display-27.py","prepare-sheng-gmu.py",
 "prepare-sheng-gpu-smmu.py","prepare-sheng-gmu-votes.py","build-adreno740-kits.py","legacy-display-26C5035r.json",
 "build-sheng-audio-hal.py","stage-video-firmware.py","stage-devauth-firmware.py"):
 dst=device/"scripts"/name;dst.parent.mkdir(parents=True,exist_ok=True)
 shutil.copyfile(sheng/"scripts"/name,dst)
# Generate a machine-name registration patch from pinned public XNU sources.
pin="ac9718fb1af618d5ce8678d0dc6e8a58f252216f"
patches=[u/"patches/xnu-12377/bcm2837-machine-config.patch",u/"patches/xnu-12377/no-apple-cpu-counters.patch",
 u/"profiles/os/macos-27.3-26C5035r/patches/xnu-12377/macos-machine-config.patch"]
expected=["aee609b3a399a34aecd1fdff8a96622ab520b531bc981a9bd8e1f45c458e3adf",
 "3d1a22541d38519be6fac6e9ef5b795d35bcfba2cfb4181e0dce1d0fa3ec75df",
 "742dcded530a5ea7fa73e74959b5d0e42186c94776312cec90872a334a7c7362"]
assert [hashlib.sha256(p.read_bytes()).hexdigest() for p in patches]==expected
with tempfile.TemporaryDirectory() as tmp:
 t=Path(tmp);(t/"config").mkdir();(t/"makedefs").mkdir()
 for name in ("config/MASTER","makedefs/MakeInc.def"):
  url=f"https://raw.githubusercontent.com/apple-oss-distributions/xnu/{pin}/{name}"
  with urllib.request.urlopen(url,timeout=45) as r:(t/name).write_bytes(r.read())
 for p in patches:
  subprocess.run(["git","apply","--include=config/MASTER.arm64.bcm2837","--include=makedefs/MakeInc.def",str(p)],cwd=t,check=True)
 m=t/"makedefs/MakeInc.def";before=m.read_text()
 after=replace(before,"SUPPORTED_ARM64_MACHINE_CONFIGS = BCM2837 ","SUPPORTED_ARM64_MACHINE_CONFIGS = BCM2837 GTS9PWIFI ")
 after=replace(after,"MACHINE_FLAGS_ARM64_BCM2837 = -DARM64_BOARD_CONFIG_BCM2837",
  "MACHINE_FLAGS_ARM64_BCM2837 = -DARM64_BOARD_CONFIG_BCM2837\nMACHINE_FLAGS_ARM64_GTS9PWIFI = -DARM64_BOARD_CONFIG_GTS9PWIFI")
 master=(t/"config/MASTER.arm64.bcm2837").read_text()+"\n#ifdef SOC_CONFIG_gts9pwifi\noptions GTS9PWIFI\noptions SM8550\n#endif\n"
 patch="diff --git a/makedefs/MakeInc.def b/makedefs/MakeInc.def\n"+"".join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile="a/makedefs/MakeInc.def",tofile="b/makedefs/MakeInc.def"))
 patch+="diff --git a/config/MASTER.arm64.gts9pwifi b/config/MASTER.arm64.gts9pwifi\nnew file mode 100644\n"
 patch+="".join(difflib.unified_diff([],master.splitlines(True),fromfile="/dev/null",tofile="b/config/MASTER.arm64.gts9pwifi"))
 (device/"patches/xnu/diagnostic-registration.patch").write_text(patch)
subprocess.run([sys.executable, str(device/"ci/select_arm64_profile.py"), str(u)], check=True)
subprocess.run([sys.executable, str(device/"ci/fix_fileset_diagnostic.py"), str(u)], check=True)
# Only edit this disposable checkout; no changes to the upstream repository.
for p in (u/"scripts").rglob("*"):
 if not p.is_file() or p.suffix not in (".py",".sh"):continue
 try:s=p.read_text()
 except UnicodeDecodeError:continue
 old=s
 s=s.replace("DEVELOPMENT_ARM64_BCM2837","DEVELOPMENT_ARM64_GTS9PWIFI")
 s=s.replace("mach.development.bcm2837.unstripped","kernel.development.gts9pwifi.unstripped")
 if s!=old:p.write_text(s)
p=u/"scripts/build-xnu-4k-baseline.sh";s=p.read_text()
assert s.count("MACHINE_CONFIGS=BCM2837")==2
s=s.replace("MACHINE_CONFIGS=BCM2837","MACHINE_CONFIGS=GTS9PWIFI PLATFORM=MacOSX")
s=replace(s,'SDKROOT="${XNU_SDKROOT:-iphoneos}"','SDKROOT=macosx')
s=replace(s,'DEPLOYMENT_TARGET_FLAGS="-miphoneos-version-min=$IOS_VERSION $XNU_TARGET_DEFINE"',
 'DEPLOYMENT_TARGET_FLAGS="-target arm64-apple-macos27.3 -mmacosx-version-min=27.3 $XNU_TARGET_DEFINE"')
s=replace(s,'DEPLOYMENT_LINKER_FLAGS="-Wl,-ios_version_min,$IOS_VERSION"',
 'DEPLOYMENT_LINKER_FLAGS="-Wl,-macos_version_min,27.3"')
from fix_memory_layout import align_layout
s=align_layout(s)
p.write_text(s)
p=u/"scripts/kernel_target.py";s=p.read_text()
s=replace(s,"TRIPLE = f'{ARCH}-apple-ios{IOS_VERSION}'","TRIPLE = f'{ARCH}-apple-macos27.3'")
s=replace(s,"_major, _minor = (IOS_VERSION.split('.') + ['0'])[:2]","_major, _minor = ('27', '3')")
s=replace(s,"DEPLOYMENT = (2,","DEPLOYMENT = (1,")
p.write_text(s)
p=u/"scripts/xnu_symbols.py";s=p.read_text()
if "if checkpoint.is_file():" in s:s=s.replace("if checkpoint.is_file():","if checkpoint.is_file() and 'GTS9PWIFI' not in OBJ:")
p.write_text(s)
print("CONFIGURED arm64-apple-macos27.3; diagnostic machine registration only")