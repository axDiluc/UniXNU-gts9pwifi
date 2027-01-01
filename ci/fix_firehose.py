"""Select the correct firehose SDK for the pinned experimental X810 build."""
from pathlib import Path
import hashlib, sys

REL = 'scripts/build-firehose.sh'
ORIGINAL_SHA = '344ed028527d05fe4fdc1b009eadcb14dc1b258bf7e4e80886882f13ed62b9b6'

def once(s, old, new):
    if s.count(old) != 1:
        raise ValueError('Unexpected firehose build marker; refusing')
    return s.replace(old, new, 1)

def transform(raw):
    if hashlib.sha256(raw).hexdigest() != ORIGINAL_SHA:
        raise ValueError('Unexpected upstream firehose script; refusing')
    s = raw.decode('utf-8')
    s = once(s, 'if [ "$(uname -s)" = Linux ]; then\n',
        'if [ "$(uname -s)" = Linux ]; then\n'
        '  if [ "${UNIXNU_XNU_TARGET:-ios}" = macosx ]; then\n'
        '    echo "macOS firehose requires the Xcode macOS SDK on this candidate" >&2\n'
        '    exit 1\n'
        '  fi\n')
    s = once(s, 'else\n  xcodebuild install -project .cache/libdispatch-work/libdispatch.xcodeproj',
        'else\n'
        '  if [ "${UNIXNU_XNU_TARGET:-ios}" = macosx ]; then\n'
        '    sdk=macosx\n'
        '    deployment=("MACOSX_DEPLOYMENT_TARGET=27.3")\n'
        '  else\n'
        '    sdk=iphoneos\n'
        '    deployment=("IPHONEOS_DEPLOYMENT_TARGET=$IOS_VERSION")\n'
        '  fi\n'
        '  xcodebuild install -project .cache/libdispatch-work/libdispatch.xcodeproj')
    s = once(s, '-configuration Release -sdk iphoneos -jobs',
             '-configuration Release -sdk "$sdk" -jobs')
    s = once(s, 'ARCHS="$ARCH" VALID_ARCHS="$ARCH" ONLY_ACTIVE_ARCH=NO IPHONEOS_DEPLOYMENT_TARGET="$IOS_VERSION"',
             'ARCHS="$ARCH" VALID_ARCHS="$ARCH" ONLY_ACTIVE_ARCH=NO "${deployment[@]}"')
    return s.encode('utf-8')

def apply(root):
    p = Path(root).resolve() / REL
    data = transform(p.read_bytes())
    p.write_bytes(data)
    return hashlib.sha256(data).hexdigest()

if __name__ == '__main__':
    print('FIREHOSE_SCRIPT_SHA256=' + apply(sys.argv[1]))
