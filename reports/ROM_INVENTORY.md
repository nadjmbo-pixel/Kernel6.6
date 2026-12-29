# ROM inventory

Evidence collected from the owner-supplied files on 2026-12-27. All large
images and proprietary contents remain outside Git under `work/rom/`; this
report contains metadata, hashes, and short property/facts excerpts only.
Nothing was flashed or written to the phone.

## 1. Sources and integrity

### Google Drive folder (small images)

Folder: https://drive.google.com/drive/folders/1ALew8wFYa4cDt6bAzhOAbkBVcOf1tXdI

SHA-256 values recorded in `work/rom/SHA256SUMS.drive`:

| File | SHA-256 |
|---|---|
| `dtbo.img` | `557087d0a6aa056cbc2e0283a06764dea71764298c5d763633b620efc5515c6e` |
| `vbmeta.img` | `99839d26f03839a8dbcb69e90f9dc65960b419d4bba7b9fdfcbd2ce1b106c5b8` |
| `vbmeta_system.img` | `20eec1688ff42a1c9c87167c4a5ba01189597e7473f173dd51866875367cd8ca` |
| `vbmeta_vendor.img` | `c274dc5aef898bf4f19ec50e01e7b08858d69543f5e2b922a7ef63e37ad6efd1` |
| `bin.zip` | `ee0fe19a14a4529a538f5ad53aaded8481ba4102dd0084a16a69de7a1be8619c` |
| `gz.img` | `f027833b9c1b1ef284613d27ef7e60e0db3b9a2f81ba8748de8c56e15392730d` |
| `lk.img` | `121aea342391f9f5ffce6af3062d8208048c0218c83129ec6bf6cfd07b0a9c89` |
| `scp.img` | `d24d4b85b7128c775beee0dbccff0bf1406c1c1308867e821b2647e8cce3c7fd` |
| `spmfw.img` | `c89010678aa56deae98fc613b204dc58b03185ed4805d727b771c4b1e76872be` |
| `cam_vpu1.img` | `137ef1414c1048400f51cde12cbbebb65b0f6954f5c093930290660e66f6b5a8` |
| `cam_vpu2.img` | `4ff4768d38c5d63ddfe331accf36bc505b7a401a364d27e99fa23f0bc9236a89` |
| `cam_vpu3.img` | `7aebbe0813e378aaf898beda5442b0f3fc72e46038fe6bcb3e0cec2a1895a10a` |

### Pixeldrain recovery ZIP (full ROM)

- Filename: `HyperOS_Rosemary_OS4.0.8.XBNMIXM.D02_hybrid_Recovery.zip`
- Size: `5,132,364,724` bytes
- SHA-256: `204d47aa50ef03c17e867476c07cc0511ef138f3cb3f2c060fb7690ee4ffa1a2`
- Installer: W4xOne universal custom-recovery flasher (`updater-script` defers
  all logic to `META-INF/com/google/android/update-binary`; the script checks
  device codenames `rosemary` / `rosemary_p` / `secret` / `maltose` and writes
  images to `boot_a`, `dtbo_a`, firmware partitions, `vbmeta*_a`, and
  `super`).
- Archive entry set (23 entries, reconstructed from archive inspection and
  `update-binary` references):
  - `META-INF/com/google/android/update-binary`, `updater-script`
  - `images/audio_dsp.img`, `images/boot.img`, `images/cam_vpu1.img`,
    `images/cam_vpu2.img`, `images/cam_vpu3.img`, `images/dtbo.img`,
    `images/gz.img`, `images/lk.img`, `images/logo.img`, `images/scp.img`,
    `images/spmfw.img`, `images/sspm.img`, `images/tee.img`,
    `images/vbmeta.img`, `images/vbmeta_system.img`,
    `images/vbmeta_vendor.img`
  - `images/super.parts`, `images/super.raw.gz.000`, `.001`, `.002`, `.003`
