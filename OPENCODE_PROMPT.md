# OpenCode master task — NBKERNEL

You are the engineering agent for the private repository:
https://github.com/nadjmbo-pixel/Kernel6.6

Target: Xiaomi Redmi Note 10S (`rosemary`, model `M2101K7BNY`), MT6785, owner-reported HyperOS 4 / Android 17 build `OS4.0.8.0.XBNMIXM`, Linux 6.6 target.

Owner ROM/device files folder:
https://drive.google.com/drive/folders/1ALew8wFYa4cDt6bAzhOAbkBVcOf1tXdI

## Read first
- `OPENCODE_REMEDIATION_EXECUTION.md` — mandatory immediate upstream integration and P0 remediation task; execute it after reading all existing instructions.
Read `AGENTS.md`, `README.md`, `PROJECT_SPEC.md`, `UPSTREAMS.md`, `BUILD_GUIDE.md`, `ROM_ANALYSIS.md`, `DEVICE_TREE.md`, `VENDOR_MODULES.md`, `KERNELSU.md`, `COMPATIBILITY.md`, `TESTING.md`, and `FLASHING.md`.

## Execute in this order
0. Execute `OPENCODE_REMEDIATION_EXECUTION.md`: pin and inspect its read-only upstream references, implement evidence-backed P0 fixes, update the required reports, and run cloud CI. Do not stop at producing another plan.
1. Check access to the Google Drive folder. If access is denied, stop and tell the owner to grant Viewer access via "Anyone with the link" or authenticate using the owner's own Google account in this runtime. Do not ask for credentials in chat.
2. Inspect the folder listing and identify ROM archives and device files. Do not download the full multi-gigabyte ROM until you know which files are needed and have checked available disk space.
3. Inventory the ROM archive first. Extract only necessary images. Hash all inputs.
4. Clone upstreams using `bash scripts/clone-upstreams.sh`.
5. Record exact branch and commit SHAs in `work/manifest.lock.md`.
6. Inspect the real source trees, build scripts, defconfig, Kbuild, Bazel targets, DTS, modules, toolchain, and licenses.
7. Produce `reports/ROM_INVENTORY.md`, `reports/MODULE_ABI_REPORT.md`, and `reports/COMPATIBILITY_REPORT.md`.
8. Decide whether the proposed Linux 6.6 kernel can realistically support this exact HyperOS build. State blockers clearly.
9. Only if the report gives a justified GO for compilation, perform a clean baseline build in a cloud runner. Do not start with custom patches.
10. Integrate device tree, modules, then KernelSU-Next in separate stages and commits.
11. Produce `reports/BUILD_REPORT.md` with exact commands, environment, source SHAs, config, logs, and SHA-256 hashes.
12. Update `TODO.md` with completed work and evidence.

## Upstream repositories
- https://github.com/Firmank123/kernel_xiaomi_mt6785-6.6 (main)
- https://github.com/Firmank123/kernel_xiaomi_mt6785-modules (main)
- https://github.com/Firmank123/kernel_xiaomi_mt6785-mediatek_modules (main)
- https://github.com/xiaomi-mt6785-dev/android_device_xiaomi_rosemary (lineage-24.0)
- https://github.com/xiaomi-mt6785-dev/proprietary_vendor_xiaomi_rosemary (lineage-24.0)
- https://github.com/ShinkaiProject/KernelSU-Next (rosemary-6.6)
- https://github.com/osm0sis/AnyKernel3 (master; packaging phase only)

## Hard safety constraints
- No flashing, no fastboot, no rebooting the phone, no partition writes.
- Do not modify vbmeta or disable AVB.
- Do not publish proprietary blobs.
- Do not claim boot compatibility based on compilation.
- Do not produce a "ready to flash" package until image/partition/module compatibility is proven.
- Ask the owner before any device-side action.
- Do not fabricate test results, build outputs, source files, or compatibility claims.

First deliverable: source + ROM inventory and an evidence-based compatibility report. Do not rush to build if the architecture is blocked.
