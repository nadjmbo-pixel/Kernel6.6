# OpenCode execution brief — HyperOS 4 / Android 17 compatibility for NBKERNEL 6.6

**Repository:** https://github.com/nadjmbo-pixel/Kernel6.6  
**Target:** Xiaomi Redmi Note 10S, `rosemary`, model `M2101K7BNY`, MediaTek MT6785 / Helio G95  
**Kernel target:** Linux 6.6.144 (retain 6.6; do not revert to 4.19)  
**Owner-reported system:** HyperOS 4, Android 17 / SDK 37, build `OS4.0.8.0.XBNMIXM`, fingerprint `Xiaomi/rosemary/rosemary:17/CP2A.260605.016/OS4.0.8.0.XBNMIXM:user/release-keys`  
**Critical ROM fact:** this is a HYBRID stack, not a uniform Android 17 vendor image:
- `system`, `system_ext`, `mi_ext`: HyperOS 4 / Android 17 / SDK 37.
- `vendor`, `odm`, `vendor_dlkm`, `odm_dlkm`: MIUI 14 / Android 12 / SDK 31, build `V14.0.17.0.TFFMIXM`, VNDK 31.
- `vbmeta_system` reports another Android 13-era build string. Treat each partition's metadata independently; do not infer the whole ROM release from one fingerprint.
- Supplied `boot.img` was identified as boot header v2, 2048-byte page size, custom Linux 4.19.325 Hyperkernel with a PitchBlack/TWRP ramdisk. It is NOT verified as an untouched stock Android boot image.
- Device-side observations previously supplied: Android 17 / SDK 37; HyperOS build `OS4.0.8.0.XBNMIXM`; active slot was reported as `_a`. Re-verify from actual files before any build or device-test decision.

## Mission

Work directly in this repository and make evidence-backed engineering progress so Linux 6.6.144 can boot and operate this exact hybrid HyperOS 4 ROM on rosemary. Do not stop at a generic report: inspect the source, identify root causes, implement safe source/config/DTS fixes where justified, build on GitHub-hosted CI, run static validation, document remaining blockers, and iterate. Preserve Linux 6.6. Do not merely rename `android15` to `android17`; kernel release text is not a compatibility port.

The target is compatibility with BOTH sides of the hybrid:
1. Android 17 framework/system userspace and its kernel expectations.
2. Android 12 / MIUI 14 vendor, ODM, proprietary HALs, init scripts, and legacy driver interfaces.

A successful compilation is not proof of bootability. A successful Recovery boot is not proof that Android userspace boots. Do not label the result bootable until tested on this exact device and ROM with evidence.

## Mandatory first actions

1. Read `AGENTS.md`, `OPENCODE_PROMPT.md`, `README.md`, `PROJECT_SPEC.md`, `UPSTREAMS.md`, `BUILD_GUIDE.md`, `ROM_ANALYSIS.md`, `DEVICE_TREE.md`, `VENDOR_MODULES.md`, `KERNELSU.md`, `COMPATIBILITY.md`, `TESTING.md`, `FLASHING.md`, `TODO.md`, and every existing file under `reports/` and `work/` that is relevant. Reconcile contradictions rather than overwriting evidence.
2. Inspect the current branch, working tree, latest commits, GitHub Actions results, `ci-results/latest/`, validation script, and current build artifacts. Avoid repeating already-completed work.
3. Check access to the owner-provided Drive folder from `ROM_ANALYSIS.md`. If inaccessible, report the exact missing input and request Viewer access; do not request passwords, cookies, or tokens.
4. Inventory ROM files before extracting large archives. Hash all inputs. Never commit proprietary ROM images or blobs.
5. Re-clone or verify every upstream at explicit refs and pin resolved SHAs in `work/manifest.lock.md`. Keep upstream trees separate and never push to upstream repositories.

## Important technical interpretation

- The text `android15-8` in the current kernel banner is consistent with an Android Common Kernel 6.6 branch naming convention; it is not proof that the device runs Android 15, nor proof by itself that this kernel cannot support this ROM. Inspect the actual source provenance, ACK/GKI patches, Kconfig, KMI symbol lists, build scripts, and device integration. Do not use a `gki_defconfig` unless the exact device boot architecture requires it.
- Android 5.10+ ACK kernels are in the GKI family, but GKI requires a deliberate generic/vendor split and compatible vendor modules/KMI. Do not infer that a device is GKI-capable just because it has a `vendor_boot` partition. The supplied rosemary boot evidence says boot header v2; verify the actual boot flow and all partitions from the ROM.
- Do not assume 4.19 vendor modules can load into 6.6. The ROM's 11 observed `.ko` files have 4.19.191 vermagic/modversions; each must be rebuilt/ported for 6.6 from legal source or replaced with a proven built-in driver/interface. Do not silently ignore failed insmod commands.
- Keep system/vendor release mismatch explicit in all compatibility analysis. Check VNDK/HAL contracts, vendor init rc files, ueventd permissions, service dependencies, device nodes, ioctl/sysfs interfaces, and SELinux policy.
- Treat all TEE, SCP, display, thermal, USB, and Recovery log messages as observations only. They are not proven causes of Android boot failure unless correlated with boot-stage logs, ramoops/pstore, init logs, or repeatable tests.

