# Module / ABI report

Evidence from the extracted ROM `vendor_a.img` (`/vendor/lib/modules`) and the
Linux 6.6 source trees. No module was loaded on a device; all conclusions are
static.

## 1. Vendor modules present in the ROM

The ROM has 11 `.ko` files under `/vendor/lib/modules`. There are no `.ko`
files in `vendor_dlkm`, `odm_dlkm`, or `/system/lib/modules` in the extracted
images.

Every module has **vermagic**:

```text
4.19.191-perf-g83a4fd2b1ed4 SMP preempt mod_unload modversions aarch64
```

Every module contains a `__versions` section (modversions symbol CRCs) and a
`.modinfo` section. No module contains the `~Module signature appended~`
marker (all 11 inspected tails are unsigned). Full per-module symbol lists are
in `work/rom/pixeldrain/vendor_modules_inventory.json` (private workspace, not
committed).

| Module | Size (B) | SHA-256 | Depends | License | `__versions` entries |
|---|---:|---|---|---|---:|
| `bt_drv_connac1x.ko` | 89,456 | `c05f549e16acc57b6de1a6619eeb032ad2bf0bee7828f55600a5b67d1ee3a208` | `wmt_drv` | Dual BSD/GPL | 102 |
| `connfem.ko` | 70,256 | `5c3f7b615ac29869467f0b48b3cf8842dbe0c4d9a4109309827563753c8812ee` | none | GPL | 50 |
| `fmradio_drv_mt6631.ko` | 389,976 | `8e133585209b888543211c56b17730cf51d3736cd19909e22790e5a66ecb1d41` | `wmt_drv` | GPL | 95 |
| `fpsgo.ko` | 62,856 | `296018f37b78aa53257bf7b3de31b807a8c87ee9605d97cbc52f23688346e496` | none | Proprietary | 58 |
| `gps_drv.ko` | 61,232 | `426909f5c3e48af98e6ddc88cdeacabb185050774162f36cbd1571f7ea74cfe3` | `wmt_drv` | GPL | 63 |
| `met.ko` | 4,448 | `d241f915d923c5db2a97b808e0f214f106ccb65b59a2f65815c46a9a04d82d27` | none | GPL | 2 |
| `mi_memory.ko` | 42,008 | `5debbe3003973b81b9f76f018b8a62f0491b0ce8bf91699835993a3332240b71` | none | GPL | 38 |
| `udc_lib.ko` | 46,552 | `289e1e6a31ca64517a299e4e8d67be08292a10584500ee3792070219a55696c7` | none | GPL v2 | 6 |
| `wlan_drv_gen4m.ko` | 3,911,776 | `4af0a1e70b9fa304204ca92714930d83ce599263a822440ff814fee0645cd00a` | `wmt_drv,wmt_chrdev_wifi` | Dual BSD/GPL | 302 |
| `wmt_chrdev_wifi.ko` | 73,368 | `a01f28bc89d7ab6201586b103a764151af516c28f7301f22d6a2e937335d1684` | `wmt_drv` | Dual BSD/GPL | 47 |
| `wmt_drv.ko` | 1,627,968 | `4d608554f202c0168a970f3d29532da25c3ececf72da5614c5fd225a7d56865` | none | GPL | 249 |

Other module metadata files:

| File | Bytes | SHA-256 | Contents |
|---|---:|---|---|
| `modules.alias` | 45 | `a29f59569ef743ade2eada4d545211be2c5ba409842cb442c0548ecb51ec33bb` | header/comment only |
| `modules.dep` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` | empty |
| `modules.load` | 10 | `97dc2cff723f6f8191956f1d3dd87d1f5e50f39e7da2793001fe765062b5c41d` | `gf_spi.ko` |
| `modules.softdep` | 55 | `ac2de753255c506934be29e69261f1485f51ee9cf9c2bf467bcc0c4cf95f8713` | comment only |

Notes:

- `modules.load` references `gf_spi.ko`, but that file is **not present** in
  `/vendor/lib/modules`. The 6.6 tree has built-in FPC/Goodix fingerprint
  drivers and matching DT nodes (see `COMPATIBILITY_REPORT.md` and §3.1), but
  the missing vendor module is still an unresolved runtime/integration gap.
- All `.ko` files carry the original MIUI 14 stock kernel vermagic
  `4.19.191-perf-g83a4fd2b1ed4`, while the supplied boot image kernel reports
  `4.19.325-hyperkernel_01820261209`. That mismatch is itself suspicious for
  the supplied custom boot image unless that kernel patches vermagic checks;
  the custom 4.19.325 source was not supplied for inspection.
- The stock kernel config has `# CONFIG_MODULE_SIG is not set` and
  `CONFIG_MODVERSIONS=y`; module loading relies on matching modversions CRCs
  and vermagic, not signatures.

