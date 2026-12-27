# Build report — cloud GitHub Actions only

**Compilation is restricted to GitHub-hosted runners. No kernel or module
compilation was run on the phone.** The only local operations were source,
ROM, and report inspection/parsing.

## 1. Status

- Cloud workflow: `.github/workflows/kernel-build.yml`
- Runner: `ubuntu-24.04` (GitHub-hosted)
- Trigger: push to `main`; first relevant project commit `1ecc41b`
  (`ci: stage MTK module trees and publish cloud build results`).
- **Current status at the time of this report revision:** result not yet
  published to the `ci-results` branch. Local environment has no GitHub API
  token/`gh`, so the remote ref is the only status channel; repeated
  `git ls-remote origin` checks showed only `refs/heads/main`.
- **No compilation success, artifact hash, or boot claim is made here until
  `ci-results` is populated and artifacts are inspected.** This section must
  be updated with the actual `build-status.txt`, toolchain, logs, and SHA-256
  hashes from the runner.

## 2. Exact source inputs

See `work/manifest.lock.md`. Build inputs:

| Input | Commit SHA |
|---|---|
| kernel-6.6 (`Firmank123/kernel_xiaomi_mt6785-6.6`, `main`) | `2e2a4183fe1a63d1fd0f714d0f830cb951de5010` (Linux 6.6.144) |
| device-modules (`Firmank123/kernel_xiaomi_mt6785-modules`, `main`) | `b1222bae3e1bbeefbc46035b5a61a25a72df107c` |
| mediatek-modules (`Firmank123/kernel_xiaomi_mt6785-mediatek_modules`, `main`) | `e64dd8de32b0e260d8acfb659130d376c4bc5a06` |
| kernelsu-next (`ShinkaiProject/KernelSU-Next`, `rosemary-6.6`) | `f39efe52b39d7c89e5b2cb475507cb502bde9be0` |

Device/vendor reference repos (`rosemary-device`, `rosemary-vendor`) and
AnyKernel3 are cloned for provenance/reference only; they are not inputs to
kernel compilation or packaging in this run.

## 3. Workflow commands and environment

Workflow file: `.github/workflows/kernel-build.yml`.

1. **Install dependencies** on runner:
   `sudo apt-get install -y --no-install-recommends bc bison build-essential
   ca-certificates ccache clang cpio device-tree-compiler dwarves flex git
   libelf-dev libssl-dev lld llvm python3 python-is-python3 rsync unzip xz-utils
   zip zstd`
   Records runner, CPU, memory, disk, clang, ld.lld, pahole, and make versions
   to `toolchain.txt`.
2. **Clone all pinned-branch upstream repositories**:
   `bash scripts/clone-upstreams.sh 2>&1 | tee clone.log`
   Stages external trees as symlinks inside `work/upstream/kernel-6.6/`:
   - `kernel_device_modules-6.6 -> ../device-modules`
   - `mediatek_modules -> ../mediatek-modules`
   - `KernelSU-Next -> ../kernelsu-next`
3. **Configure and compile** with system Ubuntu Clang (`CLANG_DIR=/usr/bin`,
   `GCC64_DIR`/`GCC32_DIR` set to nonexistent paths so `build.sh` selects
   full Clang/LLVM mode):
   ```bash
   export OUT="$GITHUB_WORKSPACE/out"
   export LOG="$OUT/build.log"
   export JOBS="$(nproc)"
   export CLANG_DIR="/usr/bin"
   export GCC64_DIR="/nonexistent/gcc64"
   export GCC32_DIR="/nonexistent/gcc32"
   export KERNEL_NAME="NBKERNEL"
   export CODENAME="rosemary"
   export DEVICE_MODEL="Redmi Note 10S"
   bash "$KERNEL_SRC/build.sh" -c -k
   ```
   `build.sh -c -k` removes `out/`, regenerates `.config` from
   `rosemary_66_defconfig`, builds `Image.gz`, and runs
   `make dtstree=kernel_device_modules-6.6/arch/arm64/boot/dts dtbs` followed
   by packaging `out/dtbo.img` from `rosemary.dtbo` with
   `mkdtboimg.py create --page_size=2048 --id=0`. It does **not** produce an
   AnyKernel3 ZIP because `-k` is passed.
4. **Capture artifacts** into `artifacts/` if present: `Image.gz`, `Image`,
   `out/dtbo.img`, `Module.symvers`, `System.map`, `.config`, and all generated
   `dtb`/`dtbo` files under
   `out/kernel_device_modules-6.6/arch/arm64/boot/dts/mediatek/`.
   SHA-256 sums are written to `artifacts.sha256`.
5. **Upload artifact** `nbkernel-linux-6.6-<run_number>` with logs/manifest
   (14-day retention).
6. **Publish results branch** (`ci-results`, force-pushed with workflow
   `GITHUB_TOKEN`, top-level `permissions: contents: write`): `latest/`
   contains `build.log`, `build-header.txt`, `build-status.txt`, `clone.log`,
   `toolchain.txt`, `artifacts.sha256`, `work/source-manifest.txt`, and
   `artifacts/`.
7. **Enforce build result**: job fails if `build-status.txt` is not `0`.

## 4. Target kernel configuration (from `rosemary_66_defconfig`)

- `CONFIG_KSU=y`; `drivers/Kconfig` sources `drivers/kernelsu/Kconfig`;
  `drivers/Makefile` builds `kernelsu/` via symlink to pinned KernelSU-Next.
- `CONFIG_LTO_CLANG_THIN=y`, `CONFIG_CFI_CLANG=y` (not permissive),
  `CONFIG_SHADOW_CALL_STACK=y`, `CONFIG_DEBUG_INFO_BTF=y`,
  `CONFIG_MODULE_ALLOW_BTF_MISMATCH=y`.
- `CONFIG_MODVERSIONS=y`, `CONFIG_MODULE_SIG=y`,
  `CONFIG_MODULE_SIG_PROTECT=y`; zero `=m` options (all enabled drivers
  built-in).
- MTK connectivity built-in via `CONFIG_WLAN_DRV_BUILD_IN=y`,
  `CONFIG_MTK_COMBO=y`, `CONFIG_MTK_COMBO_CHIP_CONSYS_6785=y`,
  Wi-Fi/BT/GPS/FM symbols; built-in FPSGO v3 (`CONFIG_MTK_FPSGO_V3=y`);
  ECCCI (`CONFIG_MTK_ECCCI_DRIVER=y`).
- Device modules integrated via `CONFIG_DEVICE_MODULES_ALLOW_BUILTIN=y` and
  `KCONFIG_EXT_PREFIX=kernel_device_modules-6.6/`.

## 5. Result fields to be filled from `ci-results`

- Runner `toolchain.txt` exact clang/ld.lld/pahole/make versions and kernel
  builder string.
- `build-status.txt` exit code and `build-header.txt` timestamps.
- `build.log` analysis for warnings/errors and generated config validation.
- SHA-256 and sizes for `Image.gz`, `Image`, `mt6785.dtb`, `rosemary.dtbo`,
  `dtbo.img`, `Module.symvers`, `System.map`, `.config`.
- Static checks on the produced DTB/DTBO (FDT magic, DT table layout, model/
  compatible strings) and whether any `.ko` files were produced (expected: none).
- Any compile fixes applied in follow-up commits, with rerun artifacts.

## 6. Interpretation boundary

Even if the cloud build succeeds, that is a **compile result only**. It does
not change the blocked compatibility verdict in
`reports/COMPATIBILITY_REPORT.md`, does not validate vendor-module ABI, and
does not authorize packaging or device testing.
