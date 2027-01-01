"""Guarded SoC patch selection for the non-bootable X810 kernel diagnostic."""
from pathlib import Path
import hashlib,sys
SOURCE_SHA="e6c768618a784c7e7ce36c710afcd83b4d35e8b19c252e830ac0085b0b55d6b2"
MARK="    return result\n\n\ndef prepare("
INSERT='''    if os.environ.get("UNIXNU_X810_MINIMAL_DIAGNOSTIC") == "1":
        board = ctx.board.get("board", {})
        if (ctx.schema_version != 2 or board.get("name") != "gts9pwifi"
                or board.get("os_profile") != "macos-27.3-26C5035r"
                or not getattr(ctx.args, "skip_prelink", False)):
            raise Error("X810 diagnostic patch selection requires the matching native-only target")
        omitted = (ctx.profile_roots["soc"] / "patches/xnu/native-smp-secondary.patch").resolve()
        raw = omitted.read_bytes()
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\\0" + raw).hexdigest()
        if blob != "a757f29830c50cddeefa1b10d5e8902ac704da10" or result.count(omitted) != 1:
            raise Error("Unexpected SM8550 diagnostic patch input")
        result.remove(omitted)
        log("X810 diagnostic: omitted SoC native-smp-secondary.patch; SMP unverified")
'''
def transform(raw):
 if hashlib.sha256(raw).hexdigest()!=SOURCE_SHA:raise ValueError("Unexpected upstream patch planner")
 text=raw.decode("utf-8")
 if text.count(MARK)!=1:raise ValueError("Unexpected patch planner marker")
 text=text.replace(MARK,INSERT+MARK,1)
 prepare_marker="\n\ndef prepare(ctx, modules, env=None):"
 apply_helper="""

def apply_selected(ctx, work, path):
    if (os.environ.get("UNIXNU_X810_MINIMAL_DIAGNOSTIC") == "1"
            and path.resolve() == (ctx.device / "patches/xnu/diagnostic-registration.patch").resolve()):
        import runpy
        helper = runpy.run_path(str(ctx.device / "ci/rebase_registration.py"))["rebase"]
        data = helper(work, path)
        with tempfile.TemporaryDirectory(prefix="x810-registration-", dir=work.parent) as directory:
            rebased = Path(directory) / "diagnostic-registration.patch"
            rebased.write_bytes(data)
            git(work, "apply", str(rebased))
        log("X810 diagnostic: rebased registration onto prepared MakeInc.def")
    else:
        git(work, "apply", str(path))
"""
 if text.count(prepare_marker)!=1:raise ValueError("Unexpected prepare marker")
 text=text.replace(prepare_marker,apply_helper+prepare_marker,1)
 signature_marker="    work = ctx.tree / '.cache/xnu-work'"
 signature_add='''    if os.environ.get("UNIXNU_X810_MINIMAL_DIAGNOSTIC") == "1":
        helper = ctx.device / "ci/rebase_registration.py"
        signature["x810_registration_rebase"] = hashlib.sha256(helper.read_bytes()).hexdigest()
'''
 if text.count(signature_marker)!=1:raise ValueError("Unexpected signature marker")
 text=text.replace(signature_marker,signature_add+signature_marker,1)
 apply_marker="                    git(work, 'apply', str(path))"
 if text.count(apply_marker)!=1:raise ValueError("Unexpected apply marker")
 text=text.replace(apply_marker,"                    apply_selected(ctx, work, path)",1)

 old='''    else:
        git(work, "apply", str(path))'''
 new='''    elif (os.environ.get("UNIXNU_X810_MINIMAL_DIAGNOSTIC") == "1"
            and path.resolve() == (ctx.device / "patches/xnu/diagnostic-registration.patch").resolve()):
        import runpy
        helper = runpy.run_path(str(ctx.device / "ci/rebase_registration.py"))["rebase"]
        data = helper(work, path)
        with tempfile.TemporaryDirectory(prefix="x810-registration-", dir=work.parent) as directory:
            rebased = Path(directory) / "diagnostic-registration.patch"
            rebased.write_bytes(data)
            git(work, "apply", str(rebased))
        log("X810 diagnostic: rebased registration onto prepared MakeInc.def")
    else:
        git(work, "apply", str(path))'''
 if text.count(old)!=1:raise ValueError("Unexpected registration apply marker")
 text=text.replace(old,new,1)
 return text.encode()
if __name__=="__main__":
 p=Path(sys.argv[1]).resolve()/"scripts/unixnu/patches.py"
 p.write_bytes(transform(p.read_bytes()))
 print("X810_SOC_DIAGNOSTIC_GUARD=1")
