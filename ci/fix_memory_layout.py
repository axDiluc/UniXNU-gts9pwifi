"""Align the experimental X810 macOS target with its small address layout."""

def align_layout(script):
    marker = "MACHINE_CONFIGS=GTS9PWIFI PLATFORM=MacOSX"
    if script.count(marker) != 2 or "ARM64_LARGE_MEMORY=" in script:
        raise ValueError("Unexpected kernel build invocation; refusing")
    if ("ARM64_LINK_ADDR=0xfffffff007004000" not in script or
            "ARM64_PLKSEG_ADDR=0xfffffff004004000" not in script):
        raise ValueError("Expected small-layout link addresses not found")
    # GNU make command-line variables override the platform default. MakeInc
    # then selects -UARM_LARGE_MEMORY, matching macos-target-kernel.patch.
    return script.replace(marker, marker + " ARM64_LARGE_MEMORY=0")
