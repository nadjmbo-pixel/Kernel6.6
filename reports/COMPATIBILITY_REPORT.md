# Compatibility report — Linux 6.6 on HyperOS 4 / Android 17 rosemary

## Decision

**BLOCKED / NO-GO for flashing or packaging.** The 6.6 source tree and cloud
compile pipeline are identifiable and a compile-only cloud build succeeds
(see `reports/BUILD_REPORT.md`), but compatibility with the owner's actual ROM
is not established. No `NBKERNEL-rosemary-6.6.zip` boot package should be
produced, and no device-side action should be taken.

Compilation result does not equal bootability. Static analysis shows
concrete blockers in legacy ION/DMA-heap coverage, DMA-heap DT registration,
DTB/DTBO structure, vendor modules, and unverified hardware/HAL variants.
Real-device testing and a verified restore path are prerequisites for any GO.

### Remediation progress (branch `remediation/6.6-rosemary`, 2026-12-29)

Source-level fixes are now applied through reviewed project patches in the
cloud runner (not by editing upstream checkouts):

- `1019f74` + `e01e2ee`: new `CONFIG_MTK_ION_COMPAT` legacy `/dev/ion`
  compatibility driver over the real 6.6 MTK DMA-BUF heaps. Cloud run
  `52265116429` (commit `4e512ff`) compiled it successfully and linked its
  marker into `Image`; runtime ABI compatibility is **NEEDS_DEVICE_TEST**.
  Secure/page-heap gaps remain (see §5).
- `4e512ff`: `mt6785.dts` root compatible is now
  `"mediatek,MT6785", "mediatek,mt6785"` (stock first, lowercase retained for
  6.6 drivers); cloud run `52265116429` produced `mt6785.dtb` with both.
- `4e512ff`: `build.sh` is hardened so AnyKernel3 staging strips
  `dtbo`/`vendor_dlkm`/`system_dlkm`, rejects the unreviewed example template,
  strips generic dtbo/dlkm flash calls, and fails closed on disallowed writes.
  Packaging remains disabled; no rosemary template exists yet.
- `6b35308`: real in-tree `mediatek_modules/udc` zlib library is now wired
  built-in when `CONFIG_MTK_ECCI_DRIVER=y` (preserving `obj-m` for external
  builds). Cloud run `52268187431` compiled all six UDC zlib objects cleanly
  but failed final link with duplicate `crc32` against nanohub
  `sensorHub/nanohub/comms.o`; `d4b776c` adds `-DZ_PREFIX` to the UDC Kbuild
  (`mediatek-modules-0002-udc-zprefix-symbols.patch`), and cloud run
  `52271593685` (`d4b776c`) then passed compile, link and static validation
  (`build-status.txt=0`, `validation-status.txt=0`) with the UDC built-in
  marker present in `Image`. Modem UDC runtime parity remains
  **NEEDS_DEVICE_TEST**.
- `ab4aa0e`: restore the stock touch pinctrl states on MT6785 `i2c0`
  (`device-modules-0003-mt6785-touch-pinctrl.patch`, plus verifier/apply-script
  checks) and rebuild in run `52278955055` (8-patch set, `build-status.txt=0`,
  `validation-status.txt=0`, 9 warnings). Built `mt6785.dtb` now contains
  `i2c0` `pinctrl-names` and all six `ts_*` state nodes/pinmux values from the
  stock overlay; runtime touch probe/pin-mux parity remains
  **NEEDS_DEVICE_TEST**.
- `435ea0c`: add the 18 stock-overlay fixup labels/nodes and
  `i2c1`/`i2c8`/`i2c1_pins` to `mt6785.dtsi`
  (`device-modules-0004-mt6785-stock-overlay-fixup-nodes.patch`, SHA-256
  `bfb8d7d085aedb8f444084a92eca3c22042b36d935d64600022dd26fb94da1e0`);
  all 49 stock overlay fixup labels now resolve against the new base. Runtime
  overlay application and the remaining stock-overlay collisions remain
  unresolved (**NEEDS_DEVICE_TEST**).
- `182917d`: pack `dtbo.img` with the stock compact DTBO layout
  (`entries_offset=32`, first entry offset 64, page size 2048) and 8 MiB
  zero padding (`kernel-6.6-0004-dtbo-stock-layout.patch`); verified in runs
  14–16 with `total_size=16,049` and entry size 15,985.
- `6e504b7`: wire the stock SCP DVFS sshub regulators
  (`mt6359p_vcore_sshub_reg`/`mt6359p_vsram_others_sshub_ldo`) and
  `pmic`/`dvfsrc-vscp-supply`/`sshub-vcore-supply`/`sshub-vsram-supply` on
  `scp_dvfs` (`device-modules-0005-mt6785-scp-dvfs-supplies.patch`); built
  run 16 `mt6785.dtb` is 153,136 B (657 nodes, 3,770 properties, 445
  symbols), verified in runs 15–16.
- `ceee944`: enable `CONFIG_MTK_GZ_LOG=y` and `CONFIG_MICROTRUST_TZ_LOG=y`
  for TEE/GenieZone logging parity
  (`kernel-6.6-0005-enable-mtk-tee-logs.patch`); run 16 `.config` has both
  options and `System.map` contains `trusty_gz_log_probe`/
  `get_gz_log_buffer` plus Microtrust TZ log symbols. Runtime TEE firmware
  protocol/behavior remains **NEEDS_DEVICE_TEST**.
- `4cc1c41`: extend `scripts/verify-artifacts.py` to require
  `trusty_gz_log_probe` in `System.map` and add the negative fixture
  (self-test 25 fixtures); locally validated 25/25 against run 16 artifacts
  (no run-17 artifacts were retained because `ci-results` is force-pushed per
  run).
- Latest full cloud-verified run is **run 16** (`52498979003`, commit
  `ceee944`, 12 patches: `build-status.txt=0`, `validation-status.txt=0`,
  12 compatibility warnings, 0 `.ko` files). The four mandatory remediation
  reports are `reports/UPSTREAM_REQUIREMENTS_MATRIX.md`,
  `reports/SECURE_MEMORY_REMEDIATION.md`, `reports/DTB_DTBO_PARITY.md` and
  `reports/VENDOR_ABI_REMEDIATION.md`.

The verdict remains **BLOCKED / NO-GO**; none of these changes has been
device-tested, and the remaining P0 gaps below are unresolved.

## Evidence

### 1. The ROM is a hybrid Android 17 / Android 12 vendor stack

- `system_a` / `system_ext_a` / `mi_ext_a`: HyperOS 4.0 Android 17 (SDK 37),
  `OS4.0.8.0.XBNMIXM`, build `CP2A.260605.016`, patch `2026-11-01`.