## 2. What vendor init expects to load

The vendor init scripts explicitly `insmod` the modules from
`/vendor/lib/modules`:

- `vendor/etc/init/hw/init.mt6785.rc:1182-1183`:
  `insmod /vendor/lib/modules/fpsgo.ko`, `insmod /vendor/lib/modules/mi_memory.ko`
- `vendor/etc/init/init.wmt_drv.rc:2`: `insmod /vendor/lib/modules/wmt_drv.ko`
- `vendor/etc/init/init.wlan_drv.rc:4-5`: `insmod /vendor/lib/modules/${ro.vendor.wlan.chrdev}.ko`
  and `.../wlan_drv_${ro.vendor.wlan.gen}.ko`
- `vendor/etc/init/init.bt_drv.rc:3,6`: `insmod .../bt_drv_${ro.vendor.bt.platform}.ko`
- `vendor/etc/init/init.gps_drv.rc:4`: `insmod .../${ro.vendor.gps.chrdev}.ko`
- `vendor/etc/init/init.fmradio_drv.rc:4`: `insmod .../fmradio_drv_${ro.vendor.fm.platform}.ko`
- `vendor/etc/init/init.connfem.rc:2`: `insmod .../connfem.ko`
- `vendor/etc/init/init.udc_lib.rc:2`: `insmod .../udc_lib.ko`
- `vendor/bin/init.insmod.sh` implements `insmod` / `modprobe` over
  `/vendor/lib/modules/modules.load`; it has no `set -e`, so failed module
  loads do not abort the script. No vendor init script was found with
  `wait_for` on `/dev/ion` or `/dev/dma_heap/*`.
- Vendor `ueventd.rc` expects `/dev/st21nfc 0660 nfc radio` (line 60),
  `/dev/ion 0666 system graphics` (line 142), and `/dev/touch 0660 root
  system` (line 145). Fingerprint init chmods `/dev/goodix_fp`; touch
  feature init chowns `/dev/xiaomi-touch`. Missing device nodes would break
  or degrade the corresponding services rather than stop init itself.

## 3. Linux 6.6 target configuration and built-in replacements

`rosemary_66_defconfig` has **zero** `=m` options; the 6.6 kernel builds all
enabled drivers into `Image.gz`. Relevant settings:

- `CONFIG_MODULES=y`, `CONFIG_MODULE_UNLOAD=y`, `CONFIG_MODVERSIONS=y`
- `CONFIG_MODULE_SIG=y`, `CONFIG_MODULE_SIG_PROTECT=y` (no module signature
  keys from the ROM; vendor `.ko` files cannot be signed for this build)
- `CONFIG_LTO_CLANG_THIN=y`, `CONFIG_CFI_CLANG=y`,
  `CONFIG_SHADOW_CALL_STACK=y`; the built `.config` has
  `CONFIG_DEBUG_INFO_NONE=y` because the cloud compile-only override disables
  DWARF/BTF, so `CONFIG_DEBUG_INFO_BTF` is not present in built output
- `CONFIG_KSU=y`
- `CONFIG_WLAN_DRV_BUILD_IN=y`, `CONFIG_MTK_COMBO=y`,
  `CONFIG_MTK_COMBO_CHIP_CONSYS_6785=y`, `CONFIG_MTK_COMBO_WIFI=y`,
  `CONFIG_MTK_COMBO_BT=y`, `CONFIG_MTK_COMBO_GPS=y`,
  `CONFIG_MTK_GPS_SUPPORT=y`, `CONFIG_MTK_FMRADIO=y`,
  `CONFIG_MTK_FM_CHIP="MT6631_FM"`
