# Source manifest lock

Locked on 2026-12-27 during cloud-build setup. All upstream checkouts live under
`work/upstream/` (ignored by Git) and are recorded here. Nothing in this file
authorizes flashing or device-side testing.

## Target and ROM identity (verified from owner-supplied ROM)

- Device: Xiaomi Redmi Note 10S (`rosemary`, board `mt6785`).
- Owner ROM wrapper: `HyperOS_Rosemary_OS4.0.8.XBNMIXM.D02_hybrid_Recovery.zip`.
- Actual ROM is a **hybrid**:
  - `system` / `system_ext` / `mi_ext`: HyperOS 4.0, Android 17 (SDK 37),
    `OS4.0.8.0.XBNMIXM`, build `CP2A.260605.016`, fingerprint
    `Xiaomi/rosemary/rosemary:17/CP2A.260605.016/OS4.0.8.0.XBNMIXM:user/release-keys`.
  - `vendor` / `odm` / `vendor_dlkm` / `odm_dlkm`: MIUI 14, Android 12 (SDK 31),
    `V14.0.17.0.TFFMIXM`, build `SP1A.210812.016`, security patch `2024-12-01`.
- Supplied `boot.img`: Android boot header v2, pagesize 2048, custom
  `4.19.325-hyperkernel_01820261209` kernel with a TWRP recovery ramdisk.
- See `reports/ROM_INVENTORY.md` for hashes and full evidence.

## Upstream repositories

| Name | URL | Branch | Commit SHA | Commit date (UTC) | License / provenance | Local path / role |
|---|---|---|---|---|---|---|
| kernel-6.6 | https://github.com/Firmank123/kernel_xiaomi_mt6785-6.6 | `main` | `2e2a4183fe1a63d1fd0f714d0f830cb951de5010` | 2026-12-27T15:11:39Z (author `+07:00`) | Linux kernel GPL-2.0 WITH Linux-syscall-note (top-level `LICENSE`) | `work/upstream/kernel-6.6`; Linux 6.6.144 source; cloud build target |
| device-modules | https://github.com/Firmank123/kernel_xiaomi_mt6785-modules | `main` | `b1222bae3e1bbeefbc46035b5a61a25a72df107c` | 2026-12-18T06:24:18Z (author `+07:00`) | No top-level LICENSE file; source headers carry SPDX GPL-2.0 | `work/upstream/device-modules`; staged as `kernel-6.6/kernel_device_modules-6.6` |
| mediatek-modules | https://github.com/Firmank123/kernel_xiaomi_mt6785-mediatek_modules | `main` | `e64dd8de32b0e260d8acfb659130d376c4bc5a06` | 2026-12-17T00:42:32+07:00 | No top-level LICENSE file; mixed MediaTek/connectivity source files (license audit incomplete) | `work/upstream/mediatek-modules`; staged as `kernel-6.6/mediatek_modules` |
| rosemary-device | https://github.com/xiaomi-mt6785-dev/android_device_xiaomi_rosemary | `lineage-24.0` | `ebc22a8b6b6035477b928db23b1d42542781317f` | 2026-11-21T03:16:44Z (author `+01:00`) | Apache-2.0 headers; no top-level LICENSE file | `work/upstream/rosemary-device`; board/partition reference only |
| rosemary-vendor | https://github.com/xiaomi-mt6785-dev/proprietary_vendor_xiaomi_rosemary | `lineage-24.0` | `c9ac48f57ae7992c5d9f2ca6cc114557d7c54dac` | 2026-11-26T19:03:41Z (author `+01:00`) | No license granted; proprietary blob reference only — do not redistribute | `work/upstream/rosemary-vendor`; reference only, MIUI 14 base |
| kernelsu-next | https://github.com/ShinkaiProject/KernelSU-Next | `rosemary-6.6` | `f39efe52b39d7c89e5b2cb475507cb502bde9be0` | 2026-12-07T18:38:58Z | GPL-3.0 (`LICENSE`) | `work/upstream/kernelsu-next`; staged as `kernel-6.6/KernelSU-Next` and wired via kernel `drivers/kernelsu` symlink + `drivers/Kconfig` + `drivers/Makefile` |
| anykernel3 | https://github.com/osm0sis/AnyKernel3 | `master` | `41f04bdb4ee30a44e429c2c1131d5e8bb32b15f1` | 2026-10-27T15:17:42Z (author `-03:00`) | BSD-style AnyKernel script license + GPLv3 Magisk tools | `work/upstream/anykernel3`; packaging template only, NOT used yet |

