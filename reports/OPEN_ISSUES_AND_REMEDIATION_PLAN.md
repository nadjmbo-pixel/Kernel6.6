# Linux 6.6 rosemary — Open Issues & Remediation Plan

**Project:** `nadjmbo-pixel/Kernel6.6`  
**Target:** Xiaomi Redmi Note 10S (`rosemary`, MT6785, model `M2101K7BNY`)  
**Current decision:** **BLOCKED / NO-GO for packaging, flashing, or device testing**  
**Branch:** `remediation/6.6-rosemary` (latest cloud-verified full build commit `ceee944`; verifier-only follow-up `4cc1c41`, 2026-12-29)
**Purpose:** Give the implementation agent a concrete, evidence-driven remediation backlog. Source-level fixes are now being implemented and cloud-compiled, but compatibility with the owner's ROM is **not** proven.

> Safety rule: A successful compile or static validation is not proof of bootability. Do not create, publish, recommend, or flash a boot ZIP while any hard blocker remains unresolved. Do not write to a device or partition. No device-side testing is authorized by this task.

## 1. Confirmed project state

- Linux 6.6.144 source tree and cloud build workflow are present. Cloud compilation is **GitHub Actions only**; no local kernel/module compilation is performed on the phone.
- Baseline compile runs `52167426421` (cold cache) and `52175465525` (warm cache, validation passed) succeeded for the unmodified tree. See `reports/BUILD_REPORT.md`.
- Remediation branch commits:
  - `1019f74` — add legacy `/dev/ion` compatibility driver over 6.6 MTK DMA-BUF heaps (`device-modules-0001-mtk-ion-compat.patch`, plus Kconfig/Makefile/defconfig patches).
  - `e01e2ee` — fix legacy MM IOVA request member names and `ION_IOC_MAP`/`ION_IOC_SHARE` error-copy handling after cloud compile failure.
  - `4e512ff` — add `mediatek,MT6785` stock root compatible while keeping `mediatek,mt6785`; harden `build.sh`/AnyKernel3 against `dtbo`/`vendor_dlkm`/`system_dlkm` staging and flashing.
  - `6b35308` — build the real in-tree MTK UDC zlib library (`mediatek_modules/udc`) built-in when `CONFIG_MTK_ECCI_DRIVER=y`, preserving external-module builds; fix `verify-artifacts.py` root-compatible parsing bug found in run `52265116429`.
  - `d4b776c` — add `-DZ_PREFIX` to the UDC zlib build (`mediatek-modules-0002-udc-zprefix-symbols.patch`) after run `52268187431` failed at final link with duplicate `crc32` between nanohub `comms.o` and `mediatek_modules/udc/crc32.o`.
  - `ab4aa0e` — restore the stock touch pinctrl states on `i2c0` (`device-modules-0003-mt6785-touch-pinctrl.patch`, SHA-256 `f2538c38c33e70b06191757159e34ee33caa2b294f5880734a5a9c7bb919f8b6`) and add source/DTB checks for them in `scripts/verify-artifacts.py` and `scripts/apply-remediation-patches.sh`.
  - `435ea0c` — add the 18 stock-overlay fixup labels/nodes and `i2c1`/`i2c8`/`i2c1_pins` to `mt6785.dtsi` (`device-modules-0004-mt6785-stock-overlay-fixup-nodes.patch`, SHA-256 `bfb8d7d085aedb8f444084a92eca3c22042b36d935d64600022dd26fb94da1e0`) plus verifier checks for the 18 labels and stock-overlay collisions.
  - `182917d` — pack `dtbo.img` with the stock compact DTBO layout (`entries_offset=32`, first entry offset 64, page 2048) and 8 MiB zero padding (`kernel-6.6-0004-dtbo-stock-layout.patch`), with verifier/apply-script checks; verified in runs 14–16.
  - `6e504b7` — wire SCP DVFS sshub regulators (`mt6359p_vcore_sshub_reg`/`mt6359p_vsram_others_sshub_ldo`) and `pmic`/`dvfsrc-vscp-supply`/`sshub-vcore-supply`/`sshub-vsram-supply` (`device-modules-0005-mt6785-scp-dvfs-supplies.patch`); verified in runs 15–16.
  - `ceee944` — enable `CONFIG_MTK_GZ_LOG=y` and `CONFIG_MICROTRUST_TZ_LOG=y` (`kernel-6.6-0005-enable-mtk-tee-logs.patch`, SHA-256 `95103d016bbe1d353d028643054d397e3b9ec830f2f8b1d15efde3c41a05d00c`) and verify config/`System.map` markers; verified in run 16.
  - `4cc1c41` — extend `scripts/verify-artifacts.py` to require `trusty_gz_log_probe` in `System.map` and add the `system-map-missing-gz-log-probe` negative fixture (self-test expanded to 25 fixtures); locally self-tested against run 16 artifacts.
