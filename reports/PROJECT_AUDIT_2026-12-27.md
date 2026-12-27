# NBKERNEL — Project audit and remaining work
**Audit date:** 2026-12-27 (UTC)  
**Repository:** https://github.com/nadjmbo-pixel/Kernel6.6  
**Target:** Xiaomi Redmi Note 10S (`rosemary`, `M2101K7BNY`, MT6785)  
**Target kernel:** Linux 6.6  
**Target ROM reported by owner:** HyperOS 4 / Android 17, `OS4.0.8.0.XBNMIXM`

> **Current decision: NOT READY TO FLASH.** This audit does not authorize creating or installing a flashable ZIP. A successful compile would still not prove boot compatibility.

## 1. Executive summary

The repository has progressed beyond an empty kernel scaffold: it contains project instructions, pinned upstream-source metadata, a ROM inventory, a module/ABI investigation, a compatibility assessment, and a GitHub Actions cloud-build workflow. Device and ROM analysis has identified significant integration risks.

The critical outstanding item is a verified Linux 6.6 cloud build and static inspection of its exact outputs. More importantly, the compatibility report remains **BLOCKED / NO-GO for packaging and flashing** because the supplied boot image is a custom TWRP/hyperkernel image, the boot/DTB/DTBO repack path is unverified, the vendor stack is Android 12 while system is Android 17, and multiple vendor module interfaces are unresolved.

No flashable NBKERNEL ZIP has been produced. That is intentional and correct at this stage.

## 2. What is already in place

### Repository and engineering process
- Private GitHub repository and project identity/documentation are present.
- `AGENTS.md` and `OPENCODE_PROMPT.md` define investigation-first development, cloud-only compilation, pinned upstreams, evidence-based reporting, and strict no-flash rules.
- Build, compatibility, device-tree, module, KernelSU, testing, and flashing guidance documents exist.
- `work/manifest.lock.md` records upstream repositories, branches, resolved commits, and provenance/licensing notes.

### Source integration groundwork
The manifest records these pinned source commits:
- Kernel 6.6: `Firmank123/kernel_xiaomi_mt6785-6.6` — `2e2a4183fe1a63d1fd0f714d0f830cb951de5010` (reported Linux 6.6.144).
- Device modules: `Firmank123/kernel_xiaomi_mt6785-modules` — `b1222bae3e1bbeefbc46035b5a61a25a72df107c`.
- MediaTek modules: `Firmank123/kernel_xiaomi_mt6785-mediatek_modules` — `e64dd8de32b0e260d8acfb659130d376c4bc5a06`.
- Rosemary device reference: `xiaomi-mt6785-dev/android_device_xiaomi_rosemary` — `ebc22a8b6b6035477b928db23b1d42542781317f`.
- Rosemary vendor reference: `xiaomi-mt6785-dev/proprietary_vendor_xiaomi_rosemary` — `c9ac48f57ae7992c5d9f2ca6cc114557d7c54dac`.
- KernelSU-Next: `ShinkaiProject/KernelSU-Next` — `f39efe52b39d7c89e5b2cb475507cb502bde9be0`.
- AnyKernel3 reference: `osm0sis/AnyKernel3` — `41f04bdb4ee30a44e429c2c1131d5e8bb32b15f1`.

The current workflow stages external device/MTK/KernelSU trees as symlinks and invokes the kernel build script with `rosemary_66_defconfig`. KernelSU-Next wiring and `CONFIG_KSU=y` are documented in the build report. These are integration claims recorded by the repository; the current run's successful compilation has not yet been established.

### ROM and ABI investigation documented
The reports record:
- HyperOS 4 Android 17 system partitions layered over MIUI 14 Android 12 vendor/ODM/dlkm partitions.
- Supplied `boot.img` is a custom 4.19.325 hyperkernel image with a TWRP recovery ramdisk, not a verified untouched stock boot image.
- Boot header v2, 2048-byte page size, a DT table in the boot header, and a separate DTBO table are described in the ROM inventory.
- Eleven vendor `.ko` files are inventoried with 4.19.191 vermagic and modversion CRCs.
- Missing or unresolved vendor functionality includes `mi_memory.ko`, `met.ko`, `udc_lib.ko` parity, and the `gf_spi.ko` reference in `modules.load` despite its absence from the inspected module directory.
- Compatibility report explicitly distinguishes compile success from bootability and HyperOS verification.

See:
- [ROM inventory](../main/reports/ROM_INVENTORY.md)
- [Module ABI report](../main/reports/MODULE_ABI_REPORT.md)
- [Compatibility report](../main/reports/COMPATIBILITY_REPORT.md)
- [Build report](../main/reports/BUILD_REPORT.md)

## 3. Current cloud build status

Latest known workflow run at audit time:

| Run | Commit | State | Finding |
|---|---|---|---|
| [Run #1](https://github.com/nadjmbo-pixel/Kernel6.6/actions/runs/52155220052) | `4cf9214...` | Failed | Defconfig could not find `drivers/kernelsu/Kconfig`. |
| [Run #2](https://github.com/nadjmbo-pixel/Kernel6.6/actions/runs/52157549692) | `1ecc41b...` | Failed | Compile step failed; prior inspection observed exit 143 during a late build/BTF-related stage. This indicates termination, not a proven source-level compiler defect. |
| [Run #3](https://github.com/nadjmbo-pixel/Kernel6.6/actions/runs/52163436220) | `4850ae9...` | In progress | Dependencies and upstream cloning completed; kernel configure/compile step was still running. Artifact upload and publishing had not started. |

At the audit snapshot, Run #3 had no published artifacts. The repository-wide artifact listing showed one old, small artifact belonging to Run #1; it is not evidence of a usable kernel image. Do not treat it as a kernel release.

The current workflow runs on GitHub-hosted `ubuntu-24.04`. Compilation must remain in cloud CI; do not build on the phone or the owner's low-memory local PC.

## 4. What remains — priority order

### P0 — Finish and inspect the active build
- [ ] Allow Run #3 to finish; do not cancel it merely to refresh the report.
- [ ] Retrieve `build-status.txt`, complete `build.log`, `toolchain.txt`, source manifest, and artifact archive.
- [ ] Confirm the actual exit code and exact compiler/linker versions.
- [ ] If successful, verify non-empty `Image.gz`, `Image` (if emitted), DTB, DTBO image, config, symbol map, and hashes.
- [ ] Inspect DTB/DTBO magic, table layout, compatible strings, model strings, and output sizes.
- [ ] If failed, isolate the first real error from the full log; do not infer the cause from exit code 143 alone.
- [ ] Update `reports/BUILD_REPORT.md` with evidence from this run, not an assumed result.

### P1 — Resolve boot and device-tree compatibility
- [ ] Obtain/verify an untouched stock boot image and a documented stock restoration route for the exact device/slot.
- [ ] Validate the boot v2 image packing path against the actual DT table and appended-FDT arrangement.
- [ ] Compare the Linux 6.6 base DTB and rosemary overlay against the ROM's base DTB/DTBO; inspect required nodes and bindings.
- [ ] Confirm partition sizes, boot/vendor_boot/init_boot/dtbo arrangement, AVB state, and bootloader/recovery facts from the exact live ROM/device evidence.
- [ ] Do not repack or publish a boot image until the format is proven.

### P1 — Resolve vendor kernel interfaces
- [ ] Determine whether the ROM init scripts can operate with the 6.6 built-in driver equivalents.
- [ ] Resolve `mi_memory`, `met`, UDC, fingerprint and any other required vendor interfaces.
- [ ] Verify Wi-Fi, Bluetooth, GPS, FM, modem/ECCCI, camera, display, touch, charging, thermal, storage and GPU integration at source/config level.
- [ ] Do not attempt to load 4.19.191 modules into 6.6 without a deliberate, source-backed port and matching ABI validation.
- [ ] Reconcile the proprietary vendor source/licensing limitations; do not redistribute proprietary blobs.

### P2 — Reproducibility and test preparation
- [ ] Repeat a clean cloud build after any source fix and preserve all logs/hashes.
- [ ] Add automated static checks for required outputs and DTB/DTBO structure.
- [ ] Document a recovery plan using verified stock images.
- [ ] Only after static compatibility gates pass, prepare a separate, owner-approved device test plan. No device action is authorized by this report.

### P3 — Packaging (deferred)
- [ ] Only after P0–P2 gates pass, review AnyKernel3 installer assertions, partition targets, boot image repack behavior, and recovery compatibility.
- [ ] Build and inspect a test ZIP in CI.
- [ ] Verify archive contents, install script safety, target assertions, checksums, and recovery instructions.
- [ ] A ZIP must not be labelled "ready to flash" until exact-device boot testing and a verified restore path are documented.

## 5. Documentation inconsistencies to reconcile

- `TODO.md` marks some ROM/source audit tasks complete, while `BUILD_REPORT.md` still contains older wording that no cloud result is published and `TODO.md` says the build result is pending. Reconcile these statuses only after checking the latest run and its `ci-results` output.
- `TODO.md` mentions a "ci-results" visibility limitation from an earlier local environment. The current workflow has a publish step, but Run #3 had not reached it at this audit snapshot.
- The current workflow triggers on every push to `main`. This audit was placed on a separate documentation branch to avoid starting another kernel build while Run #3 is active.
- The report claims that some source/ROM analysis was completed in a private workspace. Keep proprietary ROM binaries and unlicensed vendor blobs out of repository commits and CI artifacts.

## 6. Flashable ZIP decision

**No ZIP was created. No ZIP should be flashed now.**

Reasons:
1. Latest build was still running at the audit snapshot; there was no verified successful kernel artifact.
2. The supplied boot image is not a verified untouched stock boot image and contains a TWRP ramdisk.
3. Boot header / DTB / DTBO repacking has not been validated for the new kernel.
4. The Android 12 vendor stack and its 4.19 module ABI are not compatible by assumption with the Android 17 system and Linux 6.6 target.
5. Several required vendor interfaces remain unresolved.
6. There is no verified stock restore image/path in the documented workspace and no boot test.

A flashable ZIP is an installer wrapper, not a fix for these compatibility blockers. Producing one now would create a package that looks installable without proving that it can boot or be safely recovered.

## 7. Authoritative project links

- [Repository](https://github.com/nadjmbo-pixel/Kernel6.6)
- [Actions — all runs](https://github.com/nadjmbo-pixel/Kernel6.6/actions)
- [Run #3 — current build](https://github.com/nadjmbo-pixel/Kernel6.6/actions/runs/52163436220)
- [TODO task board](../main/TODO.md)
- [Flashing policy](../main/FLASHING.md)
- [Compatibility report](../main/reports/COMPATIBILITY_REPORT.md)

---
**Audit conclusion:** source/research groundwork exists; build verification is unfinished; boot compatibility is blocked; packaging and flashing are deferred.