- `images/boot.img` (64 MiB), `images/dtbo.img`, and `images/vbmeta*.img` in
  the archive match the Drive copies by SHA-256.
- `images/super.parts` lists `images/super.raw.gz.000-.003`. Concatenating the
  four chunks yields a 5,063,808,028-byte gzip stream which decompresses to a
  9,126,805,504-byte `super.raw`, SHA-256
  `5996d4e3174271c60bc1b6004e32888ae34368325582314053994f6ec3bb4781`.
  This equals the `BOARD_SUPER_PARTITION_SIZE` in the Lineage device tree.
- The archive contains **no** `vendor_boot.img`, `init_boot.img`, separate
  `vendor.img`/`system.img`, or `vendor_dlkm.img`; system/vendor/product/
  system_ext/mi_ext are logical partitions inside `super`.

## 2. Verified ROM identity is a hybrid

### HyperOS 4 / Android 17 logical partitions

Extracted with `fsck.erofs --extract` from the logical images in `super`:

| Logical partition | Image size (bytes) | Image SHA-256 |
|---|---:|---|
| `system_a` | 996,741,120 | `a4ea9d8b5329c47ec56db159240e1f5be493fa3bdda6db386199dce33243937b` |
| `system_ext_a` | 1,044,918,272 | `3ebc664371f923e5ae474feef26da5247968aa00ebdea2442b48ba86ed308cd9` |
| `vendor_a` | 740,474,880 | `074b5a1a5745ab54a2a802be5770e82f9d13fc8f0f1a7caf7f65181ca87e54a1` |
| `product_a` | 3,322,695,680 | `63aa444eda8468462e9a96c4979f8f8b03535cff32f09c55756372c39b3bdcaf` |
| `mi_ext_a` | 408,289,280 | `a107bfee20cfec42b4b2562af246b99156e8d8998923cefc961bf268c36f242b` |

`system/system/build.prop` facts:

- `ro.system.build.fingerprint=Xiaomi/rosemary/rosemary:17/CP2A.260605.016/OS4.0.8.0.XBNMIXM:user/release-keys`
- `ro.build.version.release=17`, `ro.build.version.sdk=37` (`sdk_full=37.0`)
- `ro.build.id=CP2A.260605.016`,
  `ro.build.version.incremental=OS4.0.8.0.XBNMIXM`
- `ro.build.version.security_patch=2026-11-01`
- `ro.build.date=Wed Nov 18 22:10:23 CST 2026` (UTC epoch `1795011023`)
- `ro.build.type=user`, `ro.build.tags=release-keys`, `ro.build.flavor=missi-user`
- `ro.product.system.device=rosemary`, model `rosemary`, brand/manufacturer Xiaomi
- `ro.mediatek.version.branch=alps-mp-a17q2.mssi1`,
  `ro.mediatek.version.release=alps-mp-a17q2.mp1-V6.5`
- `ro.treble.enabled=true`; `ro.product.property_source_order=odm,vendor,product,system`

`system_ext/etc/build.prop` repeats the same HyperOS 4 fingerprint/ID/SDK/date.
`mi_ext/etc/build.prop` contains:

- `ro.mi.os.version.name=OS4.0`, `ro.mi.os.version.code=4`
- `ro.mi.os.version.incremental=OS4.0.8.0.XBNMIXM`
- `ro.mi.xms.version.incremental=D02`
- `ro.miui.build.region=global`
- `ro.vendor.build.ab_ota_partitions=boot,countrycode,dtbo,gz,init_boot,lk,md1img,odm_dlkm,preloader,product,scp,spmfw,sspm,system,system_dlkm,system_ext,tee,vbmeta,vbmeta_system,vbmeta_vendor,vendor,vendor_boot,vendor_dlkm,mi_product,mi_ext`

`product_a` was hashed and its EROFS superblock inspected (magic `0xE0F5E1E2`,
1,849 inodes, UUID `21d97c21-d68b-4e0d-92f8-a80c71466ae0`) but not extracted;
product build props are therefore unverified.