- Cloud remediation runs so far:
  - **`52262438433`** (commit `1019f74`) — **failed compile** with 12 clang errors in `mtk_ion_compat.c` (`no member named 'iova'`; union member is `get_iova`). No other compile errors were reported. Fixed by `e01e2ee`.
  - **`52265116429`** (commit `4e512ff`) — **compile succeeded** at `2026-12-28T09:38:03Z` (13m47s, exit 0) with `CONFIG_MTK_ION_COMPAT=y`, the `mtk_ion_compat` marker linked into `Image`, and `mt6785.dtb` root compatible `"mediatek,MT6785", "mediatek,mt6785"`. Static validation exited 1 only because `verify-artifacts.py` called `.decode()` on an already-decoded string (line 518); fixed by `6b35308` and locally re-tested.
  - **`52268187431`** (commit `6b35308`) — 6-patch set applied; UDC zlib objects (`adler32.o`, `crc32.o`, `zutil.o`, `deflate.o`, `trees.o`, `udc_lib_main.o`) compiled cleanly with no errors or warnings, but build failed at final link at `2026-12-28T09:52:18Z`: `ld.lld: error: duplicate symbol: crc32` defined in both `sensorHub/nanohub/comms.o` and `mediatek_modules/udc/crc32.o`. Fixed by `d4b776c`.
  - **`52271593685`** (commit `d4b776c`) — 7-patch set applied (including `-DZ_PREFIX`); build started `2026-12-28T10:04:11Z`, finished `10:16:52Z` in `12m33s`, exit 0, `build-status.txt=0`; all six UDC zlib objects compiled and `mediatek_modules/udc/built-in.a` linked; `validation-status.txt=0` with 9 compatibility warnings and both `mtk_ion_compat` and MTK UDC zlib built-in markers present in `Image`; `mt6785.dtb` compatible `mediatek,MT6785, mediatek,mt6785`; 0 `.ko` files. Static validation passed (format/config only; boot/runtime compatibility NOT proven).
  - **`52278955055`** (commit `ab4aa0e`) — 8-patch set applied (all 8 verified, including `device-modules-0003` touch pinctrl); build started `2026-12-28T10:49:58Z`, finished `11:09:22Z` (wall `19m24s`; `build.sh` reported `19m15s`), exit 0, `build-status.txt=0`; `validation-status.txt=0` with 9 compatibility warnings; `mt6785.dtb` now 148,677 B, 639 nodes, 3,637 properties, 424 symbols, with root compatible `mediatek,MT6785, mediatek,mt6785` and `/soc/i2c@11007000` carrying all seven stock touch pinctrl states; `rosemary.dtbo` and `dtbo.img` unchanged; both ION and UDC markers present in `Image`; 0 `.ko` files. Static validation passed (format/config only; boot/runtime compatibility NOT proven).
  - **`52295852587`** (commit `435ea0c`) — 9-patch set applied; build started `2026-12-28T12:36:21Z`, finished `12:49:16Z`, exit 0, `build-status.txt=0`; `validation-status.txt=0` with 15 compatibility warnings; `mt6785.dtb` 152,619 B, 655 nodes, 3,756 properties, 443 symbols; all 18 added stock-overlay fixup labels resolve; `Image.gz` 19,559,131 B; 0 `.ko` files.
  - **`52467784225`** (commit `182917d`, run 14) — 10-patch set applied (adds compact DTBO packer); exit 0, `build-status.txt=0`, `validation-status.txt=0` with 12 compatibility warnings; `dtbo.img` now 8,388,608 B zero-padded compact table (`entries_offset=32`, first offset 64, logical `total_size=16,049`, entry 15,985); `mt6785.dtb` 152,619 B; `Image.gz` 19,557,821 B; 0 `.ko`.
  - **`52495041550`** (commit `6e504b7`, run 15) — 11-patch set applied (adds SCP DVFS sshub regulator/supply patch); exit 0, `build-status.txt=0`, `validation-status.txt=0` with 12 warnings; `mt6785.dtb` 153,136 B, 657 nodes, 3,770 properties, 445 symbols, SHA-256 `96865c0d168407edaa05438aa5500d8cecd4131c0354f8ac479d7a1a82e3fc00`; all SCP DVFS regulator names/supplies verified; 0 `.ko`.
  - **`52498979003`** (commit `ceee944`, run 16) — 12-patch set applied (adds GZ/Microtrust TEE log config enablement); exit 0, `build-status.txt=0`, `validation-status.txt=0` with 12 warnings; `.config` contains `CONFIG_MTK_GZ_LOG=y` and `CONFIG_MICROTRUST_TZ_LOG=y`; `System.map` contains `trusty_gz_log_probe`/`get_gz_log_buffer`; `Image.gz` 19,560,952 B (SHA-256 `93b836ca614a70f7d8c1a0a40073a14810d1b54aaa2aa30de20236353e100781`); `mt6785.dtb`/`dtbo.img`/`rosemary.dtbo` unchanged from run 15; 0 `.ko`.
  - No run-17 result was retained on the single-commit `ci-results` branch because later `main` pushes force-overwrote it; the verifier-only commit `4cc1c41` passes local `--self-test` 25/25 against run 16 artifacts.
- The compatibility report still says **BLOCKED / NO-GO**. No successful boot test on the target device is documented.
- The supplied boot image is a custom TWRP ramdisk + 4.19.325 hyperkernel image, not a verified untouched stock recovery/boot image. A verified restore route has not been established.

