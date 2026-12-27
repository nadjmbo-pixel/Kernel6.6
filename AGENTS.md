# Instructions for OpenCode agents

You are working on NBKERNEL for Xiaomi Redmi Note 10S (\`rosemary\`), targeting a Linux 6.6 kernel and investigating compatibility with the owner's HyperOS 4 / Android 17 ROM.

## Mandatory workflow
1. Read every project Markdown file before making changes.
2. Inspect the supplied ROM/device files and all upstream repositories before editing source.
3. Produce an evidence-based compatibility report first. Do not start by blindly building.
4. **All compilation must run on GitHub-hosted GitHub Actions runners or another explicitly approved cloud CI runner. Never compile on the user's phone or low-memory local computer.**
5. Keep upstream source checkouts separate under \`work/upstream/\`; do not rewrite upstream repositories.
6. Pin every source to an explicit branch and commit SHA in \`work/manifest.lock.md\`.
7. Preserve full build logs and toolchain details.
8. Make small, reviewable commits to this repository. Never push changes to upstream repositories.

## Device and ROM investigation
- Verify codename, product/model, Android release, build fingerprint, boot image header version, page size, cmdline, OS version, vendor boot usage, partition layout, DTB/DTBO arrangement, AVB/vbmeta state, and vendor module locations from the supplied ROM.
- Extract only what is necessary. Prefer listing archive contents before extracting large images.
- Identify whether the stock ROM's boot image can accept a 6.6 kernel at all. A kernel version change is not automatically compatible with the existing vendor userspace, vendor modules, KMI, or init environment.
- Inspect kernel config and source Makefiles/Kbuild, not just README claims.
- Verify the exact target board and MTK platform support. Do not infer compatibility from a matching SoC name alone.
- Compare device tree, DTS/DTSI, bindings, reserved memory, clocks, regulators, pinctrl, power domains, IOMMU, storage, display, camera, audio, modem, connectivity, thermal, charging, and GPU support.
- Investigate proprietary modules and their kernel ABI/KMI dependencies. Rebuild or port only where source and licensing permit. Do not assume 4.19 modules can load into 6.6.

## Cloud build rules
- The user's phone and personal computer are never build hosts.
- Use the repository's GitHub Actions workflow on a GitHub-hosted runner for compilation.
- Verify the actual defconfig path and build target from source before running.
- Do not invent Bazel/Kleaf targets, output paths, or compiler versions.
- Use the toolchain specified by the source tree; record exact versions.
- Build kernel image and required DTB/DTBO outputs only after confirming build system integration.
- Run config validation, build, module checks, image inspection, and artifact hashing.
- A successful build is only a compile result, not proof of boot compatibility.
- Do not download or expose proprietary ROM contents in public artifacts. Keep private ROM-derived files out of public logs and artifacts.

## Safety restrictions
- Never flash or reboot the user's phone.
- Never run fastboot, recovery, dd, flash_image, or partition-writing commands against a connected device.
- Never replace boot/vendor_boot/dtbo/vbmeta images.
- Never disable AVB or alter vbmeta.
- Do not produce a "ready to flash" claim until compatibility and boot testing are independently verified.
- If a destructive or device-side action appears necessary, stop and ask the owner for explicit approval.
- Keep stock images untouched and document a recovery plan.

## Deliverables
Maintain:
- \`work/manifest.lock.md\`: exact source URLs, branches, commit SHAs, dates.
- \`reports/ROM_INVENTORY.md\`: ROM archive inventory and verified image metadata.
- \`reports/COMPATIBILITY_REPORT.md\`: evidence, blockers, unknowns, go/no-go decision.
- \`reports/BUILD_REPORT.md\`: build command, environment, config, logs, artifact hashes.
- \`reports/MODULE_ABI_REPORT.md\`: module inventory and compatibility.
- \`TODO.md\`: task status and blockers.

Do not mark a task complete without evidence and a link/path to the result.
