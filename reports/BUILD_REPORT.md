# Build report — cloud GitHub Actions only

**Compilation is restricted to GitHub-hosted runners. No kernel or module
compilation was run on the phone.** The only local operations were source,
ROM, and report inspection/parsing, plus static inspection of downloaded
build artifacts.

## 1. Status

- Cloud workflow: `.github/workflows/kernel-build.yml`
- Runner: `ubuntu-24.04` (GitHub-hosted; observed runner: 2 CPU, 7.7 GiB RAM,
  13 GiB free disk, Ubuntu Clang 18.1.3, LLD 18.1.3, pahole 1.25, GNU Make 4.3)
- Trigger: push to `main`; first relevant project commit `1ecc41b`
  (`ci: stage MTK module trees and publish cloud build results`).
- **Current compile status:** cloud compilation of `Image`, `Image.gz`,
  DTBs and DTBOs **succeeded** and passed in-workflow static validation:
  - first successful build: run `52167426421` (commit `9f5c1a0902ab`),
    exit `0`, `57m42s` with a cold ccache;
  - warm-cache validation build: run `52175465525` (commit `760db27726a6`),
    exit `0`, `19m11s`, `validation-status.txt` = `0`, ccache hit rate
    `99.91%` in the compile phase, total job wall time about `22` minutes.
  This is a compile/format result only. The ROM/vendor compatibility verdict
  remains **BLOCKED / NO-GO for flashing or packaging**.
- **Remediation build status (branch `remediation/6.6-rosemary`):**
  - run `52262438433` (commit `1019f74`) failed compilation with 12 clang
    errors in the new ION compat driver (`no member named 'iova'`; the union
    member is `get_iova`), fixed by `e01e2ee`;
  - run `52265116429` (commit `4e512ff`) **compiled and linked successfully**
    (`build-status.txt=0`, 13m47s, exit 0) with `CONFIG_MTK_ION_COMPAT=y`, the
    `mtk_ion_compat` marker in `Image`, and `mt6785.dtb` root compatible
    `"mediatek,MT6785", "mediatek,mt6785"`. Its static validation step exited
    `1` only because of a verifier bug (line 518 called `.decode()` on an
    already-decoded string); that bug was fixed in `6b35308` and re-tested
    locally against the run's artifacts (9 compatibility warnings, exit 0
    when the new UDC-marker check is excluded for the pre-UDC image);
  - run `52268187431` (commit `6b35308`, 6-patch set adding built-in
    `mediatek_modules/udc` zlib + verifier fix) **compiled all UDC zlib
    objects cleanly** but failed at final link: `ld.lld: error: duplicate
    symbol: crc32`, defined in both `sensorHub/nanohub/comms.o` and
    `mediatek_modules/udc/crc32.o`. No other compile errors or link
    conflicts were reported. Fixed by `d4b776c`
    (`mediatek-modules-0002-udc-zprefix-symbols.patch`) adding `-DZ_PREFIX`
    to the UDC Kbuild so all zlib symbols are prefixed;
  - run `52271593685` (commit `d4b776c`, 7-patch set adding `-DZ_PREFIX` to
    UDC zlib) **compiled, linked and validated successfully**: build
    `build-status.txt=0` finished `2026-12-28T10:16:52Z` (`12m33s`, exit 0),
    validation `validation-status.txt=0` with 9 compatibility warnings, all
    six `mediatek_modules/udc` objects compiled and `mediatek_modules/udc/
    built-in.a` created, both `mtk_ion_compat` and UDC zlib built-in markers
    present in `Image`;
  - run `52278955055` (commit `ab4aa0e`, 8-patch set adding stock touch
    pinctrl states on `i2c0`) **compiled, linked and validated successfully**:
    build `build-status.txt=0` finished `2026-12-28T11:09:22Z` (wall
    `19m24s`, `build.sh` reported `19m15s`, exit 0), validation
    `validation-status.txt=0` with 9 compatibility warnings; built
    `mt6785.dtb` is 148,677 B with 639 nodes, 3,637 properties and 424 symbols,
    carrying the dual root compatible plus all seven stock touch pinctrl
    states on `i2c0`; `Image.gz` is 19,559,108 B; zero `.ko` files.
  - run `52295852587` (commit `435ea0c`, 9-patch set adding
    `device-modules-0004-mt6785-stock-overlay-fixup-nodes.patch`)
    **compiled, linked and validated successfully**: build
    `build-status.txt=0` finished `2026-12-28T12:49:16Z` (started
    `12:36:21Z`, exit 0), validation `validation-status.txt=0` with 15
    compatibility warnings; built `mt6785.dtb` is 152,619 B with 655 nodes,
    3,756 properties and 443 symbols, carrying the dual root compatible, all
    seven stock touch pinctrl states on `i2c0`, and all 18 added stock-overlay
    fixup labels (all 49 stock overlay fixup labels resolve); `Image.gz` is
    19,559,131 B; zero `.ko` files. Artifact hashes in §5.8.
  - run `52467784225` (commit `182917d`, 10-patch set adding
    `kernel-6.6-0004-dtbo-stock-layout.patch`) **compiled, linked and
    validated successfully**: `build-status.txt=0`,
    `validation-status.txt=0`, 12 compatibility warnings; `dtbo.img` is now
    8,388,608 B zero-padded in the stock compact layout
    (`entries_offset=32`, entry at offset `64`, logical `total_size=16,049`);
    built `mt6785.dtb` is 152,619 B; `Image.gz` is 19,557,821 B; zero `.ko`
    files. Artifact hashes in §5.9.
  - run `52495041550` (commit `6e504b7`, 11-patch set adding
    `device-modules-0005-mt6785-scp-dvfs-supplies.patch`) **compiled, linked
    and validated successfully**: `build-status.txt=0`,
    `validation-status.txt=0`, 12 compatibility warnings; built `mt6785.dtb`
    is 153,136 B with 657 nodes, 3,770 properties and 445 symbols, including
    the SCP DVFS `sshub` regulators and supplies; `Image.gz` is 19,557,376 B;
    zero `.ko` files. Artifact hashes in §5.10.
  - run `52498979003` (commit `ceee944`, 12-patch set adding
    `kernel-6.6-0005-enable-mtk-tee-logs.patch`) **compiled, linked and
    validated successfully**: build started `2026-12-29T10:18:04Z`,
    finished `10:43:37Z` (`25m27s`), `build-status.txt=0`;
    `validation-status.txt=0` with 12 compatibility warnings; built `.config`
    contains `CONFIG_MTK_GZ_LOG=y` and `CONFIG_MICROTRUST_TZ_LOG=y`;
    `System.map` contains `trusty_gz_log_probe`/`get_gz_log_buffer`;
    `Image.gz` is 19,560,952 B; `mt6785.dtb`/`dtbo.img`/`rosemary.dtbo`
    match run 15; zero `.ko` files. Artifact hashes in §5.11. Verifier-only
    commit `4cc1c41` adds the `System.map` probe requirement and passes local
    `--self-test` 25/25 against run 16 artifacts; no run-17 artifacts were
    retained because `ci-results` is force-pushed per run.
- **Device status:** no device was contacted; nothing was flashed, booted, or
  written to any partition. Bootability and ROM compatibility are **not**
  proven by compilation.

### Attempt history (actual GitHub Actions runs)

