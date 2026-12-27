# Flashing policy and recovery plan

**Flashing is disabled by default. No agent is authorized to flash this phone.**

Before a flashable package is even considered:
1. Verify exact target device and ROM build.
2. Verify boot/vendor_boot/init_boot/dtbo partition structure and sizes.
3. Verify image header version, page size, cmdline, ramdisk handling, DTB placement, and AVB chain.
4. Verify module ABI and required vendor modules.
5. Build and inspect the package in CI.
6. Verify package assertions and install script behavior.
7. Document a tested stock restoration method using the exact stock images.
8. Obtain explicit owner approval for a separate device test.

Never:
- Flash an unverified image or ZIP.
- Patch vbmeta or disable AVB automatically.
- Run fastboot/adb/partition-write commands on the user's phone.
- Replace stock images or delete backups.
- Claim a package is safe because it was built successfully.

AnyKernel3 is only a packaging framework, not a compatibility fix.
