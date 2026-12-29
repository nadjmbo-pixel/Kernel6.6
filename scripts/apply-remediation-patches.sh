#!/usr/bin/env bash
# Apply reviewed NBKERNEL remediation patches to the pinned upstream checkouts
# under work/upstream/.  Never edits the project repository's own sources and
# never pushes to upstream repositories.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UPSTREAM_DIR="${UPSTREAM_DIR:-${ROOT}/work/upstream}"
PATCH_DIR="${ROOT}/scripts/patches"

shopt -s nullglob

apply_repo_patches() {
  local repo="$1"
  shift
  local repo_path="${UPSTREAM_DIR}/${repo}"
  if [[ ! -d "${repo_path}" ]]; then
    echo "ERROR: upstream checkout missing: ${repo_path}" >&2
    exit 1
  fi

  local patch
  for patch in "$@"; do
    if git -C "${repo_path}" apply --reverse --check "${patch}" >/dev/null 2>&1; then
      echo "==> [${repo}] already applied: $(basename "${patch}")"
      continue
    fi
    echo "==> [${repo}] checking patch: $(basename "${patch}")"
    if ! git -C "${repo_path}" apply --check "${patch}"; then
      echo "ERROR: patch does not apply cleanly to ${repo}: ${patch}" >&2
      exit 1
    fi
    git -C "${repo_path}" apply "${patch}"
    echo "==> [${repo}] applied: $(basename "${patch}")"
  done
}

apply_repo_patches device-modules "${PATCH_DIR}"/device-modules-*.patch
apply_repo_patches mediatek-modules "${PATCH_DIR}"/mediatek-modules-*.patch
apply_repo_patches kernel-6.6 "${PATCH_DIR}"/kernel-6.6-*.patch

# Verify the expected source/config files are present after patching.
DEV="${UPSTREAM_DIR}/device-modules"
MTK="${UPSTREAM_DIR}/mediatek-modules"
KERN="${UPSTREAM_DIR}/kernel-6.6"
test -s "${DEV}/drivers/dma-buf/heaps/mtk_ion_compat.c"
grep -q '^config MTK_ION_COMPAT$' "${DEV}/drivers/dma-buf/heaps/Kconfig"
grep -q '^obj-$(CONFIG_MTK_ION_COMPAT) += mtk_ion_compat.o$' \
  "${DEV}/drivers/dma-buf/heaps/Makefile"
grep -q '^CONFIG_MTK_ION_COMPAT=y$' \
  "${KERN}/arch/arm64/configs/rosemary_66_defconfig"
grep -q '^CONFIG_MTK_GZ_LOG=y$' \
  "${KERN}/arch/arm64/configs/rosemary_66_defconfig"
grep -q '^CONFIG_MICROTRUST_TZ_LOG=y$' \
  "${KERN}/arch/arm64/configs/rosemary_66_defconfig"
grep -q '^[[:space:]]*compatible = "mediatek,MT6785", "mediatek,mt6785";$' \
  "${DEV}/arch/arm64/boot/dts/mediatek/mt6785.dts"
grep -q '^[[:space:]]*ts_int_active: ts_int_active {$' \
  "${DEV}/arch/arm64/boot/dts/mediatek/mt6785.dtsi"
grep -q '^[[:space:]]*pinctrl-6 = <&ts_eint_high>;$' \
  "${DEV}/arch/arm64/boot/dts/mediatek/mt6785.dtsi"
for label in dsi_te gpio_usage_mapping i2c1 i2c8 irq_nfc irtx_pwm \
  main_pmic msdc1_ins mt6360_pmu mt_pmic_vfp_ldo_reg mt_pmic_vtp_ldo_reg \
  mt6359p_vcore_sshub_reg mt6359p_vsram_others_sshub_ldo \
  pmic_clock_buffer_ctrl smart_pa subpmic_pmu_eint tcpc_pd thermal_message \
  touch xiaomi_touch; do
  if ! grep -q "^[[:space:]]*\([[:alnum:]_-]*: \)*${label}: " \
    "${DEV}/arch/arm64/boot/dts/mediatek/mt6785.dtsi"; then
    echo "ERROR: mt6785.dtsi lacks stock DTBO fixup label: ${label}" >&2
    exit 1
  fi
done
grep -q '^[[:space:]]*compatible = "mediatek, DSI_TE-eint", "mediatek, dsi_te-eint";$' \
  "${DEV}/arch/arm64/boot/dts/mediatek/mt6785.dtsi"
grep -q '^[[:space:]]*i2c1: i2c@11008000 {$' \
  "${DEV}/arch/arm64/boot/dts/mediatek/mt6785.dtsi"
grep -q '^[[:space:]]*i2c8: i2c@1101b000 {$' \
  "${DEV}/arch/arm64/boot/dts/mediatek/mt6785.dtsi"
grep -q '^[[:space:]]*pmic: main_pmic: mt6359p {$' \
  "${DEV}/arch/arm64/boot/dts/mediatek/mt6785.dtsi"
grep -q '^[[:space:]]*dvfsrc-vscp-supply = <&dvfsrc_vscp>;$' \
  "${DEV}/arch/arm64/boot/dts/mediatek/mt6785.dtsi"
grep -q '^[[:space:]]*sshub-vcore-supply = <&mt6359p_vcore_sshub_reg>;$' \
  "${DEV}/arch/arm64/boot/dts/mediatek/mt6785.dtsi"
grep -q '^[[:space:]]*sshub-vsram-supply = <&mt6359p_vsram_others_sshub_ldo>;$' \
  "${DEV}/arch/arm64/boot/dts/mediatek/mt6785.dtsi"
