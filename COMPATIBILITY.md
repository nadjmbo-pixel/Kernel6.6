# HyperOS 4 / Android 17 compatibility checklist

A Linux 6.6 source tree does not become HyperOS-compatible simply by compiling. The current device ROM and vendor stack must support the new kernel and its interfaces.

## Verify from actual ROM
- Android release and build fingerprint.
- Boot image header version, page size, cmdline, OS version, patch level.
- Whether `vendor_boot`, `vendor_dlkm`, `init_boot`, or other boot partitions are used.
- Partition sizes and image formats.
- DTB/DTBO placement and compatibility.
- AVB/vbmeta chain and rollback metadata.
- Kernel config, release string, module loading paths, module ABI/KMI.
- Vendor userspace dependencies and init scripts.
- Required MTK proprietary interfaces and drivers.

## Verify from source
- Exact kernel version and patches.
- Architecture and target platform.
- Rosemary defconfig and all required symbols.
- MTK drivers, GPU, camera, display, audio, connectivity, power, thermal, storage, and charging.
- Device tree compatibility.
- Module build targets and exported symbols.
- Toolchain and build system.

## Decision states
- `UNKNOWN`: evidence not collected.
- `BLOCKED`: a required interface/source/driver is missing.
- `BUILDABLE`: compilation succeeds, not boot-tested.
- `BOOT-TESTED`: boots on the exact device/build and basic hardware works.
- `HYPEROS-VERIFIED`: tested on the exact target HyperOS build with documented functionality.

Never promote status without evidence.