## 2. Critical blockers

### P0 — Legacy ION / DMA-BUF heap compatibility

**Status:** `IN_PROGRESS` — source-level compatibility driver implemented and cloud-compiled; runtime compatibility `NEEDS_DEVICE_TEST`; secure/page-heap gaps remain.

**Evidence (original gap)**
- The stock ROM kernel config enables `CONFIG_ION=y` and `CONFIG_MTK_ION=y`.
- Vendor userspace includes `libion.so` / `libion_mtk.so` expectations and ueventd permissions for `/dev/ion` (`/dev/ion 0666 system graphics`).
- Upstream 6.6 has DMA-BUF heaps (`mtk_system_heap`, `mtk_sec_heap`) but no legacy ION driver; existing heaps are not automatically ABI-compatible with the legacy MTK ION ioctl/interface.

**Source-level remediation implemented (`1019f74`, `e01e2ee`)**
- New reviewed driver `device-modules/drivers/dma-buf/heaps/mtk_ion_compat.c` (2,085 lines) registered through `device-modules-0001-mtk-ion-compat.patch` (SHA-256 `0dfeef5c1a58071363b9f7bd33dd3b6bcfe48a7e6445e53dfb42ae935fa3b3f6`), with `device-modules-0001` Kconfig `CONFIG_MTK_ION_COMPAT` and Makefile rule, plus `kernel-6.6-0001-enable-mtk-ion-compat.patch` enabling it in `rosemary_66_defconfig`.
- Genuine `/dev/ion` misc device (`name = "ion"`, mode `0666`) over registered 6.6 MTK DMA-BUF heaps using real `dma_heap_find`/`dma_heap_buffer_alloc`/`dma_buf_fd`/`dma_buf_get`/`dma_buf_put` (no stubs/fallbacks to ordinary heaps for secure allocations).
- Legacy ION ABI v2: native 32-byte ALLOC, compat 20-byte ALLOC, modern 24-byte ALLOC, `.compat_ioctl` for 32-bit; struct layouts/ioctl numbers pinned by `static_assert`; per-client IDR handles and handle ref semantics.
- Heap mapping:
  - system (0) → `system`/`system-uncached`;
  - multimedia (10) / camera (12) → `mtk_mm`/`mtk_mm-uncached`;
  - secure 13/16/17/18 → `mtk_svp_region`/`mtk_prot_region`/`mtk_2d_fr_region`/`mtk_wfd_region` (normal vs `-aligned` selected by alignment).
- Missing target heaps fail explicitly; unsupported heap IDs return `-ENODEV`; system/mm checks reject excessive alignment (`> PAGE_SIZE`) and size (`len/PAGE_SIZE > totalram_pages()/2`); secure alignment is power-of-two `<= 1 MiB`; `len > 1 GiB` returns `-ENOMEM`.
- Implemented commands include allocation/free/map/unmap/import/share/sync, `ION_SYS_CACHE_SYNC` via `dma_buf_vmap_unlocked`/`dma_buf_vunmap_unlocked` + `dcache_*_poc` with VMA/dmabuf validation, `ION_IOC_SYNC` via `dma_buf_end_cpu_access` plus clean for system/mm, `ION_MM_ACQ_CACHE_POOL` via real `dma_heap_pool_prefill`, and query paths via `mtk_dmabuf_page_pool_size`.
- Explicitly unsupported commands/behaviors return errors instead of being silently faked: secure `ION_FLAG_MM_HEAP_INIT_ZERO` (`-EOPNOTSUPP`, because 6.6 `mtk_sec_heap` has no zero/clean path), `ION_SYS_GET_PHYS`, `ION_MM_CONFIG_BUFFER(_EXT)`, `ION_MM_GET_IOVA(_EXT)`, and `USE_PA` cache sync.
- Compile evidence: initial run `52265116429` built `mtk_ion_compat.o` with no reported errors and linked the marker `mtk_ion_compat: legacy /dev/ion ABI` into `Image` (49,388,032 bytes, SHA-256 `a98044b34d21e9819278e03d30e56b6636f0e535b45352d057773c3770d0b242`); latest run 16 (and earlier runs `52271593685`/`52278955055`) validate the marker with the UDC built-in in `Image` (49,453,568 bytes, SHA-256 `1d24590d017aa798f44fbd427ee338ce6158239a6b1c5035dd6e32ef1b44176f` in run 16; runs 14–15 had the same size with different hashes as documented in `reports/BUILD_REPORT.md`). Full heap trace is in `reports/SECURE_MEMORY_REMEDIATION.md`.

