#!/usr/bin/env bash
# Prepare a cloud-only build toolchain wrapper and trim compile-only debug info.
# Usage: prepare-cloud-toolchain.sh <kernel-src> <wrapper-dir>
set -euo pipefail

KERNEL_SRC="${1:?kernel source path required}"
WRAPPER_DIR="${2:?wrapper output directory required}"

if ! command -v ccache >/dev/null 2>&1; then
  echo "ccache is required for cloud compiler caching" >&2
  exit 1
fi

mkdir -p "$WRAPPER_DIR"
for tool in clang clang++; do
  cat > "$WRAPPER_DIR/$tool" <<WRAPPER
#!/usr/bin/env bash
exec ccache /usr/bin/$tool "\$@"
WRAPPER
  chmod +x "$WRAPPER_DIR/$tool"
done

DEFCONFIG="$KERNEL_SRC/arch/arm64/configs/rosemary_66_defconfig"
"$KERNEL_SRC/scripts/config" --file "$DEFCONFIG" \
  --disable DEBUG_INFO_DWARF5 \
  --disable DEBUG_INFO_BTF \
  --disable DEBUG_INFO_COMPRESSED_ZSTD \
  --disable MODULE_ALLOW_BTF_MISMATCH \
  --enable DEBUG_INFO_NONE

{
  echo "Cloud compile config overrides applied to rosemary_66_defconfig:"
  grep -nE 'DEBUG_INFO|BTF' "$DEFCONFIG" || true
} >&2