### Vendor stack is still MIUI 14 / Android 12

`vendor/build.prop` (and `odm`/`vendor_dlkm`/`odm_dlkm`) facts:

- `ro.vendor.build.fingerprint=Redmi/rosemary/rosemary:12/SP1A.210812.016/V14.0.17.0.TFFMIXM:user/release-keys`
- `ro.vendor.build.id=SP1A.210812.016`,
  `ro.vendor.build.version.incremental=V14.0.17.0.TFFMIXM`
- `ro.vendor.build.version.release=12`, `ro.vendor.build.version.sdk=31`
- `ro.vendor.build.security_patch=2024-12-01`
- `ro.vendor.build.date=Tue Dec 17 06:16:42 UTC 2024` (epoch `1734416202`)
- `ro.vndk.version=31`, `ro.product.first_api_level=31`,
  `ro.board.first_api_level=30`
- `ro.product.vendor.marketname=Redmi Note 10S`, model/device `rosemary`, brand `Redmi`
- `ro.vendor.mediatek.version.release=alps-mp-s0.mp1.tc8sp-cs2-V1.31`
- `ro.vendor.rc=/vendor/etc/init/hw/`, `ro.hardware=mt6785`

`vendor/odm/etc/rosemary.build.prop` has
`ro.odm.build.fingerprint=Redmi/rosemary_global/rosemary:12/SP1A.210812.016/V14.0.17.0.TFFMIXM:user/release-keys`.
`vendor_dlkm` and `odm_dlkm` report `ro.*_dlkm.build.fingerprint` with the
`Redmi/rosemary/rosemary:12/...V14.0.17.0.TFFMIXM` base.

**Conclusion:** the ROM is not a coherent HyperOS 4/Android 17 vendor stack; it
is a HyperOS 4 Android 17 system partition set layered over MIUI 14 Android 12
vendor/ODM/dlkm partitions. The Lineage device/vendor repositories target that
MIUI 14 base, not HyperOS 4.

## 3. Boot image and ramdisk

`images/boot.img`:

- Size: `67,108,864` bytes (64 MiB partition image)
- SHA-256: `db3bae0657adb85edabf517e77ed586b3839d889ee45997260ab9bc9d288c65f`
- Android boot header magic `ANDROID!`, header version **2**, page size **2048**
- Kernel size `16,670,459`; ramdisk size `39,688,659`; second size `0`
- Kernel addr `0x40080000`; ramdisk addr `0x47c80000`; tags/dtb addr `0x4bc80000`
- `os_version=0x18000189` (AOSP v2 layout: Android 12.0.0, patch 2024-09;
  differs from the HyperOS system patch 2026-11 and vendor patch 2024-12)
- `dtb_size=168,449`, `dtb_addr=0x4bc80000`
- cmdline: `bootopt=64S3,32N2,64N2 buildvariant=userdebug`

Kernel inside boot:

- Kernel section starts with gzip stream at offset 2048; compressed kernel
  stream is 16,451,626 bytes and decompresses to `Image`:
  - Size `33,740,816` bytes
  - SHA-256 `635e3f397d20340e61891a5cc3cbd12751418ebf69d4a6dd4ae8648a86cf79c3`
  - Version string:
    `Linux version 4.19.325-hyperkernel_01820261209 (w4xone@hyperos) (ZyC clang version 14.0.6 ... LLD 14.0.6) #1 SMP PREEMPT Wed Dec 9 05:07:46 UTC 2026`
- After the gzip stream, within `kernel_size`, are two appended FDT blobs:
  base FDT (168,385 bytes, SHA-256 `149276262a1b7f387c7266aac3ae0e3e77d26fe8b64f1830fc55136366eb96ea`)
  and overlay FDT (50,448 bytes, SHA-256 `278566f972847449c1db20d01270c5c80c7521885f8a3beaea23a29bb3c90b44`).
