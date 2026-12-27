# NBKERNEL task board

## Phase 0 — Repository setup
- [x] Create private GitHub repository.
- [x] Add project instructions and technical documentation.
- [x] Download/inventory owner-supplied ROM files in cloud/local workspace (not committed; see `reports/ROM_INVENTORY.md`).
- [x] Create `work/manifest.lock.md` with exact source commits.

## Phase 1 — Source audit
- [x] Clone all upstream repositories (`work/upstream/`).
- [x] Verify branch names and record commit SHAs (`work/manifest.lock.md`).
- [x] Audit licenses and provenance (`work/manifest.lock.md`).
- [x] Verify rosemary defconfig and build system (`reports/BUILD_REPORT.md`).
- [x] Audit device modules build targets (`reports/MODULE_ABI_REPORT.md`).
- [x] Audit MTK modules and prove MT6785 coverage (`reports/MODULE_ABI_REPORT.md`; connectivity built-in paths).
- [x] Audit KernelSU-Next branch (`drivers/Kconfig` + `drivers/Makefile` + `CONFIG_KSU=y` verified).

## Phase 2 — ROM analysis
- [x] Generate full ROM archive inventory (`reports/ROM_INVENTORY.md`).
- [x] Extract and hash relevant boot/vendor/DT images (`reports/ROM_INVENTORY.md`).
- [x] Determine boot image header and partition layout (`reports/ROM_INVENTORY.md`).
- [x] Inventory vendor modules and ABI/KMI (`reports/MODULE_ABI_REPORT.md`).
- [x] Generate ROM inventory report (`reports/ROM_INVENTORY.md`).

## Phase 3 — Compatibility decision
- [x] Compare kernel source, device tree, vendor, and ROM (`reports/COMPATIBILITY_REPORT.md`).
- [x] Identify missing drivers and proprietary dependencies (`reports/MODULE_ABI_REPORT.md`).
- [x] Generate compatibility report with GO / BLOCKED / NO-GO (`reports/COMPATIBILITY_REPORT.md` → BLOCKED / NO-GO for flashing).

## Phase 4 — Build
- [x] Reproduce clean upstream baseline build in GitHub Actions (run `52167426421` at `9f5c1a0` succeeded: exit 0, `Image`/`Image.gz`/DTB/DTBO built in 57m42s cloud-only).
- [x] Save build logs and artifact hashes in `reports/BUILD_REPORT.md` and `ci-results` branch (`latest/` snapshot published; SHA-256 recorded).
- [x] Integrate device tree/modules in cloud workflow (`scripts/clone-upstreams.sh`, `.github/workflows/kernel-build.yml`).
- [x] Integrate KernelSU-Next in target config/source wiring (`CONFIG_KSU=y`, `drivers/kernelsu` symlink, pinned commit).
- [x] Run local static validation of built Image/DTB/DTBO (`scripts/verify-artifacts.py` passed format/config checks on run `52167426421` artifacts; compatibility warnings remain).
- [x] Confirm in-workflow static validation and warm ccache on the next GitHub Actions run (`52175465525` at `760db27`: validation exit 0; ccache 99.91% hits, build 19m11s vs 57m42s cold).
- [ ] Resolve bit-for-bit kernel image reproducibility (DT/config hashes identical across runs; `Image`/`Image.gz`/`System.map` differ due to ThinLTO internal symbol differences).

## Phase 5 — Package and test
- [ ] Verify image layout and install requirements against boot v2 DT-table/DTBO layout (BLOCKED; see compatibility report).
- [ ] Create `.zip` package only after compatibility report approval and layout validation (NOT DONE; do not package `NBKERNEL-rosemary-6.6.zip` yet).
- [ ] Prepare stock restore plan (blocked: supplied boot is already TWRP-hybrid; no verified untouched stock boot).
- [ ] Request explicit owner approval before any device-side test (not requested; no flashing done).

## Current blockers
- Compile pipeline and in-workflow static format validation succeed (run `52175465525`, warm ccache 99.91% hits, 19m11s). Static checks still warn on DTS/DTBO differences; kernel image hashes are not yet bit-reproducible across runs.
- ROM is HyperOS 4 Android 17 system over MIUI 14 Android 12 vendor; vendor modules are 4.19.191 modversions and cannot load into 6.6.
- No verified stock boot image; supplied boot is custom 4.19.325 hyperkernel + TWRP ramdisk; boot/DTB/DTBO repack path unverified.
- Module gaps: `mi_memory.ko`, `met.ko`, `udc_lib.ko` parity, and absent `gf_spi.ko`.
