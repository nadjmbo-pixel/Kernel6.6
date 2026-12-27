# Linux 6.6 rosemary — Open Issues & Remediation Plan

**Project:** `nadjmbo-pixel/Kernel6.6`  
**Target:** Xiaomi Redmi Note 10S (`rosemary`, MT6785, model `M2101K7BNY`)  
**Current decision:** **BLOCKED / NO-GO for packaging, flashing, or device testing**  
**Purpose:** Give the implementation agent a concrete, evidence-driven remediation backlog. This document records known blockers; it does not claim they are fixed.

> Safety rule: A successful compile or static validation is not proof of bootability. Do not create, publish, recommend, or flash a boot ZIP while any hard blocker remains unresolved. Do not write to a device or partition. No device-side testing is authorized by this task.

## 1. Confirmed project state

- Linux 6.6.144 source tree and cloud build workflow are present.
- Cloud builds #4 (`52167426421`) and #5 (`52175465525`) completed successfully.
- Build #5 passed the workflow's artifact validation (`validation-status.txt=0`) and achieved a 99.91% ccache hit rate.
- The compile workflow uses `build.sh -c -k`; it is a compile/validation workflow, **not** a validated AnyKernel installer build.
- Build #6 (`52185515312`) was observed in progress during the latest status check. Re-check GitHub Actions before assuming its outcome.
- The compatibility report explicitly says **BLOCKED / NO-GO**. No successful boot test on the target device is documented.
- The supplied boot image is a custom TWRP ramdisk + 4.19.325 hyperkernel image, not a verified untouched stock recovery/boot image. A verified restore route has not been established.

## 2. Critical blockers

### P0 — Legacy ION / DMA-BUF heap compatibility

**Evidence**
- The stock ROM kernel config enables `CONFIG_ION=y` and `CONFIG_MTK_ION=y`.
- The Linux 6.6 build has DMA-BUF heaps enabled but no `CONFIG_ION` / `CONFIG_MTK_ION` implementation in the pinned source trees inspected so far.
- Vendor userspace includes `libion.so` / `libion_mtk.so` expectations and ueventd permissions for `/dev/ion`.
- Existing system heaps are not automatically ABI-compatible with the legacy MTK ION ioctl/interface.

**Required work**
1. Trace every ION consumer in the exact supplied ROM (gralloc, codecs, camera, media, graphics and vendor services).
2. Determine whether the ROM has a supported DMA-BUF heap migration/fallback path; prove it from binaries/configuration or source, not assumption.
3. If required, port a compatible MTK ION implementation to this exact 6.6 tree, or implement a justified compatibility layer with correct allocation, heap, security and ioctl semantics.
4. Verify secure heap behavior and memory ownership; do not silently map secure allocations to ordinary system heaps.
5. Add static checks and a clear pass/fail report for required device nodes, heap names and interfaces.

**Acceptance criteria**
- All required vendor allocation paths are mapped to a demonstrably compatible implementation.
- No missing required `/dev/ion` or DMA-heap interfaces remain.
- The report distinguishes proven compatibility from unresolved runtime-only assumptions.

### P0 — DTB / DTBO and board hardware mismatch

**Evidence**
- The new base DTB reports `compatible = "mediatek,mt6785"`, while the stock base uses `"mediatek,MT6785"`; investigate whether this affects bootloader/platform matching.
- The new base and overlay differ substantially from the stock structures and compatible strings.
- 18 stock overlay fixup labels are absent from the new base, including `touch`, `xiaomi_touch`, `dsi_te`, `main_pmic`, `mt6360_pmu`, `tcpc_pd` and others.
- 13 stock overlay compatible strings are absent from both the new overlay and new base, including FocalTech touch, MTK USB/Type-C, NFC, sub-PMIC and related nodes.
- Display panel properties differ. The new overlay names `dsi_panel_k7_38_0c_0a_fhdp_video`; the stock overlay names `nt35695_fhd_dsi_cmd_truly_rt5081_drv`. The actual panel variant is not conclusively established.
- The generated DTBO is a valid DTBO v0 table but is not padded to the reported 8 MiB partition size. Bootloader acceptance of this layout is unverified.

