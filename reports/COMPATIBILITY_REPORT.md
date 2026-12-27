# Compatibility report — Linux 6.6 on HyperOS 4 / Android 17 rosemary

## Decision

**BLOCKED / NO-GO for flashing or packaging.** The 6.6 source tree and build
system are identifiable and a cloud compile is being validated separately
(see `reports/BUILD_REPORT.md`), but compatibility with the owner's actual ROM
is not established. No `NBKERNEL-rosemary-6.6.zip` boot package should be
produced, and no device-side action should be taken.

Compilation result does not equal bootability. This ROM has several concrete
mismatches that require analysis/porting and real-device testing first.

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
- This is a known hybrid-ROM pattern, but it means an AOSP/Lineage 6.6 kernel
  bring-up cannot assume a matching Android 17 vendor HAL contract, and a
  kernel built for the Lineage base is not automatically compatible with the
  HyperOS 4 system/vendor combination.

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

### 3. Boot header / DTB / DTBO repack path is unverified

- Stock `boot.img` kernel section contains gzip kernel + appended base FDT
  (168,385 B) + overlay FDT (50,448 B).
- Boot header dtb section is a **DT table** (`0xd7b7ab1e`, big-endian fields,
  total size 168,449, 1 entry at offset 64, size 168,385) wrapping the same
  base FDT; it is not just a bare FDT blob.
- `dtbo.img` is a DTBO table v0 with one 50,448-byte overlay at offset 64,
  identical to the overlay appended in the boot kernel; file is 8 MiB padded.
- Linux 6.6 upstream `build.sh` produces `Image.gz`, `mt6785.dtb`, and a
  freshly packed `dtbo.img` from `mt6785.dts` + `rosemary.dtso`. The device
  `BoardConfig.mk` expects boot header v2, pagesize 2048, base
  `0x40078000` + kernel offset `0x8000` = `0x40080000`, tags `0x4bc80000`,
  `BOARD_KERNEL_IMAGE_NAME=Image.gz`, `BOARD_KERNEL_SEPARATED_DTBO=true`.
- However the upstream `build.sh` AnyKernel3 path copies a raw `dtb` into
  `$SPLITIMG/dtb` and injects it before `write_boot`. That path has **not**
  been verified to produce the DT table header layout, the appended FDT
  layout, or a boot image matching this hybrid TWRP/hyperkernel image. It must
  not be used to produce a package until repack validation succeeds.
- The 6.6 DTS (`mt6785.dts` 209 B + `mt6785.dtsi` 148,572 B, `rosemary.dtso`
  14,461 B) must be compared node-by-node against the stock DTB/overlay.
  Compilation of DTB/DTBO is not proof that regulators, power domains, IOMMU,
  storage, display, camera, modem, or charging bind correctly at runtime.
- Concrete DTS discrepancy found: the stock base FDT root has
  `model = "MT6785"`, `compatible = "mediatek,MT6785"` (uppercase), while the
  6.6 `mt6785.dts` declares `model = "MediaTek MT6785"`,
  `compatible = "mediatek,mt6785"` (lowercase). The stock overlay FDT parses
  as 50,448 bytes with 148 `fragment@`/`__overlay__` nodes covering
  board/touch/charging/camera details; the 6.6 `rosemary.dtso` source is
  only 14,461 bytes with 28 `&` target overrides. This machine-compatible and
  overlay content delta must be resolved before DTB/DTBO packaging.
- The project's cloud `mkdtboimg.py` creates a v0 DT table with blobs aligned
  to `page_size` (entry offset 2048), whereas the stock `dtbo.img` header has
  `total_size=50,512`, entry size `50,448` at offset `64`, page size 2048,
  version 0, inside an 8 MiB partition image. The generated `dtbo.img` is also
  not padded to the 8 MiB `BOARD_DTBOIMG_PARTITION_SIZE`; bootloader
  acceptance of the offset/size difference is unverified.

### 4. Vendor kernel modules cannot load into 6.6

Full evidence is in `reports/MODULE_ABI_REPORT.md`.

- ROM `/vendor/lib/modules` has 11 `.ko` files, all vermagic
  `4.19.191-perf-g83a4fd2b1ed4 SMP preempt mod_unload modversions aarch64`
  with 4.19 `__versions` CRCs. The supplied custom boot kernel is
  4.19.325, so even the original hybrid boot image's module vermagic does not
  match the ROM modules unless that kernel patches module checks.