- Stock kernel config extracted from the Image (`stock-kernel.config`,
  149,970 bytes, SHA-256
  `5bf506ff8e274e1dc3cd47b7973f655c41016eac2c333d3dd5ab854c0a252011`):
  - `CONFIG_LOCALVERSION="-hyperkernel_01820261209"`
  - `CONFIG_ARCH_MEDIATEK=y`, MT6785/6785 combo
  - `CONFIG_KSU=y`, `CONFIG_KSU_MANUAL_HOOK=y`, `CONFIG_KSU_NEXT_LEGACY_HOOK=y`
  - `CONFIG_MODVERSIONS=y`; `# CONFIG_MODULE_SIG is not set`
  - `CONFIG_LTO=y`, `CONFIG_LTO_CLANG=y` (full LTO);
    `# CONFIG_CFI_CLANG is not set`
  - `# CONFIG_OF_OVERLAY is not set` (base+overlay still present as FDTs)
  - `CONFIG_ION=y`, `CONFIG_EROFS_FS=y`, `CONFIG_F2FS_FS=y`, `CONFIG_EXT4_FS=y`,
    Android binder enabled
  - `CONFIG_WLAN_DRV_BUILD_IN=y`, MTK combo Wi-Fi/BT/GPS/FM enabled
  - zero `=m` lines

Ramdisk:

- gzip ramdisk decompresses to `ramdisk.cpio`: `93,770,124` bytes, SHA-256
  `eb997909ab91d6b32023eb4ce10f97c833e2477d1c5704ccb30b42d07bc9bd93`.
- Ramdisk properties identify a TWRP recovery build, **not** a stock HyperOS
  boot ramdisk:
  - `ro.product.system.name=twrp_rosemary`
  - `PB-12-20260315-twrp_rosemary-HOMEMADE`
  - SDK 32, `twrp_rosemary-eng`
- Therefore the supplied `boot.img` is already a custom recovery-style image
  (4.19.325 hyperkernel + TWRP ramdisk), not an untouched Xiaomi stock boot
  image. No untouched stock boot image has been verified in this workspace.

## 4. DTB / DTBO layout

- Boot header v2 `dtb` section at file offset `56,363,008` (after page-aligned
  kernel + ramdisk) is a **DT table** (big-endian magic `0xd7b7ab1e`), not a
  bare FDT:
  - `total_size=0x29201` (168,449), `header_size=32`, `entry_size=32`,
    `entry_count=1`, `entries_offset=32`, `page_size=2048`, `version=0`
  - Entry: size `168,385`, offset `64`, id `0`
  - FDT at +64 is identical to the base FDT appended after the gzip kernel
    (SHA-256 `149276262a1b7f387c7266aac3ae0e3e77d26fe8b64f1830fc55136366eb96ea`).
- `dtbo.img` (Drive and ZIP copies identical):
  - File size `8,388,608` bytes (8 MiB partition size); DTBO table total size
    `50,512`
  - File SHA-256 `557087d0a6aa056cbc2e0283a06764dea71764298c5d763633b620efc5515c6e`
  - DTBO table v0, big-endian magic `0xd7b7ab1e`, header size 32, entry size
    32, entry count 1, entries offset 32, page size 2048, version 0
  - Entry: dt_size `50,448`, dt_offset `64`, id `0`, rev `0`
  - FDT SHA-256 `278566f972847449c1db20d01270c5c80c7521885f8a3beaea23a29bb3c90b44`
    — identical to the overlay FDT appended in the boot kernel section.
- Base FDT root declares `model = "MT6785"` and
  `compatible = "mediatek,MT6785"` (uppercase MT). Overlay FDT includes
  touch/display/camera/charging fragments and is 50,448 bytes.