- `vendor_a`: MIUI 14 Android 12 (SDK 31), `V14.0.17.0.TFFMIXM`, build
  `SP1A.210812.016`, patch `2024-12-01`, VNDK 31.
- `vbmeta_system.img` reports a third string (`missi:13/.../V14.0.17.0.TFFMIXM`,
  Android 13), while `vbmeta_vendor.img` reports Android 12 MIUI 14.
- The device/vendor repos are LineageOS 24 `rosemary` configs for the MIUI 14
  Android 12 binary base (`proprietary-files.txt` references
  `V14.0.17.0.TFFMIXM`), not a HyperOS 4 Android 17 vendor bring-up.
- This hybrid-ROM pattern means an AOSP/Lineage 6.6 kernel bring-up cannot
  assume a matching Android 17 vendor HAL contract, and a kernel built for
  the Lineage base is not automatically compatible with the HyperOS 4
  system/vendor combination.

### 2. Boot image is already custom (TWRP ramdisk + 4.19.325 hyperkernel)

Supplied `boot.img` is not an untouched stock Xiaomi boot image:

- Boot header v2, page size 2048, kernel size 16,670,459, ramdisk size
  39,688,659, `dtb_size=168,449`, `os_version=0x18000189` (header encodes
  Android 12.0.0 / patch 2024-09, older than the HyperOS system).
- Kernel: `Linux version 4.19.325-hyperkernel_01820261209` built by
  `w4xone@hyperos` with ZyC clang 14.0.6; extracted stock config uses full
  LTO (`CONFIG_LTO_CLANG=y`), no CFI, `CONFIG_MODVERSIONS=y`,
  `CONFIG_KSU=y` + `CONFIG_KSU_MANUAL_HOOK=y` +
  `CONFIG_KSU_NEXT_LEGACY_HOOK=y`.
- Ramdisk is TWRP (`ro.product.system.name=twrp_rosemary`,
  `PB-12-20260315-twrp_rosemary-HOMEMADE`, SDK 32, `twrp_rosemary-eng`), not a
  stock HyperOS init ramdisk.
- No untouched stock boot/recovery image is verified in this workspace, so a
  safe restore plan for a boot experiment is not yet established.

### 3. Boot header / DTB / DTBO layout and content differ

#### Boot layout arithmetic

Stock boot v2 reference (`page_size=2048`, `kernel_offset=2048`):

- kernel section: `16,670,459` bytes; ramdisk offset `16,672,768`, size
  `39,688,659`; DT table offset `56,363,008`, size `168,449`; aligned end
  `56,532,992`; 64 MiB partition headroom `10,575,872` bytes (10.086 MiB).
- Stock kernel section contains the gzip kernel plus appended base FDT
  (168,385 B) and overlay FDT (50,448 B). Boot-header DT table is a **DT
  table** (`0xd7b7ab1e`, big-endian fields, total size 168,449, one entry at
  offset 64, size 168,385) wrapping the same base FDT; it is not a bare FDT.
- `dtbo.img` is a DT table v0 with one 50,448-byte overlay at offset 64,
  identical to the overlay appended in the boot kernel; the file is 8 MiB
  padded (`8,388,608` bytes).
- With the latest `Image.gz` from run 16 (19,560,952 B, SHA-256
  `93b836ca614a70f7d8c1a0a40073a14810d1b54aaa2aa30de20236353e100781`, commit
  `ceee944`) and the existing stock ramdisk/DT-table reference: kernel
  offset 2,048; ramdisk offset 19,564,544; DT table offset 59,254,784;
  aligned end 59,424,768; **headroom 7,684,096 B (7.328 MiB)** under 64 MiB.
  The new `Image.gz` exceeds the stock kernel section (16,670,459 B) by
  2,890,493 B, so a boot v2 repack and its DT-table layout are not verified.
- Linux 6.6 upstream `build.sh` produces `Image.gz`, `mt6785.dtb`, and a
  freshly packed `dtbo.img` from `mt6785.dts` + `rosemary.dtso`. The device
  `BoardConfig.mk` expects boot header v2, pagesize 2048, base
  `0x40078000` + kernel offset `0x8000` = `0x40080000`, tags `0x4bc80000`,
  `BOARD_KERNEL_IMAGE_NAME=Image.gz`, `BOARD_KERNEL_SEPARATED_DTBO=true`.
- Upstream `build.sh` AnyKernel3 path copies a raw `dtb` into `$SPLITIMG/dtb`
  and injects it before `write_boot`; upstream AnyKernel3 `write_boot` also
  automatically calls `flash_generic dtbo`, and `build.sh` copies `dtbo.img`
  into the zip. Packaging with upstream defaults would replace the `dtbo`
  partition and conflicts with project rules. The project now patches
  `build.sh` in the cloud (`kernel-6.6-0002-safe-anykernel3-no-dtbo.patch`) to
  strip staged `dtbo`/`vendor_dlkm`/`system_dlkm` files and generic flash
  calls, reject the unreviewed upstream example template, and fail closed if
  any disallowed flash call remains. Packaging is still disabled (`-k`), no
  rosemary-specific template exists, and this does not authorize packaging.
