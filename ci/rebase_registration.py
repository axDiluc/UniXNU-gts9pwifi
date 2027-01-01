"""Rebase the X810 registration onto the already prepared XNU tree."""
from pathlib import Path
import difflib, hashlib
TEMPLATE_SHA="b78abe7a688edcbc73fd708c6a63b89bcfd1b4719a82fb352a1989548506378c"
MASTER=b"diff --git a/config/MASTER.arm64.gts9pwifi b/config/MASTER.arm64.gts9pwifi\n"
def once(s,a,b):
 if s.count(a)!=1:raise ValueError("Unexpected X810 registration context: "+a[:70])
 return s.replace(a,b,1)
def rebase(work,template):
 raw=Path(template).read_bytes()
 if hashlib.sha256(raw).hexdigest()!=TEMPLATE_SHA:
  raise ValueError("Unexpected generated registration template")
 if raw.count(MASTER)!=1:raise ValueError("Missing unique master patch")
 master=raw[raw.index(MASTER):]
 if master.count(b"diff --git ")!=1:raise ValueError("Unexpected master patch content")
 before=(Path(work)/"makedefs/MakeInc.def").read_bytes()
 if b"\r" in before or b"GTS9PWIFI" in before:
  raise ValueError("Unexpected MakeInc format or existing X810 registration")
 s=before.decode("utf-8")
 after=once(s,"SUPPORTED_ARM64_MACHINE_CONFIGS = BCM2837 ",
              "SUPPORTED_ARM64_MACHINE_CONFIGS = BCM2837 GTS9PWIFI ")
 after=once(after,"MACHINE_FLAGS_ARM64_BCM2837 = -DARM64_BOARD_CONFIG_BCM2837",
  "MACHINE_FLAGS_ARM64_BCM2837 = -DARM64_BOARD_CONFIG_BCM2837\nMACHINE_FLAGS_ARM64_GTS9PWIFI = -DARM64_BOARD_CONFIG_GTS9PWIFI")
 patch="diff --git a/makedefs/MakeInc.def b/makedefs/MakeInc.def\n"
 patch+="".join(difflib.unified_diff(s.splitlines(True),after.splitlines(True),
                    fromfile="a/makedefs/MakeInc.def",tofile="b/makedefs/MakeInc.def"))
 return patch.encode("utf-8")+master
