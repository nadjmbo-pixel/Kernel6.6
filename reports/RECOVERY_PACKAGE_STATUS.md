# Recovery ZIP / Kernel Flasher packaging status

**Decision: BLOCKED — do not publish or flash a ZIP from the current artifacts.**

This file records the packaging work requested for the rosemary Linux 6.6 kernel.
It is intentionally a build gate, not a flashable installer. The repository's
`AGENTS.md`, `FLASHING.md`, `reports/COMPATIBILITY_REPORT.md` and
`reports/BUILD_REPORT.md` are controlling requirements.

## Existing build inputs verified

- Target: Xiaomi Redmi Note 10S, codename `rosemary`, MT6785.
- Kernel build: GitHub Actions run `52278955055`, source commit
  `ab4aa0e3c4fc8104f2b3f7617721336e7714aa7a`.
- Compile and static artifact validation succeeded.
- Outputs include `Image.gz`, `Image`, `mt6785.dtb`, `rosemary.dtbo`,
  `dtbo.img`, `.config`, and `System.map`.
- `Image.gz` SHA-256:
  `c47e9ddb84e1278fc5726c9b34d6e7018f74be5304ba419206fff2a35dd9426e`.
- No `boot.img`, no verified untouched stock boot backup, and no
  rosemary-specific AnyKernel3 installer template are present in the build
  artifact. The supplied boot reference is a custom TWRP / 4.19.325 image.

## Why packaging is currently blocked

1. **No trusted boot source/restore pair.** A recovery installer must preserve
   the exact current ramdisk, header, cmdline, OS version, DTB placement,
   AVB metadata and slot behavior. The available custom recovery boot image
   is not a verified stock restore source.
2. **Boot repacking is not validated.** The new `Image.gz` is 19,559,108
   bytes, about 2.89 MB larger than the observed old kernel section. Static
   size arithmetic is not proof that the device bootloader accepts the
   repacked boot image.
3. **DTBO output differs from stock.** The generated `dtbo.img` is 18,432
   bytes with a 15,985-byte entry at offset 2,048, whereas the stock image
   has a 50,512-byte table image with a 50,448-byte entry at offset 64.
   Partition-size padding and bootloader acceptance are unverified.
4. **Device-tree compatibility remains incomplete.** The static report lists
   18 missing stock overlay fixup labels and 13 missing stock overlay
   compatible strings / hardware paths. Touch and panel variants are not
   runtime-confirmed.
5. **Vendor ABI gaps remain.** The ROM vendor modules target 4.19.191 and
   cannot be assumed to load on 6.6. The built image has no external `.ko`
   outputs. `mi_memory` replacement and UFS feature parity remain unresolved.
6. **ION / secure heap support is partial.** The compatibility driver compiles,
   but secure INIT_ZERO and several legacy custom commands return explicit
   errors; 2D-FR and page-uncached heaps are unbacked, and the required
   `ssheap` platform device is absent.
7. **No runtime boot test exists.** Display, touch, fingerprint, NFC, UFS,
   camera, audio, GPU, modem/UDC, charging and thermal behavior remain
   unverified on the actual device.

## Required work before enabling a flashable Recovery ZIP

- [ ] Obtain and privately retain exact current-ROM images and metadata:
      untouched `boot.img`, `vendor_boot.img` if present,
      `init_boot.img` if present, `dtbo.img`, `vbmeta*.img`, partition
      map, active slot and AVB state. Do not publish proprietary ROM images.
- [ ] Verify the actual device's boot header version, page size, cmdline,
      ramdisk format, DTB placement, OS version, vendor boot usage and
      partition capacity from those exact images.
- [ ] Reconstruct a rosemary boot image using the exact current ramdisk and
      boot metadata, then parse it back and compare every preserved field.
- [ ] Resolve or explicitly prove unnecessary each critical DT, ION/DMA-heap,
      vendor ABI, UFS, memory, display, touch, fingerprint, camera, audio,
      modem and power-management gap in the compatibility report.
- [ ] Generate stock-compatible DTBO only from verified stock DTS/DTBO
      sources; validate table header, entry metadata, padding and partition
      size. Do not write DTBO from an installer.
- [ ] Implement an installer only after the above gates pass. It must assert
      `rosemary`, detect supported recovery/slot layout, verify source image
      hashes and target partition size, preserve all non-kernel boot fields,
      create and verify a backup, and abort on any unknown layout.
- [ ] Installer must never patch/disable AVB, alter vbmeta, flash dtbo,
      vendor_boot, init_boot or unrelated partitions, or use broad wildcard
      partition discovery.
- [ ] Add CI tests for ZIP structure, shell syntax, device assertions,
      boot-image round-trip, backup/restore integrity, malformed input,
      insufficient space, wrong codename and unsupported recovery.
- [ ] Publish a clearly labelled **experimental / device-test-only** artifact
      only after independent review and an explicit owner-approved device test
      plan with a verified recovery route.

## Intended deliverables after gates pass

- `NBKERNEL-rosemary-6.6-recovery.zip` for TWRP / OrangeFox.
- A separately documented raw boot image workflow for compatible Kernel
  Flasher applications, only if the app supports the exact boot image layout.
- Checksums, build provenance, install log, backup/restore instructions and
  tested rollback procedure.

## Current result

No Recovery ZIP or Kernel Flasher image is emitted by design. The successful
kernel compile is retained as a build artifact, but it is not an installable
boot image. This is a hard **NO-GO** until the checklist above is evidenced.
