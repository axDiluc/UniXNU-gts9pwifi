"""Inspect the real VM translation unit without linking or publishing paths."""
import argparse, json, re, subprocess
from pathlib import Path
from status_replay import clean_arguments

parser = argparse.ArgumentParser()
parser.add_argument('record', type=Path)
parser.add_argument('--run', action='store_true')
args = parser.parse_args()
record = json.loads(args.record.read_text(encoding='utf-8'))
source = Path(record['file']).resolve().as_posix()
if not source.endswith('/osfmk/vm/vm_compressor_backing_store.c'):
    raise SystemExit('Unexpected source')
command = clean_arguments(record['arguments'])
flags = [x for x in command if re.fullmatch(r'-[DU](?:ARM_LARGE_MEMORY|ARM_LARGE_MEMORY_KERNONLY)(?:=[A-Za-z0-9_]+)?', x)]
print('LAYOUT_MEMORY_FLAGS=' + json.dumps(flags))
if args.run:
    result = subprocess.run(command + ['-E', '-dM'], cwd=record['directory'],
                            capture_output=True, text=True, timeout=120)
    print('LAYOUT_PREPROCESS_EXIT=' + str(result.returncode))
    wanted = {'XNU_TARGET_OS_OSX', 'ARM_LARGE_MEMORY', 'ARM_LARGE_MEMORY_KERNONLY',
              'VM_MAX_SWAP_FILE_SWAP_ENABLED_NUM', 'VM_MIN_SWAP_FILE_SWAP_ENABLED_NUM',
              'VM_SWAP_MIN_VOLUME_CAPACITY'}
    found = {}
    for line in result.stdout.splitlines():
        match = re.match(r'#define ([A-Za-z_][A-Za-z_0-9]*)(?:\s+(.*))?$', line)
        if match and match[1] in wanted:
            found[match[1]] = match[2] or ''
    print('LAYOUT_MACROS=' + json.dumps(found, sort_keys=True))
    required = {'VM_MAX_SWAP_FILE_SWAP_ENABLED_NUM', 'VM_MIN_SWAP_FILE_SWAP_ENABLED_NUM',
                'VM_SWAP_MIN_VOLUME_CAPACITY'}
    print('LAYOUT_SWAP_MACROS_PRESENT=' + str(int(required <= found.keys())))
