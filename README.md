# X810 kernel build experiment

Public-source-only diagnostic. No device, firmware, SDK, keys or boot artifacts are uploaded.
The macOS override is copied from the pinned sheng source except for the X810 defconfig name.
The copied sheng GPU, UFS, input, display and payload settings are **not X810-verified**.
The CI is kernel-only and skips prelinking against an IPSW. Do not flash its output.

Review before any future use: SoC config fragments, page size, CPU topology and interrupts,
panel/touch/PMIC/Wi-Fi/UFS, root volumes, firmware, embedded component fixtures and boot settings.
See sources.json for pinned public sources. The registration patch is diagnostic only.