## Build integration notes

- Kernel tree sets `DEVICE_MODULES_REL_DIR ?= kernel_device_modules-6.6` and
  sources `$(KCONFIG_EXT_PREFIX)Kconfig.ext` from its top-level `Kconfig`.
- The cloud workflow passes `KCONFIG_EXT_PREFIX=kernel_device_modules-6.6/`
  and `DEVICE_MODULES_REL_DIR=kernel_device_modules-6.6`.
- Symlinks created under `work/upstream/kernel-6.6/`:
  - `kernel_device_modules-6.6 -> work/upstream/device-modules`
  - `mediatek_modules -> work/upstream/mediatek-modules`
  - `KernelSU-Next -> work/upstream/kernelsu-next`
- Kernel root `Makefile` adds `drivers-y += kernel_device_modules-6.6/` when
  `CONFIG_DEVICE_MODULES_ALLOW_BUILTIN=y`, and adds the six MediaTek
  connectivity directories to `drivers-y` when `CONFIG_WLAN_DRV_BUILD_IN=y`
  (lines 769-792). In the unmodified upstream tree `mediatek_modules/udc` and
  `met_drv_v3` are **not** added by that Makefile integration; the reviewed
  cloud remediation patch `kernel-6.6-0003-build-mtk-udc-lib.patch` adds
  `mediatek_modules/udc/` when `CONFIG_MTK_ECCI_DRIVER=y` (commit `6b35308`),
  and `mediatek-modules-0001-udc-lib-builtin.patch` makes its Kbuild use
  `obj-y` in-tree while keeping `obj-m` for `KBUILD_EXTMOD`;
  `mediatek-modules-0002-udc-zprefix-symbols.patch` adds `-DZ_PREFIX` to
  avoid zlib symbol collisions (e.g. `crc32` with nanohub `comms.c`);
  cloud run `52271593685` (`d4b776c`) compile/link/validation succeeded.
  Remediation patch `device-modules-0003-mt6785-touch-pinctrl.patch` adds the
  six stock touch pinctrl states under `pio` and links them on `i2c0`
  (commit `ab4aa0e`); cloud run `52278955055` (8-patch set) compile/link/
  validation succeeded with the states verified in built `mt6785.dtb`.
  Remediation patch `device-modules-0004-mt6785-stock-overlay-fixup-nodes.patch`
  (SHA-256 `bfb8d7d085aedb8f444084a92eca3c22042b36d935d64600022dd26fb94da1e0`,
  commit `435ea0c`) adds the 18 stock-overlay fixup labels/nodes and `i2c1`/
  `i2c8`/`i2c1_pins` to `mt6785.dtsi`; cloud run `52295852587` (9-patch set)
  compile/link/validation succeeded and all 49 stock overlay fixup labels
  resolve in the built `mt6785.dtb`.
  Remediation patch `kernel-6.6-0004-dtbo-stock-layout.patch`
  (SHA-256 `e847e2a51bca710e36555b26435aa3858441e9fc0c8f2490f8f9ab967b4dbdbc`)
  packs `dtbo.img` with the stock compact layout (`entries_offset=32`,
  first DT offset 64, page size 2048) and zero-padding to the 8 MiB DTBO
  partition; verified in runs 14/15/16.
  Remediation patch `device-modules-0005-mt6785-scp-dvfs-supplies.patch`
  (SHA-256 `70e14ae7bd43e9fd75514f960d76e255bed6836a486a6b8022573ea17882ad95`)
  adds `mt6359p_vcore_sshub_reg`/`mt6359p_vsram_others_sshub_ldo` and wires
  `pmic`, `dvfsrc-vscp-supply`, `sshub-vcore-supply` and
  `sshub-vsram-supply` on `scp_dvfs`; built run 15/16 `mt6785.dtb` is
  153,136 B (657 nodes, 3,770 properties, 445 symbols,
  SHA-256 `96865c0d168407edaa05438aa5500d8cecd4131c0354f8ac479d7a1a82e3fc00`).
  Remediation patch `kernel-6.6-0005-enable-mtk-tee-logs.patch`
  (SHA-256 `95103d016bbe1d353d028643054d397e3b9ec830f2f8b1d15efde3c41a05d00c`)
  enables `CONFIG_MTK_GZ_LOG=y` and `CONFIG_MICROTRUST_TZ_LOG=y` in
  `rosemary_66_defconfig`; built run 16 `.config` contains both options and
  `System.map` contains `trusty_gz_log_probe`/`get_gz_log_buffer` plus the
  existing Microtrust TEE log path. Latest full cloud verification is run 16
  (`https://github.com/nadjmbo-pixel/Kernel6.6/actions/runs/52498979003`,
  commit `ceee944`): 12 remediation patches applied, `build-status.txt=0`,
  `validation-status.txt=0`, 12 compatibility warnings, and 0 `.ko` files.
  Verifier-only follow-up `4cc1c41` adds the `trusty_gz_log_probe` `System.map`
  check and passes local `--self-test` 25/25 fixtures against run 16 artifacts. `met_drv_v3` remains unintegrated.