- The generated `dtbo.img` now matches the stock compact DTBO v0 layout
  (`entries_offset=32`, first entry at offset `64`, page size 2048) and is
  zero-padded to the 8 MiB `BOARD_DTBOIMG_PARTITION_SIZE`; logical
  `total_size=16,049`, entry size `15,985` (the overlay content is smaller
  than stock's `total_size=50,512`/entry `50,448`). Bootloader acceptance of
  the content/DTBO layout is unverified.

#### Base FDT differences (stock vs 6.6)

- Stock base FDT: 168,385 B, 865 nodes, 3,932 properties, 313
  `__symbols__` entries; root `model = "MT6785"`,
  `compatible = "mediatek,MT6785"` (uppercase), 588 root children.
- 6.6 `mt6785.dtb` (run 16, commit `ceee944`, after patches 0004/0005):
  153,136 B, 657 nodes, 3,770 properties, 445 `__symbols__` entries; root
  `model = "MediaTek MT6785"`, `compatible = "mediatek,MT6785",
  "mediatek,mt6785"` (both strings, stock first), 107 root children; SHA-256
  `96865c0d168407edaa05438aa5500d8cecd4131c0354f8ac479d7a1a82e3fc00`.
  (Run `52295852587` was 152,619 B/655 nodes/3,756 props/443 symbols before
  the SCP DVFS supplies; earlier runs `52278955055`/`52271593685`/`52265116429`
  were 148,677 B/147,550 B/147,550 B.) The root-compatible string mismatch
  is resolved at source/static level; bootloader acceptance is still
  unverified.
- Source files after patches 0002/0003/0004/0005: `mt6785.dts` carries the
  dual root compatible; `mt6785.dtsi` adds the six touch pinctrl states, the
  12 root/3 bus nodes plus 4 label aliases needed by the stock overlay
  (`device-modules-0004`), and the SCP DVFS sshub regulators/supplies
  (`device-modules-0005`); `rosemary.dtso` remains 14,461 B. Compilation of
  these files is not proof that regulators, power domains, IOMMU, storage,
  display, camera, modem, charging or touch bind correctly at runtime.
- Compatible sets: stock base has 612 strings, new base 275; 148 are common,
  464 stock-only and 127 new-only.

#### Overlay FDT differences (stock vs 6.6)

Exact FDT walk (the earlier "148 fragment nodes / 28 `&` overrides" wording
was imprecise):

- Stock overlay FDT: 50,448 B, 363 nodes, 1,127 properties, 69 root children,
  123 `__symbols__` entries; **74 `fragment@` nodes / 74 `__overlay__`
  nodes** (66 root-level + 8 nested), 49 `__fixups__` labels. All 49 labels
  resolve in the stock base's 313 symbols.
- 6.6 `rosemary.dtbo`: 15,985 B, 70 nodes, 255 properties, 25 symbols;
  **14 `fragment@` nodes / 14 `__overlay__` nodes** (11 root-level + 3
  nested), 11 `__fixups__` labels and 12 fixup entries. All 11 root fragments
  resolve against the new base's 443 symbols (10 via label targets plus one
  `target-path = "/"`), and all 12 fixup entries resolve.
- **Stock overlay fixup labels resolved by patch 0004 (`435ea0c`):** the 18
  labels that were missing from the pre-patch base are now supplied:
  `dsi_te`, `gpio_usage_mapping`, `i2c1`, `i2c8`, `irq_nfc`, `irtx_pwm`,
  `main_pmic`, `msdc1_ins`, `mt6360_pmu`, `mt_pmic_vfp_ldo_reg`,
  `mt_pmic_vtp_ldo_reg`, `pmic_clock_buffer_ctrl`, `smart_pa`,
  `subpmic_pmu_eint`, `tcpc_pd`, `thermal_message`, `touch`, `xiaomi_touch`.
  Run 16 validation confirms all 18 resolve and all 49 stock overlay fixup
  labels exist in the new base `__symbols__`; see
  `reports/DTB_DTBO_PARITY.md` for the nodes added and remaining stock-overlay
  collisions.
- Stock overlay has 42 distinct `compatible` strings; the new overlay has
  10 (9 common). **33 stock overlay compatibles have no counterpart in the
  new overlay:** 20 appear elsewhere in the new base (for example camera
  sensor/CCU nodes, `fpc,fpc_spi`, `goodix,gt9885`, `awinic,aw87xxx_pa`,
  `ir,ir_spi`, `xiaomi,wl2866d`), while **13 are absent from both the new
  overlay and the new base**: `focaltech,fts`, `mediatek,CAMERA_MAIN_AF`,
  `mediatek,adc_channel`, `mediatek,ccu_sensor_i2c_7_hw`,
  `mediatek,i2c_lcd_bias`, `mediatek,mtk-usb`, `mediatek,nfc`,
  `mediatek,subpmic`, `mediatek,subpmic_ldo`, `mediatek,subpmic_pmic`,
  `mediatek,usb_c_pinctrl`, `mediatek,usb_type_c`, `mediatek,vproc_buck`.
- **Chosen/video properties:** the new overlay **does** include chosen video
  properties (`atag,videolfb-fb_base_l=0x7bd20000`, `islcmfound=1`,
  `islcm_inited=1`, `fps=6000`, `atag,videolfb-vramSize=0x022e0000`,
  `atag,videolfb-lcmname="dsi_panel_k7_38_0c_0a_fhdp_video"`) and **does**
  include LCM pin groups in `pio` (`lcd_bias_enp/enn`, `lcm_rst_out`,
  `lcd_ldo18_out`, `lcm_ldo3_out`, `lcm_dsi_te`) referenced by `mtkfb`
  pinctrl 0–10. Stock overlay instead sets
  `atag,videolfb-lcmname="nt35695_fhd_dsi_cmd_truly_rt5081_drv"` with
  `vramSize=0x017e8000` and empty `islcm_inited`; actual hardware panel
  variant is not yet proven.
- Stock overlay provides board-level `focaltech,fts` touch, `goodix,gt9885`,
  `fpc,fpc_spi`, camera, sub-PMIC, USB Type-C, NFC and audio-PA nodes; the
  6.6 tree moves some nodes into the base and omits/differs on others. The
  DTBO delta must be reviewed node-by-node before packaging.

### 4. Vendor kernel modules cannot load into 6.6

Full detail is in `reports/MODULE_ABI_REPORT.md`.

- ROM `/vendor/lib/modules` has 11 `.ko` files, all vermagic
  `4.19.191-perf-g83a4fd2b1ed4 SMP preempt mod_unload modversions aarch64`
  with 4.19 `__versions` CRCs. The supplied custom boot kernel is a 4.19.325
  hyperkernel (and its own module vermagic is not verified against these
  modules).
- 6.6 `rosemary_66_defconfig` builds zero `=m` modules; all enabled drivers
  are built-in. The built `.config` has `CONFIG_MODVERSIONS=y`,
  `CONFIG_MODULE_SIG=y`, `CONFIG_MODULE_SIG_PROTECT=y`,
  `CONFIG_LTO_CLANG_THIN=y`, `CONFIG_CFI_CLANG=y`,
  `CONFIG_SHADOW_CALL_STACK=y`, and cloud-only `CONFIG_DEBUG_INFO_NONE=y`.
- Vendor init still attempts `insmod`:
  `init.mt6785.rc` on `boot` loads `fpsgo.ko` and `mi_memory.ko`;
  `init.wmt_drv.rc`/`init.connfem.rc` load on `boot`; `init.wlan_drv.rc`,
  `init.bt_drv.rc`, `init.gps_drv.rc` and `init.fmradio_drv.rc` load on
  `vendor.connsys.driver.ready=yes|no`; `init.udc_lib.rc` loads on
  `early-init`. `vendor/bin/init.insmod.sh` has no `set -e`, so failed
  `insmod` commands do not abort the script, but the vendor `.ko` itself
  still cannot bind to 6.6.
- Built-in connectivity/FPSGO/ECCCI paths exist, but no device test shows
  their sysfs/ioctl/device-node contracts match HyperOS/MIUI vendor services.