**Remaining ION/secure-heap blockers**
- **Missing DT heaps:** `mtk_2d_fr_region`, `mtk_2d_fr_region-aligned`, `mtk_prot_page-uncached`, `mtk_wfd_page-uncached` are absent from the new base/overlay. Legacy 2D_FR allocations explicitly fail `-ENODEV`.
- **Page-based secure heaps are unbacked:** 6.6 `ssheap` requires a platform device whose `dev_name` starts with `ssheap` and compatible `mediatek,trusted_mem`/`mediatek,trusted_mem_ssheap` plus a memory region; no `ssheap` node exists in `mt6785.dtsi` or pinned 6.6 MTK DTS, so `ssheap_dev` remains NULL and `ssheap_alloc_non_contig()` returns NULL. Do not add page-heap DT nodes/properties without viable backing.
- **2D_FR/SSMR gating:** `ssmr_internal.h` hardcodes `SSMR_FEAT_2D_FR.enable = "off"`; `memory_ssmr_module.c` is not built and `CONFIG_MTK_CAM_SECURITY_SUPPORT` is unset/undefined. 2D_FR is not genuinely supported in the built 6.6 tree.
- **TUI:** `CONFIG_MICROTRUST_TUI_DRIVER` is not set (`CONFIG_MICROTRUST_TEE_SUPPORT=y` only); TUI/secure paths remain `NEEDS_DEVICE_TEST`.
- **Userspace fallback unproven:** HyperOS `libdmabufheap.so` `CheckIonSupport()`/`MapNameToIonHeap()` are 12-byte stubs returning false/0; vendor gralloc/camera/codec/DRM/APU compatibility with the compat driver is runtime-only.
- **Device test required:** allocation, mmap, cache sync, fd import/share, aligned secure mappings, gralloc/camera/codec/DRM/APU paths all remain `NEEDS_DEVICE_TEST`.

**Acceptance criteria**
- All required vendor allocation paths are mapped to a demonstrably compatible implementation and tested on the target ROM.
- No missing required `/dev/ion` or DMA-heap interfaces remain.
- Report distinguishes proven compatibility from unresolved runtime-only assumptions.

### P0 — DTB / DTBO and board hardware mismatch

**Status:** `IN_PROGRESS` — root compatible, touch pinctrl states and all 18 previously missing stock-overlay fixup labels/nodes are fixed and cloud-verified; remaining stock-overlay compatibles/collisions and hardware variants remain `OPEN`.

**Evidence**
- Original new base DTB reported `compatible = "mediatek,mt6785"`, while the stock base uses `"mediatek,MT6785"`.
- **Fixed by `device-modules-0002-mt6785-stock-compatible.patch`** (SHA-256 `6400be73a759f55aa480f57a7dd0f0514b75e87695ee58e928da4105ff46ca75`): `mt6785.dts` now declares `compatible = "mediatek,MT6785", "mediatek,mt6785";`. Run `52265116429` produced `mt6785.dtb` with root compatible `"mediatek,MT6785", "mediatek,mt6785"` (147,550 B, SHA-256 `af4f932514d9a259fe9bd20eaa37586c56282dd75b49148cea5ecf1521580e49`). Stock string is first; lowercase is retained for 6.6 `ccci_core.c`/`mdp_driver.c` `of_machine_is_compatible("mediatek,mt6785")`. Bootloader acceptance is still unverified.
- The new base and overlay still differ substantially from stock structures and compatible strings:
  - Stock overlay fixup labels resolved: `device-modules-0004-mt6785-stock-overlay-fixup-nodes.patch` (commit `435ea0c`) adds the 12 root nodes (`dsi_te`, `gpio_usage_mapping`, `irq_nfc`, `irtx_pwm`, `msdc1_ins`, `pmic_clock_buffer_ctrl`, `smart_pa`, `subpmic_pmu_eint`, `tcpc_pd`, `thermal_message`, `touch`, `xiaomi_touch`), `i2c1_pins`/`i2c1`/`i2c8`, and label aliases `main_pmic`, `mt6360_pmu`, `mt_pmic_vfp_ldo_reg`, `mt_pmic_vtp_ldo_reg`. Run 16 confirms all 18 required labels and all 49 stock overlay fixup labels resolve against the new base; current base DTB is 153,136 B, 657 nodes, 3,770 properties, 445 symbols (SHA-256 `96865c0d168407edaa05438aa5500d8cecd4131c0354f8ac479d7a1a82e3fc00`), with SCP DVFS supplies verified and current SCP/regulator phandles. See `reports/DTB_DTBO_PARITY.md`.
  - 33 stock overlay compatibles lack a counterpart in the new overlay; 13 are absent from both new overlay and new base: `focaltech,fts`, `mediatek,CAMERA_MAIN_AF`, `mediatek,adc_channel`, `mediatek,ccu_sensor_i2c_7_hw`, `mediatek,i2c_lcd_bias`, `mediatek,mtk-usb`, `mediatek,nfc`, `mediatek,subpmic`, `mediatek,subpmic_ldo`, `mediatek,subpmic_pmic`, `mediatek,usb_c_pinctrl`, `mediatek,usb_type_c`, `mediatek,vproc_buck`.
  - Touch pinctrl gap fixed by `device-modules-0003-mt6785-touch-pinctrl.patch` (commit `ab4aa0e`): stock overlay fragment@0 (target `i2c0`) applies `pinctrl-names = default,ts_int_active,ts_reset_active,ts_int_suspend,ts_reset_suspend,ts_i2c_mode,ts_eint_high` and fragment@3 (target `pio`) defines those states; the patch adds the six state nodes under `pio` with stock pinmux/GPIO values (GPIO1 `0x100`, GPIO2 `0x200`, i2c GPIO51/52 `0x3301`/`0x3401`; stock `bias-pill-up` typo corrected to standard `bias-pull-up`) and links them as `pinctrl-1`..`pinctrl-6` on `i2c0` while keeping `pinctrl-0 = <&i2c0_pins>`. GT9886 `goodix_ts_pinctrl_init()` looks up `ts_i2c_mode`/active/suspend states on the i2c adapter parent; FT3418 uses `reset-gpios`/IRQ directly. Run 16 built `mt6785.dtb` (153,136 B, SHA-256 `96865c0d168407edaa05438aa5500d8cecd4131c0354f8ac479d7a1a82e3fc00`) confirms the seven `i2c0` `pinctrl-names`, all six resolved state phandles, expected pinmux values and flags, plus the current SCP DVFS supplies. Runtime pin-mux/probe behavior remains `NEEDS_DEVICE_TEST`.
  - Known stock-overlay collisions exposed by run 16 validation (12 warnings): stock overlay adds `i2c0/touch@0` (`focaltech,fts`, reg `0x38`) next to base `i2c0/touchscreen@38` (`focaltech,ft3418`, reg `0x38`), so `i2c_check_addr_busy` rejects one client and `focaltech,fts` does not match the 6.6 FT3418 driver; `CONFIG_TOUCHSCREEN_FOCALTECH_TOUCH` is unset; stock overlay overwrites `goodix-gtx8@5d` compatible with only `goodix,gt9885`; stock overlay pinctrl state overwrites base `ts_*` with overlay-local nodes containing malformed `bias-pill-up`; 4-cell stock pio interrupts vs 6.6 `#interrupt-cells=<2>`; `irtx_pwm` and `pmic_clock_buffer_ctrl` are fixup-passive with unset configs/binding mismatches; `irq_nfc` root node is fixup-passive while ST21NFC binds `i2c3/st21nfc@8`. All remain `NEEDS_DEVICE_TEST`/OPEN.
  - Fingerprint/fragment parity: stock base `fpsensor_finger` already had `mediatek,fingerprint`/`mediatek,goodix-fp` and FPC/Goodix drivers were built in stock config; stock overlay supplied `fpc_tee@0` under spi0, raw `#vfp-supply` (not `VFP-supply`) and pinctrl fragments, while new base places `VFP-supply`/pinctrl states on both nodes. Runs `52271593685`/`52278955055`/runs 14–16 artifacts contain all built-in drivers and nodes; runtime probe/ABI remains `NEEDS_DEVICE_TEST`.
  - Display panel properties differ: new overlay names `dsi_panel_k7_38_0c_0a_fhdp_video`; stock overlay names `nt35695_fhd_dsi_cmd_truly_rt5081_drv`. The actual panel variant is not conclusively established.