- Kernel `drivers/Kconfig` sources `drivers/kernelsu/Kconfig` and
  `drivers/Makefile` adds `obj-$(CONFIG_KSU) += kernelsu/`.
- `rosemary_66_defconfig` enables `CONFIG_KSU=y`, `CONFIG_LTO_CLANG_THIN=y`,
  `CONFIG_CFI_CLANG=y`, `CONFIG_MODVERSIONS=y`, `CONFIG_MODULE_SIG=y`,
  `CONFIG_MODULE_SIG_PROTECT=y`, `CONFIG_DEBUG_INFO_BTF=y`,
  `CONFIG_SHADOW_CALL_STACK=y`, and zero `=m` options.

## ROM input hashes (private, not committed)

- Google Drive small images (SHA-256 recorded in `work/rom/SHA256SUMS.drive`):
  `dtbo.img` `557087d0a6aa056cbc2e0283a06764dea71764298c5d763633b620efc5515c6e`,
  `vbmeta.img` `99839d26f03839a8dbcb69e90f9dc65960b419d4bba7b9fdfcbd2ce1b106c5b8`,
  `vbmeta_system.img` `20eec1688ff42a1c9c87167c4a5ba01189597e7473f173dd51866875367cd8ca`,
  `vbmeta_vendor.img` `c274dc5aef898bf4f19ec50e01e7b08858d69543f5e2b922a7ef63e37ad6efd1`.
- Pixeldrain recovery ZIP: size `5,132,364,724` bytes, SHA-256
  `204d47aa50ef03c17e867476c07cc0511ef138f3cb3f2c060fb7690ee4ffa1a2`.
- Extracted `boot.img`: SHA-256
  `db3bae0657adb85edabf517e77ed586b3839d889ee45997260ab9bc9d288c65f`.
- `super.raw` (from chunked `super.raw.gz.000-.003`): size `9,126,805,504`,
  SHA-256 `5996d4e3174271c60bc1b6004e32888ae34368325582314053994f6ec3bb4781`.


## Additional read-only remediation references (pinned 2026-12-28, audited 2026-12-29)

These seven repositories are **read-only comparison references**. They are
checkouts under `work/upstream/references/`, are not git submodules, are
never merged wholesale, and are never pushed to. Exact immutable commits and
license/SPDX details below were verified from each local checkout on
2026-12-29. **No source code was copied or adapted from any of these seven
references into the project patches**: the reviewed patches in
`scripts/patches/` were authored against the pinned 6.6 build source and the
owner's stock ROM evidence; the references were used only to confirm
behavior, API evolution, license terms and limitations.

