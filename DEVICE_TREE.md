# Device tree and hardware integration

## Target
Xiaomi Redmi Note 10S (`rosemary`), MediaTek MT6785 / Helio G95.

## Candidate source
https://github.com/xiaomi-mt6785-dev/android_device_xiaomi_rosemary (branch `lineage-24.0`)

## Required investigation
- Identify the exact kernel source and DT source expected by the device tree.
- Locate DTS/DTSI files, overlays, bindings, defconfig fragments, board config, fstab, init, modules load lists, and proprietary interfaces.
- Compare all device-tree nodes with the Linux 6.6 kernel drivers and bindings.
- Verify regulators, clocks, pinctrl, power domains, reserved memory, IOMMU, storage, display, touch, camera, audio, modem, connectivity, thermal, charging, USB, sensors, and GPU.
- Verify DTB format and whether DTB is appended to Image, placed in boot, or supplied separately; derive from actual ROM and source build scripts.
- Inspect DTBO compatibility and overlay indexes.
- Do not copy a device tree from a different MTK model merely because it uses MT6785.

## Known source-tree hints to verify
The candidate kernel source was previously observed to contain `arch/arm64/configs/rosemary_66_defconfig` and MT6785 config symbols. Verify these still exist at the fetched commit and inspect the complete config. Never treat a defconfig name as proof of a working device tree.