- `CONFIG_MTK_FPSGO_V3=y`
- `CONFIG_MTK_ECCCI_DRIVER=y`, `CONFIG_MTK_ECCCI_C2K=y`
- `CONFIG_MTK_FINGERPRINT_SUPPORT=y`, `CONFIG_MTK_FINGERPRINT_SELECT="NA"`,
  plus built-in `CONFIG_FPC_FINGERPRINT=y` and
  `CONFIG_GOODIX_FINGERPRINT=y`
- Built-in touch: `CONFIG_TOUCHSCREEN_FOCALTECH_FT3418=y`,
  `CONFIG_TOUCHSCREEN_GOODIX_GT9886=y`,
  `CONFIG_TOUCHSCREEN_XIAOMI_TOUCHFEATURE=y`
  (stock used `CONFIG_TOUCHSCREEN_FTS=y`, `CONFIG_TOUCHSCREEN_GOODIX_GTX8=y`)
- NFC: `CONFIG_NFC_CHIP_SUPPORT=y`, `CONFIG_NFC_ST21NFC=y` while
  `# CONFIG_NFC is not set` (standalone `st21nfc` misc driver built-in)
- UFS: `CONFIG_DEVICE_MODULES_SCSI_UFS_MEDIATEK=y`,
  `CONFIG_DEVICE_MODULES_PHY_MTK_UFS=y`, `CONFIG_SCSI_UFS_CRYPTO=y`; stock's
  `CONFIG_SCSI_UFS_FEATURE=y`, `CONFIG_SCSI_UFS_HPB=y`,
  `CONFIG_SCSI_UFS_TW=y` are absent from built config
- Legacy ION: no upstream `CONFIG_ION`/`CONFIG_MTK_ION` (pinned trees had
  only headers); project adds `CONFIG_MTK_ION_COMPAT=y` and
  `mtk_ion_compat.c` over the 6.6 MTK DMA-BUF heaps. DMA-heap config has
  `CONFIG_DMABUF_HEAPS=y`, `CONFIG_DEVICE_MODULES_DMABUF_HEAPS_SYSTEM=y`
- `CONFIG_MTK_MET` is not set / absent from the defconfig.

Kernel root `Makefile` integration:

- `drivers-y += kernel_device_modules-6.6/` when
  `CONFIG_DEVICE_MODULES_ALLOW_BUILTIN=y`
- when `CONFIG_WLAN_DRV_BUILD_IN=y`, adds exactly these six directories from
  `mediatek_modules`:
  `connectivity/common`, `connectivity/wlan/adaptor`,
  `connectivity/wlan/core/gen4m`, `connectivity/bt/mt66xx/wmt`,
  `connectivity/gps/gps_stp`, `connectivity/fmradio`.
- `mediatek_modules/udc` and `mediatek_modules/met_drv_v3` are **not** in the
  unmodified kernel `Makefile` integration. `mediatek_modules/udc/Kbuild` is
  `obj-m += udc_lib.o`; `met_drv_v3/Kbuild` only builds MET when enabled.
  Project commits `6b35308` + `d4b776c` add reviewed patches
  (`mediatek-modules-0001-udc-lib-builtin.patch`,
  `mediatek-modules-0002-udc-zprefix-symbols.patch`,
  `kernel-6.6-0003-build-mtk-udc-lib.patch`) so the real in-tree
  `mediatek_modules/udc` zlib library is built as `obj-y` via
  `drivers-y += mediatek_modules/udc/` when `CONFIG_MTK_ECCI_DRIVER=y`,
  while preserving `obj-m` for external-module builds and prefixing zlib
  symbols (`-DZ_PREFIX`). Run `52268187431` (`6b35308`) compiled all UDC zlib
  objects cleanly but hit duplicate `crc32` against nanohub `comms.o` at final
  link; `d4b776c` adds `-DZ_PREFIX`, and runs `52271593685` through run 16
  (`52498979003`, latest 12-patch run, 12 compatibility warnings) passed
  compile, link and static validation (`validation-status.txt=0`) with the UDC
  built-in marker in `Image`. Runtime modem/UDC parity is
  `NEEDS_DEVICE_TEST`.
