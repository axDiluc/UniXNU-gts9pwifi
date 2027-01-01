import hashlib, json, os, sys, tempfile
from pathlib import Path

args = sys.argv[1:]
cwd = Path.cwd()
targets = {
    '/osfmk/arm64/status.c': ('status', 'X810_STATUS_CAPTURED'),
    '/osfmk/vm/vm_compressor_backing_store.c': ('layout', 'X810_LAYOUT_CAPTURED'),
}
for arg in args:
    if not arg.endswith('.c'):
        continue
    path = (cwd / arg).resolve()
    for suffix, (kind, label) in targets.items():
        if not path.as_posix().endswith(suffix):
            continue
        base = Path(os.environ.get('RUNNER_TEMP', tempfile.gettempdir()))
        data = json.dumps({'directory': str(cwd), 'file': str(path), 'arguments': args})
        name = hashlib.sha256(data.encode()).hexdigest()[:16]
        fd, filename = tempfile.mkstemp(prefix='x810-' + kind + '-' + name + '-', suffix='.json', dir=base)
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(data)
        print(label + '=1', flush=True)
        break
    else:
        continue
    break
if not args:
    raise SystemExit('Missing compiler command')
os.execvp(args[0], args)
