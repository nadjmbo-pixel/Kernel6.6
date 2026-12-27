# Project specification

## Identity
- Project: NBKERNEL
- Internal kernel name: nbnadjm
- Repository: https://github.com/nadjmbo-pixel/Kernel6.6
- Visibility: Private
- Target device: Xiaomi Redmi Note 10S
- Codename: rosemary
- Model: M2101K7BNY
- Platform: MediaTek MT6785 / Helio G95

## Target software
- User-reported ROM: HyperOS 4
- User-reported build: OS4.0.8.0.XBNMIXM
- User-reported Android: 17 / SDK 37
- Kernel target: Linux 6.6
- Upstream kernel repository: https://github.com/Firmank123/kernel_xiaomi_mt6785-6.6

All values above are owner-provided or previously observed device information. OpenCode must independently verify values from the actual ROM images and source trees before using them as build facts.

## Goals
1. Determine whether the selected Linux 6.6 tree is a viable rosemary bring-up base.
2. Integrate the correct device tree and required MTK platform components.
3. Determine the exact vendor module/KMI situation and port or rebuild only what is technically and legally possible.
4. Integrate KernelSU-Next only after a clean baseline build works.
5. Build reproducible artifacts in cloud CI.
6. Package with AnyKernel3 only after image/partition compatibility is proven.
7. Provide a safe, reversible test plan.

## Non-goals
- Do not build a custom recovery.
- Do not modify or flash the user's phone automatically.
- Do not bundle proprietary blobs without checking source licensing and redistribution permissions.
- Do not claim HyperOS compatibility merely because the kernel compiles.