- Generated `dtbo.img` now uses the stock compact DTBO v0 layout (`entries_offset=32`, first entry offset `64`, page size 2048) with 8,388,608-byte zero padding; logical `total_size=16,049`, entry size `15,985` due to smaller overlay content than stock (`total_size=50,512`, entry size `50,448`). Bootloader acceptance is unverified. `dtbo.img`/`rosemary.dtbo` identities are unchanged across runs 14–16.

**Required work**
1. Resolve the remaining stock-overlay compatible/binding collisions (33 stock-overlay compatibles lack a new-overlay counterpart; 13 are absent from both) and determine which nodes are required on this exact rosemary board; do not blindly copy stock fragments. All 18 previously missing fixup labels are now resolved (`435ea0c`), and SCP DVFS supplies are wired (`6e504b7`).
2. Confirm actual panel, touch, fingerprint, PMIC, USB-C, NFC, camera and audio hardware variants from device evidence/owner confirmation.
3. Restore/port required nodes/properties where supported by 6.6 drivers; document intentional replacements (e.g., `focaltech,ft3418` vs `focaltech,fts`) with proof.
4. Validate overlay targets, symbols, phandles, fixups, partition format, alignment and expected partition size against the bootloader; keep `python3 scripts/verify-artifacts.py --self-test` (25 fixtures) passing.
5. Document bootloader impact/acceptance of root compatible and DTBO layout via device test only after explicit approval.

**Acceptance criteria**
- Every required stock hardware function has an explicit, evidence-backed mapping to a new node/driver.
- No unresolved fixups, phandle errors or unexplained required-node omissions.
- DTBO image layout conforms to verified bootloader/partition expectations.

### P0 — Vendor kernel modules and userspace ABI

**Status:** `IN_PROGRESS` — UDC built-in source integration added and cloud link-verified (`6b35308` + `d4b776c`, runs `52271593685` through run 16); many module/ABI gaps remain `OPEN`.