| Run | Commit | Result | Evidence |
|---|---|---|---|
| `52155220052` | `4cf9214c722` | failure | Early setup/workflow attempt, before MTK module tree staging was added; logs not retained in this workspace. |
| `52157549692` | `1ecc41b612d6` | failure (runner terminated) | Job `161282631733` started `2026-12-27T19:09:58Z`; compiled the kernel and linked `vmlinux.o`, ran `MODPOST` and started `BTF .btf.vmlinux.bin.o` at `20:03:29Z`. The runner then sent a shutdown signal and exited with code 143 at `20:19:47Z` (~69m49s). No compiler error was reported; BTF generation did not finish. The job was killed before the upload/publish steps, so no artifact or `ci-results` snapshot was produced. |
| `52163436220` | `4850ae99a8fc` | cancelled | Job `161309520323` started `20:19:52Z`; cancelled at `20:32:27Z` when the improved workflow was pushed with `cancel-in-progress: true`. Its always-steps ran and published a partial `ci-results` snapshot (build header/log only, no `build-status.txt`), confirming `ci-results` publishing works and recording the observed runner/toolchain. |
| `52167426421` | `9f5c1a0902ab` | **success** (cold ccache) | Job `161314452332` started `2026-12-27T20:32:37Z`; kernel build started `20:35:11Z` and finished `21:33:05Z` (`57m42s`, job wall time `1h00m46s`), exit `0`. `ci-results` updated at `21:33:39Z` (`ddc8e0d0d190`). No compiler/linker errors; `Image`, `Image.gz`, `System.map`, `.config`, `mt6785.dtb`, `rosemary.dtbo`, `dtbo.img` and other DTBs/DTBOs published. Post-job ccache save recorded a `148,742,233`-byte cache (`ccache-Linux-52167426421`). |
| `52175465525` | `760db27726a6` | **success** (warm ccache + validation) | Job `161340319874` started `2026-12-27T21:39:33Z`; upstream clone finished `21:42:07Z`, cache restored `21:42:10Z`, kernel build `21:42:10Z`–`22:01:30Z` (`19m11s`), exit `0`, `validation-status.txt` = `0`. `ci-results` commit `7063d0e0f5b3` at `22:01:39Z` includes `validation.txt`, `validation-status.txt` and refreshed artifacts. ccache: 4212/4216 cacheable hits (`99.91%`), only 4 misses; job wall time about 22 minutes. |
| `52262438433` | `1019f744185e` | **failure** (ION compile) | Job started `2026-12-28T09:05:00Z`; 2-patch remediation set applied (`device-modules-0001` old revision + `kernel-6.6-0001`). Build finished `09:19:12Z`, exit 1. Exactly 12 clang errors in `device-modules/drivers/dma-buf/heaps/mtk_ion_compat.c` lines 1524-1529 and 1607-1612: `no member named 'iova' in 'union ion_mm_union_native'/'union ion_mm_union_compat'` (union member is `get_iova`). No other compile errors. `build-status.txt=1`, `validation-status.txt=0` (validation skipped with message). Fixed by `e01e2ee`. |
| `52265116429` | `4e512ffbc233` | **compile success, validation script error** | Build started `2026-12-28T09:24:10Z`; 4-patch remediation set applied (ION compat driver + `mt6785.dts` stock compatible + AnyKernel3 guard + defconfig). Kernel build finished `09:38:03Z` in `13m47s`, exit 0, `build-status.txt=0`. `Image`, `Image.gz`, `System.map`, `.config`, DTBs/DTBOs and `dtbo.img` produced; `mtk_ion_compat` marker present in `Image`; `mt6785.dtb` root compatible `"mediatek,MT6785", "mediatek,mt6785"`. `validation-status.txt=1` because `scripts/verify-artifacts.py` line 518 threw `AttributeError: 'str' object has no attribute 'decode'` on root compatible parsing. ccache 4212/4217 hits (99.88%), 5 misses. Verifier fixed in `6b35308`; local re-run against these artifacts with the new UDC-marker check skipped (pre-UDC image) yielded exit 0 and 9 warnings. |
| `52268187431` | `6b3530802df4` | **failure (UDC link duplicate `crc32`)** | Build started `2026-12-28T09:42:54Z`; 6-patch set applied (adds built-in `mediatek_modules/udc` zlib + verifier fix; `mediatek-modules-0001` + `kernel-6.6-0003`). `adler32.o`, `crc32.o`, `zutil.o`, `deflate.o`, `trees.o`, `udc_lib_main.o` compiled with no errors or warnings, and ECCCI `udc/udc.o`/`port_udc.o` compiled. Build finished `09:52:18Z` exit 1 at final `LD vmlinux.o`: `duplicate symbol: crc32` between `kernel_device_modules-6.6/drivers/misc/mediatek/sensor/1.0/sensorHub/nanohub/comms.o` and `mediatek_modules/udc/crc32.o`. `build-status.txt=1`, `validation-status.txt=0` (skipped). ccache 4193/4201 hits (99.81%), 8 misses. Fixed by `d4b776c` adding `-DZ_PREFIX`. |
| `52271593685` | `d4b776c43821` | **success (compile + link + validation)** | Build started `2026-12-28T10:04:11Z`; 7-patch remediation set applied (all 7 patches verified, hashes in `remediation-patches.sha256`). Kernel build finished `10:16:52Z` in `12m33s`, exit 0, `build-status.txt=0`; `validation-status.txt=0`, `STATIC VALIDATION PASSED (format/config only; boot compatibility NOT proven)` with 9 compatibility warnings. All UDC zlib objects (`adler32.o`, `crc32.o`, `zutil.o`, `deflate.o`, `trees.o`, `udc_lib_main.o`) compiled and `mediatek_modules/udc/built-in.a` created; `Image` contains both `mtk_ion_compat` and MTK UDC zlib built-in markers; `.config` has `CONFIG_MTK_ION_COMPAT=y`; `mt6785.dtb` root compatible `"mediatek,MT6785", "mediatek,mt6785"`; 0 `.ko` files. ccache 4213/4223 hits (99.76%), 10 misses. Artifact hashes in §5.6. |
| `52278955055` | `ab4aa0e3c4fc` | **success (compile + link + validation)** | Build started `2026-12-28T10:49:58Z`; 8-patch remediation set applied (all 8 verified, adding `device-modules-0003-mt6785-touch-pinctrl.patch` and verifier/apply-script checks). Kernel build finished `11:09:22Z` (wall `19m24s`; `build.sh` reported built in `19m15s`), exit 0, `build-status.txt=0`; `validation-status.txt=0` with 9 compatibility warnings. Built `mt6785.dtb` is 148,677 B, 639 nodes, 3,637 properties, 424 symbols; root compatible `"mediatek,MT6785", "mediatek,mt6785"`; `i2c0` has all seven stock touch pinctrl names and six verified state phandles/pinmux values; `rosemary.dtbo`/`dtbo.img` unchanged; 0 `.ko` files. ccache 4219/4223 hits (99.91%), 4 misses. Artifact hashes in §5.7. |
| `52295852587` | `435ea0cbf6ca` | **success (compile + link + validation)** | Build started `2026-12-28T12:36:21Z`; 9-patch remediation set applied (all 9 verified, adding `device-modules-0004-mt6785-stock-overlay-fixup-nodes.patch`). Kernel build finished `12:49:16Z`, exit 0, `build-status.txt=0`; `validation-status.txt=0` with 15 compatibility warnings. Built `mt6785.dtb` is 152,619 B, 655 nodes, 3,756 properties, 443 symbols; root compatible `"mediatek,MT6785", "mediatek,mt6785"`; `i2c0` has all seven stock touch pinctrl names/six states; all 18 added stock-overlay fixup labels resolve and all 49 stock overlay fixup labels now exist in the base; `rosemary.dtbo`/`dtbo.img` unchanged; 0 `.ko` files. Artifact hashes in §5.8. |
| `52467784225` | `182917d` | **success (compile + link + validation)** | 10-patch remediation set applied (adds `kernel-6.6-0004-dtbo-stock-layout.patch`); `build-status.txt=0`, `validation-status.txt=0`, 12 compatibility warnings; `dtbo.img` 8,388,608 B zero-padded in the stock compact layout (`entries_offset=32`, entry at offset 64, logical `total_size=16,049`); `dtbo.img`/`rosemary.dtbo` identities unchanged from run 12; `mt6785.dtb` 152,619 B; `Image.gz` 19,557,821 B; 0 `.ko` files. Artifact hashes in §5.9. |
| `52495041550` | `6e504b7` | **success (compile + link + validation)** | 11-patch remediation set applied (adds `device-modules-0005-mt6785-scp-dvfs-supplies.patch`); build started `2026-12-29T09:54:02Z`, finished `10:06:21Z` (`12m15s`), exit 0; `build-status.txt=0`, `validation-status.txt=0` with 12 compatibility warnings; `mt6785.dtb` 153,136 B, 657 nodes, 3,770 properties, 445 symbols with SCP DVFS sshub regulators/supplies; `Image.gz` 19,557,376 B; `dtbo.img`/`rosemary.dtbo` unchanged; 0 `.ko` files. Artifact hashes in §5.10. |
| `52498979003` | `ceee944` | **success (compile + link + validation)** | 12-patch remediation set applied (adds `kernel-6.6-0005-enable-mtk-tee-logs.patch`); build started `2026-12-29T10:18:04Z`, finished `10:43:37Z` (`25m27s`), exit 0; `build-status.txt=0`, `validation-status.txt=0` with 12 compatibility warnings; built `.config` has `CONFIG_MTK_GZ_LOG=y`/`CONFIG_MICROTRUST_TZ_LOG=y`, `System.map` has `trusty_gz_log_probe`/`get_gz_log_buffer`; `Image.gz` 19,560,952 B; `mt6785.dtb`/`dtbo.img`/`rosemary.dtbo` match run 15; 0 `.ko` files. Artifact hashes in §5.11. |

