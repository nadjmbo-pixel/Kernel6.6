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
    git -C "${path}" fetch --depth=1 origin "${branch}"
    git -C "${path}" checkout -B "${branch}" FETCH_HEAD
  else
    echo "==> Cloning ${name} (${branch})"
    git clone --depth=1 --single-branch --branch "${branch}" "${url}" "${path}"
  fi
  printf '%-32s %s\n' "${name}" "$(git -C "${path}" rev-parse HEAD)"
}

clone_or_update kernel-6.6 https://github.com/Firmank123/kernel_xiaomi_mt6785-6.6.git main
clone_or_update device-modules https://github.com/Firmank123/kernel_xiaomi_mt6785-modules.git main
clone_or_update mediatek-modules https://github.com/Firmank123/kernel_xiaomi_mt6785-mediatek_modules.git main
clone_or_update rosemary-device https://github.com/xiaomi-mt6785-dev/android_device_xiaomi_rosemary.git lineage-24.0
clone_or_update rosemary-vendor https://github.com/xiaomi-mt6785-dev/proprietary_vendor_xiaomi_rosemary.git lineage-24.0
clone_or_update kernelsu-next https://github.com/ShinkaiProject/KernelSU-Next.git rosemary-6.6
clone_or_update anykernel3 https://github.com/osm0sis/AnyKernel3.git master

echo
echo "Upstream checkouts are under work/upstream/."
echo "Record these SHAs in work/manifest.lock.md after auditing each source."