## Known, evidence-backed blockers to resolve

### A. Legacy ION and DMA-BUF heaps — highest priority
Existing `reports/COMPATIBILITY_REPORT.md` documents that the 6.6 tree has no legacy ION char-driver implementation, while vendor gralloc/codec libraries import `libion.so` / `libion_mtk.so` APIs and expect ION or named DMA heaps. The system `libdmabufheap.so` ION helpers were identified as stubs. Missing heap names include:
- `mtk_2d_fr_region` and `mtk_2d_fr_region-aligned`
- `mtk_prot_page-uncached`
- `mtk_wfd_page-uncached`

Investigate exact allocations, heap flags, secure/protected semantics, carveouts, SSMR, CMA/reserved-memory, IOMMU and cache attributes. Do NOT create dummy heap names or map secure heaps to ordinary system memory. Determine whether:
1. a correct 6.6-compatible MediaTek ION port is available from a traceable, licensed source and can be ported safely; or
2. the exact vendor userspace supports DMA-BUF heap fallback with equivalent semantics and all required heap nodes can be registered safely; or
3. the dependency is a hard blocker for this ROM.
Write tests/static checks for allocation names, ioctl behavior, heap availability and reserved-memory bounds. Never weaken secure memory protections just to make gralloc start.

### B. Device tree / DTBO
Compare stock DTB/DTBO against the 6.6 source and built artifacts node-by-node. Existing report identifies:
- Stock root compatible `mediatek,MT6785` vs new `mediatek,mt6785` (case difference).
- Stock overlay has 74 fragments and 49 fixup labels; new overlay has 14 fragments and 11 labels.
- 18 stock fixup labels are missing from the new base; 13 stock overlay compatibles are absent from both new overlay and base.
- Panel/touch/fingerprint/NFC/USB/sub-PMIC/camera/audio/charging nodes differ.
Do not blindly copy the stock DTB into a new kernel. Reconcile DTS/DTSI bindings with actual 6.6 drivers and exact board hardware. Verify overlay target symbols, fixups, phandles, reserved memory, clocks, regulators, pinctrl, power domains, IOMMU, UFS, display, touch, camera, audio, NFC, USB, thermal and charger. Establish the actual panel/touch/fingerprint/NFC variants from ROM evidence or ask owner only if unavailable. Update the static verifier to fail on critical unresolved mismatches.

### C. Vendor modules and kernel interfaces
Audit every ROM module's vermagic, CRCs, dependencies, signer, symbols, load order and init caller. Resolve/document `mi_memory.ko`, `met.ko`, `udc_lib.ko`, missing `gf_spi.ko`, and connectivity/FPSGO/ECCCI parity. A 6.6 built-in driver is acceptable only after matching the vendor HAL's device-node, ioctl, sysfs, netlink and service expectations. Verify UFS feature/HPB/TW parity because storage is boot-critical. Build external modules only against the exact final 6.6 config and Module.symvers; test modpost and loadability statically. Never reuse 4.19 binaries.

### D. Boot image and ramdisk
The current reference is custom TWRP + 4.19.325, boot header v2, page size 2048. Verify the real partition sizes, boot header, kernel/ramdisk/DT table offsets, cmdline, OS version, vendor ramdisk, fstab, first-stage init, module paths, DTB placement and AVB descriptors. The current 6.6 Image.gz is larger than the old kernel section; arithmetic headroom alone does not prove bootloader acceptance. Reproduce the exact stock-compatible boot v2 layout and inspect it byte-for-byte. Determine whether `vendor_boot` is actually used in this device's boot path; partition existence alone is not evidence. Do not invent `init_boot` or GKI image structure.
Do not create AnyKernel3 or flash ZIP until this layout and installation behavior are proven. If AnyKernel3 is later used, inspect and disable any default dtbo flashing unless explicitly justified and approved.

### E. Android 17 system + Android 12 vendor integration
Inspect system and vendor expectations separately. Verify:
- kernel config and Android required options;
- binder/binderfs, ashmem/memfd, namespaces, cgroups, PSI, seccomp, BPF, SELinux, fscrypt, F2FS, dm-verity/AVB, UFS, USB gadget and power/thermal;
- VINTF manifests, VNDK, vendor services and HAL versions;
- gralloc/mapper/allocator, HWC/DRM, codec2, camera, audio, sensors, Wi-Fi/BT/GPS/FM, NFC, fingerprint and touch;
- device nodes, sysfs paths, permissions, init triggers and SELinux denials.
Separate boot-critical blockers from post-boot hardware feature gaps. Never state that TEE failure alone prevents boot without logs showing that dependency.

## Implementation rules