- Kernel config also gains `CONFIG_MTK_ION_COMPAT=y` via
  `kernel-6.6-0001-enable-mtk-ion-compat.patch`; see §3.1 and
  `COMPATIBILITY_REPORT.md` §5.
- **UFS vendor feature dead-code finding:** `device-modules/drivers/ufs/vendor`
  Kconfig/Makefile define `UFSFEATURE`/`UFSSHPB`/`UFSTW`/`UFSHID`/`UFSRINGBUF`
  and compile their objects when enabled, but no non-vendor source calls
  `ufsf_*`/feature hooks; `ufs-mediatek.c`/`ufs-mediatek.h`/sysfs have no
  hooks and `ufs-mediatek-btag.c` checks `CONFIG_SCSI_UFS_HPB` (a different
  symbol; no HPB header in tree). Enabling those config symbols adds
  unreferenced feature code, not restored 4.19 UFS parity.

### Module-by-module compatibility assessment

| Vendor module | 6.6 handling | Assessment |
|---|---|---|
| `wmt_drv.ko` | Built-in connectivity stack from `mediatek_modules/connectivity` (`WLAN_DRV_BUILD_IN=y`) | Vendor `.ko` cannot load into 6.6 (vermagic 4.19.191 + modversions mismatch). Built-in replacement source is present, but userspace interface parity is unverified. |
| `wmt_chrdev_wifi.ko` | Built-in in `mediatek_modules/connectivity/wlan/adaptor` path | Same: 4.19 `.ko` not loadable; built-in path present. |
| `wlan_drv_gen4m.ko` | Built-in gen4m WLAN core path (`connectivity/wlan/core/gen4m`) | Same; Wi-Fi functionality must be device-tested. |
| `bt_drv_connac1x.ko` | Built-in WMT/BT path (`connectivity/bt/mt66xx/wmt`) | Same; BT firmware/init sequence unverified. |
| `connfem.ko` | Built-in connectivity common (`connectivity/common`) | Same; front-end-module handling unverified. |
| `gps_drv.ko` | Built-in GPS STP path (`connectivity/gps/gps_stp`) | Same; GPS unverified. |
| `fmradio_drv_mt6631.ko` | Built-in FM radio path (`connectivity/fmradio`) | Same; FM unverified. |
| `fpsgo.ko` | Source for built-in FPSGO v3 exists in `device-modules/drivers/misc/mediatek/performance/fpsgo_v3`; `CONFIG_MTK_FPSGO_V3=y` | Vendor proprietary module cannot load. In-kernel FPSGO is present, but sysfs/API and scheduler behavior parity are unverified. Its `__versions` references `fstb_*`/`xgf_*` symbols from the 4.19 kernel. |
| `udc_lib.ko` | Device-modules ECCCI has `eccci/udc/udc.o` built under `CONFIG_MTK_ECCI_DRIVER=y`; commits `6b35308` + `d4b776c` build the real in-tree `mediatek_modules/udc` zlib library (`adler32.c`, `crc32.c`, `zutil.c`, `deflate.c`, `trees.c`, `udc_lib_main.c`, `-DZ_SOLO -DZ_PREFIX`) built-in and register callbacks via `register_udc_functions`, preserving external `obj-m` builds | Vendor 4.19 module still cannot load; real built-in callback implementation is wired in source instead of relying on the unbuilt module. Objects compiled cleanly in run `52268187431`, which then failed final link on duplicate `crc32` with nanohub `comms.o`; `d4b776c` adds `-DZ_PREFIX` and runs `52271593685`/`52278955055` through run 16 (`52498979003`) passed compile, link and static validation with the UDC built-in marker in `Image`. Device modem/UDC runtime parity remains `NEEDS_DEVICE_TEST`. No fake stub was added. |
| `met.ko` | `CONFIG_MTK_MET` not enabled; `mediatek_modules/met_drv_v3` not integrated | **No static consumer identified.** Stock module is a minimal `MET_DEFAULT` stub (`description=MET_DEFAULT`, `Hello MET default module`), not referenced by any inspected init script, and a whole extracted-ROM grep found zero `met.ko`/`met_drv` references outside the module itself. No 6.6 replacement is configured; runtime consumer check remains `NEEDS_DEVICE_TEST`. |
| `mi_memory.ko` | No matching `CONFIG_MI_MEMORY` or source integration found in inspected 6.6 trees (`mi_memory`/`mi_memory_monitor` search found only an unrelated nouveau header false positive) | **Unresolved missing replacement (profiled as monitoring-only; no static consumer or exported symbol).** Vendor init loads it at `init.mt6785.rc:1183` (`insmod /vendor/lib/modules/mi_memory.ko`, non-fatal on failure); module is `Interface for xiaomi memory` by Venco. ELF analysis: imports 4.19 symbols `memblock_mem_size_in_gb`, `ufshcd_read_desc_mi`, `send_ufs_hba_data`, `ufs_get_string_desc`, `ufs_read_desc_param` (none matched by exact name in pinned 6.6 `mm/memblock.c` or UFS sources; 6.6 exposes `ufshcd_read_desc_param` instead); exports no `__ksymtab` symbols, so no other module resolves against it. Defined code/strings show a diagnostic interface: class/device `mi_memory`/`mi_memory_device`, DDR sysfs attributes (`ddr_id`/`ddr_size`/`ddr_vendor`), `ufshcd_sysfs` attributes (`err_state`, `tag_stats`, `req_stats`, `hr`, descriptor dumps, `show_hba`), char-device registration and `mvufs`/`mv_proc_fops` proc code, not a storage data path. ROM text references: `init.mt6785.rc` only; `vendor_sepolicy.cil` labels `.../mi_memory_device/ddr/ddr_vendor` and `.../ufshcd0`; no references in searched vendor/system `bin`/`lib`/`lib64`. System `init.rc` chowns `/sys/kernel/mi_memory_monitor/*`, a separate memory-monitor sysfs also absent from 6.6 (failure of `chown` is non-fatal). Cannot load into 6.6; runtime dependency remains unverified and it must not be stubbed. |
| UFS vendor features | 6.6 config lacks stock `CONFIG_SCSI_UFS_FEATURE`/`HPB`/`TW`; vendor Kconfig equivalents exist but feature objects are unreferenced/dead in non-vendor UFS sources | **Unproven/blocked.** Enabling them would compile unreferenced code, not restore integration; `ufs-mediatek-btag.c` checks nonexistent `CONFIG_SCSI_UFS_HPB`. |
| `gf_spi.ko` (modules.load only) | File absent from ROM vendor modules; built-in `CONFIG_FPC_FINGERPRINT=y`, `CONFIG_GOODIX_FINGERPRINT=y`, `CONFIG_DEVICE_MODULES_SPI_MT65XX=y`; built DT nodes `fpc_tee@0` (`fpc,fpc_spi`), `fpsensor_fp_eint`, `fpsensor_finger` (`mediatek,fingerprint`, `mediatek,goodix-fp`); run 16 `System.map` carries `fpc_sensor_init`, `mtk6765_probe`, `gf_init`, `gf_probe`, `spi_fingerprint`, `fpc1022_fp_exist`, `goodix_fp_exist`; Goodix creates cdev `goodix_fp`, FPC shares SPI globals | **Built-in coverage statically verified; runtime `NEEDS_DEVICE_TEST`.** FPC initcall precedes Goodix; Goodix `gf_init` exits early if FPC is detected. Actual sensor variant, probe result, `/dev/goodix_fp` and HAL/ioctl parity remain unverified. |