- **Concrete replacement gaps:** `mi_memory.ko` (loaded by
  `init.mt6785.rc:1183`; GPL module `Interface for xiaomi memory` by Venco;
  imports `memblock_mem_size_in_gb`, `ufshcd_read_desc_mi`, `send_ufs_hba_data`,
  `ufs_get_string_desc` and `ufs_read_desc_param`) has no matching 6.6
  source/config replacement. A targeted search for
  `mi_memory`/`mi_memory_monitor` across the pinned `device-modules`,
  `kernel-6.6` and `mediatek-modules` trees found only an unrelated nouveau
  header false positive. ELF/string/ROM profile: the module exports no
  `__ksymtab` symbols (no module can resolve against it), registers only a
  char device/class `mi_memory`/`mi_memory_device`, DDR and `ufshcd0` sysfs
  groups (descriptor dumps, error/tag/req stats, `hr`/`show_hba`) plus `mvufs`
  proc operations; no storage data path is present. Static ROM references
  occur only in `init.mt6785.rc` and SELinux genfs labels for
  `mi_memory_device/ddr/ddr_vendor` and `mi_memory_device/ufshcd0`; searches
  of vendor/system `bin`/`lib`/`lib64` found no consumer, and init `insmod`
  is non-fatal. System `init.rc` also chowns `/sys/kernel/mi_memory_monitor/*`
  (separate absent memory-monitor sysfs; non-fatal). This is a
  monitoring/diagnostic ABI gap rather than a statically proven storage
  dependency, but runtime framework use is unverified, so it remains
  unresolved/P0 until proven unnecessary; it must not be stubbed.
  `met.ko` is a minimal `MET_DEFAULT` stub (`description=MET_DEFAULT`,
  `Hello MET default module`), is not loaded by any inspected init script,
  and a whole extracted-ROM grep found zero references to `met.ko`/`met_drv`
  outside the module itself. No 6.6 replacement is configured for `met.ko`;
  no static consumer is identified (runtime consumer check remains
  `NEEDS_DEVICE_TEST`). For `udc_lib.ko`, commit `6b35308`
  adds reviewed patches to build the real in-tree `mediatek-modules/udc`
  zlib library (`adler32.c`, `crc32.c`, `zutil.c`, `deflate.c`, `trees.c`,
  `udc_lib_main.c`) built-in when `CONFIG_MTK_ECCI_DRIVER=y` and preserve
  external `obj-m` builds, using the real `register_udc_functions` callback
  path (no stub). Run `52268187431` compiled the UDC objects cleanly but hit
  duplicate `crc32` at final link; `d4b776c` adds `-DZ_PREFIX`, and run
  `52271593685` passed compile, link and validation with the UDC built-in
  marker in `Image`. Modem UDC runtime parity remains
  **NEEDS_DEVICE_TEST**.
- **UFS vendor feature dead-code finding:** enabling
  `CONFIG_UFSFEATURE`/`UFSSHPB`/`UFSTW`/`UFSHID`/`UFSRINGBUF` currently
  compiles unreferenced feature objects: no non-vendor source calls
  `ufsf_*`/feature hooks, `ufs-mediatek.c`/`ufs-mediatek.h`/sysfs have no
  hooks, and `ufs-mediatek-btag.c` checks `CONFIG_SCSI_UFS_HPB` (a different
  symbol with no HPB header in the tree). Enabling those symbols is not
  restored UFS feature parity; real integration and `mi_memory` hooks remain
  blockers.
- `gf_spi.ko` is listed in `/vendor/lib/modules/modules.load` but absent from
  the ROM directory. The 6.6 build has built-in FPC and Goodix fingerprint
  drivers (`CONFIG_FPC_FINGERPRINT=y`, `CONFIG_GOODIX_FINGERPRINT=y`,
  `CONFIG_DEVICE_MODULES_SPI_MT65XX=y`) and matching DT nodes; run 16
  artifacts confirm the built-in symbols/nodes statically (see §6). The
  4.19 `.ko` gap and runtime HAL/device-node parity remain
  unresolved and `NEEDS_DEVICE_TEST`.

#### 4.1 Vendor init / device-node expectations (static)

- `vendor/etc/ueventd.rc`: `/dev/st21nfc 0660 nfc radio` (line 60),
  `/dev/ion 0666 system graphics` (line 142), `/dev/touch 0660 root system`
  (line 145). No vendor init `wait_for` on `/dev/ion` or `/dev/dma_heap/*`
  was found; init does `wait_for_prop hwservicemanager.ready` in a few
  scripts.
- Fingerprint init: `init.mt6785.rc:490` runs `chmod 0666 /dev/goodix_fp`;
  the fingerprint HAL rc runs `chmod 0644`/`chown system system` on
  `/dev/goodix_fp` and chowns SPI sysfs attributes. Touch feature rc expects
  `/dev/xiaomi-touch` and `/sys/class/touch/tp_dev/fod_status`.
- NFC: `init.stnfc.rc` starts `nfc_hal_service` on `post-fs` when
  `ro.boot.hwname=rosemary`; `ueventd.rc` expects `/dev/st21nfc`.
- Core graphics/camera/media services (`vendor.gralloc-4-0`,
  `vendor.hwcomposer-2-2`, `camerahalserver`, `media.c2`) have no explicit
  shell-level `wait_for` for `/dev/ion`; they expect kernel/HAL device nodes
  to exist when they start. Missing nodes would degrade or fail those
  services rather than stop `init` itself, so a boot might reach some
  userspace stages without proving the hardware stack works. Static evidence
  cannot prove which services tolerate failure.

### 5. Legacy ION / DMA-BUF heap blocker

This is the largest newly confirmed incompatibility.

#### Stock/new configuration and kernel implementation

- Stock config: `CONFIG_ION=y`, `CONFIG_MTK_ION=y`,
  `# CONFIG_MTK_ION_SEC_HEAP is not set`, `CONFIG_MTK_SSMR=y`.
- 6.6 config: no `CONFIG_ION`/`CONFIG_MTK_ION` (or `CONFIG_MTK_SSMR`
  symbol); `CONFIG_IONIC` is off; `CONFIG_DMABUF_HEAPS=y`,
  `CONFIG_DMABUF_HEAPS_DEFERRED_FREE=y`, `CONFIG_DMABUF_HEAPS_PAGE_POOL=y`,
  `CONFIG_DEVICE_MODULES_DMABUF_HEAPS_SYSTEM=y`,
  `# CONFIG_DMABUF_HEAPS_SYSTEM is not set`,
  `# CONFIG_DMABUF_HEAPS_DEBUG is not set`,
  `# CONFIG_MTK_HANG_DETECT is not set`.
