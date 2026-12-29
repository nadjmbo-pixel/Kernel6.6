# NBKERNEL — HyperOS 4 / Linux 6.6

Private development workspace for investigating and building a Linux 6.6 kernel for **Xiaomi Redmi Note 10S (rosemary)**.

> **Status: BLOCKED / NO-GO for flashing or packaging. Not boot-verified.**
>
> Source-level remediation patches are applied and cloud-compiled/static-validated
> on GitHub-hosted Actions runners only. Latest verified run is run 16
> (`ceee944`, 12 patches, `build-status.txt=0`, `validation-status.txt=0`,
> 12 compatibility warnings, 0 `.ko` files); verifier-only follow-up `4cc1c41`
> passes local `--self-test` 25/25 against run 16 artifacts. Fixes cover the
> legacy `/dev/ion` compatibility driver over 6.6 MTK DMA-BUF heaps, stock-first
> root compatible, touch pinctrl states, 18 stock-overlay fixup labels/nodes,
> SCP DVFS supplies, built-in MTK UDC zlib, compact 8 MiB-padded DTBO layout,
> MTK GZ/Microtrust TZ logging configs, and a hardened AnyKernel3 `build.sh`.
>
> Remaining blockers include unbacked secure page/2D_FR heaps and unsupported
> secure ION commands, 33 unmatched stock-overlay compatibles plus
> touch/pinctrl/IRTX/CLKBUF/NFC collisions, unproven panel/touch/fingerprint
> hardware variants, 4.19.191 vendor modules that cannot load into 6.6 with
> `mi_memory`/UFS parity gaps, unverified boot v2 repack/bootloader acceptance,
> and a supplied custom TWRP/4.19.325 boot image with no verified untouched
> stock restore path. Built-in FPC/Goodix fingerprint, FT3418/GT9886 touch,
> ST21NFC and MTK UFS paths exist, but hardware-variant/HAL/runtime parity is
> unverified. Do not flash any image or ZIP until compatibility, boot repack,
> AVB state, and a verified restore path are settled, and the owner explicitly
> approves a device test.
>
> Evidence reports:
> - [ROM inventory](reports/ROM_INVENTORY.md)
> - [Vendor module / ABI report](reports/MODULE_ABI_REPORT.md)
> - [Compatibility decision](reports/COMPATIBILITY_REPORT.md)
> - [Cloud build report](reports/BUILD_REPORT.md)
> - [DTB / DTBO parity](reports/DTB_DTBO_PARITY.md)
> - [Secure memory remediation](reports/SECURE_MEMORY_REMEDIATION.md)
> - [Vendor ABI remediation](reports/VENDOR_ABI_REMEDIATION.md)
> - [Upstream requirements matrix](reports/UPSTREAM_REQUIREMENTS_MATRIX.md)
> - [Open issues and remediation plan](reports/OPEN_ISSUES_AND_REMEDIATION_PLAN.md)
> - [Source manifest lock](work/manifest.lock.md)

## Target device
- Device: Xiaomi Redmi Note 10S
- Codename: \`rosemary\`
- Model: \`M2101K7BNY\`
- SoC: MediaTek MT6785 / Helio G95
- Target OS: HyperOS 4, Android 17
- User-reported ROM build: \`OS4.0.8.0.XBNMIXM\`
- Target kernel source: Linux 6.6 (upstream repository currently reports 6.6.144; verify at build time)
- Kernel project name: \`NBKERNEL\`
- Internal/local name: \`nbnadjm\`

## Build location — cloud only
**All kernel compilation must run on GitHub-hosted GitHub Actions runners.** The phone and the owner's low-memory antiX computer are not build machines and must never be used for compilation.

- Workflow: [NBKERNEL cloud build](.github/workflows/kernel-build.yml)
- Start it from the repository's **Actions** tab → **NBKERNEL cloud build** → **Run workflow**.
- The workflow clones the pinned kernel, device-module, MediaTek-module and KernelSU-Next trees on an Ubuntu 24.04 GitHub-hosted runner, applies the cloud compile-only no-DWARF/no-BTF override, compiles `Image.gz`, DTB and DTBO with system Clang/LLD, and runs static artifact checks.
- A persistent `ccache` cache speeds subsequent runs; full logs, artifact hashes and validation results are uploaded as workflow artifacts and force-pushed to the `ci-results` branch.
- This is a compile/format validation build only. Latest verified run 16 (`ceee944`, 12 remediation patches) built and passed static format validation in 25m27s with 12 compatibility warnings and 0 `.ko` files; it does not integrate or load the ROM's proprietary modules and does not prove compatibility or bootability. The run 16 `Image.gz` is 19,560,952 B; against the stock boot v2 page/ramdisk/DT-table reference it leaves 7,684,096 B (7.328 MiB) headroom under 64 MiB, while the generated `dtbo.img` now matches the stock compact layout with 8 MiB zero padding (logical `total_size=16,049` vs stock 50,512). Bootloader acceptance of a repacked boot/DTBO layout is not validated. See the compatibility report for all blockers.

No build workflow connects to the phone, runs fastboot, flashes images, or writes device partitions.

## Start here
1. Read [AGENTS.md](AGENTS.md) before changing anything.
2. Read [PROJECT_SPEC.md](PROJECT_SPEC.md), [UPSTREAMS.md](UPSTREAMS.md), and [ROM_ANALYSIS.md](ROM_ANALYSIS.md).
3. Check [TODO.md](TODO.md) and update it with evidence, not assumptions.
4. Use [OPENCODE_PROMPT.md](OPENCODE_PROMPT.md) as the task brief for OpenCode.

## Device files
Google Drive folder supplied by the owner:
https://drive.google.com/drive/folders/1ALew8wFYa4cDt6bAzhOAbkBVcOf1tXdI

The folder must be accessible to the OpenCode runtime. If it is not public, the owner must authenticate in the browser/session used by OpenCode. Never request or store Google passwords, cookies, access tokens, or private keys in this repository.

## Core upstreams
See [UPSTREAMS.md](UPSTREAMS.md). Upstream sources are kept separate from this project; do not copy or vendor entire repositories into this repository unless explicitly required and justified.

## Safety
- No flashing, rebooting to bootloader/recovery, partition writes, or boot image replacement without explicit owner approval.
- Preserve a verified stock boot image and recovery method before any device test.
- Never claim compatibility based only on successful compilation.
- Never use random device trees, vendor blobs, or modules from a different device as if they were rosemary-compatible.
- Record source commit SHAs, toolchain versions, config hashes, build logs, and artifact hashes.