### 3.1 Additional built-in interfaces relevant to module/device-node parity

These are not loadable `.ko` replacements, but they are part of the kernel
boundary that vendor init/userspace expects:

| Interface | 6.6 built-in/config | Stock/ROM expectation | Assessment |
|---|---|---|---|
| Legacy ION | No upstream `CONFIG_ION`/`CONFIG_MTK_ION`; project adds real `/dev/ion` compat driver `mtk_ion_compat.c` under `CONFIG_MTK_ION_COMPAT=y` over registered 6.6 MTK DMA-BUF heaps (compiled/linked/validated in cloud runs `52265116429` through run 16 `52498979003`) | Stock `CONFIG_ION=y`, `CONFIG_MTK_ION=y`; vendor ueventd creates `/dev/ion`; gralloc/codec depend on `libion.so`/`libion_mtk.so` | **Source implemented; runtime NEEDS_DEVICE_TEST.** Explicit remaining gaps: secure INIT_ZERO, `ION_MM_CONFIG_BUFFER`/`GET_IOVA`/`SYS_GET_PHYS`/USE_PA sync unimplemented, missing `mtk_2d_fr_region`(+aligned) and page-uncached heaps (`ssheap` backing absent), 2D_FR hardcoded off/TUI disabled; see `reports/SECURE_MEMORY_REMEDIATION.md` and `COMPATIBILITY_REPORT.md` §5. |
| Touch | `focaltech-ft3418.c` + `GT9886` + `xiaomi_touch`, config for FT3418/GT9886/Xiaomi feature; built DT `touchscreen@38` (`focaltech,ft3418`) + `goodix-gtx8@5d` (`goodix,gt9885`, `goodix,gt9886`) under `i2c0`; run 16 `System.map` has `ft3418_probe`, `goodix_i2c_probe`, `goodix_ts_probe`, `xiaomi_touch_probe` | Stock uses `focaltech_touch` (`CONFIG_TOUCHSCREEN_FTS=y`) + Goodix GTX8; stock overlay applied touch pinctrl states on `i2c0`; vendor touchfeature expects `/dev/xiaomi-touch` and sysfs `fod_status` | **Static driver/DT coverage present; variant/binding and runtime pin-mux `NEEDS_DEVICE_TEST`.** Commit `ab4aa0e` restores all six stock touch pinctrl states (`ts_int_active`, `ts_reset_active`, `ts_int_suspend`, `ts_reset_suspend`, `ts_i2c_mode`, `ts_eint_high`) and i2c0 `pinctrl-names`/`pinctrl-1..6`; run 16 DTB verifies names, phandles, pinmux and flags. Patch 0004 (`435ea0c`) adds base `touch`/`xiaomi_touch`/`i2c1`/`i2c8` fixup labels so all 49 stock overlay fixup labels resolve, but stock overlay still collides with the base touch client (`i2c0/touch@0` vs `touchscreen@38`) and lacks FT3418 matching (`NEEDS_DEVICE_TEST`). FT3418 still uses `reset-gpios`/IRQ. |
| Fingerprint | Built-in FPC (`late_initcall(fpc_sensor_init)`) then Goodix (`late_initcall(gf_init)`); built DT `fpc_tee@0`, `fpsensor_fp_eint`, `fpsensor_finger` with `VFP-supply` and reset pinctrl; Goodix creates `goodix_fp` cdev + `/proc/hwinfo`; FPC handles `fpc,fpc_spi` and creates `/proc/hwinfo` | Vendor HAL expects `/dev/goodix_fp`; `gf_spi.ko` absent from ROM; stock built FPC/Goodix drivers too | **Static built-in coverage verified through runs `52271593685`/`52278955055` and run 16 (`52498979003`); runtime `NEEDS_DEVICE_TEST`.** FPC sets `spi_fingerprint`/`fpc1022_fp_exist`; Goodix skips registration when FPC is detected. Actual sensor variant and HAL/device-node/ioctl parity unverified. |
| NFC | Standalone `st21nfc` built-in (`CONFIG_NFC_ST21NFC=y`, `CONFIG_NFC` off); DT `st21nfc@8` (`st,st21nfc`) | Stock DT has MTK NFC nodes (`mediatek,nfc-gpio-v2`, `mt6382_nfc`); vendor `init.stnfc.rc` starts NFC HAL for rosemary and ueventd expects `/dev/st21nfc` | Hardware/HAL ioctl parity unverified. |
| UFS | `DEVICE_MODULES_SCSI_UFS_MEDIATEK` + `DEVICE_MODULES_PHY_MTK_UFS` built-in; DT `uhshci@11270000`, `ufs-phy@11fa0000` | Stock enables MTK UFS + `SCSI_UFS_FEATURE`/`HPB`/`TW`; `mi_memory.ko` expects Xiaomi UFS hooks | Boot-critical; vendor feature objects are currently unreferenced/dead, and Xiaomi hooks are missing/unverified. |
| Display | DRM MediaTek V2 + rosemary panel driver; DT `dsi@14014000`/`panel@0`; chosen LCM `k7_38_0c_0a...` | Stock uses `CONFIG_MTK_FB=y` (DRM off); stock overlay chosen LCM `nt35695...` | Panel/display stack parity unverified. |