**Evidence**
- ROM vendor modules use vermagic `4.19.191-perf-g83a4fd2b1ed4 SMP preempt mod_unload modversions aarch64`; they cannot be loaded by Linux 6.6 (and the 6.6 build has zero `=m` modules; enabled drivers are built in).
- Vendor init still attempts `insmod` for legacy modules including `wmt_drv`, `wlan_drv_gen4m`, `bt_drv_connac1x`, `gps_drv`, `fmradio_drv_mt6631`, `fpsgo`, `mi_memory` and `udc_lib` (`vendor/bin/init.insmod.sh` has no `set -e`, so failures do not abort init, but the services still lack the vendor modules). `init.mt6785.rc:1183` loads `mi_memory.ko` on `boot` immediately after `fpsgo.ko`.
- `mi_memory.ko` (`Interface for xiaomi memory` by Venco; imports `memblock_mem_size_in_gb`, `ufshcd_read_desc_mi`, `send_ufs_hba_data`, `ufs_get_string_desc`, `ufs_read_desc_param`) has no matching 6.6 source/config replacement. A targeted search for `mi_memory`/`mi_memory_monitor` across the pinned `device-modules`, `kernel-6.6` and `mediatek-modules` trees found only an unrelated nouveau header false positive. ELF/string/ROM profile shows it exports no `__ksymtab` symbols and only registers a `mi_memory` class/device, DDR and `ufshcd0` diagnostic sysfs groups, a char device and `mvufs` proc operations (no storage data path); static ROM references are limited to `init.mt6785.rc` and SELinux labels for `mi_memory_device/ddr/ddr_vendor` and `.../ufshcd0`, with no consumer found in vendor/system `bin`/`lib`/`lib64` and non-fatal `insmod`. System `init.rc` also chowns absent `/sys/kernel/mi_memory_monitor/*` sysfs (separate monitor). Monitoring-only profile, but runtime framework dependence is unverified; remains an unresolved P0/OPEN gap and must not be stubbed.
- `met.ko` is a minimal `MET_DEFAULT` stub (`description=MET_DEFAULT`, `Hello MET default module`), not loaded by any inspected init script, and a whole extracted-ROM grep found zero references to `met.ko`/`met_drv` outside the module itself. No static consumer is identified and no 6.6 replacement is configured (runtime consumer check remains `NEEDS_DEVICE_TEST`); `mediatek_modules/met_drv_v3` remains unintegrated.
- `gf_spi.ko` is absent from the supplied vendor module directory. The built-in fingerprint path is statically verified in runs `52271593685`, `52278955055` and 14–16: `System.map` contains `fpc_sensor_init`, `mtk6765_probe`, `gf_init`, `gf_probe`, `spi_fingerprint`, `fpc1022_fp_exist` and `goodix_fp_exist`; `.config` has `CONFIG_FPC_FINGERPRINT=y`, `CONFIG_GOODIX_FINGERPRINT=y` and `CONFIG_DEVICE_MODULES_SPI_MT65XX=y`; built `mt6785.dtb` has `fpc_tee@0` (`fpc,fpc_spi`), `fpsensor_fp_eint` and `fpsensor_finger` (`mediatek,fingerprint`, `mediatek,goodix-fp`) with `VFP-supply` and `fpsensor_fpc_rst_low/high`. FPC binds `fpc,fpc_spi`, defines `spi_fingerprint`/`fpc1022_fp_exist`, and Goodix `gf_init` returns early if FPC is detected; otherwise Goodix matches `mediatek,goodix-fp`, creates `/dev/goodix_fp` (expected by vendor HAL) and `/proc/hwinfo`. Actual sensor variant, probe result, `/dev/goodix_fp` and HAL ioctl parity remain `NEEDS_DEVICE_TEST`.
- **UDC finding/fix:** ECCCI `port_udc.c` needs the UDC callback table filled by `register_udc_functions` in `device-modules/drivers/misc/mediatek/eccci/udc/udc.c`. The real zlib sources exist in `mediatek-modules/udc` (`adler32.c`, `crc32.c`, `zutil.c`, `deflate.c`, `trees.c`, `udc_lib_main.c`, `Kbuild` with `-DZ_SOLO`), but 6.6 built zero `mediatek_modules/udc` objects and the 4.19 `udc_lib.ko` cannot load. `6b35308` adds reviewed patches:
  - `mediatek-modules-0001-udc-lib-builtin.patch` (SHA-256 `cadb6c4b2b5544748cd99bba9c5fd53f9be6ba73510dc55a991dbba962a6f25f`): builds `udc_lib.o` with `obj-y` when built in-tree while preserving `obj-m` for `KBUILD_EXTMOD`.
  - `kernel-6.6-0003-build-mtk-udc-lib.patch` (SHA-256 `1c48d1e76adbdf680ef86b6bff4b2761721092874be019ce3b40a49aa073f221`): adds `mediatek_modules/udc/` to `drivers-y` when `CONFIG_MTK_ECCI_DRIVER=y` under `CONFIG_DEVICE_MODULES_ALLOW_BUILTIN=y`.
  - `mediatek-modules-0002-udc-zprefix-symbols.patch` (SHA-256 `0850baf4ec86554c1c4ad8aac36d191a1607c4d0bd13b2d89b862928d314635e`): adds `-DZ_PREFIX` to `udc/Kbuild` so zlib symbols (`crc32`, `deflate*`, `adler32`, etc.) do not collide with other built-in kernel symbols; `udc_lib_main.c` sees the same prefixed declarations via `zlib.h`.
  - This uses the real MTK zlib library, registers the real callbacks via `udc_lib_mod_init`/`register_udc_functions`, adds no fake stubs, and preserves upstream out-of-tree `obj-m` builds. Run `52268187431` (`6b35308`) compiled all UDC zlib objects cleanly but failed final link on duplicate `crc32` with nanohub `comms.o`; `d4b776c` adds `-DZ_PREFIX`, and runs `52271593685` through run 16 passed compile, link and static validation with the UDC built-in marker present in `Image`. Runtime modem/UDC parity is `NEEDS_DEVICE_TEST`.