### Build-time changes made after the 70-minute runner termination

The first full attempt showed that object compilation and `vmlinux.o` linking
succeeded, but DWARF/BTF generation pushed the job past the observed runner
lifetime. The workflow was revised in project commit `9f5c1a0` without
modifying upstream repositories:

- Cloud-only defconfig override via `scripts/prepare-cloud-toolchain.sh`:
  `CONFIG_DEBUG_INFO_NONE=y`, with `DEBUG_INFO_DWARF5`,
  `DEBUG_INFO_BTF`, `DEBUG_INFO_COMPRESSED_ZSTD`, and
  `MODULE_ALLOW_BTF_MISMATCH` disabled. This affects debug metadata only (not
  runtime drivers, LTO/CFI, or KSU); BTF/DWARF are not required for compile
  validation. The exact override list is printed into `build-header.txt`.
- Persistent `ccache` cache (`~/.cache/ccache`, max 3 GiB) via GitHub Actions
  cache; `CLANG_DIR` points to wrapper scripts that invoke
  `ccache /usr/bin/clang` and `ccache /usr/bin/clang++`.
- Deterministic `KBUILD_BUILD_TIMESTAMP` from the pinned kernel commit date,
  plus fixed build user/host, improving cache reuse and reproducibility.
- `concurrency.cancel-in-progress: true` cancels superseded runs.
- Documentation-only pushes (`reports/**`, `TODO.md`, `work/manifest.lock.md`,
  `*.md`) no longer trigger expensive kernel builds.
- `ccache-stats.txt` is recorded with build logs/artifacts.

### Post-run improvements (validated in run 52175465525)

After run `52167426421`, the workflow was updated in commit `760db27` to:

- Use `actions/cache/restore@v4` plus an explicit `actions/cache/save@v4`
  step (`if: always()`) so the compiler cache is saved before validation and
  publishing, using a key that includes `run_attempt` for rerun safety.
- Run `scripts/verify-artifacts.py` in the workflow and publish
  `validation.txt` / `validation-status.txt`.
- Fail the job when static validation fails.

Run `52175465525` confirmed all three changes:

- The saved ccache was restored in 3 seconds (`21:42:07Z`–`21:42:10Z`).
- Compile phase ccache statistics: 4216 cacheable calls, **4212 hits
  (99.91%)**, 4 misses (0.09%), 1859 uncacheable calls; cache size 0.2 GB /
  3.0 GB (7.5%). Build time dropped from `57m42s` to `19m11s` (~3x faster).
- `validation-status.txt` is `0` and `validation.txt` is published on
  `ci-results`; the job's enforce step succeeded.

The validation run still produces the expected compatibility warnings for
the stock-vs-6.6 DTS/DTBO differences (see §5.4). No local compilation is
used as a substitute for cloud execution.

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
kernel compilation or packaging in this run. `source-manifest.txt` in
`ci-results` confirms all checked-out SHAs and staged symlinks.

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
3. **Configure and compile** with system Ubuntu Clang (`CLANG_DIR` points to
   ccache wrapper scripts wrapping `/usr/bin/clang` and `/usr/bin/clang++`;
   `GCC64_DIR`/`GCC32_DIR` set to nonexistent paths so `build.sh` selects
   full Clang/LLVM mode):
   ```bash
   export OUT="$GITHUB_WORKSPACE/out"
   export LOG="$OUT/build.log"
   export JOBS="$(nproc)"
   export CLANG_DIR="$GITHUB_WORKSPACE/.toolchain-bin"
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
6. **Validate and publish results branch** (`ci-results`, force-pushed with
   workflow `GITHUB_TOKEN`, top-level `permissions: contents: write`):
   `scripts/verify-artifacts.py` runs before upload/publish; `latest/`
   contains `build.log`, `build-header.txt`, `build-status.txt`,
   `validation.txt`, `validation-status.txt`, `clone.log`, `toolchain.txt`,
   `ccache-stats.txt`, `artifacts.sha256`, `work/source-manifest.txt`, and
   `artifacts/`.
7. **Enforce build result**: job fails if `build-status.txt` or
   `validation-status.txt` is not `0`.

## 4. Target kernel configuration (from rosemary_66_defconfig)

- `CONFIG_KSU=y`; `drivers/Kconfig` sources `drivers/kernelsu/Kconfig`;
  `drivers/Makefile` builds `kernelsu/` via symlink to pinned KernelSU-Next.
- `CONFIG_LTO_CLANG_THIN=y`, `CONFIG_CFI_CLANG=y` (not permissive),
  `CONFIG_SHADOW_CALL_STACK=y`.
- Cloud compile override: `CONFIG_DEBUG_INFO_NONE=y`; no
  `CONFIG_DEBUG_INFO_BTF`; `DEBUG_INFO_DWARF5`, `DEBUG_INFO_COMPRESSED_ZSTD`
  and `MODULE_ALLOW_BTF_MISMATCH` disabled.
- `CONFIG_MODULES=y`, `CONFIG_MODVERSIONS=y`, `CONFIG_MODULE_SIG=y`,
  `CONFIG_MODULE_SIG_ALL=y`, `CONFIG_MODULE_SIG_PROTECT=y`,
  `CONFIG_MODULE_SIG_FORCE` not set; zero `=m` options in the built `.config`
  (all enabled drivers built-in).
- MTK connectivity built-in via `CONFIG_WLAN_DRV_BUILD_IN=y`,
  `CONFIG_MTK_COMBO=y`, `CONFIG_MTK_COMBO_CHIP_CONSYS_6785=y`,
  Wi-Fi/BT/GPS/FM symbols; built-in FPSGO v3 (`CONFIG_MTK_FPSGO_V3=y`);
  ECCCI (`CONFIG_MTK_ECCCI_DRIVER=y`).
- Device modules integrated via `CONFIG_DEVICE_MODULES_ALLOW_BUILTIN=y` and
  `KCONFIG_EXT_PREFIX=kernel_device_modules-6.6/`.

## 5. Actual cloud build results

### 5.1 Build and toolchain

- First successful run `52167426421` `build-header.txt`: build started
  `2026-12-27T20:35:11Z`; project commit
  `9f5c1a0902abd517a6a781221879a7bbf4eb1c81`; kernel source commit
  `2e2a4183fe1a63d1fd0f714d0f830cb951de5010`; command
  `bash /home/runner/work/Kernel6.6/Kernel6.6/work/upstream/kernel-6.6/build.sh -c -k`;
  `KBUILD_BUILD_TIMESTAMP=2026-12-27T22:11:39+07:00`.
- Validation run `52175465525` `build-header.txt`: build started
  `2026-12-27T21:42:10Z`; project commit
  `760db27726a64feff112c33d83f02ddd792ac4c8`; same pinned kernel/module
  commits and `KBUILD_BUILD_TIMESTAMP=2026-12-27T22:11:39+07:00`. The
  workflow ran `validation.txt` and wrote `validation-status.txt=0`.
- Toolchain: Ubuntu `clang 18.1.3 (1ubuntu1)`, `Ubuntu LLD 18.1.3`,
  `pahole v1.25`, GNU Make 4.3; runner 2 CPU, 7.7 GiB RAM.
- `build.log`: no compiler/linker errors, no `No rule to make`, no
  out-of-space or OOM kill; `MODPOST vmlinux.symvers` succeeded.
  - 121 compiler/linker warning lines (including 2 `ld.lld` stack-frame-size
    warnings and ordinary unused-variable/format warnings).
  - 251 DTC warnings, mostly in `lamu`/`lamulite`/`mt6768` overlays
    (`reg_format`, `avoid_default_addr_size`, etc.), plus the `mt6785`/`rosemary`
    DTB warnings; 2 Kconfig `CAN_RX_OFFLOAD` unmet-dependency warnings.
  - `Image`, `vmlinux`, kallsyms and DTBs/DTBOs were produced; build finished
    `2026-12-27T21:33:05Z` with exit `0`, reported `57m 42s`.
- `ccache-stats.txt` after the cold-cache build: 6075 calls, 4216 cacheable
  (69.40%), 130 hits (3.08%), 4086 misses (96.92%), 1859 uncacheable
  (30.60%); local cache 0.2 GB / 3.0 GB. The post-job cache save created
  `ccache-Linux-52167426421` (`148,742,233` bytes), which later cloud runs
  can restore.
- Warm-cache validation run `52175465525`: 6075 calls, 4216 cacheable
  (69.40%), **4212 hits (99.91%)**, 4 misses (0.09%), 1859 uncacheable
  (30.60%); local cache 0.2 GB / 3.0 GB (7.50%). Build time `19m11s`; the
  workflow also ran static validation and published `validation.txt`.

### 5.2 Published artifacts and SHA-256

From `ci-results` (`latest/artifacts.sha256`, updated from run `52175465525`):

| Artifact | Size (bytes) | SHA-256 |
|---|---:|---|
| `Image` | 49,388,032 | `5c0b9fb22d46b05ad4a0994e10137e7f8631dea85b8cfd76c628d2b6f1c6d3fa` |
| `Image.gz` | 19,532,319 | `f8f0f251c3f60d71c24f856a0229506e80b0f5f3e3eb229825806bf7c896fa9d` |
| `System.map` | 7,374,959 | `6637f212ee306add68253af1eb7072de916b119303c05f41f1db61d9337bb3f3` |
| `.config` | 247,382 | `fffce849142becd65c0dd37e865199b693457727146ea34a97688bb26a485a7e` |
| `mt6785.dtb` | 147,534 | `17da9d5b993a4dde54abcc49f6b127d09bb7fac59a09f8eaedfe0ae0c03aa960` |
| `rosemary.dtbo` | 15,985 | `d9390f58317da170ee6b97ba6b41775a8ac6b039d227bd5fbe5df95c2b0c18ff` |
| `dtbo.img` | 18,432 | `b9ef9c3d086db823032aed700955a37c1bd2c6dbbd268c3dafb718427870f3b0` |
| `lamu.dtbo` | 117,108 | `45d85c4cca51cc5b95a24a85d20cec3d2d624bf96c7d9b2233b6fb746900f121` |
| `lamulite.dtbo` | 117,112 | `cf8403e862e2f064adfe243f54e59f57f123353082ec3ade56de2501619f4db6` |
| `mt6768.dtb` | 145,030 | `d80c5958bd23a5e5d2f939aec4813a031713bd079180f7334e2f943529505557` |

`Module.symvers` is absent from the published snapshot: `build.sh -c -k`
builds `Image.gz` and `dtbs`, not a loadable module target, and the built
`.config` has zero `=m` entries; zero `.ko` files were produced under `out/`.

**Run-to-run reproducibility caveat:** between runs `52167426421` and
`52175465525` the DTBs, DTBOs, `dtbo.img` and `.config` are byte-identical
(same SHA-256), but `Image`, `Image.gz` and `System.map` differ (same sizes;
`Image.gz` 19,533,111 vs 19,532,319 bytes). `System.map` differences include
ThinLTO internal `.str.*.llvm.*` symbol names/addresses. Bit-for-bit
reproducible kernel images are therefore **not yet demonstrated**; both builds
still pass all static format/config checks.

### 5.3 Static inspection of built outputs

- **Image header:** ARM64 Image magic `ARM\x64` at offset 56; `Image.gz`
  decompresses byte-for-byte to `Image` (49,388,032 bytes).
- **Kernel banner:** at image offset `0x20216e8`:
  `Linux version 6.6.144-android15-8-rosemary-g2e2a4183fe1a-dirty (NBKERNEL@github-actions) (Ubuntu clang version 18.1.3 (1ubuntu1), Ubuntu LLD 18.1.3) # SMP PREEMPT 2026-12-27T22:11:39+07:00`.
  The `-dirty` suffix is from the cloud-only defconfig debug-info override on
  the runner; it is not an upstream commit or release artifact.
