# Validation and test plan

## Static validation
- Verify all upstream URLs, branches, licenses, and commit SHAs.
- Validate defconfig and config fragments.
- Inspect DTS compilation and DTB/DTBO outputs.
- Check module vermagic, dependencies, symbol versions, and signing.
- Inspect boot image output and compare its header/ramdisk layout with stock.
- Hash every input and output with SHA-256.

## Build validation
- Reproducible clean build.
- Save compiler, linker, build system, host OS, environment, config hash, source SHAs, exact command, and full logs.
- Confirm required image and module outputs exist and are non-empty.
- Run relevant static checks and build-system tests.

## Device testing (not authorized automatically)
Any real-device test requires a separate explicit approval from the owner. Before asking:
- Confirm exact partition layout and image target.
- Confirm a known-good stock backup and restore route.
- Confirm bootloader state and recovery access.
- Prepare a non-destructive test plan and explain risks.
- Do not write to any partition without explicit approval.

Compilation success must be reported separately from boot success and hardware functionality.
