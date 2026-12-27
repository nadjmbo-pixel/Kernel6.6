# NBKERNEL task board

## Phase 0 — Repository setup
- [x] Create private GitHub repository.
- [x] Add project instructions and technical documentation.
- [ ] Make supplied Google Drive folder accessible to the OpenCode runtime.
- [ ] Download/inventory owner-supplied ROM files in cloud workspace.
- [ ] Create `work/manifest.lock.md` with exact source commits.

## Phase 1 — Source audit
- [ ] Clone all upstream repositories.
- [ ] Verify branch names and record commit SHAs.
- [ ] Audit licenses and provenance.
- [ ] Verify rosemary defconfig and build system.
- [ ] Audit device modules build targets.
- [ ] Audit MTK modules and prove MT6785 coverage.
- [ ] Audit KernelSU-Next branch.

## Phase 2 — ROM analysis
- [ ] Generate full ROM archive listing.
- [ ] Extract and hash relevant boot/vendor/DT images.
- [ ] Determine boot image header and partition layout.
- [ ] Inventory vendor modules and ABI/KMI.
- [ ] Generate ROM inventory report.

## Phase 3 — Compatibility decision
- [ ] Compare kernel source, device tree, vendor, and ROM.
- [ ] Identify missing drivers and proprietary dependencies.
- [ ] Generate compatibility report with GO / BLOCKED / NO-GO.

## Phase 4 — Build
- [ ] Reproduce clean upstream baseline build.
- [ ] Save build logs and artifact hashes.
- [ ] Integrate device tree/modules in small stages.
- [ ] Integrate KernelSU-Next separately.
- [ ] Run static validation.

## Phase 5 — Package and test
- [ ] Verify image layout and install requirements.
- [ ] Create AnyKernel3 package only after approval of compatibility report.
- [ ] Prepare stock restore plan.
- [ ] Request explicit owner approval before any device-side test.