- The 6.6 `device-modules` source originally declared
  `compatible = "mediatek,mt6785"` (lowercase) and `rosemary.dtso` is 14,461
  bytes. Remediation patch 0002 now makes the 6.6 root compatible
  `"mediatek,MT6785", "mediatek,mt6785"` (stock-first), but the 6.6
  `mt6785.dtb`/`rosemary.dtbo` still differ structurally from this stock
  base/overlay (33 stock-overlay compatibles unmatched, overlay collisions, and
  smaller overlay content: run 16 `dtbo.img` logical `total_size=16,049`,
  entry 15,985 B, versus stock 50,512/50,448 B). Bootloader acceptance of the
  repacked boot/DTBO layout has not been proven; see
  `reports/DTB_DTBO_PARITY.md`.

## 5. `super` dynamic partition metadata

- `super.raw` size `9,126,805,504` bytes; SHA-256
  `5996d4e3174271c60bc1b6004e32888ae34368325582314053994f6ec3bb4781`.
- LP geometry at offset 4096: magic `0x616c4467` (`gDla` LE), struct size 52,
  metadata max size 65,536, slot count 3, logical block size 4096; SHA-256
  checksum valid. Backup geometry at 8192 matches magic.
- Slot 0 metadata at offset 12,288: magic `0x414c5030` (`0PLA` LE), major 10,
  minor 2, header size 256, tables size 848; header and table checksums valid.
- 10 partition entries, 5 extents, 3 groups, 1 block device. Only `_a` slots
  have extents; `_b` entries have `num_extents=0`:
  - `mi_ext_a`: 797,440 sectors (408,289,280 B), target_data 2048 (disk offset 1,048,576), group 1
  - `system_a`: 1,946,760 sectors (996,741,120 B), target_data 800,768 (offset 409,993,216), group 1
  - `system_ext_a`: 2,040,856 sectors (1,044,918,272 B), target_data 2,748,416 (offset 1,407,188,992), group 1
  - `vendor_a`: 1,446,240 sectors (740,474,880 B), target_data 4,790,272 (offset 2,452,619,264), group 1
  - `product_a`: 6,489,640 sectors (3,322,695,680 B), group 1
- All five logical partition images are EROFS. `system`, `system_ext`,
  `vendor`, `mi_ext` were extracted for read-only analysis.

## 6. `vbmeta` and AVB observations

- Reference `rosemary-device/BoardConfig.mk` declares `AB_OTA_UPDATER := true`,
  `BOARD_USES_RECOVERY_AS_BOOT := true`, `BOARD_INCLUDE_DTB_IN_BOOTIMG := true`,
  `BOARD_KERNEL_SEPARATED_DTBO := true`, and `BOARD_AVB_ENABLE := true` with
  test-key settings for Lineage builds; these are build-tree declarations, not
  proof of the phone's current AVB state.
- Actual owner ROM `vbmeta.img`: AVB algorithm NONE, flags `3`, zero descriptors.
- `vbmeta_system.img`: fingerprint
  `Xiaomi/missi/missi:13/TP1A.220624.014/V14.0.17.0.TFFMIXM:user/release-keys`,
  patch `2024-12-01`.
- `vbmeta_vendor.img`: fingerprint
  `Redmi/rosemary/rosemary:12/SP1A.210812.016/V14.0.17.0.TFFMIXM:user/release-keys`,
  patch `2024-12-01`.
- AVB state, rollback indices, and verified-boot behavior on the actual phone
  are not verified. Per project rules, `vbmeta*` must not be modified or
  disabled.

## 7. Vendor module location

All runtime vendor kernel modules are in `/vendor/lib/modules` inside
`vendor_a.img`: 11 `.ko` files plus `modules.load`, `modules.alias`,
`modules.dep`, and `modules.softdep`. There are no `.ko` files in
`vendor_dlkm`, `odm_dlkm`, or `/system/lib/modules` in the inspected image.
See `reports/MODULE_ABI_REPORT.md` for every module's hash, vermagic,
dependencies, and symbol-version counts.