**Required work**
1. Compare stock DTB/DTBO and new DTB/DTBO node-by-node; produce a machine-readable diff and a human-readable mapping table.
2. Resolve every missing fixup label and determine whether each omitted compatible/node is required on this exact rosemary board.
3. Confirm the actual panel, touch controller, fingerprint sensor, PMIC, USB-C, NFC, camera and audio variants from supplied device evidence.
4. Restore or port required nodes/properties without blindly copying incompatible stock fragments.
5. Validate overlay targets, symbols, phandles, fixups, partition format, alignment and expected partition size.
6. Investigate the root compatible string case difference and document the bootloader/kernel impact with evidence.

**Acceptance criteria**
- Every required stock hardware function has an explicit, evidence-backed mapping to a new node/driver.
- No unresolved fixups, phandle errors or unexplained required-node omissions.
- DTBO image layout conforms to the target device's verified bootloader/partition expectations.

### P0 — Vendor kernel modules and userspace ABI

**Evidence**
- ROM vendor modules use vermagic `4.19.191-perf-g83a4fd2b1ed4 SMP preempt mod_unload modversions aarch64`; they cannot be assumed loadable by Linux 6.6.
- The 6.6 config currently builds zero modules as `=m`; enabled drivers are built in.
- The vendor init scripts attempt to load legacy modules including `wmt_drv`, `wlan_drv_gen4m`, `bt_drv_connac1x`, `gps_drv`, `fmradio_drv_mt6631`, `fpsgo`, `mi_memory` and `udc_lib`.
- Built-in connectivity/FPSGO/ECCCI paths exist, but userspace ABI and service parity are not verified.
- `mi_memory.ko` has no matching 6.6 implementation identified and references Xiaomi-specific UFS hooks.
- `met.ko` is not enabled/integrated. `udc_lib` parity is unproven. Fingerprint and touch HAL/device-node parity are also unverified.
- `gf_spi.ko` is listed in `modules.load` but absent from the supplied vendor module directory.

**Required work**
1. Build a complete module-to-driver-to-userspace dependency matrix from the supplied ROM.
2. For each module, choose and document one path: compatible built-in replacement, ported 6.6 driver, justified removal with proof of no consumer, or explicit unresolved blocker.
3. Trace required symbols, sysfs nodes, ioctl interfaces, device nodes, firmware loading and init triggers for Wi-Fi, Bluetooth, GPS, FM, FPSGO, modem/UDC, fingerprint and touch.
4. Investigate `mi_memory` and Xiaomi UFS hooks; do not stub out storage-critical behavior.
5. Check module signing, vermagic and MODVERSIONS policy. Do not try to force-load 4.19 modules into 6.6.
6. Update init/device configuration only when the replacement interface is implemented and verified.

**Acceptance criteria**
- No required vendor init action depends on an incompatible 4.19 module.
- Each required HAL/service interface has a verified implementation or remains explicitly blocking.
- UFS/storage and modem/connectivity paths are not replaced with unsafe stubs.

### P0 — Boot image format, partition sizing and restore path

**Evidence**
- Target boot reference uses boot header v2, 2048-byte pages and a DT table layout.
- New `Image.gz` is larger than the stock kernel section; calculated headroom alone does not prove the repacked image is valid.
- Existing build command uses `-k` and does not create a validated AnyKernel3 ZIP.
- Upstream AnyKernel3 behavior may flash `dtbo` automatically; this conflicts with the project's safety rules unless explicitly reviewed and disabled/controlled.
- No untouched stock boot/recovery image and verified restore procedure are currently established.