- **UFS vendor features finding:** `device-modules/drivers/ufs/vendor/Kconfig` defines `UFSFEATURE`/`UFSSHPB`/`UFSTW`/`UFSHID`/`UFSRINGBUF`, and `vendor/Makefile` builds their objects when enabled, but no non-vendor source references `ufsf_*`/feature code; `ufs-mediatek.c`/`ufs-mediatek.h`/sysfs have no feature hooks, and `ufs-mediatek-btag.c` checks `CONFIG_SCSI_UFS_HPB` (a different symbol with no HPB header in the tree). Enabling `CONFIG_UFSFEATURE` etc. currently adds unreferenced feature code, not restored 4.19 parity; FEATURE/HPB/TW parity is unproven/blocked pending real integration evidence and `mi_memory` hooks.

**Required work**
1. Complete the module-to-driver-to-userspace dependency matrix from the supplied ROM.
2. Compile-verify and device-test the UDC built-in path (callback registration, modem compression/checksum commands, no init-order regression).
3. Find/port or explicitly document replacements for `mi_memory` Xiaomi UFS hooks (P0 missing source), `met` (proven `MET_DEFAULT` stub with no inspected-ROM consumer), fingerprint (`gf_spi` absent but built-in FPC/Goodix coverage statically verified; runtime probe/ABI `NEEDS_DEVICE_TEST`), connectivity/FPSGO user/kernel ABI, and UFS feature parity. Do not stub storage/modem interfaces.
4. Do not force-load 4.19 modules; do not enable unreferenced vendor UFS feature code as if parity were restored.
5. Verify module signing/MODVERSIONS policy and built-in coverage against vendor init actions.

**Acceptance criteria**
- No required vendor init action depends on an incompatible 4.19 module.
- Each required HAL/service interface has a verified implementation or remains explicitly blocking.
- UFS/storage and modem/connectivity paths are not replaced with unsafe stubs.

### P0 — Boot image format, partition sizing and restore path

**Status:** `IN_PROGRESS` — AnyKernel3 staging/flash writes hardened in `4e512ff`; packaging/flashing still prohibited; restore path unresolved.

**Evidence**
- Target boot reference uses boot header v2, 2048-byte pages and a DT table layout.
- Run 16: `Image.gz` 19,560,952 bytes (SHA-256 `93b836ca614a70f7d8c1a0a40073a14810d1b54aaa2aa30de20236353e100781`), exceeds stock boot kernel section (16,670,459 B) by 2,890,493 B; arithmetic with stock ramdisk/DT table gives ramdisk offset 19,564,544, DT table offset 59,254,784, aligned end 59,424,768 B and 7,684,096 B (7.328 MiB) headroom under 64 MiB, but boot v2 repack/DT-table layout and bootloader acceptance are unverified. (Historical runs `52278955055`, `52271593685` and `52265116429` had `Image.gz` 19,559,108 B, 19,559,175 B and 19,537,797 B respectively; runs 14–16 were 19,557,821/19,557,376/19,560,952 B.)
- `build.sh -c -k` does not create an AnyKernel3 ZIP. The reviewed `kernel-6.6-0002-safe-anykernel3-no-dtbo.patch` (SHA-256 `38f68e4d062d75c94bbefe9ed4285118f1f1c64cf6f860c2b7675139badc8264`) hardens `build.sh`:
  - strips staged `dtbo`/`dtbo.img`/`vendor_dlkm`/`vendor_dlkm.img`/`system_dlkm`/`system_dlkm.img`;
  - rejects the unreviewed upstream example template (`device.name1=maguro`/`BLOCK=/dev/block/platform/omap`) so `package()` fails closed;
  - requires the expected `flash_generic dtbo;` marker in staged `ak3-core.sh`, strips `flash_generic (dtbo|vendor_dlkm|system_dlkm);` calls, and fails closed if any disallowed generic partition flash call remains.
- No rosemary-specific AnyKernel3 template/installer exists yet; `package()` intentionally dies on the upstream template. Packaging remains prohibited while P0 blockers remain.
- No untouched stock boot/recovery image and verified restore procedure are currently established (supplied boot is custom TWRP + 4.19.325).

**Required work**
1. Identify exact active boot/recovery/boot partition layout and image header from verified device dumps.
2. Verify boot header v2 fields, page alignment, kernel/ramdisk/DT table offsets, image size and partition limits.
3. Decide whether DTB is appended to kernel, stored in boot DT table, or handled separately; avoid duplicate/conflicting DTB injection.
4. Review AnyKernel3 scripts line-by-line and, if packaging is ever authorized, create a rosemary-specific reviewed template that writes only explicitly approved partitions and never implicitly writes `dtbo`.
5. Document a tested, independent restore route and exact required backups before any device test.
6. Keep installer generation disabled until all previous P0 items pass.

