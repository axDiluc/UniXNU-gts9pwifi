import hashlib, json, os, sys, tempfile
from pathlib import Path

args = sys.argv[1:]
cwd = Path.cwd()
for arg in args:
    if not arg.endswith('status.c'):
        continue
    path = (cwd / arg).resolve()
    if path.as_posix().endswith('/osfmk/arm64/status.c'):
        base = Path(os.environ.get('RUNNER_TEMP', tempfile.gettempdir()))
        data = json.dumps({'directory': str(cwd), 'file': str(path), 'arguments': args})
        name = hashlib.sha256(data.encode()).hexdigest()[:16]
        fd, filename = tempfile.mkstemp(prefix='x810-status-' + name + '-', suffix='.json', dir=base)
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(data)
        print('X810_STATUS_CAPTURED=1', flush=True)
        break
if not args:
    raise SystemExit('Missing compiler command')
os.execvp(args[0], args)
