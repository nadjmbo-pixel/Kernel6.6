# Vendor ABI remediation — modules, init consumers, UFS and `mi_memory`

**Branch:** `remediation/6.6-rosemary`  
**Latest cloud-verified source:** `ceee944` (project commit `ceee944c648e579be68a46fd313ce757e3a4e845`), GitHub Actions run [https://github.com/nadjmbo-pixel/Kernel6.6/actions/runs/52498979003](https://github.com/nadjmbo-pixel/Kernel6.6/actions/runs/52498979003); verifier-only follow-up `4cc1c41` is locally self-tested 25/25 against run 16 artifacts  
**Evidence:** extracted owner ROM (`vendor/lib/modules`, vendor init/ueventd/SELinux files), `work/rom/pixeldrain/vendor_modules_inventory.json`, pinned 6.6 build source and device modules, and the seven pinned read-only references in `work/manifest.lock.md`.  
**Source links:** [remediation patches](https://github.com/nadjmbo-pixel/Kernel6.6/tree/4cc1c41/scripts/patches), [vendor module report](https://github.com/nadjmbo-pixel/Kernel6.6/blob/4cc1c41/reports/MODULE_ABI_REPORT.md), [6.6 UFS/device modules](https://github.com/nadjmbo-pixel/Kernel6.6/tree/4cc1c41/work/upstream/device-modules/drivers), [rosemary 4.19 `mi-memory`](https://github.com/ramabondanp/kernel_xiaomi_rosemary/tree/73e4193336fa468af3e3952fb933fb2bbd1e5943/drivers/misc/mi-memory), [Realme UFS `f957aea`](https://github.com/realme-mt6785-devs/android_kernel_realme_mt6785/blob/f957aea259276cf05288ffa13dc3167dd5f2183d/drivers/scsi/ufs/ufs-mediatek.c), [Nexus SM8250 `mi-memory`](https://github.com/projects-nexus/nexus_kernel_xiaomi_sm8250/tree/d26c193dcd97812a9a565ac40fe5092cc9a18fbf/drivers/misc/mi-memory), [6.6 base `2e2a418`](https://github.com/Firmank123/kernel_xiaomi_mt6785-6.6/tree/2e2a4183fe1a63d1fd0f714d0f830cb951de5010).  
**Verdict:** direct vendor-module load into Linux 6.6 is impossible; real in-tree/built-in replacement paths are cloud-compiled for UDC and several subsystems, but `mi_memory`, UFS vendor features and all runtime userspace/init/HAL behavior remain unresolved. Overall decision remains **BLOCKED / NO-GO**.

Status labels: `SOURCE_FIXED`, `CLOUD_COMPILED`, `STATICALLY_VALIDATED`, `RUNTIME_DEVICE_TEST_REQUIRED`, `BLOCKED_BY_MISSING_FIRMWARE_OR_EVIDENCE`.

## 1. ROM vendor module inventory and ABI facts

Eleven `.ko` files exist under `/vendor/lib/modules`; there are no `.ko`
files in `vendor_dlkm`, `odm_dlkm` or `/system/lib/modules`. All 11 carry:

```text
vermagic: 4.19.191-perf-g83a4fd2b1ed4 SMP preempt mod_unload modversions aarch64
```

All have `__versions` (MODVERSIONS CRCs) and `.modinfo`, none is signed with
`~Module signature appended~`. Stock kernel config had `CONFIG_MODVERSIONS=y`
and `# CONFIG_MODULE_SIG is not set`; the supplied custom `boot.img` kernel
reports `4.19.325-hyperkernel_01820261209` with a TWRP ramdisk, whose source
was not supplied.

| Module | Size (B) | SHA-256 | Depends | License | `__versions` entries | Decision / status |
|---|---:|---|---|---|---:|---|
| `bt_drv_connac1x.ko` | 89,456 | `c05f549e16acc57b6de1a6619eeb032ad2bf0bee7828f55600a5b67d1ee3a208` | `wmt_drv` | Dual BSD/GPL | 102 | Cannot load; in-tree built-in WMT/BT path (`connectivity/bt/mt66xx/wmt`); `CLOUD_COMPILED`; runtime `RUNTIME_DEVICE_TEST_REQUIRED` |
| `connfem.ko` | 70,256 | `5c3f7b615ac29869467f0b48b3cf8842dbe0c4d9a4109309827563753c8812ee` | none | GPL | 50 | Cannot load; built-in `connectivity/common`; `CLOUD_COMPILED`; runtime `RUNTIME_DEVICE_TEST_REQUIRED` |
| `fmradio_drv_mt6631.ko` | 389,976 | `8e133585209b888543211c56b17730cf51d3736cd19909e22790e5a66ecb1d41` | `wmt_drv` | GPL | 95 | Cannot load; built-in `connectivity/fmradio` + `CONFIG_MTK_FM_CHIP="MT6631_FM"`; `CLOUD_COMPILED`; runtime `RUNTIME_DEVICE_TEST_REQUIRED` |
| `fpsgo.ko` | 62,856 | `296018f37b78aa53257bf7b3de31b807a8c87ee9605d97cbc52f23688346e496` | none | Proprietary | 58 | Cannot load; built-in FPSGO v3 source/config (`CONFIG_MTK_FPSGO_V3=y`); `CLOUD_COMPILED`; sysfs/scheduler/API parity `RUNTIME_DEVICE_TEST_REQUIRED` |
| `gps_drv.ko` | 61,232 | `426909f5c3e48af98e6ddc88cdeacabb185050774162f36cbd1571f7ea74cfe3` | `wmt_drv` | GPL | 63 | Cannot load; built-in `connectivity/gps/gps_stp`; `CLOUD_COMPILED`; runtime `RUNTIME_DEVICE_TEST_REQUIRED` |
| `met.ko` | 4,448 | `d241f915d923c5db2a97b808e0f214f106ccb65b59a2f65815c46a9a04d82d27` | none | GPL | 2 | `MET_DEFAULT` stub; zero ROM references outside module; no static consumer identified; no 6.6 replacement configured; runtime consumer check `RUNTIME_DEVICE_TEST_REQUIRED` |
| `mi_memory.ko` | 42,008 | `5debbe3003973b81b9f76f018b8a62f0491b0ce8bf91699835993a3332240b71` | none | GPL | 38 | Cannot load; no 6.6 replacement source/config; monitoring/diagnostic interface; **`BLOCKED_BY_MISSING_FIRMWARE_OR_EVIDENCE`**, do not stub; runtime dependence `RUNTIME_DEVICE_TEST_REQUIRED` |
| `udc_lib.ko` | 46,552 | `289e1e6a31ca64517a299e4e8d67be08292a10584500ee3792070219a55696c7` | none | GPL v2 | 6 | Real in-tree zlib library built-in with `-DZ_PREFIX`; `SOURCE_FIXED` + `CLOUD_COMPILED` + `STATICALLY_VALIDATED`; runtime modem/UDC `RUNTIME_DEVICE_TEST_REQUIRED` |
| `wlan_drv_gen4m.ko` | 3,911,776 | `4af0a1e70b9fa304204ca92714930d83ce599263a822440ff814fee0645cd00a` | `wmt_drv,wmt_chrdev_wifi` | Dual BSD/GPL | 302 | Cannot load; built-in `connectivity/wlan/core/gen4m`; `CLOUD_COMPILED`; runtime `RUNTIME_DEVICE_TEST_REQUIRED` |
| `wmt_chrdev_wifi.ko` | 73,368 | `a01f28bc89d7ab6201586b103a764151af516c28f7301f22d6a2e937335d1684` | `wmt_drv` | Dual BSD/GPL | 47 | Cannot load; built-in `connectivity/wlan/adaptor`; `CLOUD_COMPILED`; runtime `RUNTIME_DEVICE_TEST_REQUIRED` |
| `wmt_drv.ko` | 1,627,968 | `4d608554f202c0168a970f3d29532da25c3ececf72da5614c5fd225a7d56865` | none | GPL | 249 | Cannot load; built-in connectivity stack (`CONFIG_WLAN_DRV_BUILD_IN=y`, `MTK_COMBO=y`); `CLOUD_COMPILED`; runtime `RUNTIME_DEVICE_TEST_REQUIRED` |

Metadata: `modules.alias` 45 B header/comment only; `modules.dep` empty;
`modules.load` 10 B = `gf_spi.ko`; `modules.softdep` 55 B comment only.

## 2. Vendor init / ueventd / SELinux consumers

Init scripts explicitly `insmod` from `/vendor/lib/modules`:

- `vendor/etc/init/hw/init.mt6785.rc:1182-1183`:
  `insmod /vendor/lib/modules/fpsgo.ko`, `insmod /vendor/lib/modules/mi_memory.ko`
- `vendor/etc/init/init.wmt_drv.rc:2`: `wmt_drv.ko`
- `vendor/etc/init/init.wlan_drv.rc:4-5`: `${ro.vendor.wlan.chrdev}.ko` and
  `wlan_drv_${ro.vendor.wlan.gen}.ko`
- `vendor/etc/init/init.bt_drv.rc:3,6`: `bt_drv_${ro.vendor.bt.platform}.ko`
- `vendor/etc/init/init.gps_drv.rc:4`: `${ro.vendor.gps.chrdev}.ko`
- `vendor/etc/init/init.fmradio_drv.rc:4`: `fmradio_drv_${ro.vendor.fm.platform}.ko`
- `vendor/etc/init/init.connfem.rc:2`: `connfem.ko`
- `vendor/etc/init/init.udc_lib.rc:2`: `udc_lib.ko`

`vendor/bin/init.insmod.sh` implements `insmod`/`modprobe` over
`modules.load` and has no `set -e`; failed loads do not abort init. No vendor
init script was found with `wait_for` on `/dev/ion` or `/dev/dma_heap/*`.

Device/sysfs expectations:

- `vendor ueventd.rc`: `/dev/st21nfc 0660 nfc radio` (line 60),
  `/dev/ion 0666 system graphics` (line 142), `/dev/touch 0660 root system`
  (line 145).
- Fingerprint init chmods `/dev/goodix_fp`; touch feature init chowns
  `/dev/xiaomi-touch`.
- `vendor_sepolicy.cil` labels `.../mi_memory_device/ddr/ddr_vendor` and
  `.../ufshcd0`.
- System `init.rc` chowns `/sys/kernel/mi_memory_monitor/*`, a separate memory
  monitor sysfs also absent from 6.6; `chown` failure is non-fatal.
- `gf_spi.ko` is referenced by `modules.load` but is not present as a file in
  `/vendor/lib/modules` in the extracted ROM.

No `wait_for` on the above device nodes was found; missing nodes/services would
degrade or break userspace HALs rather than abort init itself.

## 3. Target 6.6 module/ABI policy and built-in replacements

- `rosemary_66_defconfig` has **zero** `=m` options (`CONFIG_MODULES=y`,
  `CONFIG_MODVERSIONS=y`, `CONFIG_MODULE_SIG=y`, `CONFIG_MODULE_SIG_PROTECT=y`,
  `CONFIG_LTO_CLANG_THIN=y`, `CONFIG_CFI_CLANG=y`,
  `CONFIG_SHADOW_CALL_STACK=y`); run 16 produced **0 `.ko` files**.
- 4.19.191 vendor modules cannot be force-loaded into 6.6 (vermagic and
  MODVERSIONS CRC mismatch; no module loading was attempted and none will be).
- Root `Makefile`: `drivers-y += kernel_device_modules-6.6/` when
  `CONFIG_DEVICE_MODULES_ALLOW_BUILTIN=y`; when `CONFIG_WLAN_DRV_BUILD_IN=y`
  adds exactly `connectivity/common`, `wlan/adaptor`, `wlan/core/gen4m`,
  `bt/mt66xx/wmt`, `gps/gps_stp`, `fmradio` from `mediatek_modules`.
- Built-in config in run 16: `WLAN_DRV_BUILD_IN=y`, `MTK_COMBO=y`,
  `MTK_COMBO_CHIP_CONSYS_6785=y`, `MTK_COMBO_WIFI/BT/GPS=y`,
  `MTK_GPS_SUPPORT=y`, `MTK_FMRADIO=y`, `MTK_FPSGO_V3=y`,
  `MTK_ECCI_DRIVER=y`, `MTK_ECCI_C2K=y`, `FPC_FINGERPRINT=y`,
  `GOODIX_FINGERPRINT=y`, `TOUCHSCREEN_FOCALTECH_FT3418=y`,
  `TOUCHSCREEN_GOODIX_GT9886=y`, `TOUCHSCREEN_XIAOMI_TOUCHFEATURE=y`,
  `NFC_CHIP_SUPPORT=y`, `NFC_ST21NFC=y` (`CONFIG_NFC` unset),
  `DEVICE_MODULES_SCSI_UFS_MEDIATEK=y`, `DEVICE_MODULES_PHY_MTK_UFS=y`,
  `SCSI_UFS_CRYPTO=y`, `DMABUF_HEAPS=y`,
  `DEVICE_MODULES_DMABUF_HEAPS_SYSTEM=y`, `MTK_ION_COMPAT=y`.

### 3.1 `udc_lib.ko` — real in-tree zlib built-in

Source finding: `device-modules/drivers/misc/mediatek/eccci/udc/udc.c` needs
the callback table filled by `register_udc_functions`; the real zlib sources
live in `mediatek_modules/udc` (`adler32.c`, `crc32.c`, `zutil.c`, `deflate.c`,
`trees.c`, `udc_lib_main.c`). Original 6.6 integration built no objects from
`mediatek_modules/udc` and the 4.19 `udc_lib.ko` cannot load.

Reviewed patches (all applied in run 16):

| Patch | SHA-256 | Change |
|---|---|---|
| `mediatek-modules-0001-udc-lib-builtin.patch` | `cadb6c4b2b5544748cd99bba9c5fd53f9be6ba73510dc55a991dbba962a6f25f` | Kbuild builds `udc_lib.o` with `obj-y` when built in-tree, keeps `obj-m` for `KBUILD_EXTMOD` |
| `kernel-6.6-0003-build-mtk-udc-lib.patch` | `1c48d1e76adbdf680ef86b6bff4b2761721092874be019ce3b40a49aa073f221` | Adds `mediatek_modules/udc/` to `drivers-y` when `CONFIG_MTK_ECCI_DRIVER=y` under `CONFIG_DEVICE_MODULES_ALLOW_BUILTIN=y` |
| `mediatek-modules-0002-udc-zprefix-symbols.patch` | `0850baf4ec86554c1c4ad8aac36d191a1607c4d0bd13b2d89b862928d314635e` | Adds `-DZ_PREFIX` to avoid zlib symbol collisions (e.g. `crc32` vs nanohub `comms.o`) |

Cloud history: run `52268187431` compiled all six UDC zlib objects cleanly but
failed final link on duplicate `crc32`; `-DZ_PREFIX` fixed it. Run
run 16 compile/link/validation passed, `Image` contains the MTK UDC
zlib built-in marker, and no fake stub was added. Runtime modem/UDC parity
(callback registration, compression/checksum commands, init order) remains
`RUNTIME_DEVICE_TEST_REQUIRED`.

### 3.2 `mi_memory.ko` profile and unresolved status

- Module identity: 42,008 B, GPL, 38 `__versions` entries, author/string
  `Interface for xiaomi memory` by Venco.
- ELF imports five 4.19 kernel symbols absent from pinned 6.6:
  - `memblock_mem_size_in_gb`
  - `ufshcd_read_desc_mi`
  - `send_ufs_hba_data`
  - `ufs_get_string_desc`
  - `ufs_read_desc_param` (6.6 exposes `ufshcd_read_desc_param`)
- Exports **no** `__ksymtab` symbols, so no other module links against it.
- Defined behavior/strings show a diagnostic interface: class/device
  `mi_memory`/`mi_memory_device`; DDR sysfs attributes `ddr_id`, `ddr_size`,
  `ddr_vendor`; `ufshcd_sysfs` attributes (`err_state`, `tag_stats`,
  `req_stats`, `hr`, descriptor dumps, `show_hba`); char-device registration
  and `mvufs`/`mv_proc_fops` proc operations — not a storage data path.
- ROM references: `init.mt6785.rc:1183` only, plus SELinux labels for
  `.../mi_memory_device/ddr/ddr_vendor` and `.../ufshcd0`; no references in
  searched vendor/system `bin`/`lib`/`lib64`. `insmod` failure is non-fatal
  according to `init.insmod.sh` semantics. System `init.rc` chowns absent
  `/sys/kernel/mi_memory_monitor/*`, a separate monitor.
- Pinned references: rosemary 4.19 `drivers/misc/mi-memory/` contains only
  `mi_opensource.c` (stub), not the ROM implementation; Nexus SM8250
  `drivers/misc/mi-memory/*` is a different SoC/API reference and was **not**
  copied or adapted (GPL-2.0 comparison only). No `mi_memory`/`mi_memory_monitor`
  implementation or `CONFIG_MI_MEMORY` exists in the pinned 6.6 trees (search
  found only an unrelated nouveau header false positive).
- Decision: do not create fake exports, no-op stubs or guessed UFS hooks. Keep
  **`BLOCKED_BY_MISSING_FIRMWARE_OR_EVIDENCE`** until the real Xiaomi UFS
  hooks/interface and runtime dependency are proven; runtime dependence remains
  `RUNTIME_DEVICE_TEST_REQUIRED`.

### 3.3 `met.ko`

ELF/string analysis identifies a minimal `MET_DEFAULT` stub
(`description=MET_DEFAULT`, `Hello MET default module`) with 4,448 B and 2
`__versions` entries. No inspected init script loads it and a whole extracted
ROM grep found zero references to `met.ko`/`met_drv` outside the module
itself. `CONFIG_MTK_MET` is not set and `mediatek_modules/met_drv_v3` is not
integrated. No 6.6 replacement is required at static level; runtime consumer
check remains `RUNTIME_DEVICE_TEST_REQUIRED`.

### 3.4 `gf_spi.ko` / fingerprint coverage

`gf_spi.ko` is listed in `modules.load` but absent from `/vendor/lib/modules`.
The 6.6 build has built-in `CONFIG_FPC_FINGERPRINT=y`,
`CONFIG_GOODIX_FINGERPRINT=y`, `CONFIG_DEVICE_MODULES_SPI_MT65XX=y`, DT nodes
`fpc_tee@0` (`fpc,fpc_spi`), `fpsensor_fp_eint`, `fpsensor_finger`
(`mediatek,fingerprint`, `mediatek,goodix-fp`) with `VFP-supply`/reset pinctrl,
and `System.map` symbols `fpc_sensor_init`, `mtk6765_probe`, `gf_init`,
`gf_probe`, `spi_fingerprint`, `fpc1022_fp_exist`, `goodix_fp_exist`.
Goodix creates cdev `/dev/goodix_fp` and `/proc/hwinfo`; FPC shares SPI globals.
Static coverage is `STATICALLY_VALIDATED`; actual sensor variant, probe order
and HAL/ioctl parity remain `RUNTIME_DEVICE_TEST_REQUIRED`.

### 3.5 Connectivity and FPSGO

WLAN/BT/GPS/FM/connfem and FPSGO are built from in-tree MediaTek sources
(§3); their vendor `.ko` files cannot load. Userspace/init/HAL parity
(`vendor/bin`, `vendor/lib64`, WMT character devices, connectivity firmware
loading, FPSGO sysfs and scheduler effects) has not been device-tested and
remains `RUNTIME_DEVICE_TEST_REQUIRED`.

## 4. UFS vendor feature and Xiaomi-hook findings

- Stock kernel config enables `CONFIG_SCSI_UFS_FEATURE=y`,
  `CONFIG_SCSI_UFS_HPB=y` and `CONFIG_SCSI_UFS_TW=y`; `mi_memory.ko` imports
  Xiaomi-specific UFS symbols listed in §3.2.
- 6.6 config enables base `CONFIG_DEVICE_MODULES_SCSI_UFS_MEDIATEK=y`,
  `CONFIG_DEVICE_MODULES_PHY_MTK_UFS=y` and `CONFIG_SCSI_UFS_CRYPTO=y`;
  `CONFIG_SCSI_UFS_FEATURE`/`HPB`/`TW` are absent from built `.config`.
- `device-modules/drivers/ufs/vendor` Kconfig/Makefile define `UFSFEATURE` /
  `UFSSHPB` / `UFSTW` / `UFSHID` / `UFSRINGBUF` and would compile their
  objects when enabled, but no non-vendor source calls `ufsf_*`/feature hooks:
  `ufs-mediatek.c`/`ufs-mediatek.h`/sysfs have no hooks, and
  `ufs-mediatek-btag.c` checks `CONFIG_SCSI_UFS_HPB` (a different symbol with
  no HPB header in the tree). Enabling these options adds unreferenced/dead
  code, not restored 4.19 UFS parity; it was not done.
- Realme MT6785 UFS source is a comparison reference only (GPL-2.0); its
  implementation differs from both stock rosemary and 6.6 and was not copied.
- UFS probe/storage is boot-critical; no real parity is proven.
  Decision: **`BLOCKED_BY_MISSING_FIRMWARE_OR_EVIDENCE`** for FEATURE/HPB/TW and
  Xiaomi hooks; runtime UFS behavior `RUNTIME_DEVICE_TEST_REQUIRED`.

## 5. Decision summary

| Interface / module group | Decision | Current evidence level |
|---|---|---|
| All 11 4.19 `.ko` files | Never force-load; built-in replacements or explicit gaps | Static ELF/config analysis; 0 `.ko` built in run 16 |
| UDC (`udc_lib.ko` → real zlib) | Real in-tree built-in with `-DZ_PREFIX`; no stub | `SOURCE_FIXED`, `CLOUD_COMPILED`, `STATICALLY_VALIDATED`; runtime `RUNTIME_DEVICE_TEST_REQUIRED` |
| WLAN/BT/GPS/FM/connfem | Built-in connectivity stack | `CLOUD_COMPILED`; runtime `RUNTIME_DEVICE_TEST_REQUIRED` |
| FPSGO | Built-in FPSGO v3 | `CLOUD_COMPILED`; runtime `RUNTIME_DEVICE_TEST_REQUIRED` |
| Fingerprint (`gf_spi.ko` absent) | Built-in FPC/Goodix + DT/symbols | `STATICALLY_VALIDATED`; runtime `RUNTIME_DEVICE_TEST_REQUIRED` |
| `mi_memory.ko` | No 6.6 replacement; monitoring/diagnostic profile; no fake stubs | **`BLOCKED_BY_MISSING_FIRMWARE_OR_EVIDENCE`**; runtime dependence unproven |
| `met.ko` | `MET_DEFAULT` stub with no ROM consumer; no replacement configured | Static non-consumer; runtime check `RUNTIME_DEVICE_TEST_REQUIRED` |
| UFS FEATURE/HPB/TW + Xiaomi hooks | Dead/unreferenced vendor objects; hooks missing | **`BLOCKED_BY_MISSING_FIRMWARE_OR_EVIDENCE`**; runtime `RUNTIME_DEVICE_TEST_REQUIRED` |
| Legacy ION / touch / NFC / display / secure heaps | Covered in dedicated reports | Runtime `RUNTIME_DEVICE_TEST_REQUIRED` / blocked gaps as documented |

**Final decision: BLOCKED / NO-GO.** Compilation, static ELF/config validation
and built-in source integration are not runtime/ABI proof; `mi_memory`, UFS
feature parity, userspace HAL/service compatibility and a verified restore
path remain unresolved.
