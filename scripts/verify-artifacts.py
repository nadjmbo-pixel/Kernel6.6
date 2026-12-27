#!/usr/bin/env python3
"""Static, offline validation of cloud-built Linux 6.6 artifacts.

This script checks artifact presence, format, and configuration only. It does
not prove bootability or compatibility with the owner's HyperOS/MIUI hybrid ROM.
"""
from __future__ import annotations

import gzip
import hashlib
import struct
import sys
from pathlib import Path

DT_TABLE_MAGIC = 0xD7B7AB1E
STOCK_DTBO_REFERENCE = {
    "total_size": 50512,
    "entry_size": 50448,
    "entry_offset": 64,
    "page_size": 2048,
    "version": 0,
}
STOCK_BASE_COMPATIBLE = "mediatek,MT6785"


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fail(message: str) -> None:
    print(f"FAIL: {message}")
    raise SystemExit(1)


def parse_fdt(data: bytes, label: str) -> dict:
    if len(data) < 40:
        fail(f"{label}: shorter than FDT header")
    fields = struct.unpack_from(">10I", data, 0)
    magic, totalsize, off_struct, off_strings, off_rsv, version, last_ver, boot_cpu, size_strings, size_struct = fields
    if magic != 0xD00DFEED:
        fail(f"{label}: bad FDT magic 0x{magic:08x}")
    if totalsize != len(data):
        fail(f"{label}: FDT totalsize {totalsize} != file size {len(data)}")
    strings = data[off_strings:off_strings + size_strings]
    end = off_struct + size_struct
    p = off_struct

    def cstr(buf: bytes, start: int) -> str:
        e = buf.find(b"\0", start)
        if e < 0:
            fail(f"{label}: unterminated string")
        return buf[start:e].decode("utf-8", "replace")

    root_props: dict[str, bytes] = {}
    all_props: list[str] = []
    fragments: list[str] = []
    depth = 0
    while p + 4 <= end:
        token, = struct.unpack_from(">I", data, p)
        p += 4
        if token == 1:  # FDT_BEGIN_NODE
            name = cstr(data, p)
            p = (p + len(name.encode()) + 1 + 3) & ~3
            depth += 1
            if name.startswith("fragment@") or name == "__overlay__":
                fragments.append(name)
        elif token == 3:  # FDT_PROP
            if p + 8 > end:
                fail(f"{label}: truncated property")
            plen, nameoff = struct.unpack_from(">2I", data, p)
            p += 8
            name = cstr(strings, nameoff)
            value = data[p:p + plen]
            p = (p + plen + 3) & ~3
            all_props.append(name)
            if depth == 1:
                root_props[name] = value
        elif token == 2:  # FDT_END_NODE
            depth -= 1
        elif token == 4:  # FDT_NOP
            continue
        elif token == 9:  # FDT_END
            break
        else:
            fail(f"{label}: unknown FDT token 0x{token:x} at offset {p - 4}")
    return {
        "total_size": totalsize,
        "version": version,
        "last_comp_version": last_ver,
        "root_props": root_props,
        "fragments": fragments,
        "prop_count": len(all_props),
    }


def nice(value: bytes) -> str:
    return b", ".join(value.rstrip(b"\0").split(b"\0")).decode("utf-8", "replace")


def check_required(path: Path) -> bytes:
    if not path.is_file():
        fail(f"missing required artifact: {path}")
    data = path.read_bytes()
    if not data:
        fail(f"empty artifact: {path}")
    print(f"OK   {path.name}: {len(data)} bytes sha256={sha256(data)}")
    return data


