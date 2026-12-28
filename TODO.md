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
- [x] Investigate secure page-heap `ssheap` backing requirement (no `ssheap` platform device node in pinned 6.6 MTK DTS; page-heap path unbacked), 2D_FR hardcoded off in SSMR/`memory_ssmr_module.c` unbuilt, and UFS vendor FEATURE/HPB/TW unreferenced/no non-vendor hooks (`reports/`).

## Phase 4 — Build
- [x] Reproduce clean upstream baseline build in GitHub Actions (run `52167426421` at `9f5c1a0` succeeded: exit 0, `Image`/`Image.gz`/DTB/DTBO built in 57m42s cloud-only).
- [x] Save build logs and artifact hashes in `reports/BUILD_REPORT.md` and `ci-results` branch (`latest/` snapshot published; SHA-256 recorded).
- [x] Integrate device tree/modules in cloud workflow (`scripts/clone-upstreams.sh`, `.github/workflows/kernel-build.yml`).
- [x] Integrate KernelSU-Next in target config/source wiring (`CONFIG_KSU=y`, `drivers/kernelsu` symlink, pinned commit).
- [x] Run local static validation of built Image/DTB/DTBO (`scripts/verify-artifacts.py` passed format/config checks on run `52167426421` artifacts; compatibility warnings remain).
- [x] Confirm in-workflow static validation and warm ccache on the next GitHub Actions run (`52175465525` at `760db27`: validation exit 0; ccache 99.91% hits, build 19m11s vs 57m42s cold).
- [x] Extend `scripts/verify-artifacts.py` for exact FDT/overlay resolution, missing secure-heap diagnostics, ION absence warning, SSMR/CAM warning, DTBO layout checks and boot-fit arithmetic; locally re-tested against exported run `52175465525` artifacts (9 compatibility warnings, exit 0); cloud workflow result later verified in remediation runs (`52265116429` validation script bug fixed in `6b35308`).
- [x] Apply remediation patches through `scripts/apply-remediation-patches.sh` in cloud runs; 4-patch set applied/verified in run `52265116429` (and 2-patch set in failed run `52262438433`).
- [x] Legacy `/dev/ion` compatibility driver (`device-modules-0001-mtk-ion-compat.patch`, `CONFIG_MTK_ION_COMPAT=y`) implemented and cloud-compiled/linked in run `52265116429` at commit `4e512ff`; union-member compile errors fixed in `e01e2ee`.
- [x] Root DTB compatible fixed to `"mediatek,MT6785", "mediatek,mt6785"` (`device-modules-0002-mt6785-stock-compatible.patch`, commit `4e512ff`); verified in run `52265116429` `mt6785.dtb`.
- [x] AnyKernel3 `build.sh` staging/flash guard (`kernel-6.6-0002-safe-anykernel3-no-dtbo.patch`, commit `4e512ff`): strips dtbo/dlkm staging/flash, rejects upstream example template, fails closed; no rosemary template and packaging remains disabled.
- [x] Fix static verifier root-compatible `.decode()` bug (`6b35308`); local re-run against run `52265116429` artifacts (excluding new UDC marker check) exited 0 with 9 warnings.
- [x] Cloud run `52268187431` for `6b35308` applied 6 patches and compiled all six `mediatek_modules/udc` zlib objects cleanly (no warnings/errors), but failed final link on duplicate `crc32` with nanohub `sensorHub/nanohub/comms.o`.
- [x] Add `-DZ_PREFIX` to `mediatek_modules/udc/Kbuild` (`mediatek-modules-0002-udc-zprefix-symbols.patch`, commit `d4b776c`) so UDC zlib symbols cannot collide with built-in kernel symbols; apply/verifier scripts check it.
- [x] Cloud run `52271593685` for `d4b776c` (`-DZ_PREFIX` link fix for built-in `mediatek_modules/udc` zlib) succeeded: `build-status.txt=0`, `validation-status.txt=0` (9 warnings), `mediatek_modules/udc/built-in.a` linked, UDC zlib built-in marker present in `Image`, 7 patches applied, 12m33s.
- [x] Verify built-in fingerprint coverage in run `52271593685` artifacts: `.config` enables FPC/Goodix and MT65XX SPI; `System.map` has `fpc_sensor_init`, `mtk6765_probe`, `gf_init`, `gf_probe`, `spi_fingerprint`, `fpc1022_fp_exist`, `goodix_fp_exist`; built `mt6785.dtb` has `fpc_tee@0`, `fpsensor_fp_eint`, `fpsensor_finger` with `VFP-supply`/pinctrl. Runtime probe/HAL remains `NEEDS_DEVICE_TEST`.
- [x] Add stock touch pinctrl states on MT6785 `i2c0` (`device-modules-0003-mt6785-touch-pinctrl.patch`, commit `ab4aa0e`) and verifier/apply-script checks; run `52278955055` applied all 8 patches, built `mt6785.dtb` (148,677 B, 639 nodes, 3,637 properties, 424 symbols) with all seven `i2c0` `pinctrl-names` and six state nodes/pinmux/flags, `build-status.txt=0`, `validation-status.txt=0` with 9 warnings. Runtime pin-mux still `NEEDS_DEVICE_TEST`.
- [x] Confirm `met.ko` is an unreferenced `MET_DEFAULT` stub (whole extracted-ROM grep found zero `met.ko`/`met_drv` references outside the module) and `mi_memory.ko` is loaded at `init.mt6785.rc:1183` with no 6.6 source replacement (targeted pinned-tree search found only an unrelated nouveau header); record static non-consumer vs P0 blocker.
- [ ] Device runtime verification of ION compat and built-in UDC/modem behavior (`NEEDS_DEVICE_TEST`; requires explicit owner approval and verified restore path).
- [ ] Resolve bit-for-bit kernel image reproducibility (DT/config hashes identical across runs; `Image`/`Image.gz`/`System.map` differ due to ThinLTO internal symbol differences).
- [ ] Finish ION/DMA-heap blocker: runtime test compiled-in `/dev/ion` compat layer against vendor gralloc/codec/camera/DRM/APU and system `libdmabufheap` stubs (`NEEDS_DEVICE_TEST`); resolve or keep explicitly blocked missing secure heaps `mtk_2d_fr_region` (+aligned), `mtk_prot_page-uncached`, `mtk_wfd_page-uncached`, `ssheap` backing, 2D_FR/TUI gating, and unsupported secure/MM commands.
- [ ] Review 18 stock overlay fixup labels missing from new base and 13 stock overlay compatibles absent from both new overlay and new base; resolve critical missing bindings (USB Type-C/subpmic/NFC/camera/charging/touch variants) without blind copy.
- [ ] Resolve hardware-variant coverage (panel `k7_38_0c_0a` vs `k7_44_*`/stock DT `nt35695...`; touch FTS vs FT3418/GT9886 (stock touch pinctrl states restored on `i2c0` by `ab4aa0e` and DTB-verified in run `52278955055`; runtime pin-mux/probe `NEEDS_DEVICE_TEST`); FPC vs Goodix fingerprint; ST21NFC vs stock MTK NFC nodes; UFS FEATURE/HPB/TW parity) before any device test.
- [ ] Resolve vendor module/ABI gaps: `mi_memory.ko` Xiaomi UFS hooks (loaded at `init.mt6785.rc:1183`; P0 missing source), UFS feature parity, UDC modem runtime parity after built-in source compile, and userspace ABI/service parity for built-in connectivity/FPSGO/ECCI/fingerprint/touch/NFC/UFS; `met.ko` is a `MET_DEFAULT` stub with no identified static consumer; `gf_spi.ko` absent but built-in FPC/Goodix statically verified.

