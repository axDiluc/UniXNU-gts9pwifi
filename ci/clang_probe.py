"""Compile-only arm64 kernel target probe. Not a full XNU build."""
from pathlib import Path
import subprocess, tempfile
SOURCE = r"""
#if defined(__arm64e__)
#error unexpected_arm64e
#endif
#if __has_feature(ptrauth_calls)
#error unexpected_ptrauth_calls_for_non_pac_profile
#endif
int kernel_target_probe(int value) { return value + 1; }
"""
with tempfile.TemporaryDirectory() as tmp:
    root = Path(tmp)
    source = root / 'probe.c'
    source.write_text(SOURCE, encoding='utf-8')
    for fmt in ('ll', 's'):
        out = root / ('probe.' + fmt)
        cmd = ['xcrun', '--sdk', 'macosx', 'clang', '-target', 'arm64-apple-macos27.3', '-mkernel', '-O1', '-S']
        if fmt == 'll':
            cmd.append('-emit-llvm')
        result = subprocess.run(cmd + [str(source), '-o', str(out)], capture_output=True, text=True)
        print('ARM64_KERNEL_PROBE_' + fmt.upper() + '_EXIT=' + str(result.returncode))
        if result.returncode:
            print('PROBE_ERROR=' + result.stderr.replace(str(source), '[probe.c]')[:500])
            raise SystemExit(result.returncode)
        print('PROBE_OUTPUT_BYTES=' + str(out.stat().st_size))
