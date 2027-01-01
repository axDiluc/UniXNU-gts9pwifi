"""Single deterministic registration generator for CI and offline replay."""
from pathlib import Path
import difflib,hashlib,subprocess,tempfile
PIN="ac9718fb1af618d5ce8678d0dc6e8a58f252216f"
SOURCE_SHA={
 "config/MASTER":"13e798255556e07e07b438a9e71a559c34e2bc35c5602655319a6c28fc6e9845",
 "makedefs/MakeInc.def":"36f6f4ed246da4d26bb4ffb6935de6160a276561c87a7cb8e19aaacc494eb29f"}
PATCHES=[
 ("patches/xnu-12377/bcm2837-machine-config.patch","aee609b3a399a34aecd1fdff8a96622ab520b531bc981a9bd8e1f45c458e3adf"),
 ("patches/xnu-12377/no-apple-cpu-counters.patch","3d1a22541d38519be6fac6e9ef5b795d35bcfba2cfb4181e0dce1d0fa3ec75df"),
 ("profiles/os/macos-27.3-26C5035r/patches/xnu-12377/macos-machine-config.patch","742dcded530a5ea7fa73e74959b5d0e42186c94776312cec90872a334a7c7362")]
def once(s,a,b):
 if s.count(a)!=1:raise ValueError("Unexpected registration context: "+a[:70])
 return s.replace(a,b,1)
def generate(upstream,read_source):
 upstream=Path(upstream)
 sources={n:read_source(n) for n in SOURCE_SHA}
 for n,data in sources.items():
  if hashlib.sha256(data).hexdigest()!=SOURCE_SHA[n]:raise ValueError("Unexpected XNU source: "+n)
 patches=[upstream/n for n,_ in PATCHES]
 for p,(_,expected) in zip(patches,PATCHES):
  if hashlib.sha256(p.read_bytes()).hexdigest()!=expected:raise ValueError("Unexpected patch: "+p.name)
 with tempfile.TemporaryDirectory(prefix="x810-template-") as td:
  t=Path(td);(t/"config").mkdir();(t/"makedefs").mkdir()
  for n,data in sources.items():(t/n).write_bytes(data)
  for p in patches:
   subprocess.run(["git","-c","core.autocrlf=false","apply","--include=config/MASTER.arm64.bcm2837",
                   "--include=makedefs/MakeInc.def",str(p)],cwd=t,check=True)
  # The preimage must be read after the upstream patches, not from pristine XNU.
  before=(t/"makedefs/MakeInc.def").read_text(encoding="utf-8")
  after=once(before,"SUPPORTED_ARM64_MACHINE_CONFIGS = BCM2837 ","SUPPORTED_ARM64_MACHINE_CONFIGS = BCM2837 GTS9PWIFI ")
  after=once(after,"MACHINE_FLAGS_ARM64_BCM2837 = -DARM64_BOARD_CONFIG_BCM2837",
   "MACHINE_FLAGS_ARM64_BCM2837 = -DARM64_BOARD_CONFIG_BCM2837\nMACHINE_FLAGS_ARM64_GTS9PWIFI = -DARM64_BOARD_CONFIG_GTS9PWIFI")
  master=(t/"config/MASTER.arm64.bcm2837").read_text(encoding="utf-8")+"\n#ifdef SOC_CONFIG_gts9pwifi\noptions GTS9PWIFI\noptions SM8550\n#endif\n"
  patch="diff --git a/makedefs/MakeInc.def b/makedefs/MakeInc.def\n"
  patch+="".join(difflib.unified_diff(before.splitlines(True),after.splitlines(True),fromfile="a/makedefs/MakeInc.def",tofile="b/makedefs/MakeInc.def"))
  patch+="diff --git a/config/MASTER.arm64.gts9pwifi b/config/MASTER.arm64.gts9pwifi\nnew file mode 100644\n"
  patch+="".join(difflib.unified_diff([],master.splitlines(True),fromfile="/dev/null",tofile="b/config/MASTER.arm64.gts9pwifi"))
  return patch.encode("utf-8")
