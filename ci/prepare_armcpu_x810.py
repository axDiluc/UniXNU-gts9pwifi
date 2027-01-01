from pathlib import Path
import hashlib,os,sys,struct
DRIVER_SHA="96300386eca49befa23fb8690e7adf7b0c4469a8283716155a45aa1a658fb842"
HEADERS={"ArmCpuSleep.h":"dc56ff252cd5b62395ec78416ac8841faa935e397e491499013a0e6660b4a0a5",
         "ArmCpuPsciIdle.h":"93b2c75032a9d80062d306d57fae3d43c9027eef535c03883a0c7f2417147a6d"}
BUILDER_SHA="c5ed63ac03dc15aa006e491cc3809641323b28d103b6daf15be28513343511d6"
GUARD="#if !defined(X810_DIAGNOSTIC_NO_OPTIONAL_IDLE) || !X810_DIAGNOSTIC_NO_OPTIONAL_IDLE\n"
def sha(b):return hashlib.sha256(b).hexdigest()
def wrap(s,start,end):
 if s.count(start)!=1 or s.count(end)!=1:raise ValueError("Unexpected ArmCpu marker")
 a=s.index(start);b=s.index(end,a)
 return s[:a]+GUARD+s[a:b]+"#endif\n"+s[b:]
def transform_driver(raw):
 if sha(raw)!=DRIVER_SHA:raise ValueError("Unexpected pinned ArmCpu.cpp")
 s=raw.decode("utf-8")
 s=wrap(s,'extern "C" boolean_t (*arm64_platform_idle_enter_hook)',
          'extern "C" void ml_arm_sleep')
 s=wrap(s,'static bool gPsciIdleHvc = false;\n','static volatile uint32_t gPsciIdleMode')
 s=wrap(s,'    unsigned psciIdle = 0;\n','  }\n  cpuName = OSSymbol::withCStringNoCopy')
 s=wrap(s,'boolean_t ArmCpu::psciIdleEnter (','// A core back through the reset vector after a PSCI power-down:')
 return s.encode("utf-8")
def prepare(source,out):
 source=Path(source);out=Path(out)
 if source.name!="ArmCpu.cpp":raise ValueError("Unexpected driver filename")
 raw=source.read_bytes()
 for name,digest in HEADERS.items():
  if sha((source.parent/name).read_bytes())!=digest:raise ValueError("Unexpected pinned "+name)
 generated=transform_driver(raw)
 out.mkdir(parents=True,exist_ok=True)
 target=out/"ArmCpu.cpp"
 if not target.exists() or target.read_bytes()!=generated:target.write_bytes(generated)
 # Preserve quoted-include resolution against the exact verified inputs.
 for name in HEADERS:
  content=(source.parent/name).read_bytes()
  dest=out/name
  if not dest.exists() or dest.read_bytes()!=content:dest.write_bytes(content)
 return target

# Mach-O object audit. Never infer that weak imports are linkable on XNU.
WATCH={"_arm64_platform_idle_enter_hook","_arm64_platform_idle_resume_hook",
       "_native_external_display_active","_native_legacy_panel_off",
       "_sheng_sched_has_active_gpu_render","_sheng_system_sleeping"}
def undefined_symbols(data):
 if len(data)<32:raise ValueError("Truncated Mach-O header")
 magic,cpu,sub,kind,ncmds,cmdbytes,flags,reserved=struct.unpack_from("<IiiIIIII",data)
 if magic!=0xfeedfacf or cpu!=0x100000c or kind!=1 or ncmds>65536 or 32+cmdbytes>len(data):
  raise ValueError("Expected arm64 Mach-O object")
 pos=32; table=None
 for _ in range(ncmds):
  if pos+8>32+cmdbytes:raise ValueError("Truncated load command")
  cmd,size=struct.unpack_from("<II",data,pos)
  if size<8 or pos+size>32+cmdbytes:raise ValueError("Invalid load command")
  if cmd==2:
   if size<24 or table is not None:raise ValueError("Invalid symbol table")
   _,_,symoff,nsyms,stroff,strsize=struct.unpack_from("<IIIIII",data,pos)
   table=(symoff,nsyms,stroff,strsize)
  pos+=size
 if table is None:raise ValueError("Missing symbol table")
 symoff,nsyms,stroff,strsize=table
 if nsyms>1000000 or symoff+16*nsyms>len(data) or stroff+strsize>len(data):
  raise ValueError("Invalid symbol bounds")
 strings=data[stroff:stroff+strsize];out=set()
 for i in range(nsyms):
  strx,typ,sect,desc,value=struct.unpack_from("<IBBHQ",data,symoff+16*i)
  if typ&0xe0 or (typ&0x0e)!=0 or not typ&1 or value!=0 or strx==0:continue
  end=strings.find(b"\0",strx)
  if strx>=len(strings) or end<0:raise ValueError("Invalid symbol name")
  out.add(strings[strx:end].decode("ascii","replace"))
 return out
def audit_object(data):
 remaining=sorted(undefined_symbols(data)&WATCH)
 if remaining:
  raise SystemExit("error: X810_ARMCPU_UNEXPECTED_UNDEFINED="+",".join(remaining))
 return True

def transform_builder(raw):
 raw=raw.replace(b"\r\n",b"\n")
 if sha(raw)!=BUILDER_SHA:raise ValueError("Unexpected configured ArmCpu builder")
 s=raw.decode("utf-8")
 mark="source = ROOT / 'drivers' / directory / filename\n"
 if s.count(mark)!=1:raise ValueError("Unexpected builder source marker")
 add="""x810_original_source = None
if identifier == 'ArmCpu':
    import os
    if os.environ.get('UNIXNU_X810_MINIMAL_DIAGNOSTIC') == '1':
        import runpy
        x810_original_source = source
        helper = runpy.run_path(os.environ['UNIXNU_X810_ARMCPU_HELPER'])
        source = helper['prepare'](source, ROOT / 'build/x810-armcpu-diagnostic')
"""
 s=s.replace(mark,mark+add,1)
 mark="command.extend(['-Wall',"
 if s.count(mark)!=1:raise ValueError("Unexpected builder flags marker")
 s=s.replace(mark,"""if x810_original_source is not None:
    command += ['-I', str(x810_original_source.parent), '-DX810_DIAGNOSTIC_NO_OPTIONAL_IDLE=1']
"""+mark,1)
 mark="check_object(destination.read_bytes(), component)\n"
 if s.count(mark)!=1:raise ValueError("Unexpected builder audit marker")
 s=s.replace(mark,mark+"if x810_original_source is not None:\n    helper['audit_object'](destination.read_bytes())\n",1)
 return s.encode("utf-8")
if __name__=="__main__":
 root=Path(sys.argv[1]).resolve()
 p=root/"scripts/build-arm-driver.py"
 p.write_bytes(transform_builder(p.read_bytes()))
 print("X810_ARMCPU_BUILDER_GUARD=1")