# NBKERNEL — HyperOS 4 / Linux 6.6

Private development workspace for investigating and building a Linux 6.6 kernel for **Xiaomi Redmi Note 10S (rosemary)**.

> **Status: research / integration in progress. Not boot-verified.**
>
> Do not flash any image or ZIP until the exact device ROM layout, boot image header, DTB/DTBO arrangement, vendor module requirements, AVB state, and recovery path have been verified.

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
- The workflow clones the kernel source on an Ubuntu 24.04 GitHub-hosted runner, configures \`rosemary_66_defconfig\`, and attempts a baseline \`Image.gz\` + DTB build.
- Logs and any produced outputs are uploaded as a workflow artifact.
- This is a baseline source build only. It does not yet integrate the ROM's proprietary modules or prove compatibility/bootability.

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