- `find` over the pinned upstream checkouts found **zero** legacy ION driver
  implementation files (`ion.c`, `ion_priv.h`, `ion_drv.c`, `ion_iommu.c`).
  Only headers remain (`device-modules/include/linux/ion.h`,
  `include/uapi/linux/ion.h`, selftest header); `kernel-6.6`'s
  `drivers/staging/android` contains only ashmem, and `drivers/dma-buf/heaps`
  has upstream `system_heap`/`cma_heap`, not an ION char-driver backend.
  Names such as `mtk_drm_gem_ion_*`, `ISP_ion_*` in `System.map` are
  internal/compatibility function names, not proof of a `/dev/ion` device.
- No legacy ION driver existed in the pinned upstream trees. The project has
  now added a reviewed compatibility driver
  (`device-modules/drivers/dma-buf/heaps/mtk_ion_compat.c`, 2,085 lines via
  `device-modules-0001-mtk-ion-compat.patch`, enabled by
  `CONFIG_MTK_ION_COMPAT=y`) that registers a real `/dev/ion` misc device
  (`name = "ion"`, mode `0666`) on top of the real 6.6 registered MTK
  DMA-BUF heaps. It implements legacy ION ABI v2 native/compat ioctls,
  per-client handle/ref semantics, heap mapping (system→`system`/
  `system-uncached`; multimedia/camera→`mtk_mm`/`mtk_mm-uncached`; secure
  heaps→region/aligned heaps), allocation via `dma_heap_buffer_alloc`/
  `dma_buf_fd`, cache sync via real dma-buf vmap + dcache operations, and
  explicit errors for unsupported operations. It never silently maps secure
  allocations to ordinary heaps.
- **Implemented limitations / remaining ION blockers:** secure
  `ION_FLAG_MM_HEAP_INIT_ZERO` returns `-EOPNOTSUPP` (6.6 `mtk_sec_heap` has
  no zero/clean path); `ION_SYS_GET_PHYS`, `ION_MM_CONFIG_BUFFER(_EXT)`,
  `ION_MM_GET_IOVA(_EXT)` and `USE_PA` cache sync return explicit errors;
  legacy heap 17 (`mtk_2d_fr_region`) is unbacked and fails `-ENODEV`;
  page-heaps have no `ssheap` backing (see below); `CONFIG_MTK_CAM_SECURITY_SUPPORT`
  is unset/undefined and `SSMR_FEAT_2D_FR` is hardcoded off; TUI driver is
  disabled. Cloud compile/link/validation success (run 16; first compiled in
  `52265116429`) proves compilation/static validation only; userspace ABI
  compatibility remains **NEEDS_DEVICE_TEST**.

#### Vendor/system userspace dependency on `/dev/ion`

- `vendor/etc/ueventd.rc:142` creates `/dev/ion 0666 system graphics`;
  `libion.so` exports legacy `ion_open`/`ion_close`/`ion_alloc`/
  `ion_import`; `libion_mtk.so` exports `mt_ion_open`/`mt_ion_close` and
  depends on `libion.so` and `libion_ulit.so`.
- A raw string scan of top-level `.so` files found `ion_open` /
  `mt_ion_open` / `/dev/ion` / `/dev/dma_heap/` in 32/24/11/2 files under
  `vendor/lib64`, 25/20/4/2 under `vendor/lib`, 10/0/2/2 under
  `system/system/lib64`, and 1/0/0/1 under `system_ext/lib64` (counts are
  files containing the string, not ELF import counts).
- ELF inspection of the vendor gralloc allocator and mapper
  (`android.hardware.graphics.{allocator,mapper}@4.0-impl-mediatek.so`)
  shows `DT_NEEDED` on `libdmabufheap.so`, `libion_mtk.so`, `libion.so`, and
  undefined imports of `mt_ion_open`, `ion_import`, `ion_close`,
  `ion_custom_ioctl`. Their strings request DMA-heap names `system`,
  `system-uncached`, `mtk_mm`, `mtk_mm-uncached`, `mtk_prot_region`,
  `mtk_2d_fr_region`, `mtk_svp_page-uncached`, `mtk_wfd_page-uncached` and
  ION names `ion_sec_heap_protected`, `ion_sec_heap_wfd`,
  `ion_sec_heap_2d_fr`, `ion_mm_heap`, with error/fallback strings such as
  `No %s heap, ion name %s...`, `libdmabufheap allocation failed for %s
  heap, falling back to system heap`, and `libdmabufheap fallback allocation
  failed`.
- `vendor/lib64/libcodec2_mtk_c2store.so` also has `DT_NEEDED` on
  `libion.so`, `libion_mtk.so`, `libdmabufheap.so` and names `mtk_mm`,
  `mtk_mm-uncached`, `mtk_svp_region-aligned`; other vendor libraries
  reference `mtk_svp_region`, `mtk_prot_region`, `ion_mm_heap` and secure
  heap names.
- The HyperOS `system/system/lib64/libdmabufheap.so` has
  `CheckIonSupport()` and `MapNameToIonHeap()` compiled as 12-byte stubs
  (`bti c; mov w0, wzr; ret` => return false/0), contains `/dev/dma_heap/`,
  and has no `/dev/ion` string or `libion` dependency. Thus the system-side
  ION compatibility path is gone, while vendor gralloc and other vendor libs
  still import ION APIs. Runtime fallback behavior is **unverified**.

#### DMA-heap registration in the 6.6 build

- Built-in `mtk_system_heap.c` registers dynamic aliases `system`,
  `system-uncached`, `mtk_mm`, `mtk_mm-uncached` (subject to
  `CONFIG_DEVICE_MODULES_DMABUF_HEAPS_SYSTEM=y`).
- `mtk_sec_heap.c` parses `mediatek,dmaheap-mtk-sec-region` and
  `mediatek,dmaheap-mtk-sec-page` DT nodes. The new `mt6785.dtsi` contains
  five nodes, yielding nine names: `mtk_prot_region` +
  `mtk_prot_region-aligned`, `mtk_svp_region` + `mtk_svp_region-aligned`,
  `mtk_wfd_region` + `mtk_wfd_region-aligned`, `mtk_tui_region` +
  `mtk_tui_region-aligned`, and `mtk_svp_page-uncached`.
- **Page-heap `ssheap` finding:** the 6.6 secure page-heap path requires an
  `ssheap` platform device (`dev_name` starting `"ssheap"`, compatible
  `mediatek,trusted_mem`/`mediatek,trusted_mem_ssheap`, memory-region);
  `ssheap_set_cma_region()` issues `HYP_PMM_SET_CMA_REGION` SMC. No `ssheap`
  node exists in `mt6785.dtsi` or any pinned 6.6 MTK DTS, so `ssheap_dev`
  stays NULL and `ssheap_alloc_non_contig()` returns NULL. Per review, the
  project does **not** add `mtk_prot_page-uncached`/`mtk_wfd_page-uncached`
  nodes or `prot-page-based-size`/`wfd-page-based-size` properties until a
  viable backing exists.