| Name | URL / ref | Exact commit | Commit dates | License / SPDX audit | Relevant paths inspected | Local checkout & use | Compatibility / adaptation decision |
|---|---|---|---|---|---|---|---|
| rosemary legacy kernel | https://github.com/ramabondanp/kernel_xiaomi_rosemary branch `R` | `73e4193336fa468af3e3952fb933fb2bbd1e5943` | author 2022-05-12T11:18:58+00:00; committer 2022-05-12T11:55:06+00:00 | Top-level `COPYING` is the old kernel GPL v2 notice; source headers carry "GNU General Public License version 2" text (no SPDX in `drivers/misc/mediatek/trusted_mem/entry.c` or `memory-ssmr/memory_ssmr.c`) | `arch/arm64/boot/dts/mediatek/mt6785.dts`, `rosemary.dts`; `drivers/misc/mediatek/trusted_mem/`; `drivers/misc/mediatek/memory-ssmr/`; `drivers/misc/mi-memory/{Kconfig,Makefile,mi_opensource.c}`; `arch/arm64/configs/rosemary_defconfig`; no `drivers/staging/android/mtk_ion/` directory at this commit | `work/upstream/references/kernel_xiaomi_rosemary` | **Comparison only.** GPL-2.0 kernel source; used to confirm stock 4.19 SSMR DTS layout (`alloc-range` singular) and that the old `mi-memory` reference is only a tiny open-source stub, not the ROM `mi_memory.ko` implementation |
| Realme MT6785 kernel | https://github.com/realme-mt6785-devs/android_kernel_realme_mt6785 branch `lineage-24.0` | `f957aea259276cf05288ffa13dc3167dd5f2183d` | author 2026-11-19T11:48:14+00:00; committer 2026-12-02T20:55:24+05:30 | `COPYING`: GPL-2.0 WITH Linux-syscall-note; inspected files use `SPDX-License-Identifier: GPL-2.0` (e.g. `trusted_mem/proc.c`, `ssmr/memory_ssmr.c`, `scsi/ufs/ufs-mediatek.c`) | `drivers/misc/mediatek/trusted_mem/` (SSMR present; no `ssheap/ssheap_lib.c`); `drivers/staging/android/mtk_ion/`; `drivers/scsi/ufs/ufs-mediatek.c`; `arch/arm64/configs/vendor/RM6785.config`; no `drivers/dma-buf/heaps/` | `work/upstream/references/android_kernel_realme_mt6785` | **Comparison only.** GPL-2.0 MT6785 sibling; hardware/vendor variant differs from rosemary; confirmed stock-like `SECURE_MEM_SUPPORT`/`WFD_SMEM_SUPPORT` config and absence of a 6.6 `ssheap` implementation |
| MediaTek secure heap example | https://github.com/MotorolaMobilityLLC/kernel-mtk commit ref | `4cbe43fe20dc19b9c5218553468efb3b868567c5` | author/committer 2026-09-18T11:35:38+08:00 | `COPYING`: GPL-2.0 WITH Linux-syscall-note (Android common kernel README); inspected files carry `SPDX-License-Identifier: GPL-2.0` | `drivers/dma-buf/heaps/{mtk_sec_heap.c,mtk_heap_debug.c,cma_heap.c,system_heap.c,page_pool.c}`; `drivers/misc/mediatek/trusted_mem/` (`proc.c`, `entry.c`, `ssheap/ssheap_lib.c`) | `work/upstream/references/kernel_mtk_motorola` (actual path; previously misnamed `kernel-mtk` in this file) | **Comparison only.** Different platform/TEE protocol; used to understand `mtk_sec_heap`/SSHEAP API evolution. Not a drop-in port and not adapted |
| Current MT6785 Linux 6.6 base | https://github.com/Firmank123/kernel_xiaomi_mt6785-6.6 commit ref | `2e2a4183fe1a63d1fd0f714d0f830cb951de5010` | author/committer 2026-12-27T22:11:39+07:00 | `COPYING`: GPL-2.0 WITH Linux-syscall-note; `LICENSES/` present (`deprecated`, `dual`, `exceptions`, `preferred`) | Symlink to `../kernel-6.6` (82,274 files); `drivers/of/of_reserved_mem.c`, `drivers/dma-buf/heaps/`, `drivers/misc/mediatek/trusted_mem/`, `arch/arm64/boot/dts/mediatek/` | `work/upstream/references/kernel_xiaomi_mt6785-6.6` (symlink `../kernel-6.6`) | Same snapshot as the pinned project build source; kept as a reference view only, not a second active build checkout |
| Xiaomi MI memory/UFS example | https://github.com/projects-nexus/nexus_kernel_xiaomi_sm8250 commit ref | `d26c193dcd97812a9a565ac40fe5092cc9a18fbf` | author/committer 2023-07-22T07:31:35+00:00 | `COPYING`: GPL-2.0 WITH Linux-syscall-note; inspected files carry GPL-2.0 SPDX and `mv.c`/memory-state file preserve Google GPL notices | `drivers/misc/mi-memory/{mem_interface.c,mi_dram_info.c,mi_memory_sysfs.c,mi_ufs_info.c,mv.c,mv.h}` and Makefile/Kconfig | `work/upstream/references/nexus_kernel_xiaomi_sm8250` | **Comparison only, NOT adapted or copied.** Qualcomm SM8250 code; used only to understand possible diagnostic/interface intent. No fake exports or stubs were created for the five missing symbols |
| rosemary device tree/config | https://github.com/xiaomi-mt6785-dev/android_device_xiaomi_rosemary branch `lineage-24.0` | `ebc22a8b6b6035477b928db23b1d42542781317f` | author 2022-10-31T18:07:07+01:00; committer 2026-11-21T04:16:44+01:00 | Source headers carry `SPDX-License-Identifier: Apache-2.0`; no top-level `LICENSE` file in this checkout | `BoardConfig.mk` (boot v2, `BOARD_BOOTIMAGE_PARTITION_SIZE := 67108864`, `BOARD_DTBOIMG_PARTITION_SIZE := 8388608`, `BOARD_KERNEL_PAGESIZE := 2048`, `BOARD_KERNEL_SEPARATED_DTBO := true`), `AndroidProducts.mk`, `configs/` (audio, NFC, seccomp, keylayout) | `work/upstream/references/android_device_xiaomi_rosemary` | **Comparison only.** Lineage device configuration is not proof of the owner's HyperOS hardware/firmware contract |
| rosemary proprietary vendor metadata | https://github.com/xiaomi-mt6785-dev/proprietary_vendor_xiaomi_rosemary branch `lineage-24.0` | `c9ac48f57ae7992c5d9f2ca6cc114557d7c54dac` | author 2026-11-10T22:37:07+01:00; committer 2026-11-26T20:03:41+01:00 | **No license file and no SPDX grant found** in the pinned checkout; proprietary blobs are not redistributable | `Android.bp`, `Android.mk`, `BoardConfigVendor.mk`, `rosemary-vendor.mk` (metadata/manifests only) | `work/upstream/references/proprietary_vendor_xiaomi_rosemary` | **Reference metadata only.** No proprietary blob was copied, committed or redistributed; not used as code source |

## Latest remediation patch checksums (cloud-applied daemon source of truth)

The cloud runner logs all applied patch SHA-256 values in
`latest/remediation-patches.sha256`; the 12 reviewed patches are those under
`scripts/patches/` listed in `scripts/apply-remediation-patches.sh`. The
latest full successful run is
`https://github.com/nadjmbo-pixel/Kernel6.6/actions/runs/52498979003`
(`ceee944`) with `build-status.txt=0`, `validation-status.txt=0`, 12
compatibility warnings and 0 `.ko` files. Verifier-only follow-up `4cc1c41`
passes the 25-fixture `--self-test` against run 16 artifacts.

**Important:** Commit SHAs identify source snapshots only. If any future
change copies or adapts code from a reference, re-check the license file and
SPDX headers at that pinned commit, record the obligation, and preserve
copyright notices. Do not copy from the proprietary vendor repository. If
license compatibility is unclear, use the repository only for behavioral
comparison and reimplement from documented interfaces.
