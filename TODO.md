# NBKERNEL task board

## Phase 0 — Repository setup
- [x] Create private GitHub repository.
- [x] Add project instructions and technical documentation.
- [x] Download/inventory owner-supplied ROM files in cloud/local workspace (not committed; see `reports/ROM_INVENTORY.md`).
- [x] Create `work/manifest.lock.md` with exact source commits.

## Phase 1 — Source audit
- [x] Clone all upstream repositories (`work/upstream/`).
- [x] Verify branch names and record commit SHAs (`work/manifest.lock.md`).
- [x] Audit licenses and provenance (`work/manifest.lock.md`).
- [x] Verify rosemary defconfig and build system (`reports/BUILD_REPORT.md`).
- [x] Audit device modules build targets (`reports/MODULE_ABI_REPORT.md`).
- [x] Audit MTK modules and prove MT6785 coverage (`reports/MODULE_ABI_REPORT.md`; connectivity built-in paths).
- [x] Audit KernelSU-Next branch (`drivers/Kconfig` + `drivers/Makefile` + `CONFIG_KSU=y` verified).

## Phase 2 — ROM analysis
- [x] Generate full ROM archive inventory (`reports/ROM_INVENTORY.md`).
- [x] Extract and hash relevant boot/vendor/DT images (`reports/ROM_INVENTORY.md`).
- [x] Determine boot image header and partition layout (`reports/ROM_INVENTORY.md`).
- [x] Inventory vendor modules and ABI/KMI (`reports/MODULE_ABI_REPORT.md`).
- [x] Generate ROM inventory report (`reports/ROM_INVENTORY.md`).

## Phase 3 — Compatibility decision
- [x] Compare kernel source, device tree, vendor, and ROM (`reports/COMPATIBILITY_REPORT.md`).
- [x] Identify missing drivers and proprietary dependencies (`reports/MODULE_ABI_REPORT.md`).
- [x] Generate compatibility report with GO / BLOCKED / NO-GO (`reports/COMPATIBILITY_REPORT.md` → BLOCKED / NO-GO for flashing).
- [x] Audit legacy ION absence vs vendor dependency, system `libdmabufheap` ION stubs, DMA heap DT nodes, missing secure heaps (`mtk_2d_fr_region` + aligned, `mtk_prot_page-uncached`, `mtk_wfd_page-uncached`), and SSMR 2D_FR/TUI gating (`reports/COMPATIBILITY_REPORT.md` §5).
- [x] Audit exact stock/new DTB/DTBO tree structure, overlay fragment/fixup resolution, base/overlay compatible deltas, and chosen/LCM/pio content (`reports/COMPATIBILITY_REPORT.md` §3).
- [x] Classify vendor init/module/device-node expectations (`insmod` non-fatal behavior, `/dev/ion`, `/dev/dma_heap/*`, `/dev/goodix_fp`, `/dev/st21nfc`, `/dev/touch`, `/dev/xiaomi-touch`) (`reports/MODULE_ABI_REPORT.md` §2 and `reports/COMPATIBILITY_REPORT.md` §4.1).
- [x] Audit built-in coverage for FPC/Goodix fingerprint, FT3418/GT9886 touch, ST21NFC, MTK UFS and rosemary panel against stock config/DT/ROM (`reports/COMPATIBILITY_REPORT.md` §6).