- Make changes in this repository via small scripts/patches/commits; never edit the upstream checkout directly. Keep patches reproducible and explain their upstream origin.
- Fix one subsystem at a time. For every change: state the evidence, expected effect, risk, test, and rollback.
- Do not disable CFI, SELinux, AVB, module verification, secure memory, or security features as a shortcut.
- Preserve the current successful compile workflow, exact toolchain records, logs, artifact hashes and source manifest. Build only on GitHub-hosted Actions or another explicitly approved cloud runner; never compile on the phone or the owner's 2-GB PC.
- Run clean baseline build first if the current build is not reproducible. Then integrate fixes in isolated stages and run full static validation after each.
- Update `scripts/verify-artifacts.py` with meaningful checks for DTB/DTBO, heap registration, module ABI, boot-image structure and artifact integrity. A static test must not claim runtime success.
- Keep KernelSU-Next separate from compatibility work. First establish a clean, reproducible, unrooted baseline; then integrate KSU in its own commit and rebuild.
- Update `TODO.md`, `reports/COMPATIBILITY_REPORT.md`, `reports/MODULE_ABI_REPORT.md`, `reports/ROM_INVENTORY.md`, `reports/BUILD_REPORT.md`, and `work/manifest.lock.md` with evidence and exact commit/run links.

## Required execution order

1. Verify ROM inventory, source pins, branch and latest CI outputs.
2. Reproduce current clean baseline build and validator.
3. Resolve ION/DMA heap semantics or prove a safe equivalent; if impossible, document a hard blocker rather than faking support.
4. Reconcile DTB/DTBO and board-specific device tree for the exact hardware.
5. Resolve required vendor module replacements/ports and module ABI.
6. Verify Android 17 system + Android 12 vendor kernel/userspace contracts.
7. Verify boot v2 image packing and ramdisk compatibility.
8. Run cloud builds and all static checks; compare artifacts and hashes.
9. Produce a final GO/BLOCKED decision with remaining unknowns and the minimum safe real-device test plan.

## Safety — absolute
- Never flash, reboot, use fastboot, run recovery commands, use adb to write, or write any partition.
- Never replace boot/vendor_boot/dtbo/vbmeta or disable AVB.
- Never touch preloader, lk, tee, scp, spmfw, gz, md1img or other firmware partitions.
- Never create or publish a claimed flash-ready ZIP/Release while compatibility is BLOCKED.
- Do not perform a device-side test without a separate explicit owner approval and a verified restore route.
- Keep stock images and proprietary files untouched and private. Do not expose proprietary blobs in public artifacts/logs.
- Do not fabricate boot logs, device test results, image metadata, successful functionality, or source availability.

## Deliverables

- `reports/HYPEROS4_ANDROID17_BRINGUP.md`: subsystem-by-subsystem compatibility matrix, evidence and blockers.
- `reports/ION_DMA_HEAP_PORTING.md`: exact legacy ION/DMA heap requirements, chosen strategy and tests.
- `reports/DTB_DTBO_RECONCILIATION.md`: stock-vs-6.6 node/fixup/compatible mapping.
- `reports/BOOT_V2_LAYOUT.md`: verified boot image layout and repack validation.
- Updated `reports/COMPATIBILITY_REPORT.md`, `reports/MODULE_ABI_REPORT.md`, `reports/BUILD_REPORT.md`, `TODO.md`, `work/manifest.lock.md`.
- Cloud CI build artifacts and SHA-256 manifests. Clearly label them compile/static-only until actual device testing is approved and completed.

## Completion criteria

Do not call the project complete merely because Image.gz builds. Completion requires:
1. Exact source/ROM provenance pinned.
2. Required device tree, heaps, drivers, vendor interfaces and module ABI accounted for.
3. Correct boot image/ramdisk/DTB layout independently validated.
4. Android 17 system and Android 12 vendor compatibility evidence.
5. A clean reproducible cloud build with passing static checks.
6. A separately approved and documented device boot test on this exact ROM, followed by functional checks for display/touch, storage, graphics, audio, camera, connectivity, charging/thermal, sensors, fingerprint/NFC as applicable.
7. A tested stock restoration path before any test flash.

If a required proprietary source or interface cannot be obtained, mark it BLOCKED with precise evidence and explain the minimum missing input. Do not hide the blocker or silently substitute a different device's code.

## Technical references
- Android kernel / ACK / GKI concepts: https://source.android.com/docs/core/architecture/kernel
- Generic boot partition and init_boot: https://source.android.com/docs/core/architecture/partitions/generic-boot
- Vendor boot partitions: https://source.android.com/docs/core/architecture/partitions/vendor-boot-partitions
- Android vendor and GKI module model: https://source.android.com/docs/core/architecture/kernel/modules
- Vendor/ODM DLKM partitions: https://source.android.com/docs/core/architecture/partitions/vendor-odm-dlkm-partition

**Start now. Execute the investigation and implementation sequence in this brief. Do not ask the owner to approve routine read-only inspection or cloud CI builds. Stop only for inaccessible required inputs, unavailable/licensing-blocked source, or any action that would touch the device or its partitions.**
