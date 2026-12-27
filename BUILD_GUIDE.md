# Build guide (investigation-first)

## Build environment
Use GitHub Actions or another cloud Linux runner with adequate disk/RAM/CPU. Do not rely on the owner's 2 GB local PC for a full Android kernel build.

## Phase 1 — Inventory and source validation
1. Clone this project.
2. Read `AGENTS.md`.
3. Run `bash scripts/clone-upstreams.sh`.
4. Record exact commits and branch refs in `work/manifest.lock.md`.
5. Inspect source READMEs, Makefiles, Kbuild, defconfig, build scripts, Bazel files, toolchain requirements, and licensing.
6. Inventory ROM contents using `unzip -l` before extracting.
7. Extract the relevant boot/vendor/DT images to a separate analysis directory.

## Phase 2 — ROM analysis
Inspect at minimum:
- `boot.img`
- `vendor_boot.img` (if present)
- `dtbo.img`
- `vbmeta.img`
- `vendor_dlkm.img` (if present)
- `vendor.img` / `super.img` (only as needed)
- DTB/DTBO and module files

Use suitable tools such as `unpack_bootimg.py`, `avbtool`, `magiskboot`, `file`, `strings`, `dtc`, and `modinfo` where appropriate. Verify tool versions and preserve raw outputs.

## Phase 3 — Compatibility assessment
Write a go/no-go report before compiling. Explicitly answer:
- Can the boot image header and boot flow support the proposed kernel?
- Does the ROM require vendor_boot or vendor_dlkm?
- What is the expected kernel KMI and module ABI?
- Are required MTK drivers present and buildable for MT6785?
- Are device tree sources and blobs aligned with this ROM?
- Which required drivers are absent or proprietary?
- What changes would be needed for a working 6.6 port?

## Phase 4 — Baseline build
Only after the compatibility report:
1. Reproduce the upstream's documented build.
2. Use the actual rosemary defconfig after verifying it exists.
3. Use the exact documented compiler/toolchain.
4. Save full logs, environment details, config, source SHAs, and artifact hashes.
5. Inspect the resulting Image/Image.gz, DTB, DTBO, and modules.

## Phase 5 — Integrations
- Integrate device tree and MTK modules in small stages.
- Build and test after each stage.
- Add KernelSU-Next only after a clean baseline build is reproducible.
- Do not mix unrelated fixes into one commit.

## Phase 6 — Packaging
AnyKernel3 packaging is a later phase. First establish exact partition and image layout, boot header requirements, ramdisk handling, DTB placement, and device assertions. Never guess these values.

## Required reports
Create/update:
- `reports/ROM_INVENTORY.md`
- `reports/COMPATIBILITY_REPORT.md`
- `reports/MODULE_ABI_REPORT.md`
- `reports/BUILD_REPORT.md`