- **`mt6785.dtb`:** valid FDT, 147,534 bytes, root
  `model = "MediaTek MT6785"`, `compatible = "mediatek,mt6785"` (lowercase),
  3,607 properties, zero overlay fragments. Stock base FDT is 168,385 bytes
  with 3,932 properties and declares uppercase `model = "MT6785"`,
  `compatible = "mediatek,MT6785"` — still a compatibility warning.
- **`rosemary.dtbo`:** valid FDT, 15,985 bytes, 14 `fragment@` nodes /
  14 `__overlay__` nodes, 255 property entries. Stock appended overlay FDT is
  50,448 bytes with 74 `fragment@` / 74 `__overlay__` nodes (148 total node
  names), so board content still differs significantly.
- **`dtbo.img`:** valid DT table header `magic=0xd7b7ab1e total_size=18432
  header_size=32 entry_size=32 count=1 entries_offset=32 page_size=2048
  version=0`; entry 0 is size `15985`, offset `2048`, id `0`, rev `0`, and its
  SHA-256 matches `rosemary.dtbo`. This differs from stock `dtbo.img`
  (`total_size=50512`, entry size `50448` at offset `64`, page size `2048`,
  version `0`, inside an 8 MiB partition image); bootloader acceptance of the
  generated layout is unverified.
- **Size observation:** `Image.gz` is 19,532,319 bytes in the validation run
  (19,533,111 in the first run) versus the supplied custom boot image's
  16,670,459-byte kernel section; boot partition fit and boot-image repacking
  are not verified.

### 5.4 Validation script

`scripts/verify-artifacts.py` checks required artifact presence, gzip
round-trip, ARM64 magic, Linux 6.6 banner, expected config options, FDT
parsing, overlay target/fixup resolution against base `__symbols__`, DT table
parsing, `dtbo.img` blob identity, secure DMA-heap DT registration, stock
DTBO layout differences, boot v2 fit arithmetic with the stock
ramdisk/DT-table reference, and absence of built `.ko` files. The original
version passed locally on exported run `52167426421` artifacts and
in-workflow in run `52175465525` (`validation-status.txt=0`,
`validation.txt` shows `STATIC VALIDATION PASSED (format/config only; boot
compatibility NOT proven)`).

The extended verifier was re-tested locally against the exported run
`52175465525` artifacts in an `out/`-style layout; it exited 0 with 9
compatibility warnings. After remediation patches, the verifier also checks
`CONFIG_MTK_ION_COMPAT=y`, the `mtk_ion_compat` marker in `Image`, the
`mt6785.dts`/DTB dual root compatible (`"mediatek,MT6785", "mediatek,mt6785"`),
the restored `mt6785.dtsi` touch pinctrl states on `i2c0` (source strings and
built DTB node names/pinmux/flags/phandle targets),
safe AnyKernel3 `build.sh` markers, and the built-in MTK UDC (`udc_lib`)
rules plus `udc lib init` marker in `Image`.

For run `52265116429` (`4e512ff`), the in-workflow static verifier aborted at
line 518 (`prop_strings` already returned `str`, but the code called
`.decode()`); this was a verifier-only bug, not a compile/artifact failure.
Commit `6b35308` fixed it. Local re-run of the fixed verifier against the
exported `52265116429` artifacts (pre-UDC image, with only the new UDC marker
check disabled) exited 0 with 9 compatibility warnings:

- 18 stock overlay target labels absent from new base;
- missing secure DMA heaps `mtk_2d_fr_region` (+aligned),
  `mtk_prot_page-uncached`, `mtk_wfd_page-uncached`;
- ION compat limitations: secure INIT_ZERO, SYS_GET_PHYS, MM config/IOVA and
  USE_PA cache sync explicit errors; 2D_FR/prot-page/wfd-page heaps unbacked;
- `mtk_svp_page-uncached` registered from DT but no `ssheap` platform node, so
  page-based secure allocations fail;