## 4. Conclusion

- Every ROM `.ko` is built for a 4.19.191 kernel with modversions and
  vermagic `4.19.191-perf-g83a4fd2b1ed4`. Linux 6.6 cannot load these modules
  as-is; in addition the 6.6 build has no `=m` outputs and enables
  `MODULE_SIG_PROTECT`, `CFI_CLANG`, and thin LTO.
- Init scripts will still attempt `insmod` at boot (`vendor/bin/init.insmod.sh`
  has no `set -e`). Failures may be tolerated for drivers that are built in,
  but that behavior is not verified on a phone.
- `mi_memory` (loaded by `init.mt6785.rc:1183`, no 6.6 source replacement),
  `udc_lib` runtime parity, UFS FEATURE/HPB/TW integration, and absent
  `gf_spi` module runtime parity remain concrete module gaps. `met.ko` is a
  `MET_DEFAULT` stub with zero inspected-ROM consumers, so no replacement is
  required at static level (runtime check still `NEEDS_DEVICE_TEST`). The
  `udc_lib` gap now has a real source-level built-in integration
  (`6b35308` + `d4b776c`; compile, link and validation passed in
  `52271593685`, `52278955055` and run 16 `52498979003`) rather than a stub;
  built-in FPC/Goodix fingerprint coverage is statically verified in those
  runs, stock touch pinctrl states are restored and verified in run 16 DTB
  (`ab4aa0e`), patch `435ea0c` supplies all 18 previously missing stock-overlay
  fixup labels (all 49 resolve), patch `182917d` matches the stock compact
  padded DTBO layout, patch `6e504b7` wires SCP DVFS supplies, patch `ceee944`
  enables MTK GZ/Microtrust TZ logging, and FT3418/GT9886 touch, ST21NFC and
  MTK UFS paths improve static coverage, but none are device-tested. Run 16
  reports 12 compatibility warnings and details are in
  `reports/VENDOR_ABI_REMEDIATION.md`.