**Acceptance criteria**
- Repacked image layout is validated against actual device bootloader format/partition sizes.
- Installer writes only explicitly approved partitions; no implicit DTBO write.
- Verified restore package and procedure exist before a device test is proposed.

## 3. Important compatibility risks (P1)

- **Hybrid ROM:** HyperOS 4 / Android 17 system (SDK 37) paired with MIUI 14 / Android 12 vendor (VNDK 31); do not assume Android 17 vendor HAL compatibility.
- **UFS:** New config lacks some stock UFS features and Xiaomi-specific hooks used by `mi_memory`; 6.6 vendor UFS feature code is unreferenced/dead. Treat storage and boot-critical.
- **Touch/fingerprint:** New driver selections differ from stock FTS/GTX8; confirm actual controller/panel variants and HAL ABI. Built-in FPC/Goodix fingerprint drivers, DT nodes and symbols are statically verified in runs `52271593685`/`52278955055`/runs 14–16, but runtime probe/ABI remains unverified. Stock touch pinctrl states are now present on new `i2c0` and verified in the run 16 DTB (`ab4aa0e`), but runtime pin-mux/probe behavior still needs device test; stock overlay duplicate touch client/Goodix overwrite warnings remain.
- **NFC:** New ST21NFC implementation differs from stock MTK NFC DT arrangement; confirm hardware/ioctl compatibility.
- **Display/power/charging/thermal/camera/audio:** Successful DTS compilation does not prove runtime binding or correct regulator/clock/IOMMU/power-domain/HAL behavior.
- **Kernel config hardening:** LTO/CFI/SCS and module-signature settings need review against all in-kernel modules; do not weaken security settings merely to silence a failure.
- **Secure memory:** 2D_FR/TUI/page-based secure heaps remain unbacked or disabled; secure ION paths other than region-backed allocation are explicitly unsupported.

## 4. Required engineering workflow

1. Read `AGENTS.md`, `OPENCODE_PROMPT.md`, this file, `reports/COMPATIBILITY_REPORT.md`, `reports/MODULE_ABI_REPORT.md`, `reports/BUILD_REPORT.md`, `reports/ROM_INVENTORY.md` and `work/manifest.lock.md`.
2. Verify current Git branch, working tree, latest commits and latest Actions run; check `origin/ci-results` rather than stale monitor snapshots.
3. Inspect exact pinned upstream source revisions before changing code. Apply all changes through reviewed project patches and `scripts/apply-remediation-patches.sh` in the cloud runner; keep `work/upstream/` unmodified locally.
4. Work on dedicated branch `remediation/6.6-rosemary`. Make small, reviewable commits grouped by blocker; do not push while a same-ref cloud run is active (`cancel-in-progress: true`).
5. Fix one P0 blocker at a time. Update reports with source paths, symbols, commands, logs and evidence; never claim compile/static success equals boot compatibility.
6. Add repeatable scripts/tests for every static invariant that can be checked in CI (`bash -n`, `python3 -m py_compile`, isolated patch-apply/idempotency test, cloud verifier).
7. Keep packaging/flashing disabled until every P0 item is resolved and a verified restore path exists.
8. Maintain blocker status: `OPEN`, `IN_PROGRESS`, `RESOLVED_STATIC`, or `NEEDS_DEVICE_TEST`.
9. At the end, provide a concise summary: changed files, commits, tests run, test results, remaining blockers and why each is or is not safe.

## 5. Explicit prohibitions

- Do not compile kernel/modules locally on the phone.
- Do not flash, reboot, fastboot, sideload, or write to any connected device/partition.
- Do not create or publish a flashable ZIP while P0 blockers remain; request explicit owner approval before any device-side action.
- Do not force-load 4.19 vendor modules into Linux 6.6.
- Do not stub storage, ION, secure heap, modem or hardware interfaces merely to make checks pass; do not silently map secure allocations to ordinary heaps.
- Do not delete warnings or weaken validation/security settings to obtain a green CI result.
- Do not claim hardware compatibility without actual device evidence.
- Do not overwrite user data, supplied ROM images, source manifests or existing reports.

## 6. Definition of done

The project is **not** done when `Image.gz` compiles. It is ready for a carefully controlled device-test proposal only when:
- P0 ION/DMA compatibility is resolved with evidence (including secure/page-heap handling and runtime `NEEDS_DEVICE_TEST` paths);
- required DTB/DTBO nodes and partition format are validated;
- all required vendor module and userspace interfaces have replacements or proven non-use (including UDC, `mi_memory`, `met` static non-consumer/`MET_DEFAULT` stub, `gf_spi` built-in FPC/Goodix static coverage, UFS feature parity);
- boot image layout is verified and restore path documented/tested;
- CI checks pass and reports accurately reflect remaining runtime-only risks.

Even then, device testing must be a separate, explicitly approved phase. This document does not authorize flashing.