- `CONFIG_MTK_CAM_SECURITY_SUPPORT` unset (2D_FR SSMR enable off);
- TUI driver disabled (secure TUI needs device test);
- `dtbo.img` total size / entry size / entry offset differ from stock;
- new `Image.gz` exceeds stock kernel section (7,708,672 B boot-partition
  headroom remains with stock ramdisk/DT table; repack unverified);
- zero built `.ko` files.

The root-compatible warning is gone in the `52265116429` artifacts. The
post-UDC cloud run `52268187431` (`6b35308`) failed at final link
(duplicate `crc32` with nanohub `comms.o`); `d4b776c` added `-DZ_PREFIX` to the
UDC Kbuild, and run `52271593685` (`d4b776c`) then completed compile, link and
static validation successfully with the same 9 compatibility warnings and both
ION and UDC built-in markers in `Image`.

### 5.5 Remediation artifact snapshot (run `52265116429`, commit `4e512ff`)

Run `52265116429` applied the 4-patch remediation set (ION compat driver and
defconfig enablement, stock `mt6785` root compatible, safe AnyKernel3 guard;
hashes recorded in `remediation-patches.sha256`) and compiled/linked
successfully (`build-status.txt=0`, build `13m47s`, ccache 4212/4217 hits
`99.88%`). Published artifacts:

| Artifact | Size (bytes) | SHA-256 |
|---|---:|---|
| `Image` | 49,388,032 | `a98044b34d21e9819278e03d30e56b6636f0e535b45352d057773c3770d0b242` |
| `Image.gz` | 19,537,797 | `644ba50833233176f4b94e742f559b10d5a3742f8b52b9edfb685aa4852726fe` |
| `System.map` | 7,375,995 | `41f0aae3bc0bd08097da5edeb35fd693845c5aa8dc973c0301983d6d99368a26` |
| `.config` | 247,406 | `7e6fdafc8437d79e5f8f14d57279ec9e58eb87bbf4fa87ff704e92eb54c909bb` |
| `mt6785.dtb` | 147,550 | `af4f932514d9a259fe9bd20eaa37586c56282dd75b49148cea5ecf1521580e49` |
| `rosemary.dtbo` | 15,985 | `d9390f58317da170ee6b97ba6b41775a8ac6b039d227bd5fbe5df95c2b0c18ff` |
| `dtbo.img` | 18,432 | `b9ef9c3d086db823032aed700955a37c1bd2c6dbbd268c3dafb718427870f3b0` |

- `Image` contains the `mtk_ion_compat` marker; `.config` contains
  `CONFIG_MTK_ION_COMPAT=y`, `CONFIG_COMPAT=y`,
  `CONFIG_DEVICE_MODULES_ALLOW_BUILTIN=y`.
- `mt6785.dtb` root compatible is `"mediatek,MT6785", "mediatek,mt6785"`
  (both strings; stock first).
- `Image.gz` is 19,537,797 bytes; boot v2 arithmetic with the stock
  ramdisk/DT-table reference leaves 7,708,672 B headroom under 64 MiB, but
  repacking/bootloader acceptance is unverified.
- Validation script exited 1 due only to the `prop_strings` `.decode()` bug
  fixed in `6b35308`.

Cloud run `52268187431` (`6b35308`, built-in MTK UDC zlib rules/marker and
verifier fix) compiled the UDC zlib objects cleanly but failed at final link
with duplicate `crc32` (nanohub `comms.o` vs `mediatek_modules/udc/crc32.o`).
Commit `d4b776c` added `mediatek-modules-0002-udc-zprefix-symbols.patch`
(`-DZ_PREFIX` in `udc/Kbuild`, SHA-256
`0850baf4ec86554c1c4ad8aac36d191a1607c4d0bd13b2d89b862928d314635e`). Cloud run
`52271593685` (`d4b776c`) then passed compile, link and validation
(`build-status.txt=0`, `validation-status.txt=0`), linking the UDC zlib objects
into `built-in.a` and embedding both the `mtk_ion_compat` and MTK UDC zlib
built-in markers in `Image`.

### 5.6 Remediation artifact snapshot (run `52271593685`, commit `d4b776c`)

Run `52271593685` applied all 7 remediation patches (hashes in
`remediation-patches.sha256`) and completed compile/link/validation:

| Artifact | Size (bytes) | SHA-256 |
|---|---:|---|
| `Image` | 49,453,568 | `83ccd855c3f2f2dea61ae437a641e8a8b0a68298b9b96bf778b1f61c6067a19c` |
| `Image.gz` | 19,559,175 | `accab63d4f419615909d04af9eddf24f6d3218c1f08aaf1f2c61ba27744a037e` |
| `System.map` | 7,378,798 | `45e39edb575a7abe9d9c3eb9d50ff3d9c7b7d8338e641b0ebf0767ec97439985` |
| `.config` | 247,406 | `7e6fdafc8437d79e5f8f14d57279ec9e58eb87bbf4fa87ff704e92eb54c909bb` |
| `mt6785.dtb` | 147,550 | `af4f932514d9a259fe9bd20eaa37586c56282dd75b49148cea5ecf1521580e49` |
| `rosemary.dtbo` | 15,985 | `d9390f58317da170ee6b97ba6b41775a8ac6b039d227bd5fbe5df95c2b0c18ff` |
| `dtbo.img` | 18,432 | `b9ef9c3d086db823032aed700955a37c1bd2c6dbbd268c3dafb718427870f3b0` |

- Validation: 9 compatibility warnings; `validation-status.txt=0`; zero built
  `.ko` files; `CONFIG_MTK_ION_COMPAT=y`; `Image` has both `mtk_ion_compat` and
  MTK UDC zlib built-in markers; `mt6785.dtb` root compatible remains
  `"mediatek,MT6785", "mediatek,mt6785"`.
- Boot-fit arithmetic: `Image.gz` 19,559,175 bytes exceeds the stock kernel
  section by 2,888,716 bytes; with the stock ramdisk/DT-table reference,
  aligned end 59,422,720 bytes leaves 7,686,144 bytes (7.330 MiB) headroom
  under 64 MiB. Repacking/bootloader acceptance and all device runtime behavior
  remain unverified (`NEEDS_DEVICE_TEST`).
- DTBO layout warnings unchanged (total size 18,432 vs stock 50,512; entry
  size 15,985 vs 50,448; entry offset 2,048 vs 64; not padded to 8 MiB).
- Fingerprint/touch artifact checks: `.config` has `CONFIG_FPC_FINGERPRINT=y`,
  `CONFIG_GOODIX_FINGERPRINT=y`, `CONFIG_DEVICE_MODULES_SPI_MT65XX=y`,
  `CONFIG_TOUCHSCREEN_FOCALTECH_FT3418=y`,
  `CONFIG_TOUCHSCREEN_GOODIX_GT9886=y`,
  `CONFIG_TOUCHSCREEN_XIAOMI_TOUCHFEATURE=y` and
  `CONFIG_MTK_FINGERPRINT_SUPPORT=y`; `System.map` contains `fpc_sensor_init`,
  `mtk6765_probe`, `gf_init`, `gf_probe`, `goodix_i2c_probe`,
  `goodix_ts_probe`, `ft3418_probe`, `xiaomi_touch_probe`, `spi_fingerprint`,
  `fpc1022_fp_exist` and `goodix_fp_exist`; built `mt6785.dtb` has
  `fpc_tee@0` (`fpc,fpc_spi`), `fpsensor_fp_eint`, `fpsensor_finger`
  (`mediatek,fingerprint`, `mediatek,goodix-fp`) with `VFP-supply` and
  `fpsensor_fpc_rst_low/high`. Runtime probe/HAL behavior remains
  `NEEDS_DEVICE_TEST`.
- `Image`/`Image.gz`/`System.map` remain not bit-reproducible across runs due
  to ThinLTO; DTB/DTBO and `.config` identities match the previous run.

### 5.7 Remediation artifact snapshot (run `52278955055`, commit `ab4aa0e`)

Run `52278955055` applied all 8 remediation patches (including
`device-modules-0003-mt6785-touch-pinctrl.patch`, SHA-256
`f2538c38c33e70b06191757159e34ee33caa2b294f5880734a5a9c7bb919f8b6`) and
completed compile/link/validation:

| Artifact | Size (bytes) | SHA-256 |
|---|---:|---|
| `Image` | 49,453,568 | `23eb5d74252b878bd9e669a02190c75a4776ea514269b0a587541dd83640e502` |
| `Image.gz` | 19,559,108 | `c47e9ddb84e1278fc5726c9b34d6e7018f74be5304ba419206fff2a35dd9426e` |
| `System.map` | 7,378,798 | `844016758a05b7dd1a51e47c7678b11cd635fcc3e99ad5d6520482f6a4d26ecc` |
| `.config` | 247,406 | `7e6fdafc8437d79e5f8f14d57279ec9e58eb87bbf4fa87ff704e92eb54c909bb` |
| `mt6785.dtb` | 148,677 | `a1605b08859fd8829ba9e4f421e22e9e690a6bcab16fd40f4b2bde2b1597d385` |
| `rosemary.dtbo` | 15,985 | `d9390f58317da170ee6b97ba6b41775a8ac6b039d227bd5fbe5df95c2b0c18ff` |
| `dtbo.img` | 18,432 | `b9ef9c3d086db823032aed700955a37c1bd2c6dbbd268c3dafb718427870f3b0` |

- Validation: 9 compatibility warnings; `validation-status.txt=0`; zero built
  `.ko` files; `CONFIG_MTK_ION_COMPAT=y`; `Image` has both `mtk_ion_compat` and
  MTK UDC zlib built-in markers.
- Built `mt6785.dtb`: 639 nodes, 3,637 properties, 424 symbols; root
  compatible `"mediatek,MT6785", "mediatek,mt6785"`; `/soc/i2c@11007000`
  `pinctrl-names` = `default,ts_int_active,ts_reset_active,ts_int_suspend,ts_reset_suspend,ts_i2c_mode,ts_eint_high`;
  `pinctrl-0` -> `i2c0-pins`; `pinctrl-1`..`6` resolve to
  `/soc/pinctrl@10005000/ts_*` nodes with pinmux `0x100`/`0x200`/`0x3301`/`0x3401`
  and stock flags (`input-enable` + `bias-pull-up`, `output-high`, `output-low`).
- `rosemary.dtbo` and `dtbo.img` are byte-identical to run `52271593685`
  (same SHA-256); `.config` is also identical.
- Boot-fit arithmetic: `Image.gz` 19,559,108 bytes exceeds the stock kernel
  section by 2,888,649 bytes; with the stock ramdisk/DT-table reference,
  aligned end 59,422,720 bytes leaves 7,686,144 bytes (7.330 MiB) headroom
  under 64 MiB. Repacking/bootloader acceptance and all device runtime behavior
  remain unverified (`NEEDS_DEVICE_TEST`).
- `Image`/`Image.gz`/`System.map` remain not bit-reproducible across runs
  (ThinLTO internal symbol/address differences), while `mt6785.dtb` changed
  only due to the six added touch pinctrl states (148,677 B vs 147,550 B).

### 5.8 Remediation artifact snapshot (run `52295852587`, commit `435ea0c`)

Run `52295852587` applied all 9 remediation patches (including
`device-modules-0004-mt6785-stock-overlay-fixup-nodes.patch`, SHA-256
`bfb8d7d085aedb8f444084a92eca3c22042b36d935d64600022dd26fb94da1e0`) and
completed compile/link/validation:

| Artifact | Size (bytes) | SHA-256 |
|---|---:|---|
| `Image` | 49,453,568 | `3deaa072b204f949a3418f3b643cdb9bd5c0cd2d514214535f152d57975b2a6e` |
| `Image.gz` | 19,559,131 | `21fefd2c74802bf5a473ffbb0f7b61a237800af44e985f2b0eb4dfefbc9ab6a3` |
| `System.map` | 7,378,798 | `45e39edb575a7abe9d9c3eb9d50ff3d9c7b7d8338e641b0ebf0767ec97439985` |
| `.config` | 247,406 | `7e6fdafc8437d79e5f8f14d57279ec9e58eb87bbf4fa87ff704e92eb54c909bb` |
| `mt6785.dtb` | 152,619 | `5cd557ffa95033e6e05426c6232b572ba159fc0cecdcae9e82c4f092171878ff` |
| `rosemary.dtbo` | 15,985 | `d9390f58317da170ee6b97ba6b41775a8ac6b039d227bd5fbe5df95c2b0c18ff` |
| `dtbo.img` | 18,432 | `b9ef9c3d086db823032aed700955a37c1bd2c6dbbd268c3dafb718427870f3b0` |
| `lamu.dtbo` | 117,108 | `45d85c4cca51cc5b95a24a85d20cec3d2d624bf96c7d9b2233b6fb746900f121` |
| `lamulite.dtbo` | 117,112 | `cf8403e862e2f064adfe243f54e59f57f123353082ec3ade56de2501619f4db6` |
| `mt6768.dtb` | 145,030 | `d80c5958bd23a5e5d2f939aec4813a031713bd079180f7334e2f943529505557` |

- Validation: 15 compatibility warnings; `validation-status.txt=0`; zero built
  `.ko` files; `CONFIG_MTK_ION_COMPAT=y`; both `mtk_ion_compat` and MTK UDC
  zlib built-in markers present in `Image`.
- Built `mt6785.dtb`: 655 nodes, 3,756 properties, 443 symbols, 107 root
  children; root compatible `"mediatek,MT6785", "mediatek,mt6785"`; `/soc/i2c@11007000`
  retains all seven stock touch pinctrl names and six verified state
  phandles/pinmux values; all 18 added stock overlay fixup labels resolve and
  all 49 stock overlay fixup labels resolve against the new base.
- Added by patch 0004: 12 root nodes (`dsi_te`, `gpio_usage_mapping`,
  `irq_nfc`, `irtx_pwm`, `msdc1_ins`, `pmic_clock_buffer_ctrl`, `smart_pa`,
  `subpmic_pmu_eint`, `tcpc_pd`, `thermal_message`, `touch`, `xiaomi_touch`),
  `i2c1_pins`/`i2c1`/`i2c8`, and label aliases `main_pmic`, `mt6360_pmu`,
  `mt_pmic_vfp_ldo_reg`, `mt_pmic_vtp_ldo_reg`. Base values use 6.6 two-cell
  pio interrupts; remaining stock-overlay collisions are documented in
  `reports/DTB_DTBO_PARITY.md`.
- `rosemary.dtbo` and `dtbo.img` remain byte-identical to runs `52271593685`
  and `52278955055`; `.config` is identical to run `52278955055`.
- Boot-fit arithmetic: `Image.gz` 19,559,131 bytes exceeds the stock kernel
  section (16,670,459 B) by 2,888,672 bytes; with the stock ramdisk/DT-table
  reference, ramdisk offset 19,562,496, DT table offset 59,252,736, aligned end
  59,422,720 bytes, and 7,686,144 bytes (7.330 MiB) headroom under 64 MiB.
  Repacking/bootloader acceptance and all device runtime behavior remain
  unverified (`NEEDS_DEVICE_TEST`).
- Static verifier self-test (`--self-test`) passes all 18 fixtures (baseline
  plus 17 negative/mutation fixtures); details in
  `reports/DTB_DTBO_PARITY.md`.

### 5.9 Remediation artifact snapshot (run `52467784225`, commit `182917d`)

Run `52467784225` applied all 10 remediation patches (adding
`kernel-6.6-0004-dtbo-stock-layout.patch`, SHA-256
`e847e2a51bca710e36555b26435aa3858441e9fc0c8f2490f8f9ab967b4dbdbc`) and
completed compile/link/validation:

| Artifact | Size (bytes) | SHA-256 |
|---|---:|---|
| `Image` | 49,453,568 | `fc49a3a9130cb3e3c37e2d699f66f4b0ed438462cc1b9ab047544e1c1667b317` |
| `Image.gz` | 19,557,821 | `5b3da0f1fcff1e1e076fea57964d0195447fba98dc942f8afcc1e68e1a7668ea` |
| `System.map` | 7,378,798 | `1508342e09db52cd801ea26acb21d2efc471a617b8168857e6a1f704c4699665` |
| `.config` | 247,406 | `7e6fdafc8437d79e5f8f14d57279ec9e58eb87bbf4fa87ff704e92eb54c909bb` |
| `mt6785.dtb` | 152,619 | `5cd557ffa95033e6e05426c6232b572ba159fc0cecdcae9e82c4f092171878ff` |
| `rosemary.dtbo` | 15,985 | `d9390f58317da170ee6b97ba6b41775a8ac6b039d227bd5fbe5df95c2b0c18ff` |
| `dtbo.img` | 8,388,608 | `5a3ee484c5791401c343c43dc7ba91ccf9c5005977c19181428a6d2cc04b4bfa` |