## Phase 4 — Build
- [x] Reproduce clean upstream baseline build in GitHub Actions (run `52167426421` at `9f5c1a0` succeeded: exit 0, `Image`/`Image.gz`/DTB/DTBO built in 57m42s cloud-only).
- [x] Save build logs and artifact hashes in `reports/BUILD_REPORT.md` and `ci-results` branch (`latest/` snapshot published; SHA-256 recorded).
- [x] Integrate device tree/modules in cloud workflow (`scripts/clone-upstreams.sh`, `.github/workflows/kernel-build.yml`).
- [x] Integrate KernelSU-Next in target config/source wiring (`CONFIG_KSU=y`, `drivers/kernelsu` symlink, pinned commit).
- [x] Run local static validation of built Image/DTB/DTBO (`scripts/verify-artifacts.py` passed format/config checks on run `52167426421` artifacts; compatibility warnings remain).
- [x] Confirm in-workflow static validation and warm ccache on the next GitHub Actions run (`52175465525` at `760db27`: validation exit 0; ccache 99.91% hits, build 19m11s vs 57m42s cold).
- [x] Extend `scripts/verify-artifacts.py` for exact FDT/overlay resolution, missing secure-heap diagnostics, ION absence warning, SSMR/CAM warning, DTBO layout checks and boot-fit arithmetic; locally re-tested against exported run `52175465525` artifacts (9 compatibility warnings, exit 0); cloud workflow run pending next push.
- [ ] Resolve bit-for-bit kernel image reproducibility (DT/config hashes identical across runs; `Image`/`Image.gz`/`System.map` differ due to ThinLTO internal symbol differences).
- [ ] Resolve ION/DMA-heap blocker: either prove/test DMA-heap fallback for gralloc/camera/codec/DRM, add reviewed missing heap/SSMR DT/config support via project scripts, or port a tested `/dev/ion` compatibility layer.
- [ ] Review 18 stock overlay fixup labels missing from new base and 13 stock overlay compatibles absent from both new overlay and new base; resolve critical missing bindings (USB Type-C/subpmic/NFC/camera/charging/touch variants).
- [ ] Resolve hardware-variant coverage (panel `k7_38_0c_0a` vs `k7_44_*`/stock DT `nt35695...`; touch FTS vs FT3418/GT9886; FPC vs Goodix fingerprint; ST21NFC vs stock MTK NFC nodes; UFS FEATURE/HPB/TW parity) before any device test.

## Phase 5 — Package and test
- [ ] Verify image layout and install requirements against boot v2 DT-table/DTBO layout (BLOCKED; see compatibility report).
- [ ] Create `.zip` package only after compatibility report approval and layout validation (NOT DONE; do not package `NBKERNEL-rosemary-6.6.zip` yet).
- [ ] Prepare stock restore plan (blocked: supplied boot is already TWRP-hybrid; no verified untouched stock boot).
- [ ] Request explicit owner approval before any device-side test (not requested; no flashing done).

## Current blockers
- Compile pipeline and in-workflow static format validation succeed (run `52175465525`, warm ccache 99.91% hits, 19m11s). Static analysis still shows major DT/DTBO and heap incompatibilities; kernel image hashes are not yet bit-reproducible across runs.
- ROM is HyperOS 4 Android 17 system over MIUI 14 Android 12 vendor; vendor modules are 4.19.191 modversions and cannot load into 6.6.
- Legacy ION `/dev/ion` has no 6.6 driver/config while vendor gralloc/codec/etc. import `ion_open`/`mt_ion_open`; system `libdmabufheap` ION helpers are stubs. Required DMA heaps `mtk_2d_fr_region` (+aligned), `mtk_prot_page-uncached`, `mtk_wfd_page-uncached` are missing; SSMR 2D_FR/TUI gating is off.
- DTS/DTBO content delta: stock base 168,385 B (313 symbols) vs new 147,534 B (418 symbols); stock overlay 74/74 fragment/overlay nodes vs new 14/14; 18 stock overlay fixup labels missing from new base; 13 stock overlay compatibles absent from new overlay and base; DTBO table layout/unpadded file differs; bootloader acceptance unverified.
- No verified stock boot image; supplied boot is custom 4.19.325 hyperkernel + TWRP ramdisk; repack arithmetic fits with 7.355 MiB headroom using the stock DT-table/ramdisk reference, but boot v2 repack/DTBO layout is unverified and upstream AnyKernel3 would flash `dtbo` by default.
- Module/hardware gaps: `mi_memory.ko`, `met.ko`, `udc_lib.ko` parity; absent `gf_spi.ko` (built-in FPC/Goodix drivers exist but runtime parity unverified); hardware variants for panel/touch/fingerprint/NFC/UFS are not confirmed on device.
