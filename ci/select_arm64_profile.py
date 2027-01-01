from pathlib import Path
import hashlib, sys, tomllib

PROFILE = 'profiles/os/macos-27.3-26C5035r/profile.toml'
ARM_SERIES = 'profiles/arch/arm64/patches/xnu/series'
E_SERIES = 'profiles/arch/arm64e/patches/xnu/series'
PROFILE_SHA = '6b1c6b053d768fb5a7d992f713fe115195f7d6cc4eb6bb922802fe423bfbbe80'
ARM_SHA = '9225f0543400d1c091e71d170e9d2783bc2a7dea0356a3f72a4b4fa110546ccd'
E_SHA = 'c891a476d8b18697dd915b9583b941720f87d7fb48165ec7d4713f951db1402c'
def digest(data):
    return hashlib.sha256(data).hexdigest()

def build_series(raw):
    # Preserve the upstream 12377 patch ordering and dependencies. PAC-related
    # code remains subject to its upstream architecture/feature guards.
    if digest(raw) != E_SHA:
        raise ValueError('Unexpected pinned 12377 patch series; refusing')
    return raw

def select(root):
    root = Path(root).resolve()
    profile = root / PROFILE
    arm_series = root / ARM_SERIES
    e_series = root / E_SERIES
    raw_profile = profile.read_bytes()
    raw_arm = arm_series.read_bytes()
    target_series = build_series(e_series.read_bytes())
    old, new = b'"arch" = "arm64e"', b'"arch" = "arm64"'
    if raw_profile.count(old) == 1 and digest(raw_profile) == PROFILE_SHA:
        target_profile = raw_profile.replace(old, new, 1)
    elif raw_profile.count(new) == 1 and digest(raw_profile.replace(new, old, 1)) == PROFILE_SHA:
        target_profile = raw_profile
    else:
        raise ValueError('Unexpected upstream OS profile; refusing')
    if digest(raw_arm) != ARM_SHA and raw_arm != target_series:
        raise ValueError('Unexpected arm64 patch series; refusing')
    if tomllib.loads(target_profile.decode('utf-8'))['os']['arch'] != 'arm64':
        raise ValueError('Invalid architecture selection')
    if raw_profile != target_profile:
        profile.write_bytes(target_profile)
    if raw_arm != target_series:
        arm_series.write_bytes(target_series)
    return 'arm64-xnu12377-experimental'

if __name__ == '__main__':
    print('PROFILE_SELECTION=' + select(sys.argv[1]))
