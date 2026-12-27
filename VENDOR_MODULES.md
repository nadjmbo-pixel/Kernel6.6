# Vendor and MediaTek module compatibility

## Candidate sources
- https://github.com/Firmank123/kernel_xiaomi_mt6785-modules
- https://github.com/Firmank123/kernel_xiaomi_mt6785-mediatek_modules
- https://github.com/xiaomi-mt6785-dev/proprietary_vendor_xiaomi_rosemary (reference vendor blobs)

## Critical ABI warning
A module built for Linux 4.19 is not automatically loadable by Linux 6.6. Android KMI, symbol versions, vermagic, configuration, compiler ABI, exported symbols, and vendor interface requirements must all be checked. A successful build of the kernel does not establish module compatibility.

## Required work
1. Inventory all vendor modules from the ROM and record path, size, SHA-256, vermagic, dependencies, signer, and required symbols.
2. Inventory source modules and determine which ones are actually for MT6785/rosemary.
3. Inspect Kbuild/Makefiles/Bazel targets and build scripts; verify all target names.
4. Resolve any apparent mismatch among `mt6785.dtb`, `rosemary.dtbo`, and any unrelated SoC/device references in build files.
5. Identify proprietary modules that have no available source. Document blockers; do not fabricate substitutes.
6. Check whether the target ROM expects GKI/KMI modules, vendor_dlkm, or legacy vendor module loading.
7. Build modules only against the exact target kernel build/config and ABI.
8. Produce `reports/MODULE_ABI_REPORT.md`.

## Licensing
Do not redistribute proprietary vendor binaries or source unless the license permits it. Keep owner-supplied blobs in the private workspace and publish only allowed metadata/artifacts.
