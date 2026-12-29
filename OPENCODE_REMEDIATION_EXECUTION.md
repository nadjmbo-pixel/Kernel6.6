# NBKERNEL 6.6 — Immediate Upstream Integration & Full Remediation

**Target:** Xiaomi Redmi Note 10S / rosemary / M2101K7BNY / MediaTek MT6785  
**Target kernel:** Linux 6.6.144  
**Target ROM reported by owner:** HyperOS 4 / Android 17 system with Android 12 MIUI 14 vendor base, build OS4.0.8.0.XBNMIXM  
**Working branch:** `remediation/6.6-rosemary`  
**Baseline commit at authoring:** `447e97301e023db496797458c867e82f6e02f170`  
**Latest verified remediation build:** GitHub Actions run [52498979003](https://github.com/nadjmbo-pixel/Kernel6.6/actions/runs/52498979003) (run 16), source `ceee944`, build and static validation succeeded; compatibility remains **BLOCKED / NO-GO**. Verifier-only follow-up `4cc1c41` is locally self-tested 25/25 against run 16 artifacts (`ci-results` is force-pushed per run, so no run-17 artifacts were retained).

> **Execution directive:** Start work immediately. Do not return a plan-only response. Inspect, clone/pin the references, compare source, implement safe source-level fixes, run tests, update reports, and launch cloud builds when justified. Work in small commits on this branch. Never flash, reboot, write a partition, or claim bootability based on compilation.

## 0. Read project instructions first

Read in full before editing:
- `AGENTS.md`
- `OPENCODE_PROMPT.md`
- this file
- `TODO.md`
- `work/manifest.lock.md`
- all files under `reports/`
- `scripts/clone-upstreams.sh`, `scripts/apply-remediation-patches.sh`, `scripts/verify-artifacts.py`
- `.github/workflows/kernel-build.yml`

The project instructions and safety rules remain authoritative. This file adds urgent upstream investigation and implementation priorities; it does not weaken existing restrictions.

## 1. Upstream references to attach to this repository

These are **read-only reference sources**, not git submodules and not code to merge blindly. Clone them under `work/upstream/references/<repo-name>/` (or an equivalent clearly separated directory), checkout the exact commit below, record the checkout SHA and license in `work/manifest.lock.md`, and keep the project's existing build source checkouts unchanged. Do not push to upstream repositories. Do not add large kernel repositories as submodules.

| Purpose | Repository / ref | Pinned commit |
|---|---|---|
| Exact rosemary / MT6785 legacy kernel, DTS, ION, Trusted Memory and SSMR reference | [ramabondanp/kernel_xiaomi_rosemary](https://github.com/ramabondanp/kernel_xiaomi_rosemary), branch `R` | `73e4193336fa468af3e3952fb933fb2bbd1e5943` |
| MT6785 Trusted Memory, SSMR, ION and platform implementation reference | [realme-mt6785-devs/android_kernel_realme_mt6785](https://github.com/realme-mt6785-devs/android_kernel_realme_mt6785), branch `lineage-24.0` | `f957aea259276cf05288ffa13dc3167dd5f2183d` |
| Rosemary device configuration, product makefiles, overlays and hardware declarations | [xiaomi-mt6785-dev/android_device_xiaomi_rosemary](https://github.com/xiaomi-mt6785-dev/android_device_xiaomi_rosemary), branch `lineage-24.0` | `ebc22a8b6b6035477b928db23b1d42542781317f` |
| Rosemary proprietary vendor manifest/config reference; inspect only, do not republish blobs | [xiaomi-mt6785-dev/proprietary_vendor_xiaomi_rosemary](https://github.com/xiaomi-mt6785-dev/proprietary_vendor_xiaomi_rosemary), branch `lineage-24.0` | `c9ac48f57ae7992c5d9f2ca6cc114557d7c54dac` |
| Xiaomi MI memory / UFS diagnostic implementation pattern; Qualcomm SM8250, not MT6785 | [projects-nexus/nexus_kernel_xiaomi_sm8250](https://github.com/projects-nexus/nexus_kernel_xiaomi_sm8250), commit ref | `d26c193dcd97812a9a565ac40fe5092cc9a18fbf` |
| Newer MediaTek secure heap / trusted-memory implementation pattern; platform differs, not a drop-in port | [MotorolaMobilityLLC/kernel-mtk](https://github.com/MotorolaMobilityLLC/kernel-mtk), commit ref | `4cbe43fe20dc19b9c5218553468efb3b868567c5` |
| Current Linux 6.6 MT6785 base already used by the project; compare against existing pinned checkout, do not create a duplicate build source | [Firmank123/kernel_xiaomi_mt6785-6.6](https://github.com/Firmank123/kernel_xiaomi_mt6785-6.6), commit ref | `2e2a4183fe1a63d1fd0f714d0f830cb951de5010` |

For each reference, record: URL, ref, immutable SHA, date, license/SPDX, relevant paths, whether source is copied/adapted or used only for comparison, and the reason it is compatible or incompatible. If a pinned ref is unavailable, stop using that source and record the failure; do not silently substitute a moving branch.

### Required reference paths to inspect

**Rosemary legacy kernel**
- `arch/arm64/boot/dts/mediatek/mt6785.dts`
- `arch/arm64/boot/dts/mediatek/rosemary.dts`
- `drivers/staging/android/mtk_ion/`
- `drivers/misc/mediatek/trusted_mem/`
- `drivers/misc/mediatek/memory-ssmr/` (or exact tree path discovered)
- `drivers/misc/mi-memory/` (verify exact path; do not assume it contains full implementation)
- `arch/arm64/configs/rosemary_defconfig`

**MT6785 Realme kernel**
- Trusted Memory / SSMR Kconfig, Makefiles, API headers, implementation and DT bindings
- secure DMA heap / ION implementation and heap-name registration
- MT6785 DTS reserved-memory, IOMMU, TEE and secure-memory nodes
- UFS and vendor feature interfaces
- camera security / 2D_FR gating

**Device and vendor repositories**
- panel, touch, fingerprint, NFC, USB-C/TCPC, PMIC, camera, audio, charging, battery and storage declarations
- proprietary module load lists, module paths, init rc, ueventd permissions and SELinux labels
- verify actual rosemary variants against the supplied ROM inventory; Lineage device configuration is not proof of the owner's HyperOS hardware/firmware contract.

**MI memory / UFS reference**
- inspect `mem_interface.c`, `mi_ufs_info.c`, headers and all callers
- this source is Qualcomm SM8250 and must NOT be copied into MT6785
- identify equivalent Linux 6.6 / MediaTek UFS APIs from the current target source; implement only a minimal diagnostic-compatible replacement if evidence proves it is needed and the license permits it
- do not create fake exports or stub implementations for the five missing symbols.

**Motorola MediaTek secure-memory reference**
- inspect `mtk_sec_heap.c`, `ssheap_lib.c`, trusted-memory APIs, memory-region bindings and TEE calls
- use it only to understand design/API evolution; verify SoC-specific secure monitor, TEE protocol, memory reservation and IOMMU assumptions before adapting anything.

## 2. Current verified state — do not redo completed work

Run 16 (`52498979003`, commit `ceee944`) succeeded with `build-status.txt=0`, `validation-status.txt=0`, 12 compatibility warnings, twelve remediation patches applied, zero `.ko` outputs. It verified the touch pinctrl fix, the 18 stock-overlay fixup labels/nodes, SCP DVFS supplies and TEE logging configs in the compiled artifacts:
- `mt6785.dtb`: 153,136 bytes; 657 nodes; 3,770 properties; 445 symbols; SHA-256 `96865c0d168407edaa05438aa5500d8cecd4131c0354f8ac479d7a1a82e3fc00`
- `/soc/i2c@11007000`: all seven stock pinctrl names and six `ts_*` states verified
- all 49 stock overlay fixup labels resolve against the new base (the 18 previously missing labels are supplied by patch 0004); `scp_dvfs` carries the sshub regulators/supplies from patch 0005
- `rosemary.dtbo` 15,985 bytes (SHA-256 `d9390f58317da170ee6b97ba6b41775a8ac6b039d227bd5fbe5df95c2b0c18ff`); `dtbo.img` 8,388,608 bytes zero-padded in the stock compact layout (`entries_offset=32`, entry offset 64, logical `total_size=16,049`; SHA-256 `5a3ee484c5791401c343c43dc7ba91ccf9c5005977c19181428a6d2cc04b4bfa`)
- `Image.gz`: 19,560,952 bytes; SHA-256 `93b836ca614a70f7d8c1a0a40073a14810d1b54aaa2aa30de20236353e100781`
- built `.config` has `CONFIG_MTK_GZ_LOG=y` and `CONFIG_MICROTRUST_TZ_LOG=y`; `System.map` has `trusty_gz_log_probe` and `get_gz_log_buffer`
- verifier self-test (`python3 scripts/verify-artifacts.py --self-test <artifacts-dir>`) passes 25 fixtures (baseline + 24 negative/mutation) against run 16 artifacts

Already implemented and cloud-compiled:
- legacy `/dev/ion` compatibility driver (`CONFIG_MTK_ION_COMPAT=y`); compile/link/static validation only, runtime ABI not proven
- stock-first + 6.6-compatible root DT compatible
- UDC zlib built-in with `-DZ_PREFIX`, avoiding duplicate `crc32`
- stock MT6785 touch pinctrl states on i2c0
- 18 stock-overlay fixup labels/nodes plus `i2c1`/`i2c8` (patch 0004)
- SCP DVFS sshub regulators/supplies on `scp_dvfs` (patch 0005)
- MTK GZ and Microtrust TZ logging configs (kernel patch 0005)
- stock compact, 8 MiB-padded DTBO layout (kernel patch 0004)
- guarded AnyKernel3 build script; packaging intentionally disabled

Do not rewrite these fixes. Remaining secure page/2D_FR/TUI heaps and stock-overlay compatibles/collisions remain blocked/needs-device-test as documented in the reports. Audit current patch files and verifier before extending them.

## 3. P0 remediation work — execute in this order

### P0-A. Resolve secure DMA-BUF heaps, ION and SSMR

Known unresolved heap names:
- `mtk_2d_fr_region`
- `mtk_2d_fr_region-aligned`
- `mtk_prot_page-uncached`
- `mtk_wfd_page-uncached`

Known evidence:
- the 6.6 ION compatibility layer maps secure heap IDs to named DMA-BUF heaps and correctly returns errors when a heap is missing; do not silently map secure requests to ordinary system heaps
- 6.6 `ssheap` allocation requires a registered platform device, trusted-memory compatible and a valid reserved memory region; current pinned DTS lacks the required `ssheap` device node, so page allocations are not backed
- `SSMR_FEAT_2D_FR` is hard-disabled in the current source; `memory_ssmr_module.c` is not built; camera security config is absent
- TUI driver/config is not enabled; TEE support alone is not proof of TUI support

Actions:
1. Compare exact rosemary 4.19 DTS + implementation with the MT6785 Realme implementation and current 6.6 MTK secure heap code.
2. Build a table for every heap: name, compatible, backing region, alignment, cache policy, secure monitor/TEE operation, allocator, userspace consumer, source path and proof.
3. Trace allocation path end-to-end from gralloc/camera/codec/DRM/APU caller through ioctl or DMA-BUF heap to secure monitor. Identify all required init-zero, IOVA, physical-address and cache-sync semantics.
4. Port only code with matching MT6785 hardware and secure firmware protocol. Verify license and Kconfig/Makefile dependencies.
5. If required secure firmware/TEE support is absent or unverified, keep that heap explicitly unavailable and the overall verdict BLOCKED. Never invent reserved-memory sizes, carveouts, secure IDs, TEE commands, or fake heap names.
6. Implement/extend static verifier checks for every required heap and backing device; add negative tests proving missing backing fails closed.

### P0-B. Reconcile DTB / DTBO with exact stock rosemary layout

Known unresolved items:
- 18 stock overlay fixup labels were missing in the new base at prior audit; patch 0004 now supplies them and all 49 stock overlay fixup labels resolve in run 16 DTB (remaining overlay compatible/collision gaps documented in `reports/DTB_DTBO_PARITY.md`)
- stock overlay compatibles and nodes differ; several stock compatibles were missing from both new base and overlay, including camera, ADC, LCD bias, USB-C, NFC and sub-PMIC variants
- display panel identity differs between current new overlay and stock reference; actual hardware panel remains unproven
- patch `182917d` now packs the DTBO table in stock compact layout and pads it to 8 MiB; logical `total_size=16,049` (entry 15,985) is smaller than stock's 50,512-byte table and bootloader acceptance is unverified
- stock boot header is v2, page size 2048; stock kernel section is 16,670,459 bytes; run 16 `Image.gz` is 19,560,952 bytes and exceeds that kernel section by 2,890,493 B (7,684,096 B headroom under 64 MiB with the stock ramdisk/DT table reference; repack/bootloader acceptance unverified)

Actions:
1. Re-run a machine-readable diff of stock base DTB, stock overlay, current base DTB and current overlay. Compare node paths, compatible lists, labels, fixups, target paths, phandles, properties, regulators, clocks, GPIOs, pinctrl, reserved memory and chosen/bootargs.
2. Use exact stock ROM evidence and both rosemary reference repositories to map each stock node to a 6.6 driver. Do not copy every 4.19 node blindly.
3. Resolve all overlay fixups or document why an item is not required on this exact device. Confirm target symbols and fragment targets.
4. Confirm exact panel/touch/fingerprint/NFC/PMIC/USB-C/camera/audio hardware from ROM files and available device-specific manifests; no guesses.
5. Determine correct Android boot v2 packaging method, kernel payload format, appended DTB/DT table expectations, offsets, alignment, compression, partition sizes and DTBO padding from actual boot image tooling and stock image evidence.
6. Do not shrink/strip kernel features merely to fit without measuring effects. Evaluate supported compression/config choices and boot-image construction separately.
7. Extend `scripts/verify-artifacts.py` to assert the exact intended boot/DTBO structure and fail closed on unexplained differences.

### P0-C. Vendor modules, KMI and UFS

Known:
- stock vendor modules have 4.19 vermagic and cannot be loaded as 6.6 modules
- current build emits zero `.ko` files; built-in drivers are not equivalent to every vendor module
- vendor init attempts modules such as `wmt_drv`, `wlan_drv_gen4m`, `bt_drv_connac1x`, `gps_drv`, `fmradio_drv_mt6631`, `fpsgo`, `mi_memory`, `udc_lib`; some fail non-fatally but functionality may be lost
- UDC library is now linked built-in, but modem runtime parity is untested
- `mi_memory.ko` imports five symbols absent from pinned 6.6 trees: `memblock_mem_size_in_gb`, `ufs_get_string_desc`, `ufs_read_desc_param`, `send_ufs_hba_data`, `ufshcd_read_desc_mi`
- static analysis suggests mi_memory is a diagnostic/sysfs/char/proc interface with no identified userspace consumer; that does not prove it is safe to omit
- UFS vendor FEATURE/HPB/TW functionality remains unproven

Actions:
1. Inventory every vendor module and every init/rc/ueventd/SELinux consumer. Classify each as required for boot, required hardware, optional diagnostics, obsolete, or unknown. Cite exact evidence.
2. For each required module, choose one: rebuild from licensed source against 6.6, port equivalent in-tree driver, replace with a verified userspace/vendor implementation, or mark unsupported with explicit functional consequence.
3. For `mi_memory`, trace sysfs/proc/device consumers across the complete ROM and service framework; compare the Qualcomm reference only for conceptual behavior. Prefer a small real diagnostic implementation using 6.6 APIs if required. Do not add fake symbol exports or no-op stubs.
4. For UFS, inspect the current 6.6 MediaTek UFS source and real MT6785 legacy driver. Determine whether HPB, vendor feature descriptors, string descriptors, health/diagnostic data, and TW hooks are required by the ROM. Implement only documented protocol-compatible support.
5. Verify MODVERSIONS/KMI, symbol namespaces, module signing, vermagic, built-in vs module load order, init rc behavior and SELinux device/sysfs labels.
6. If vendor modules cannot be replaced/rebuilt, document exact missing functionality and keep NO-GO if required functions are affected.

### P0-D. Missing hardware / platform parity

Audit and verify:
- display panel and DSI/TE
- touchscreen controllers and reset/interrupt states
- FPC/Goodix fingerprint sensor and HAL interface
- NFC chip and IRQ/clock/reset
- USB-C, TCPC, PD and charger
- camera sensors, EEPROM, OIS, ISP/CCU and secure camera
- audio codec, smart PA and routing
- Wi-Fi, Bluetooth, GNSS and FM
- UFS, storage encryption, thermal, battery gauge, charging and power management
- GPU/Mali, IOMMU, memory allocator and graphics heaps

For each item provide: exact stock node, exact new node, driver/config, vendor consumer, source evidence, expected device node/sysfs/HAL, compile evidence, runtime proof status. Do not call a function compatible based only on matching driver names.

### P0-E. ROM and restore-path uncertainty

- Current supplied boot image is a custom TWRP ramdisk + 4.19.325 hyperkernel, not verified untouched stock boot/recovery.
- No verified restore path is currently documented.
- System is Android 17 while vendor is Android 12/MIUI 14; confirm exact interface contract.
- Inspect existing owner-provided ROM inventory and Google Drive folder using the existing project workflow. Do not request credentials in chat. Do not publish proprietary files.
- If the exact stock boot/recovery and recovery route cannot be verified, keep device testing blocked.

## 4. Implementation method and time priority

Time is limited. Avoid report-only loops and avoid rebuilding after every trivial documentation edit.

1. **Immediately:** clone/pin reference repositories in parallel (read-only) and create a source-path/feature matrix.
2. **Immediately after:** compare the exact rosemary kernel and MT6785 Realme kernel against the 6.6 source for secure memory, SSMR, ION, UFS and DT.
3. **Implement in small independent patches:** prioritize source changes with strong MT6785 + ROM evidence; separate each subsystem patch and add a verifier assertion.
4. **Build once per coherent patch batch** on GitHub Actions. Preserve logs, source SHAs, artifacts and failure details.
5. **Parallelize independent static research** (DT, secure memory, vendor module ABI, boot image layout), but serialize modifications to shared source files and branch.
6. Do not spend time on cosmetic changes, AnyKernel packaging, or unsupported module stubs while P0 blockers remain.
7. Do not wait for the user for decisions that can be resolved from already supplied ROM files and source. If actual hardware identification or private ROM access is genuinely missing, record the precise missing evidence and continue other independent work.

## 5. Mandatory deliverables

Create/update all of the following with source links, exact commits, evidence and status:
- `work/manifest.lock.md` — add all seven references above with immutable SHAs, license, purpose and local checkout path
- `reports/UPSTREAM_REQUIREMENTS_MATRIX.md` — subsystem-by-subsystem source matrix: required behavior, stock evidence, upstream reference, 6.6 implementation, license, patch plan, tests and unresolved risks
- `reports/SECURE_MEMORY_REMEDIATION.md` — complete heap/SSMR/TEE/ION trace and decision for each secure heap
- `reports/DTB_DTBO_PARITY.md` — full stock-vs-new node/fixup/compatible/layout diff
- `reports/VENDOR_ABI_REMEDIATION.md` — every vendor module/init consumer, replacement decision and UFS/mi_memory findings
- update `reports/COMPATIBILITY_REPORT.md`, `reports/MODULE_ABI_REPORT.md`, `reports/BUILD_REPORT.md`, `reports/OPEN_ISSUES_AND_REMEDIATION_PLAN.md` and `TODO.md`
- add tests to `scripts/verify-artifacts.py` and test the verifier against current artifacts plus negative fixtures

Do not mark an item fixed unless its evidence is reproducible and linked. Clearly distinguish:
- SOURCE_FIXED
- CLOUD_COMPILED
- STATICALLY_VALIDATED
- RUNTIME_DEVICE_TEST_REQUIRED
- BLOCKED_BY_MISSING_FIRMWARE_OR_EVIDENCE

## 6. Build and final decision

- Use GitHub Actions only for all kernel/module compilation.
- Run a fresh build after each coherent patch batch; ensure workflow runs on this branch and the exact source SHA is recorded.
- Preserve artifact hashes and logs.
- Static validation must fail on missing required secure heaps/backing, unresolved required overlay fixups, incorrect image layout, unexpected module ABI assumptions, or absent required build markers.
- A green build is not a GO for packaging.
- Do not create a flashable ZIP while any P0 item is unresolved, while boot image layout is unverified, or while restore path is unverified.
- No device access, flashing, reboot, fastboot, dd, partition write, vbmeta change, AVB disablement or test boot is authorized.
- Final report must state exactly what is fixed, what remains, what evidence is missing, latest Actions run URL, artifact hashes and a strict GO / BLOCKED / NO-GO verdict.

## 7. Start command

Begin now. First inspect the current branch head and worktree, read all project instructions/reports, clone the pinned read-only references, and create the upstream requirements matrix. Then implement the highest-confidence MT6785 fixes rather than stopping after writing a report. Commit progress frequently and launch cloud CI when a coherent source batch is ready. Never overwrite another agent's uncommitted changes; inspect branch/worktree status before every patch batch.