grep -q '^[[:space:]]*mt6359p_vcore_sshub_reg: buck-vcore-sshub {$' \
  "${DEV}/arch/arm64/boot/dts/mediatek/mt6785.dtsi"
grep -q '^[[:space:]]*mt6359p_vsram_others_sshub_ldo: ldo-vsram-others-sshub {$' \
  "${DEV}/arch/arm64/boot/dts/mediatek/mt6785.dtsi"
if ! awk '
  /^[[:space:]]*scp_dvfs: scp_dvfs \{/ { in_scp = 1 }
  in_scp && /^[[:space:]]*pmic = <&pmic>;/ { found = 1 }
  in_scp && /^[[:space:]]\};/ { in_scp = 0 }
  END { exit found ? 0 : 1 }
' "${DEV}/arch/arm64/boot/dts/mediatek/mt6785.dtsi"; then
  echo "ERROR: mt6785.dtsi scp_dvfs node lacks pmic = <&pmic> phandle" >&2
  exit 1
fi
grep -q 'NBKERNEL safety: never stage dtbo/vendor_dlkm/system_dlkm images.' \
  "${KERN}/build.sh"
grep -q 'NBKERNEL safety: reject the unreviewed upstream tuna example template.' \
  "${KERN}/build.sh"
grep -q 'NBKERNEL safety: strip generic partition flash calls from upstream' \
  "${KERN}/build.sh"
if grep -q 'cp "$OUT/dtbo.img" "$stage/dtbo.img"' "${KERN}/build.sh"; then
  echo "ERROR: kernel build.sh still stages dtbo.img into AnyKernel3" >&2
  exit 1
fi
if [[ "$(grep -c -- '--layout=compact --pad_to=8388608' "${KERN}/build.sh")" -lt 2 ]]; then
  echo "ERROR: kernel build.sh DTBO pack calls do not use compact stock layout + 8 MiB padding" >&2
  exit 1
fi
if grep -q -- '--page_size=2048 --id=0 "$dtbo"' "${KERN}/build.sh"; then
  echo "ERROR: kernel build.sh still has old page-aligned unpadded DTBO pack call" >&2
  exit 1
fi
grep -q 'choices=("page", "compact")' "${KERN}/scripts/mkdtboimg.py"
grep -q -- '"--pad_to"' "${KERN}/scripts/mkdtboimg.py"
grep -q 'blob_alignment = 1 if args.layout == "compact" else args.page_size' \
  "${KERN}/scripts/mkdtboimg.py"
grep -q '^obj-y += udc_lib.o$' "${MTK}/udc/Kbuild"
grep -q '^obj-m += udc_lib.o$' "${MTK}/udc/Kbuild"
grep -q '^[[:space:]]*-DZ_PREFIX$' "${MTK}/udc/Kbuild"
grep -q '^drivers-y += mediatek_modules/udc/$' "${KERN}/Makefile"
grep -q 'else if (crtc_id == 2 && tmp_client)' \
  "${DEV}/drivers/gpu/drm/mediatek/mediatek_v2/mtk_disp_sec.c"
if ! awk '
  /^[[:space:]]*fpc_tee@0 \{/ { in_fpc = 1 }
  in_fpc && /^[[:space:]]*pinctrl-names = "fpsensor_fpc_rst_low", "fpsensor_fpc_rst_high";/ { found = 1 }
  in_fpc && /^[[:space:]]*\};/ { in_fpc = 0 }
  END { exit found ? 0 : 1 }
' "${DEV}/arch/arm64/boot/dts/mediatek/mt6785.dtsi"; then
  echo "ERROR: mt6785.dtsi fpc_tee@0 node lacks fpsensor_fpc_rst pinctrl states" >&2
  exit 1
fi

echo "==> Remediation patches verified:"
printf '    %s\n' \
  "device-modules/drivers/dma-buf/heaps/mtk_ion_compat.c ($(wc -l < "${DEV}/drivers/dma-buf/heaps/mtk_ion_compat.c") lines)" \
  "device-modules/drivers/dma-buf/heaps/Kconfig" \
  "device-modules/drivers/dma-buf/heaps/Makefile" \
  "device-modules/arch/arm64/boot/dts/mediatek/mt6785.dts (MT6785 + mt6785 compatible)" \
  "device-modules/arch/arm64/boot/dts/mediatek/mt6785.dtsi (stock touch pinctrl states on i2c0 + 18 stock DTBO fixup labels + SCP DVFS sshub supplies/regulators)" \
  "kernel-6.6/arch/arm64/configs/rosemary_66_defconfig" \
  "kernel-6.6/build.sh (AnyKernel3 dtbo/dlkm staging+flash disabled; example template rejected; DTBO compact stock layout + 8 MiB pad)" \
  "kernel-6.6/scripts/mkdtboimg.py (compact entries/blobs layout and --pad_to support)" \
  "mediatek-modules/udc/Kbuild (udc_lib built-in with ECCCI; Z_PREFIX; external module path preserved)" \
  "kernel-6.6/Makefile (mediatek_modules/udc built-in when CONFIG_MTK_ECCCI_DRIVER=y)"

# Record applied patch hashes for cloud build provenance when a log directory
# is available in the caller's working directory.
if [[ -d "${PWD}" ]]; then
  {
    echo "Applied remediation patch files:"
    sha256sum "${PATCH_DIR}"/*.patch | sort
  } > remediation-patches.sha256
fi
