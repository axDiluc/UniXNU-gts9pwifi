#!/usr/bin/env python3
"""Configure a disposable public-source CI checkout. Never access a device."""
from pathlib import Path
import difflib,hashlib,shutil,subprocess,sys,tempfile,urllib.request
u,device=map(lambda p:Path(p).resolve(),sys.argv[1:3])
def replace(s,a,b):
 if s.count(a)!=1:raise RuntimeError("Unexpected public source marker: "+a[:80])
 return s.replace(a,b)
# Generate from the same pinned preimage and patch order used by offline replay.
from generate_registration import PIN, generate
def read_xnu(name):
 url=f"https://raw.githubusercontent.com/apple-oss-distributions/xnu/{PIN}/{name}"
 with urllib.request.urlopen(url,timeout=45) as r:return r.read()
(device/"patches/xnu/diagnostic-registration.patch").write_bytes(generate(u,read_xnu))
subprocess.run([sys.executable, str(device/"ci/select_arm64_profile.py"), str(u)], check=True)
subprocess.run([sys.executable, str(device/"ci/fix_fileset_diagnostic.py"), str(u)], check=True)
subprocess.run([sys.executable, str(device/"ci/fix_firehose.py"), str(u)], check=True)
subprocess.run([sys.executable, str(device/"ci/fix_soc_patch_plan.py"), str(u)], check=True)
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
subprocess.run([sys.executable, str(device/"ci/prepare_armcpu_x810.py"), str(u)], check=True)
print("CONFIGURED arm64-apple-macos27.3; diagnostic machine registration only")