- Vendor init runs `insmod` on `fpsgo.ko`, `mi_memory.ko`, `wmt_drv.ko`,
  `wlan_drv_gen4m.ko`, `bt_drv_connac1x.ko`, `connfem.ko`, `gps_drv.ko`,
  `fmradio_drv_mt6631.ko`, `udc_lib.ko`.
- 6.6 `rosemary_66_defconfig` builds 0 `=m` modules and all enabled drivers
  built-in; its config sets `CONFIG_MODVERSIONS=y`, `CONFIG_MODULE_SIG=y`,
  `CONFIG_MODULE_SIG_PROTECT=y`, `CONFIG_LTO_CLANG_THIN=y`,
  `CONFIG_CFI_CLANG=y`, `CONFIG_DEBUG_INFO_BTF=y`, and
  `CONFIG_SHADOW_CALL_STACK=y`.
- Built-in connectivity/FPSGO paths exist, but no device test shows their
  userspace/sysfs/ioctl contracts match HyperOS/MIUI vendor services.
- **Concrete gaps:** `mi_memory.ko` has no 6.6 source/config replacement in
  the inspected trees and needs Xiaomi UFS symbol hooks; `met.ko` has no
  enabled 6.6 driver; `udc_lib.ko` compatibility with the built-in ECCCI UDC
  is unproven; `gf_spi.ko` is listed in `modules.load` but absent from the ROM
  vendor modules and not configured by the 6.6 defconfig
  (`CONFIG_MTK_FINGERPRINT_SUPPORT=y`, `CONFIG_MTK_FINGERPRINT_SELECT="NA"`).

### 5. Kernel configuration / toolchain differences

- Stock custom kernel: full LTO (`CONFIG_LTO_CLANG=y`), CFI off, module
  signing off, manual KSU hook + legacy hook.
- 6.6 target: thin LTO, `CONFIG_CFI_CLANG=y` (non-permissive),
  `CONFIG_SHADOW_CALL_STACK=y`, `CONFIG_DEBUG_INFO_BTF=y`, module signing
  protection enabled, KernelSU-Next build (`CONFIG_KSU=y`).
- CFI/SCS/CFI-cross-DSO behavior with closed-source MTK firmware interfaces
  and vendor userspace cannot be validated by compilation. If the 6.6 build
  succeeds, the resulting image is still compile-only evidence.

### 6. AVB / vbmeta constraints

- `vbmeta.img` algorithm NONE, flags 3, zero descriptors;
  `vbmeta_system.img` and `vbmeta_vendor.img` carry MIUI 14 fingerprints.
- Actual phone verified-boot state and rollback index are unknown. Per project
  rules, no `vbmeta*` modification, no AVB disabling, no partition writes.

## Unknowns requiring evidence before a GO

1. Exact stock boot backup and restore path for this phone's current slot and
   boot/vbmeta state.
2. Whether the 6.6 `Image.gz` can be packed into boot v2 with the stock DT
   table + DTBO overlay layout and still boot.
3. Whether the custom 4.19.325 hyperkernel/hybrid ROM currently boots normally
   on the phone and which vendor modules it actually accepts.
4. Userspace compatibility of 6.6 built-in connectivity/FPSGO/ECCCI drivers
   with the MIUI 14 vendor init and HyperOS 4 system services.
5. Fingerprint (`gf_spi`), memory reporting (`mi_memory`), MET, UDC and any
   other vendor-specific kernel interfaces.
6. SELinux policy, verified-boot state, and whether `Of_overlay`/DTBO
   application works with new base/overlay DTS.
7. `product_a` contents (hashed, not extracted) and any HyperOS 4-specific
   vendor/ODM props beyond the extracted partitions.

## Required path forward

1. Complete cloud compile validation and keep reports/logs/hashes per build
   (cloud runner only; never compile on the phone).
2. Treat the stock 4.19.325 boot image as an unrecovered baseline; document a
   non-device backup plan and require owner confirmation before any boot test.
3. Port/validate DTB/DTBO and boot header packing against the stock layout in
   a separate review step.
4. Resolve module gaps or explicitly design a built-in equivalent and test
   init behavior; do not package `.ko` modules for 6.6 that cannot load.
5. Only after static validation, ask the owner for explicit approval for
   device-side testing on the exact phone/ROM, with a verified restore path.
