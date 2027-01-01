#!/usr/bin/env python3
from pathlib import Path
import hashlib,json,os,subprocess
here=Path(__file__).resolve().parent
ids=json.loads((here/"header-path-ids.json").read_text())
sdk=Path(subprocess.check_output(["xcrun","--sdk","macosx","--show-sdk-path"],text=True).strip())
framework=sdk/"System/Library/Frameworks/Kernel.framework/Versions/A"
found={}
for kind in ("Headers","PrivateHeaders"):
 base=framework/kind
 if not base.is_dir():continue
 for p in base.rglob("*"):
  if not p.is_file():continue
  rel="System/Library/Frameworks/Kernel.framework/Versions/A/"+kind+"/"+p.relative_to(base).as_posix()
  key=hashlib.sha256(rel.encode()).hexdigest()
  if key in ids:found[key]=hashlib.sha256(p.read_bytes()).hexdigest()
print("SDK_VERSION="+subprocess.check_output(["xcrun","--sdk","macosx","--show-sdk-version"],text=True).strip())
print("SDK_BUILD="+subprocess.check_output(["xcrun","--sdk","macosx","--show-sdk-build-version"],text=True).strip())
print("SDK_HEADER_HASHES="+json.dumps({k:found.get(k) for k in ids},sort_keys=True))
hits=[]
for root,dirs,files in os.walk(sdk,followlinks=False):
 if "Image4_V2" in Path(root).parts:
  hits.extend((Path(root)/f).relative_to(sdk).as_posix() for f in files if f in ("Nonce.h","Context.h"))
print("IMAGE4_V2_NONCE_CONTEXT="+json.dumps(hits[:100]))