**Required work**
1. Identify exact active boot/recovery/boot partition layout and image header from verified device dumps.
2. Verify boot header v2 fields, page alignment, kernel/ramdisk/DT table offsets, image size and partition limits.
3. Decide whether DTB is appended to the kernel, stored in the boot DT table, or handled separately; avoid duplicate or conflicting DTB injection.
4. Review AnyKernel3 scripts line-by-line, especially all write/flash commands and DTBO behavior.
5. Keep installer generation disabled until all previous P0 items pass.
6. Document a tested, independent restore route and the exact required backup images before any future device test.

**Acceptance criteria**
- Repacked image layout is validated against the actual device bootloader format and partition sizes.
- Installer writes only explicitly approved partitions; no implicit DTBO write.
- A verified restore package and procedure exist before a device test is proposed.

## 3. Important compatibility risks (P1)

- **Hybrid ROM:** HyperOS 4 / Android 17 system (SDK 37) is paired with an older MIUI 14 / Android 12 vendor partition (VNDK 31). Do not assume Android 17 vendor HAL compatibility.
- **UFS:** New config lacks some stock UFS features and Xiaomi-specific hooks used by `mi_memory`. Treat storage as boot-critical.
- **Touch/fingerprint:** New driver selections differ from stock FTS/GTX8 configuration. Confirm actual controller and HAL ABI.
- **NFC:** New ST21NFC implementation differs from stock MTK NFC DT arrangement; confirm hardware and ioctl compatibility.
- **Display/power/charging/thermal/camera/audio:** successful DTS compilation does not prove runtime binding or correct regulator, clock, IOMMU, power-domain or HAL behavior.
- **Kernel config hardening:** LTO/CFI/SCS and module-signature settings need a compatibility review against the selected source and all in-kernel modules; do not weaken security settings merely to silence a failure.

## 4. Required engineering workflow

1. Read `AGENTS.md`, `OPENCODE_PROMPT.md`, this file, `reports/COMPATIBILITY_REPORT.md`, `reports/MODULE_ABI_REPORT.md`, `reports/BUILD_REPORT.md`, `reports/ROM_INVENTORY.md` and `work/manifest.lock.md`.
2. Verify the current Git branch, working tree, latest commits and latest Actions run. Do not rely on stale run numbers or this document alone.
3. Inspect the exact pinned upstream source revisions before changing code.
4. Work on a dedicated branch. Make small, reviewable commits grouped by blocker.
5. Fix one P0 blocker at a time. Update reports with source paths, symbols, commands, logs and evidence.
6. Add repeatable scripts/tests for every static invariant that can be checked in CI.
7. Run cloud builds and validations after relevant code changes. Do not claim success based only on a successful compile.
8. Re-run the compatibility analysis and maintain a blocker table with status: `OPEN`, `IN_PROGRESS`, `RESOLVED_STATIC`, or `NEEDS_DEVICE_TEST`.
9. Keep packaging and flashing disabled until every P0 item is resolved and a verified restore path exists.
10. At the end, provide a concise summary: changed files, commits, tests run, test results, remaining blockers and why each is or is not safe.

## 5. Explicit prohibitions

- Do not flash, reboot, fastboot, sideload, or write to any connected device.
- Do not create or publish a flashable ZIP while P0 blockers remain.
- Do not force-load 4.19 vendor modules into Linux 6.6.
- Do not stub storage, ION, secure heap, modem or hardware interfaces merely to make checks pass.
- Do not delete warnings or weaken validation to obtain a green CI result.
- Do not claim hardware compatibility without actual device evidence.
- Do not overwrite user data, supplied ROM images, source manifests or existing reports.

## 6. Definition of done

The project is **not** done when `Image.gz` compiles. It is ready for a carefully controlled device-test proposal only when:
- P0 ION/DMA compatibility is resolved with evidence;
- required DTB/DTBO nodes and partition format are validated;
- all required vendor module and userspace interfaces have replacements or proven non-use;
- boot image layout is verified;
- a safe restore path is documented and verified;
- CI checks pass and reports accurately reflect remaining runtime-only risks.

Even then, device testing must be a separate, explicitly approved phase. This document does not authorize flashing.
