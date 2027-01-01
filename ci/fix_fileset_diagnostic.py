"""Adapt only the fileset panic diagnostic in a disposable upstream checkout."""
from pathlib import Path
import hashlib, sys

REL = 'patches/xnu-12377/fileset-unmapped-call.patch'
ORIGINAL_SHA = 'ba41d37493e0fcf2557c5ec57eff2d5790c768b27af63debfe69d5d3e9695f77'

def transform(raw):
    if hashlib.sha256(raw).hexdigest() != ORIGINAL_SHA:
        raise ValueError('Unexpected upstream fileset patch; refusing')
    old = (b'+\tpanic("fileset: original component called an unmapped kernel function from %p (x0 0x%llx x1 0x%llx)",\n'
           b'+\t    __builtin_ptrauth_strip(__builtin_return_address(0), 0), arg0, arg1);\n')
    new = (b'+\tvoid *caller;\n'
           b'+#if __has_feature(ptrauth_calls)\n'
           b'+\tcaller = __builtin_ptrauth_strip(__builtin_return_address(0), 0);\n'
           b'+#else\n'
           b'+\tcaller = __builtin_return_address(0);\n'
           b'+#endif\n'
           b'+\tpanic("fileset: original component called an unmapped kernel function from %p (x0 0x%llx x1 0x%llx)",\n'
           b'+\t    caller, arg0, arg1);\n')
    if raw.count(old) != 1 or raw.count(b'@@ -2577,3 +2577,15 @@') != 1:
        raise ValueError('Unexpected patch context; refusing')
    return raw.replace(old, new, 1).replace(b'@@ -2577,3 +2577,15 @@', b'@@ -2577,3 +2577,21 @@', 1)

def apply(root):
    path = Path(root).resolve() / REL
    before = path.read_bytes()
    after = transform(before)
    path.write_bytes(after)
    return hashlib.sha256(after).hexdigest()

if __name__ == '__main__':
    print('FILESET_DIAGNOSTIC_PATCH_SHA256=' + apply(sys.argv[1]))