- Validation: 12 compatibility warnings; `validation-status.txt=0`; zero built
  `.ko` files; `CONFIG_MTK_ION_COMPAT=y`; both `mtk_ion_compat` and MTK UDC
  zlib built-in markers present in `Image`.
- `dtbo.img` now uses the stock compact DTBO v0 layout (`entries_offset=32`,
  first entry at offset 64, page size 2048), contains the
  15,985-byte `rosemary.dtbo`, and is zero-padded to the 8 MiB partition size;
  logical `total_size=16,049`. Bootloader acceptance remains unverified.
- `mt6785.dtb`/`rosemary.dtbo` remain byte-identical to run 12; `.config`
  remains identical to run 12.

### 5.10 Remediation artifact snapshot (run `52495041550`, commit `6e504b7`)

Run `52495041550` applied all 11 remediation patches (adding
`device-modules-0005-mt6785-scp-dvfs-supplies.patch`, SHA-256
`70e14ae7bd43e9fd75514f960d76e255bed6836a486a6b8022573ea17882ad95`) and
completed compile/link/validation in `12m15s`:

| Artifact | Size (bytes) | SHA-256 |
|---|---:|---|
| `Image` | 49,453,568 | `051bba1f21337742fd86575e3f7b2380ebbf7436b584ad7b3295825ba99ac482` |
| `Image.gz` | 19,557,376 | `a6ee89662c4cb838a50234d26d1931b8996bb8a752877b5828516d20ebcb37a7` |
| `System.map` | 7,378,798 | `6000fd49ec79ca666ed8c2175a164feba571800cd8d301fb9628fc5c18941640` |
| `.config` | 247,406 | `7e6fdafc8437d79e5f8f14d57279ec9e58eb87bbf4fa87ff704e92eb54c909bb` |
| `mt6785.dtb` | 153,136 | `96865c0d168407edaa05438aa5500d8cecd4131c0354f8ac479d7a1a82e3fc00` |
| `rosemary.dtbo` | 15,985 | `d9390f58317da170ee6b97ba6b41775a8ac6b039d227bd5fbe5df95c2b0c18ff` |
| `dtbo.img` | 8,388,608 | `5a3ee484c5791401c343c43dc7ba91ccf9c5005977c19181428a6d2cc04b4bfa` |
| `lamu.dtbo` | 117,108 | `45d85c4cca51cc5b95a24a85d20cec3d2d624bf96c7d9b2233b6fb746900f121` |
| `lamulite.dtbo` | 117,112 | `cf8403e862e2f064adfe243f54e59f57f123353082ec3ade56de2501619f4db6` |
| `mt6768.dtb` | 145,030 | `d80c5958bd23a5e5d2f939aec4813a031713bd079180f7334e2f943529505557` |

- Validation: 12 compatibility warnings; `validation-status.txt=0`; zero built
  `.ko` files; `CONFIG_MTK_ION_COMPAT=y`; both `mtk_ion_compat` and MTK UDC
  zlib built-in markers present in `Image`.
- Built `mt6785.dtb` grew to 153,136 B, 657 nodes, 3,770 properties, 445
  symbols with `mt6359p_vcore_sshub_reg`/`mt6359p_vsram_others_sshub_ldo` and
  `pmic`/`dvfsrc-vscp-supply`/`sshub-vcore-supply`/`sshub-vsram-supply` wired
  on `scp_dvfs`; verifier checks the regulator names/phandles.
- `rosemary.dtbo`, `dtbo.img` and `.config` are unchanged from run 14.

### 5.11 Remediation artifact snapshot (run `52498979003`, commit `ceee944`)

Run `52498979003` applied all 12 remediation patches (adding
`kernel-6.6-0005-enable-mtk-tee-logs.patch`, SHA-256
`95103d016bbe1d353d028643054d397e3b9ec830f2f8b1d15efde3c41a05d00c`) and
completed compile/link/validation in `25m27s`:

| Artifact | Size (bytes) | SHA-256 |
|---|---:|---|
| `Image` | 49,453,568 | `1d24590d017aa798f44fbd427ee338ce6158239a6b1c5035dd6e32ef1b44176f` |
| `Image.gz` | 19,560,952 | `93b836ca614a70f7d8c1a0a40073a14810d1b54aaa2aa30de20236353e100781` |
| `System.map` | 7,380,273 | `61a9766b6a5897df009eadf40ad595c3352969f3d3bd4c57b12c2a38d0328668` |
| `.config` | 247,384 | `402897765203228701bad12b3514afae67c92d25c1356c6904abdde993079062` |
| `mt6785.dtb` | 153,136 | `96865c0d168407edaa05438aa5500d8cecd4131c0354f8ac479d7a1a82e3fc00` |
| `rosemary.dtbo` | 15,985 | `d9390f58317da170ee6b97ba6b41775a8ac6b039d227bd5fbe5df95c2b0c18ff` |
| `dtbo.img` | 8,388,608 | `5a3ee484c5791401c343c43dc7ba91ccf9c5005977c19181428a6d2cc04b4bfa` |
| `lamu.dtbo` | 117,108 | `45d85c4cca51cc5b95a24a85d20cec3d2d624bf96c7d9b2233b6fb746900f121` |
| `lamulite.dtbo` | 117,112 | `cf8403e862e2f064adfe243f54e59f57f123353082ec3ade56de2501619f4db6` |
| `mt6768.dtb` | 145,030 | `d80c5958bd23a5e5d2f939aec4813a031713bd079180f7334e2f943529505557` |

- Validation: 12 compatibility warnings; `validation-status.txt=0`; zero built
  `.ko` files; `CONFIG_MTK_ION_COMPAT=y`; `CONFIG_MTK_GZ_LOG=y`;
  `CONFIG_MICROTRUST_TZ_LOG=y`; `System.map` contains
  `trusty_gz_log_probe`, `get_gz_log_buffer`, `trusty_gz_log_driver` and
  Microtrust `tz_log_probe`; `Image` contains both `mtk_ion_compat` and MTK
  UDC zlib built-in markers.
- `mt6785.dtb`, `rosemary.dtbo` and `dtbo.img` remain byte-identical to
  run 15; `.config`/`System.map` changed only for the two TEE logging options
  and the resulting logging symbols/table adjustments.
- `Image.gz` 19,560,952 B exceeds the stock kernel section (16,670,459 B) by
  2,890,493 B; with the stock ramdisk/DT-table reference, ramdisk offset
  19,564,544, DT table offset 59,254,784, aligned end 59,424,768 and
  7,684,096 B (7.328 MiB) headroom under 64 MiB; repack/bootloader acceptance
  unverified.
- `python3 scripts/verify-artifacts.py --self-test /tmp/opencode/artifacts-run16`
  passes all **25 fixtures** (baseline + 24 negative/mutation fixtures);
  verifier-only commit `4cc1c41` adds the `System.map` `trusty_gz_log_probe`
  requirement and negative fixture.

## 6. Interpretation boundary

Cloud compilation succeeded and basic image/FDT/DT-config format checks pass,
which validates the compile-only pipeline. It does **not** change the blocked
compatibility verdict in `reports/COMPATIBILITY_REPORT.md`:

- vendor modules are 4.19.191/modversions and cannot load into 6.6;
- `mi_memory.ko` (loaded at `init.mt6785.rc:1183`, no 6.6 source replacement)
  and UFS feature parity remain gaps; `met.ko` is a `MET_DEFAULT` stub with
  zero inspected-ROM consumer references (no static replacement needed);
  `gf_spi.ko` is absent from ROM modules but built-in FPC/Goodix coverage is
  statically verified in run 16 (runtime `NEEDS_DEVICE_TEST`);
  `udc_lib.ko` now has a real built-in source integration
  (`6b35308` + `d4b776c` `-DZ_PREFIX`) built-in and link-verified in run 16
  rather than a stub, but modem/UDC runtime parity is unverified; built-in
  touch/NFC/UFS paths exist but are unverified;
