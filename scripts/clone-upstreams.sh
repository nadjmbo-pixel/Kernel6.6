#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DEST="${ROOT}/work/upstream"
mkdir -p "${DEST}"

clone_or_update() {
  local name="$1"
  local url="$2"
  local branch="$3"
  local path="${DEST}/${name}"

  if [[ -d "${path}/.git" ]]; then
    echo "==> Updating ${name}"
    # Fetch the exact branch head. If the remote history was rewritten and the
    # shallow fetch cannot fast-forward, fall back to a fresh single-branch clone.
    if ! git -C "${path}" fetch --depth=1 origin "${branch}"; then
      echo "==> Fetch failed for ${name}; recloning"
      rm -rf "${path}"
      git clone --depth=1 --single-branch --branch "${branch}" "${url}" "${path}"
    else
      git -C "${path}" checkout -B "${branch}" FETCH_HEAD
    fi
  else
    echo "==> Cloning ${name} (${branch})"
    git clone --depth=1 --single-branch --branch "${branch}" "${url}" "${path}"
  fi
  git -C "${path}" submodule update --init --recursive --depth=1 || true
  printf '%-32s %s\n' "${name}" "$(git -C "${path}" rev-parse HEAD)"
}

clone_or_update kernel-6.6 https://github.com/Firmank123/kernel_xiaomi_mt6785-6.6.git main
clone_or_update device-modules https://github.com/Firmank123/kernel_xiaomi_mt6785-modules.git main
clone_or_update mediatek-modules https://github.com/Firmank123/kernel_xiaomi_mt6785-mediatek_modules.git main
clone_or_update rosemary-device https://github.com/xiaomi-mt6785-dev/android_device_xiaomi_rosemary.git lineage-24.0
clone_or_update rosemary-vendor https://github.com/xiaomi-mt6785-dev/proprietary_vendor_xiaomi_rosemary.git lineage-24.0
clone_or_update kernelsu-next https://github.com/ShinkaiProject/KernelSU-Next.git rosemary-6.6
clone_or_update anykernel3 https://github.com/osm0sis/AnyKernel3.git master

# The kernel tree expects its external MTK device-module, MediaTek module and
# KernelSU-Next trees at fixed paths relative to the kernel root. Keep them as
# symlinks into work/upstream rather than copying or rewriting upstream sources.
stage_link() {
  local link="$1"
  local target="$2"
  rm -rf "${link}"
  ln -s "${target}" "${link}"
  printf 'staged %s -> %s\n' "${link#${ROOT}/}" "${target}"
}

stage_link "${DEST}/kernel-6.6/kernel_device_modules-6.6" "${DEST}/device-modules"
stage_link "${DEST}/kernel-6.6/mediatek_modules" "${DEST}/mediatek-modules"
stage_link "${DEST}/kernel-6.6/KernelSU-Next" "${DEST}/kernelsu-next"

echo
echo "Upstream checkouts are under work/upstream/."
echo "Record these SHAs in work/manifest.lock.md after auditing each source."
