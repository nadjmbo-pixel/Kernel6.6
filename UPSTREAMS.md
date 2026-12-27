# Upstream repository map

These are source repositories, not mirrors. Keep them as separate checkouts under `work/upstream/`. Do not push commits to them.

| Component | Repository | Branch / ref | Purpose | Status |
|---|---|---|---|---|
| Main kernel | https://github.com/Firmank123/kernel_xiaomi_mt6785-6.6 | `main` | Linux 6.6 kernel source; inspect rosemary defconfig and build system | Candidate; validate |
| Device modules | https://github.com/Firmank123/kernel_xiaomi_mt6785-modules | `main` | Device-specific module source/build integration | Candidate; validate targets |
| MediaTek modules | https://github.com/Firmank123/kernel_xiaomi_mt6785-mediatek_modules | `main` | MTK platform modules | Candidate; validate MT6785 support |
| Device tree | https://github.com/xiaomi-mt6785-dev/android_device_xiaomi_rosemary | `lineage-24.0` | Device configuration and build metadata | AOSP/Lineage reference; not assumed HyperOS-compatible |
| Vendor blobs | https://github.com/xiaomi-mt6785-dev/proprietary_vendor_xiaomi_rosemary | `lineage-24.0` | Proprietary vendor files | Reference only; licensing and ABI must be checked |
| KernelSU-Next | https://github.com/ShinkaiProject/KernelSU-Next | `rosemary-6.6` | Root integration | Branch exists; verify current head and compatibility |
| AnyKernel3 | https://github.com/osm0sis/AnyKernel3 | `master` | Packaging framework for later testing | Do not package until image format is verified |

## Important integration note
The source repositories are linked here by URL and are fetched by the helper script. They are deliberately not embedded as Git submodules yet: submodules pin a specific commit and need a reviewed commit SHA for each source. First fetch and inspect the repositories, record exact commit SHAs in `work/manifest.lock.md`, and only then decide whether pinned Git submodules are useful.

## Required validation
- Verify each repository still exists and the listed branch is available.
- Record commit SHA, last commit date, license, and source provenance.
- Inspect actual files and build scripts. Do not infer targets from repository names.
- For the device modules repository, investigate any mismatch between build scripts, Bazel targets, DTB names, and MT6785/rosemary paths.
- For the MediaTek modules repository, prove that each required MT6785 module has a matching source/build target.
- Confirm the kernel tree's defconfig, toolchain, output image format, DTB/DTBO build path, and KernelSU-Next integration point.
- Check whether the rosemary device tree and vendor repository target the same Android release and kernel ABI. Treat LineageOS 24.0 branches as references, not proof of HyperOS 4 support.

## Fetch helper
Run:
```bash
bash scripts/clone-upstreams.sh
```
The script shallow-clones the selected branches into `work/upstream/`. OpenCode must record resolved commit SHAs after cloning.