- legacy ION now has a compiled-in `/dev/ion` compat driver over 6.6 MTK
  DMA-BUF heaps (verified linked in runs `52271593685` through run 16; first
  compiled in `52265116429`), but runtime userspace ABI compatibility is
  unverified (`NEEDS_DEVICE_TEST`); secure INIT_ZERO/custom commands are
  unsupported by design, `mtk_2d_fr_region`(+aligned) and page-uncached heaps
  are unbacked (`ssheap` device absent, 2D_FR hardcoded off, TUI disabled),
  and system `libdmabufheap` ION helpers are stubs;
- stock DTB/DTBO content and layout still differ from the 6.6 outputs (root
  compatible includes `mediatek,MT6785`, i2c0 has the stock touch pinctrl
  states, all 18 previously missing stock overlay fixup labels plus all 49
  stock overlay fixup labels are present, SCP DVFS supplies are wired, and
  `dtbo.img` now uses the stock compact layout with 8 MiB zero padding in
  runs 14–16; however 33 stock-overlay compatibles lack a new-overlay
  counterpart, 13 are absent from both new overlay/base, stock-overlay
  duplicate touch/Goodix/pinctrl/IRTX/CLKBUF/NFC collisions remain, and
  logical overlay content is smaller than stock (16,049 vs 50,512); touch
  variant/pin-mux runtime behavior is `NEEDS_DEVICE_TEST`);
- TEE/GenieZone logging options are enabled and `System.map`-verified in
  run 16, but TEE firmware protocol/logging runtime remains
  `RUNTIME_DEVICE_TEST_REQUIRED`;
- the supplied boot image is already custom/TWRP + 4.19.325 and no verified
  untouched stock restore image exists; `build.sh` AnyKernel3 packaging is
  hardened to strip dtbo/dlkm writes and fails closed on the upstream example
  template, but no rosemary template exists and packaging remains disabled;
- no device boot or compatibility test has been performed.

Accordingly, no `NBKERNEL-rosemary-6.6.zip` package, AnyKernel3 packaging,
GitHub Release, or device flash is authorized by this build result.

## 7. Final remediation report

**Latest verified Actions run:** [52498979003](https://github.com/nadjmbo-pixel/Kernel6.6/actions/runs/52498979003) (`ci(run 16)`, source commit `ceee944c648e579be68a46fd313ce757e3a4e845`, 2026-12-29T10:18:04Z–10:43:37Z; `build-status.txt=0`, `validation-status.txt=0`, 12 compatibility warnings, 12 patches applied, 0 `.ko` files). Verifier-only commit `4cc1c41eebb99c7c305be88374405ccbdeec6ebc` adds the `System.map` `trusty_gz_log_probe` check and passes local `--self-test` 25/25 against run 16 artifacts; no run-17 artifacts were retained.

**What is fixed (source-level, cloud-compiled and statically validated only):**
- legacy `/dev/ion` compatibility driver over real 6.6 MTK DMA-BUF heaps (`device-modules-0001`, `kernel-6.6-0001`; `CONFIG_MTK_ION_COMPAT=y`);
- stock-first root compatible `"mediatek,MT6785", "mediatek,mt6785"` (`device-modules-0002`);
- all six stock touch pinctrl states plus `pinctrl-names` on `i2c0` (`device-modules-0003`);
- 18 stock-overlay fixup labels/nodes and `i2c1`/`i2c8`/`i2c1_pins` (`device-modules-0004`), so all 49 stock overlay fixup labels resolve;
- SCP DVFS sshub regulators/supplies on `scp_dvfs` (`device-modules-0005`);
- real in-tree MTK UDC zlib built-in (`mediatek-modules-0001/0002`, `kernel-6.6-0003`, `-DZ_PREFIX`);
- stock compact, 8 MiB-padded DTBO packer (`kernel-6.6-0004`);
- MTK GZ and Microtrust TZ logging configs (`kernel-6.6-0005`, `CONFIG_MTK_GZ_LOG=y`/`CONFIG_MICROTRUST_TZ_LOG=y`);
- AnyKernel3 `build.sh` guard that strips dtbo/dlkm writes and fails closed on the unreviewed example template (`kernel-6.6-0002`), with packaging still prohibited;
- verifier self-test (`--self-test`, 25/25 fixtures) and seven audited read-only references in `work/manifest.lock.md`.

**What remains unresolved (BLOCKED):**
- no verified untouched stock boot/recovery restore path (supplied boot is custom 4.19.325 hyperkernel + TWRP ramdisk);
- 6.6 emits zero `=m` modules; 4.19.191 vendor modules cannot load; `mi_memory.ko` has no 6.6 replacement and runtime dependence is unverified; UFS FEATURE/HPB/TW vendor code is unreferenced/dead; UDC/modem runtime parity unproven;
- ION runtime ABI unproven; secure INIT_ZERO/custom MM/IOVA/GET_PHYS/USE_PA paths are unsupported; `mtk_2d_fr_region(+aligned)`, `mtk_prot_page-uncached`, `mtk_wfd_page-uncached` are unbacked; no `ssheap` platform device; SSMR 2D_FR hardcoded off, camera security unset, TUI disabled;
- 33 stock-overlay compatibles lack a new-overlay counterpart (13 absent from both new overlay and base); stock overlay still collides on duplicate `i2c0/touch@0` FTS vs FT3418, overwrites GT9886 compatible/pinctrl, has malformed `bias-pill-up`, 4-cell pio IRQs, fixup-passive IRTX/CLKBUF/NFC nodes; panel identity is unproven;
- DTBO layout/padding now matches stock (8 MiB file, `entries_offset=32`, entry offset 64, logical `total_size=16,049`), but overlay content size differs from stock (50,512/50,448) and `Image.gz` 19,560,952 B exceeds the stock kernel section 16,670,459 B by 2,890,493 B (headroom 7,684,096 B under 64 MiB); boot v2 repack/bootloader acceptance unverified;
- TEE/GZ logging runtime firmware compatibility is unproven; hardware variants (panel, touch, fingerprint variant, NFC, UFS/modem/connectivity runtime, charging/USB-C/camera/audio) require on-device confirmation.

**Missing evidence required before device testing:** verified stock boot/recovery restore path and owner approval; real secure-heap/TEE backing and allocation paths; exact hardware-variant proof; bootloader acceptance/repack evidence; runtime ION/UFS/UDC/HAL/TEE verification. All device-dependent items are `NEEDS_DEVICE_TEST` / `BLOCKED_BY_MISSING_FIRMWARE_OR_EVIDENCE`.

**Run 16 artifact SHA-256 hashes (sizes in §5.11):**
- `Image`: `1d24590d017aa798f44fbd427ee338ce6158239a6b1c5035dd6e32ef1b44176f`
- `Image.gz`: `93b836ca614a70f7d8c1a0a40073a14810d1b54aaa2aa30de20236353e100781`
- `System.map`: `61a9766b6a5897df009eadf40ad595c3352969f3d3bd4c57b12c2a38d0328668`
- `.config`: `402897765203228701bad12b3514afae67c92d25c1356c6904abdde993079062`
- `mt6785.dtb`: `96865c0d168407edaa05438aa5500d8cecd4131c0354f8ac479d7a1a82e3fc00`
- `rosemary.dtbo`: `d9390f58317da170ee6b97ba6b41775a8ac6b039d227bd5fbe5df95c2b0c18ff`
- `dtbo.img`: `5a3ee484c5791401c343c43dc7ba91ccf9c5005977c19181428a6d2cc04b4bfa`
- `lamu.dtbo`: `45d85c4cca51cc5b95a24a85d20cec3d2d624bf96c7d9b2233b6fb746900f121`
- `lamulite.dtbo`: `cf8403e862e2f064adfe243f54e59f57f123353082ec3ade56de2501619f4db6`
- `mt6768.dtb`: `d80c5958bd23a5e5d2f939aec4813a031713bd079180f7334e2f943529505557`

**Final verdict: BLOCKED / NO-GO.** Compilation and static validation are not bootability or runtime-compatibility proof; no package, flash, reboot, partition write or device test is authorized.
