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
  `/vendor/lib/modules`. This is an unresolved fingerprint-module gap.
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
  `/vendor/lib/modules/modules.load`.

## 3. Linux 6.6 target configuration and built-in replacements

`rosemary_66_defconfig` has **zero** `=m` options; the 6.6 kernel builds all
enabled drivers into `Image.gz`. Relevant settings:

- `CONFIG_MODULES=y`, `CONFIG_MODULE_UNLOAD=y`, `CONFIG_MODVERSIONS=y`
- `CONFIG_MODULE_SIG=y`, `CONFIG_MODULE_SIG_PROTECT=y` (no module signature
  keys from the ROM; vendor `.ko` files cannot be signed for this build)
- `CONFIG_LTO_CLANG_THIN=y`, `CONFIG_CFI_CLANG=y`, `CONFIG_DEBUG_INFO_BTF=y`,
  `CONFIG_SHADOW_CALL_STACK=y`, `CONFIG_MODULE_ALLOW_BTF_MISMATCH=y`
- `CONFIG_KSU=y`
- `CONFIG_WLAN_DRV_BUILD_IN=y`, `CONFIG_MTK_COMBO=y`,
  `CONFIG_MTK_COMBO_CHIP_CONSYS_6785=y`, `CONFIG_MTK_COMBO_WIFI=y`,
  `CONFIG_MTK_COMBO_BT=y`, `CONFIG_MTK_COMBO_GPS=y`,
  `CONFIG_MTK_GPS_SUPPORT=y`, `CONFIG_MTK_FMRADIO=y`,
  `CONFIG_MTK_FM_CHIP="MT6631_FM"`
- `CONFIG_MTK_FPSGO_V3=y`
- `CONFIG_MTK_ECCCI_DRIVER=y`, `CONFIG_MTK_ECCCI_C2K=y`
- `CONFIG_MTK_FINGERPRINT_SUPPORT=y`, `CONFIG_MTK_FINGERPRINT_SELECT="NA"`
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
  kernel `Makefile` integration. `mediatek_modules/udc/Kbuild` is `obj-m +=
  udc_lib.o`; `met_drv_v3/Kbuild` only builds MET when enabled.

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
| `udc_lib.ko` | Device-modules ECCCI has `eccci/udc/udc.o` built under `CONFIG_MTK_ECCCI_DRIVER=y`; `mediatek_modules/udc` (`udc_lib.o`) is not integrated in kernel Makefile | Vendor module cannot load. Whether the built-in ECCCI UDC provides the same `register_udc_functions`/modem service interface is unverified. |
| `met.ko` | `CONFIG_MTK_MET` not enabled; `mediatek_modules/met_drv_v3` not integrated | No built-in replacement configured. Vendor module cannot load. Minimal module (`printk`/`module_layout` only), but runtime consumers unverified. |
| `mi_memory.ko` | No matching `CONFIG_MI_MEMORY` or source integration found in inspected 6.6 trees | **Missing replacement.** Vendor module requires 4.19 symbol versions including Xiaomi-specific UFS hooks (`ufshcd_read_desc_mi`, `send_ufs_hba_data`, `ufs_read_desc_param`) and cannot load into 6.6. |
| `gf_spi.ko` (modules.load only) | File absent from ROM vendor modules; 6.6 fingerprint support is generic/`NA` selection | **Unresolved gap** for fingerprint hardware; must inspect device/product files before any boot claim. |

## 4. Conclusion

- Every ROM `.ko` is built for a 4.19.191 kernel with modversions and
  vermagic `4.19.191-perf-g83a4fd2b1ed4`. Linux 6.6 cannot load these modules
  as-is; in addition the 6.6 build has no `=m` outputs and enables
  `MODULE_SIG_PROTECT`, `CFI_CLANG`, and thin LTO.
- Init scripts will still attempt `insmod` at boot. Failures may be tolerated
  for drivers that are built in, but that behavior is not verified on a phone.
- `mi_memory`, `met` (enabled state), `udc_lib` parity, and `gf_spi` are
  concrete module gaps that must be resolved or explicitly accepted before any
  boot/flash decision.
- **Status: module ABI compatibility is BLOCKED for a direct 6.6 swap; only
  compiled-in replacement paths exist for some subsystems and none are
  device-tested.**
