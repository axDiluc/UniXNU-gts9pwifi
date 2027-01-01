"""Opt-in replay of a locally captured XNU status.c compiler invocation."""
import argparse, json, os, re, subprocess, tempfile
from pathlib import Path

def clean_arguments(args):
    if not args:
        raise ValueError('Empty compiler command')
    compiler = Path(args[0]).name
    if not re.fullmatch(r'(?:clang|clang\+\+|cc|clang-[0-9]+)', compiler):
        raise ValueError('Unexpected compiler')
    out = [args[0]]
    takes_value = {'-o', '-MF', '-MT', '-MQ', '-MJ', '-serialize-diagnostics'}
    i = 1
    while i < len(args):
        a = args[i]
        if a in takes_value:
            if i + 1 >= len(args): raise ValueError('Incomplete output flag')
            i += 2
            continue
        if a in {'-c', '-MD', '-MMD', '-MP', '-M', '-MM', '-fsyntax-only'}:
            i += 1
            continue
        if a.startswith(('-save-temps', '-ftime-trace', '-Wp,-M', '-fmodules-cache-path')) or a in {'-Xclang', '-dependency-file'}:
            raise ValueError('Unsupported side-effect or forwarded flag; inspect manually')
        out.append(a)
        i += 1
    return out

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('record', type=Path)
    parser.add_argument('--run', action='store_true', help='Execute compiler; otherwise inspect only')
    args = parser.parse_args()
    record = json.loads(args.record.read_text(encoding='utf-8'))
    source = Path(record['file']).resolve()
    if not source.as_posix().endswith('/osfmk/arm64/status.c'):
        raise SystemExit('Not the XNU arm64 status.c record')
    command = clean_arguments(record['arguments'])
    flags = []
    for i, item in enumerate(command):
        if item in ('-arch', '-target', '--target') and i + 1 < len(command):
            if re.fullmatch(r'[A-Za-z0-9_.+-]+', command[i+1]):
                flags.append(item + '=' + command[i+1])
        elif item == '-mkernel' or re.fullmatch(r'-m(?:arch|cpu)=[A-Za-z0-9_.+-]+', item) or item.startswith('-fptrauth-'):
            flags.append(item)
    print('STATUS_TARGET_FLAGS=' + json.dumps(flags))
    if not args.run:
        print('REPLAY=not requested')
        return
    cwd = record['directory']
    # Use the captured source and its real include paths. Nothing is linked.
    with tempfile.TemporaryDirectory() as tmp:
        marker = Path(tmp) / 'feature.h'
        marker.write_text('#if __has_feature(ptrauth_calls)\n#define X810_PTRAUTH_CALLS 1\n#else\n#define X810_PTRAUTH_CALLS 0\n#endif\n', encoding='utf-8')
        p = subprocess.run(command + ['-include', str(marker), '-E', '-dM'], cwd=cwd, capture_output=True, text=True, timeout=120)
        print('PREPROCESS_EXIT=' + str(p.returncode))
        for line in p.stdout.splitlines():
            if re.match(r'#define (?:X810_PTRAUTH_CALLS|__arm64e__|__PTRAUTH__|HAS_APPLE_PAC|HAS_NATIVE_PAC)(?:\s|$)', line):
                print('FEATURE=' + line[:160])
        c = subprocess.run(command + ['-fsyntax-only'], cwd=cwd, capture_output=True, text=True, timeout=180)
        print('STATUS_SYNTAX_EXIT=' + str(c.returncode))
        for line in c.stderr.splitlines():
            if 'error:' in line:
                print('STATUS_ERROR=' + re.sub(r'[^ ]*/status\.c:', 'status.c:', line)[:220])
                break
if __name__ == '__main__':
    main()