- Legacy ION now has a compiled-in `/dev/ion` compatibility driver (cloud
  run `52265116429`) that maps legacy system/multimedia/secure heaps onto
  registered 6.6 MTK DMA-BUF heaps, with explicit errors for unsupported
  secure/page commands and unbacked 2D_FR/page heaps. Vendor libraries and
  gralloc still require runtime validation (`NEEDS_DEVICE_TEST`); system
  `libdmabufheap.so` ION helpers remain stubs.
- **Status: module ABI compatibility is BLOCKED for a direct 6.6 swap.
  Compiled-in replacement paths now exist for several subsystems (including
  legacy ION, UDC, and FPC/Goodix fingerprint), but none are device-tested
  and `mi_memory`/UFS feature parity remain unresolved (MET has no identified
  static consumer and is a default stub). Latest cloud-validated state: run
  16 (`52498979003`) at commit `ceee944`, 12 patches applied,
  `build-status.txt=0`, `validation-status.txt=0`, 12 compatibility warnings,
  0 `.ko` files; verifier-only commit `4cc1c41` passes local `--self-test`
  25/25 against run 16 artifacts.**
  Required report deliverables: `reports/UPSTREAM_REQUIREMENTS_MATRIX.md`,
  `reports/SECURE_MEMORY_REMEDIATION.md`, `reports/DTB_DTBO_PARITY.md`,
  `reports/VENDOR_ABI_REMEDIATION.md`.