- **Missing from DT/config but referenced by kernel drivers and/or vendor
  gralloc:** `mtk_2d_fr_region`, `mtk_2d_fr_region-aligned`,
  `mtk_prot_page-uncached`, `mtk_wfd_page-uncached`. In-tree references
  include `mtk_vcodec_util.c` (`mtk_wfd_page-uncached`), Mali protected
  allocator / `iommu_test.c` (`mtk_prot_page-uncached`,
  `mtk_2d_fr_region`), and `mtk_heap_debug.c`'s expected heap list (which
  also lists `mtk_sapu_*` heaps; DMA-heap debug/hang-detect is off). Stock DTB
  has an `ion-carveout-heap` node (`size 0xc000`, alignment `0x1000`) and
  `ssmr-reserved-cma_memory`; the new base has `ssmr-reserved-cma_memory`
  (`size 0x10000000`, alignment `0x1000000`) but no `ion-carveout-heap` or
  the missing secure heap nodes.
- `memory-ssmr-features` exists in both stock and new DTS with
  `2d_fr-size = <0 0x8000000>`, `wfd-size`, `tui-size`, etc. In
  `memory_ssmr_module.c`, `SSMR_FEAT_2D_FR` is enabled only under undefined
  `CONFIG_MTK_CAM_SECURITY_SUPPORT` (not defined by any inspected Kconfig;
  referenced only in #ifdefs), and `SSMR_FEAT_TUI` requires
  `CONFIG_TRUSTONIC_TRUSTED_UI` or `CONFIG_BLOWFISH_TUI_SUPPORT`.
- Built config relevant values: `CONFIG_MTK_SECURE_MEM_SUPPORT=y`,
  `CONFIG_MTK_TRUSTED_MEMORY_SUBSYSTEM=y`, `CONFIG_MTK_PROT_MEM_SUPPORT=y`,
  `CONFIG_MTK_PROT_MEM_SSHEAP_V2=y`, `CONFIG_MTK_CAMERA_MEM_SUPPORT=y`,
  `# CONFIG_MTK_CAMERA_MEM_SECURE_SUPPORT is not set`,
  `# CONFIG_MTK_CAM_SECURITY_SUPPORT is not set` (symbol absent),
  `# CONFIG_TRUSTONIC_TEE_SUPPORT is not set`,
  `# CONFIG_TRUSTONIC_TRUSTED_UI` absent,
  `# CONFIG_MICROTRUST_TUI_DRIVER is not set`,
  `# CONFIG_BLOWFISH_TUI_SUPPORT` absent, `CONFIG_MTK_TEE_GP_SUPPORT=y`,
  `CONFIG_MICROTRUST_TEE_SUPPORT=y`. Stock also had
  `CONFIG_MTK_CAM_SECURITY_SUPPORT` unset, so current 2D_FR/TUI gating is
  not proven compatible with the vendor's ION-era secure-heap use.
- Static consequence: even if graphics can allocate from `system`/`mtk_mm`,
  protected/secure 2D-FR/WFD/camera paths require heaps and SSMR features that
  are currently not registered/enabled, and legacy ION fallback has no kernel
  backend. This is a hard compatibility blocker until resolved or proven
  unnecessary for this ROM.

### 6. Built-in driver coverage vs hardware variants

- **Display:** new base has `dsi@14014000` (`mediatek,mt6785-dsi`) and
  `panel@0` (`samsung,s6e8fc0-k7-38-0c-0a`); built config has
  `CONFIG_DRM_PANEL_ROSEMARY_S6E8FC0=y`, `CONFIG_DRM_MEDIATEK_V2=y`. The panel
  driver matches `samsung,s6e8fc0-k7-38-0c-0a`, `xiaomi,rosemary-s6e8fc0`,
  `visionox,k7-44-06-0b`, `visionox,k7-44-0e-0b` and supports three panel
  descriptions; the ROM has three `dsi_panel_k7_*_mi.xml` files. New overlay
  chosen LCM name matches `k7_38_0c_0a`; stock overlay chosen name is
  `nt35695_fhd_dsi_cmd_truly_rt5081_drv`. Stock config used `CONFIG_MTK_FB=y`
  with `# CONFIG_DRM is not set`, whereas 6.6 uses DRM/KMS; actual panel
  variant and full display-stack parity are unverified.
- **Touch:** new base has `touchscreen@38` compatible `focaltech,ft3418`
  (also `goodix-gtx8@5d` compatible `goodix,gt9885`, `goodix,gt9886`); new
  config has `CONFIG_TOUCHSCREEN_FOCALTECH_FT3418=y`,
  `CONFIG_TOUCHSCREEN_GOODIX_GT9886=y`,
  `CONFIG_TOUCHSCREEN_XIAOMI_TOUCHFEATURE=y`,
  `CONFIG_TOUCHSCREEN_COMMON=y` (`focaltech-ft3418.c` and `GT9886` built-in).
  Stock config instead has `CONFIG_TOUCHSCREEN_FTS=y` (generic
  `focaltech_touch`) and `CONFIG_TOUCHSCREEN_GOODIX_GTX8=y`; stock overlay
  has `touch@0` compatible `focaltech,fts` plus `goodix-gtx8@5d` compatible
  `goodix,gt9885`. Stock overlay fragment@0 (target `i2c0`) applies touch
  pinctrl states
  (`default,ts_int_active,ts_reset_active,ts_int_suspend,ts_reset_suspend,ts_i2c_mode,ts_eint_high`)
  with state nodes in fragment@3 (target `pio`). Patch
  `device-modules-0003-mt6785-touch-pinctrl.patch` (commit `ab4aa0e`) adds
  the six state nodes under `pio` with stock pinmux/GPIO settings (GPIO1
  `0x100`, GPIO2 `0x200`, GPIO51/52 `0x3301`/`0x3401`; stock `bias-pill-up`
  typo corrected to `bias-pull-up`) and sets `pinctrl-names`/`pinctrl-1..6`
  on `i2c0` while retaining `pinctrl-0 = <&i2c0_pins>`. Run 16 built
  `mt6785.dtb` (153,136 B) confirms all seven names, resolved state
  phandles, pinmux values and flags; GT9886
  `goodix_ts_pinctrl_init()` looks up those states on the i2c adapter
  parent, and FT3418 uses `reset-gpios`/IRQ directly. New overlay has
  `xiaomi-touch` node; `xiaomi_touch.c` registers misc device
  `xiaomi-touch`, and vendor touchfeature rc expects `/dev/xiaomi-touch`
  plus `/sys/class/touch/tp_dev/fod_status`. Run 16 `System.map` contains
  `ft3418_probe`, `goodix_i2c_probe`, `goodix_ts_probe` and
  `xiaomi_touch_probe`. Patch `435ea0c` adds base `touch`/`xiaomi_touch`
  fixup labels so stock overlay fragments resolve, but stock overlay still
  creates a duplicate `i2c0/touch@0` FTS client at `0x38` and overwrites the
  GT9886 compatible/pinctrl; actual controller variant, pin-mux/probe behavior
  and reset/IRQ/feature sysfs parity are `NEEDS_DEVICE_TEST`.
- **Fingerprint:** new base has `spi0@1100a000/fpc_tee@0` compatible
  `fpc,fpc_spi`, `fpsensor_fp_eint` compatible `mediatek,fpsensor_fp_eint`
  (`int-gpios`), and `fpsensor_finger` compatible
  `mediatek,fingerprint`/`mediatek,goodix-fp` with `VFP-supply` and
  `fpsensor_fpc_rst_low`/`fpsensor_fpc_rst_high` pinctrl states; built config
  has `CONFIG_FPC_FINGERPRINT=y`, `CONFIG_GOODIX_FINGERPRINT=y`,
  `CONFIG_MTK_FINGERPRINT_SUPPORT=y`, `CONFIG_MTK_FINGERPRINT_SELECT="NA"`,
  `CONFIG_DEVICE_MODULES_SPI_MT65XX=y`. Run 16 (and earlier runs 14–15)
  artifacts confirm built `System.map` symbols
  `fpc_sensor_init`,
  `mtk6765_probe`, `gf_init`,
  `gf_probe`, `spi_fingerprint`, `fpc1022_fp_exist` and `goodix_fp_exist`;
  initcall order is FPC (`fpc_sensor_init`) then Goodix (`gf_init`), and the
  built `Image` contains `goodix_fp`/`Fingerprint: Goodix`/`fpc,fpc_spi`/
  `mediatek,goodix-fp` markers. Source behavior: FPC binds `fpc,fpc_spi` on
  `fpc_tee@0`, swaps `spidev->dev.of_node` to `mediatek,fingerprint` for
  regulator/pinctrl, and sets `spi_fingerprint`/`fpc1022_fp_exist`; Goodix
  matches `mediatek,goodix-fp` on `fpsensor_finger`, creates a cdev/class/
  device named `goodix_fp` and `/proc/hwinfo`, and its `gf_init` returns early
  if `fpc1022_fp_exist` is true. Both vendor HAL stacks are shipped in the ROM
  (Goodix `libgf_hal.so` + `/dev/goodix_fp`, FPC HAL + `/dev/teei_fp`), and
  init chmods `/dev/goodix_fp`. Stock base had the same `fpsensor_finger`
  compatible pair and FPC/Goodix built-in drivers; stock overlay placed
  `fpc_tee@0` under spi0 and used raw `#vfp-supply` plus pinctrl fragments,
  while the new base uses `VFP-supply` and pinctrl states on both nodes.
  Actual sensor variant (FPC vs Goodix), probe result, `/dev/goodix_fp`,
  `/proc/hwinfo` and HAL ioctl parity remain `NEEDS_DEVICE_TEST`; `gf_spi.ko`
  is still absent from ROM modules.
- **NFC:** new base has `i2c@1100f000/st21nfc@8` compatible `st,st21nfc`;
  built config has `CONFIG_NFC_CHIP_SUPPORT=y`, `CONFIG_NFC_ST21NFC=y` and
  `# CONFIG_NFC is not set`; standalone `st21nfc` driver is built-in
  (`st21nfc_probe`, misc device `st21nfc`). Stock base instead has
  `mt6382_nfc` (`mediatek,mt6382_nfc-eint`), `nfc`
  (`mediatek,nfc-gpio-v2`) and `irq_nfc`; vendor `init.stnfc.rc` starts
  `nfc_hal_service` for `ro.boot.hwname=rosemary` and `ueventd.rc` expects
  `/dev/st21nfc`. Runtime/HAL parity is unverified.
- **Storage/UFS:** new base has `uhshci@11270000` compatible
  `mediatek,mt8183-ufshci` and `ufs-phy@11fa0000` compatible
  `mediatek,mt8183-ufsphy`; built config has
  `CONFIG_DEVICE_MODULES_SCSI_UFS_MEDIATEK=y`,
  `CONFIG_DEVICE_MODULES_PHY_MTK_UFS=y`, `CONFIG_SCSI_UFS_CRYPTO=y`.
  Stock config has `CONFIG_SCSI_UFS_MEDIATEK=y`, `CONFIG_PHY_MTK_UFS=y`,
  `CONFIG_SCSI_UFS_FEATURE=y`, `CONFIG_SCSI_UFS_HPB=y`,
  `CONFIG_SCSI_UFS_TW=y`, `CONFIG_SCSI_UFS_CRYPTO=y`; the 6.6 built config
  does not contain the FEATURE/HPB/TW symbols. More importantly, the 6.6
  vendor UFS feature objects are currently unreferenced/dead: no non-vendor
  source calls the feature hooks, `ufs-mediatek.c`/`ufs-mediatek.h`/sysfs
  have no hooks, and `ufs-mediatek-btag.c` checks `CONFIG_SCSI_UFS_HPB` (a
  different symbol with no HPB header in the tree), so enabling those
  config symbols would not restore parity. System.map contains
  `ufs_mtk_*`/UFS trace symbols; `mi_memory.ko` Xiaomi UFS hooks are absent.
  UFS probe is boot-critical and untested.
- **Other gaps/risks:** the 13 stock overlay compatibles absent from both new
  overlay and new base include USB (`mediatek,mtk-usb`,
  `mediatek,usb_type_c`, `mediatek,usb_c_pinctrl`), sub-PMIC/charging
  (`mediatek,subpmic*`, `mediatek,vproc_buck`, `mediatek,adc_channel`,
  `mediatek,i2c_lcd_bias`), NFC (`mediatek,nfc`), and camera AF/CCU paths.
  Camera, audio PA (`awinic`), IR, charger and USB nodes require node-by-node
  review; compilation does not show functional binding.

### 7. Kernel configuration / toolchain differences

- Stock custom kernel: full LTO (`CONFIG_LTO_CLANG=y`), CFI off, full debug
  info as configured by the custom source, module signing off, manual KSU
  hook + legacy hook, fbdev MTK display stack (`CONFIG_MTK_FB=y`, DRM off).
- 6.6 target defconfig/build: thin LTO (`CONFIG_LTO_CLANG_THIN=y`),
  `CONFIG_CFI_CLANG=y` (non-permissive), `CONFIG_SHADOW_CALL_STACK=y`,
  module signing + `CONFIG_MODULE_SIG_PROTECT=y`, KernelSU-Next
  (`CONFIG_KSU=y`), DRM MediaTek V2 + rosemary panel.
- Cloud compile-only override in `scripts/prepare-cloud-toolchain.sh` sets
  `CONFIG_DEBUG_INFO_NONE=y` and disables DWARF5/BTF/compressed debug/BTF
  mismatch checks. The built `.config` has no `CONFIG_DEBUG_INFO_BTF=y`; the
  target defconfig's BTF setting is intentionally overridden only for cloud
  compilation, not for runtime compatibility claims.
- CFI/SCS/CFI-cross-DSO behavior with closed-source MTK firmware interfaces
  and vendor userspace cannot be validated by compilation. If the 6.6 build
  succeeds, the resulting image is still compile-only evidence.

### 8. AVB / vbmeta constraints

- `vbmeta.img` algorithm NONE, flags 3, zero descriptors;
  `vbmeta_system.img` and `vbmeta_vendor.img` carry MIUI 14 fingerprints.
- Actual phone verified-boot state and rollback index are unknown. Per project
  rules, no `vbmeta*` modification, no AVB disabling, no partition writes.

## Unknowns requiring evidence before a GO

1. Exact stock boot backup and restore path for this phone's current slot and
   boot/vbmeta state; no verified untouched stock boot/recovery image exists.
2. Whether the 6.6 `Image.gz` can be packed into boot v2 with the stock DT
   table + compact 8 MiB-padded DTBO layout and accepted by the bootloader
   (overlay content is smaller than stock).
3. Whether the compiled-in legacy `/dev/ion` compat driver works with vendor
   gralloc, camera, codec, GPU/Mali, DRM, APU and system `libdmabufheap` at
   runtime (`NEEDS_DEVICE_TEST`); how to back `mtk_2d_fr_region`(+aligned),
   `mtk_prot_page-uncached`, `mtk_wfd_page-uncached` without a viable
   `ssheap` DT/platform device; whether SSMR 2D_FR/TUI can/should be enabled
   and how. The `ssheap` node is absent, 2D_FR is hardcoded off, and TUI is
   disabled.
4. Whether the owner's actual hardware is the `focaltech,ft3418` or FTS touch
   variant, FPC or Goodix fingerprint sensor, ST21NFC hardware, and which
   panel variant (`k7_38_0c_0a` vs `k7_44_*` vs stock DT name); plus UFS
   feature/HPB/TW parity (currently unreferenced vendor code, not integrated).
5. Userspace compatibility of 6.6 built-in connectivity/FPSGO/ECCCI,
   fingerprint, touch, NFC, UDC and PowerVR/display services with MIUI 14
   vendor init and HyperOS 4 system services.
6. Memory reporting (`mi_memory`, loaded at `init.mt6785.rc:1183`, no 6.6
   source replacement), UDC (built-in source objects compiled, linked and
   statically validated in run 16; runtime modem parity still needs
   device test), any runtime consumer of `met.ko` (static ROM grep found none;
   module is a `MET_DEFAULT` stub), and any other vendor-specific kernel
   interfaces.
7. SELinux policy, verified-boot state, and whether DTBO overlay application
   works with the new base/overlay DTS.
8. `product_a` contents (hashed, not extracted) and any HyperOS 4-specific
   vendor/ODM props beyond the extracted partitions.

## Required path forward

1. Keep compilation cloud-only and keep the build as compile/static validation
   only; do not create a package, Release, or device action from this state.
2. Finish ION/DMA-heap verification in separate reviewed steps: compile-check
   the new compat layer (done in run `52265116429`; re-linked with UDC/DT
   fixes in runs `52271593685`, `52278955055`, 14, 15 and 16), validate
   every explicit error path, and resolve or keep blocked the
   secure/page heaps (`mtk_2d_fr_region`, page-uncached heaps, `ssheap` DT
   backing, SSMR 2D_FR/TUI) before claiming coverage. Validate DT
   reserved-memory/SSMR mappings before adding any heap nodes; runtime
   gralloc/camera/codec/DRM/APU compatibility remains `NEEDS_DEVICE_TEST`.
3. Continue applying DTS/config changes through reviewed project scripts
   (never edit upstream checkouts directly), rebuild in GitHub Actions, and
   re-run the extended static verifier. Treat overlay/compatible deltas as
   unresolved until each critical subsystem has a match; the 18 stock-overlay
   fixup labels are now supplied (`435ea0c`), the compact DTBO layout and
   8 MiB padding are fixed (`182917d`), SCP DVFS supplies are wired
   (`6e504b7`) and TEE logging configs are enabled (`ceee944`), but 33
   overlay compatibles and stock-overlay
   touch/pinctrl/Goodix/IRTX/CLKBUF/NFC collisions remain. Do not
   blindly add `ssheap` nodes or vendor UFS feature symbols.
4. Validate boot v2 repacking against the supplied TWRP/4.19.325 baseline and
   stock DT table/DTBO layout. The patched `build.sh` now strips dtbo/dlkm
   writes and fails closed, but packaging stays disabled until a reviewed
   rosemary template and restore path exist; never use upstream AnyKernel3
   `write_boot` defaults.
5. Finish cloud/device validation of the built-in UDC zlib and FPC/Goodix
   fingerprint integrations and preserve the real-module/no-stub rule; resolve
   or explicitly document `mi_memory` (P0 missing source), MET (`MET_DEFAULT`
   stub, no static consumer), `gf_spi` (built-in coverage statically verified,
   runtime unverified), UFS feature, hardware variant and init/device-node
   expectations; require owner confirmation of actual hardware variants.
   The touch pinctrl states are now restored in DT (`ab4aa0e`, re-verified in
   run 16 DTB), but runtime touch probe/pin-mux behavior still
   requires device testing. Full upstream/remediation traceability is in
   `reports/UPSTREAM_REQUIREMENTS_MATRIX.md`,
   `reports/SECURE_MEMORY_REMEDIATION.md`, `reports/DTB_DTBO_PARITY.md` and
   `reports/VENDOR_ABI_REMEDIATION.md`.
6. Only after static compatibility and boot-layout validation, ask the owner
   for explicit approval for a device-side test with a verified restore path.
   Never claim “ready to flash” from compilation alone.