def main() -> int:
    if len(sys.argv) != 3:
        print(f"Usage: {sys.argv[0]} <out-dir> <build-status-file>", file=sys.stderr)
        return 2
    out = Path(sys.argv[1]).resolve()
    status_file = Path(sys.argv[2])
    status = status_file.read_text().strip() if status_file.is_file() else "missing"
    print(f"Build status file: {status}")
    if status != "0":
        print("Build did not succeed; static artifact validation skipped.")
        return 0

    print(f"Artifact directory: {out}")
    version_file = out / "include/generated/utsversion.h"
    if version_file.is_file():
        print("UTS version header:")
        print(version_file.read_text().strip())

    image_gz = check_required(out / "arch/arm64/boot/Image.gz")
    image = check_required(out / "arch/arm64/boot/Image")
    if image_gz[:2] != b"\x1f\x8b":
        fail("Image.gz is not gzip")
    if gzip.decompress(image_gz) != image:
        fail("Image.gz does not decompress byte-for-byte to Image")
    if len(image) < 64 or image[56:60] != b"ARM\x64":
        fail("Image lacks ARM64 header magic 'ARM\\x64' at offset 56")
    start = image.find(b"Linux version 6.6.")
    if start < 0:
        fail("Image does not contain a Linux version 6.6 banner")
    end = image.find(b"\0", start)
    if end < 0:
        end = min(len(image), start + 512)
    print(f"Kernel banner at offset 0x{start:x}:", image[start:end].decode("utf-8", "replace"))
    print("OK   Image.gz decompresses to Image and carries ARM64/Linux 6.6 markers")

    check_required(out / "System.map")
    if (out / "Module.symvers").is_file():
        check_required(out / "Module.symvers")
    else:
        print("NOTE Module.symvers is absent (expected when no loadable =m modules are built)")
    config_path = out / ".config"
    config_text = check_required(config_path).decode("utf-8", "replace")
    config_lines = set(config_text.splitlines())
    required_config = [
        "CONFIG_MODULES=y",
        "CONFIG_MODVERSIONS=y",
        "CONFIG_LTO_CLANG_THIN=y",
        "CONFIG_CFI_CLANG=y",
        "CONFIG_KSU=y",
        "CONFIG_WLAN_DRV_BUILD_IN=y",
        "CONFIG_MTK_COMBO=y",
        "CONFIG_MTK_FPSGO_V3=y",
        "CONFIG_MTK_ECCCI_DRIVER=y",
        "CONFIG_DEBUG_INFO_NONE=y",
    ]
    for line in required_config:
        if line not in config_lines:
            fail(f"expected config option missing: {line}")
        print(f"OK   .config contains {line}")
    if "CONFIG_DEBUG_INFO_BTF=y" in config_lines:
        fail("CONFIG_DEBUG_INFO_BTF is still enabled despite cloud compile override")
    print("OK   .config has no DEBUG_INFO_BTF (compile-only override active)")

    dts_dir = out / "kernel_device_modules-6.6/arch/arm64/boot/dts/mediatek"
    dtb = check_required(dts_dir / "mt6785.dtb")
    dtbo = check_required(dts_dir / "rosemary.dtbo")
    dtb_info = parse_fdt(dtb, "mt6785.dtb")
    dtbo_info = parse_fdt(dtbo, "rosemary.dtbo")
    compat = nice(dtb_info["root_props"].get("compatible", b""))
    model = nice(dtb_info["root_props"].get("model", b""))
    print(f"mt6785.dtb: model={model!r} compatible={compat!r} fragments={len(dtb_info['fragments'])}")
    print(f"rosemary.dtbo: root_props={sorted(dtbo_info['root_props'])} fragments={dtbo_info['fragments'][:8]} count={len(dtbo_info['fragments'])}")
    if STOCK_BASE_COMPATIBLE not in compat:
        print(f"COMPAT-WARN: mt6785.dtb compatible lacks stock string {STOCK_BASE_COMPATIBLE!r}")
    if not dtbo_info["fragments"]:
        fail("rosemary.dtbo has no fragment/overlay nodes")

    dtbo_img = check_required(out / "dtbo.img")
    if len(dtbo_img) < 32:
        fail("dtbo.img shorter than DT table header")
    hdr = struct.unpack_from(">8I", dtbo_img, 0)
    magic, total_size, header_size, entry_size, count, entries_offset, page_size, table_version = hdr
    if magic != DT_TABLE_MAGIC:
        fail(f"dtbo.img: bad DT table magic 0x{magic:08x}")
    print(
        f"dtbo.img header: magic=0x{magic:08x} total_size={total_size} header_size={header_size} "
        f"entry_size={entry_size} count={count} entries_offset={entries_offset} "
        f"page_size={page_size} version={table_version}"
    )
    if header_size != 32 or entry_size != 32 or count < 1:
        fail("dtbo.img: unexpected header/entry layout")
    if total_size > len(dtbo_img):
        fail("dtbo.img: table total_size exceeds file size")
    matches_dtbo = False
    first_dt_size = first_dt_offset = None
    for i in range(count):
        off = entries_offset + i * entry_size
        if off + entry_size > len(dtbo_img):
            fail("dtbo.img: entry outside file")
        dt_size, dt_offset, entry_id, rev, *_ = struct.unpack_from(">8I", dtbo_img, off)
        if first_dt_size is None:
            first_dt_size, first_dt_offset = dt_size, dt_offset
        if dt_offset + dt_size > total_size:
            fail("dtbo.img: DT blob outside table total_size")
        blob = dtbo_img[dt_offset:dt_offset + dt_size]
        parse_fdt(blob, f"dtbo.img entry {i}")
        print(f"dtbo.img entry {i}: size={dt_size} offset={dt_offset} id={entry_id} rev={rev} sha256={sha256(blob)}")
        if blob == dtbo:
            matches_dtbo = True
    if not matches_dtbo:
        fail("dtbo.img does not contain rosemary.dtbo")
    for key, ref in STOCK_DTBO_REFERENCE.items():
        actual = {
            "total_size": total_size,
            "entry_size": first_dt_size,
            "entry_offset": first_dt_offset,
            "page_size": page_size,
            "version": table_version,
        }[key]
        if actual != ref:
            print(f"COMPAT-WARN: dtbo.img {key}={actual} differs from stock reference {ref}")
    print(f"dtbo.img file size={len(dtbo_img)}; stock reference header total_size={STOCK_DTBO_REFERENCE['total_size']}")

    ko_files = sorted(p for p in out.rglob("*.ko") if p.is_file())
    print(f"Built .ko files under out/: {len(ko_files)}")
    for p in ko_files[:20]:
        print(f"  {p.relative_to(out)}")
    print("STATIC VALIDATION PASSED (format/config only; boot compatibility NOT proven)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