## Phase 5 — Package and test
- [ ] Verify image layout and install requirements against boot v2 DT-table/DTBO layout (BLOCKED; see compatibility report).
- [ ] Create `.zip` package only after compatibility report approval and layout validation (NOT DONE; do not package `NBKERNEL-rosemary-6.6.zip` yet; AnyKernel3 `package()` intentionally fails closed on unreviewed template).
- [ ] Prepare stock restore plan (blocked: supplied boot is already TWRP-hybrid; no verified untouched stock boot).
- [ ] Request explicit owner approval before any device-side test (not requested; no flashing done).

## Current blockers
- Compile pipeline succeeds for baseline and for remediation run `52265116429` (`4e512ff`, compile/link exit 0, 13m47s); run `52265116429` static validation had a script-only `.decode()` bug fixed in `6b35308`. Run `52268187431` (`6b35308`) compiled UDC zlib objects cleanly but failed final link on duplicate `crc32` with nanohub `comms.o`; `d4b776c` adds `-DZ_PREFIX`, and run `52271593685` passed compile, link and static validation (`build-status.txt=0`, `validation-status.txt=0`, 9 warnings, ION and UDC markers in `Image`). Run `52278955055` (`ab4aa0e`, 8 patches adding touch pinctrl states) also passed compile, link and validation (`build-status.txt=0`, `validation-status.txt=0`, 9 warnings); built `mt6785.dtb` now carries all stock touch pinctrl states on `i2c0`. Static analysis still shows major DT/DTBO, secure-heap and module/ABI gaps; kernel image hashes are not yet bit-reproducible across runs.
- ROM is HyperOS 4 Android 17 system over MIUI 14 Android 12 vendor; vendor modules are 4.19.191 modversions and cannot load into 6.6.
- Legacy ION `/dev/ion` now has a real compat driver compiled into `Image` (first run `52265116429`; re-linked with UDC in run `52271593685`), mapping system/multimedia/secure region heaps to 6.6 MTK DMA-BUF heaps; runtime compatibility is `NEEDS_DEVICE_TEST`. Explicit unsupported paths: secure INIT_ZERO, `ION_SYS_GET_PHYS`, `ION_MM_CONFIG_BUFFER(_EXT)`, `ION_MM_GET_IOVA(_EXT)`, USE_PA sync; required DMA heaps `mtk_2d_fr_region` (+aligned), `mtk_prot_page-uncached`, `mtk_wfd_page-uncached` missing; `mtk_svp_page-uncached` cannot allocate because no `ssheap` platform device exists (`ssheap_dev` NULL); SSMR 2D_FR hardcoded off and TUI disabled. System `libdmabufheap` ION helpers are stubs.
- DTS/DTBO content delta: root compatible now fixed/compiled (`"mediatek,MT6785", "mediatek,mt6785"`), but stock base 168,385 B (313 symbols) vs new 148,677 B (424 symbols, run `52278955055` after touch pinctrl); stock overlay 74/74 fragment/overlay nodes vs new 14/14; 18 stock overlay fixup labels missing from new base; 13 stock overlay compatibles absent from both new overlay and base; DTBO table layout/unpadded file differs; bootloader acceptance unverified.
- No verified stock boot image; supplied boot is custom 4.19.325 hyperkernel + TWRP ramdisk; anykernel3 build.sh hardened against implicit `dtbo`/dlkm writes and fails closed on example template, but no rosemary template exists and packaging is prohibited while P0 blockers remain.
- Module/hardware gaps: `mi_memory.ko` Xiaomi memory/UFS diagnostic interface (loaded at `init.mt6785.rc:1183`; no 6.6 source replacement, P0/OPEN pending runtime proof; exports no ksymtab symbols, static references only init rc + SELinux labels, imports `memblock_mem_size_in_gb`/`ufshcd_read_desc_mi`/`send_ufs_hba_data`/`ufs_get_string_desc`/`ufs_read_desc_param`); `met.ko` is a `MET_DEFAULT` stub with zero references in the extracted ROM (no static consumer); UFS vendor FEATURE/HPB/TW objects are unreferenced/dead (not real parity); `udc_lib` real built-in source integration added in `6b35308` + `d4b776c` (`-DZ_PREFIX`; compile, link and static validation passed in run `52271593685`; modem runtime `NEEDS_DEVICE_TEST`); absent `gf_spi.ko` but built-in FPC/Goodix drivers/nodes/symbols statically verified in run `52271593685` (runtime `NEEDS_DEVICE_TEST`); stock touch pinctrl states restored on `i2c0` (`ab4aa0e`, DTB-verified in run `52278955055`; runtime `NEEDS_DEVICE_TEST`); hardware variants for panel/touch/fingerprint/NFC/UFS are not confirmed on device.
