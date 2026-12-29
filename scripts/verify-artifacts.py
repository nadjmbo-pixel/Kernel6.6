#!/usr/bin/env python3
"""Static, offline validation of cloud-built Linux 6.6 artifacts.

This script checks artifact presence, format, configuration, overlay
target/fixup resolution, secure DMA-heap nodes, and stock boot-layout fit. It
does not prove bootability or compatibility with the owner's HyperOS/MIUI
hybrid ROM.
"""
from __future__ import annotations

import gzip
import hashlib
import struct
import sys
from pathlib import Path

DT_TABLE_MAGIC = 0xD7B7AB1E
STOCK_DTBO_LAYOUT = {
    "header_size": 32,
    "entry_size": 32,
    "entries_offset": 32,
    "first_dt_offset": 64,
    "page_size": 2048,
    "version": 0,
}
STOCK_DTBO_REFERENCE = {
    "total_size": 50512,
    "dt_size": 50448,
}
STOCK_BASE_COMPATIBLE = "mediatek,MT6785"
STOCK_OVERLAY_TARGET_LABELS = {
    "dsi_te",
    "gpio_usage_mapping",
    "i2c1",
    "i2c8",
    "irq_nfc",
    "irtx_pwm",
    "main_pmic",
    "msdc1_ins",
    "mt6360_pmu",
    "mt_pmic_vfp_ldo_reg",
    "mt_pmic_vtp_ldo_reg",
    "pmic_clock_buffer_ctrl",
    "smart_pa",
    "subpmic_pmu_eint",
    "tcpc_pd",
    "thermal_message",
    "touch",
    "xiaomi_touch",
}
STOCK_BOOT_REFERENCE = {
    "header_version": 2,
    "page_size": 2048,
    "kernel_offset": 2048,
    "kernel_size": 16670459,
    "ramdisk_offset": 16672768,
    "ramdisk_size": 39688659,
    "dtb_offset": 56363008,
    "dtb_size": 168449,
    "partition_size": 64 * 1024 * 1024,
    "dtbo_partition_size": 8 * 1024 * 1024,
}
# Names requested by the stock vendor gralloc allocator/mapper and by the 6.6
# kernel drivers, split between DT-registered secure heaps and the dynamic
# system-heap aliases created by mtk_system_heap.c.
EXPECTED_DMABUF_HEAPS = {
    "system",
    "system-uncached",
    "mtk_mm",
    "mtk_mm-uncached",
    "mtk_prot_region",
    "mtk_prot_region-aligned",
    "mtk_prot_page-uncached",
    "mtk_svp_region",
    "mtk_svp_region-aligned",
    "mtk_svp_page-uncached",
    "mtk_wfd_region",
    "mtk_wfd_region-aligned",
    "mtk_wfd_page-uncached",
    "mtk_tui_region",
    "mtk_tui_region-aligned",
    "mtk_2d_fr_region",
    "mtk_2d_fr_region-aligned",
}
DYNAMIC_SYSTEM_HEAPS = {"system", "system-uncached", "mtk_mm", "mtk_mm-uncached"}

WARNINGS = 0


class FdtNode:
    __slots__ = ("name", "props", "children")

    def __init__(self, name: str):
        self.name = name
        self.props: dict[str, bytes] = {}
        self.children: list[FdtNode] = []


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fail(message: str) -> None:
    print(f"FAIL: {message}")
    raise SystemExit(1)


def warn(message: str) -> None:
    global WARNINGS
    WARNINGS += 1
    print(f"COMPAT-WARN: {message}")


def prop_strings(value: bytes) -> list[str]:
    return [part.decode("utf-8", "replace") for part in value.rstrip(b"\0").split(b"\0") if part]


def prop_first(value: bytes) -> str:
    values = prop_strings(value)
    return values[0] if values else ""


def prop_cells(value: bytes) -> list[int]:
    if len(value) % 4:
        return []
    return list(struct.unpack(f">{len(value) // 4}I", value))


def nice(value: bytes) -> str:
    return ", ".join(prop_strings(value))


def parse_fdt(data: bytes, label: str) -> dict:
    if len(data) < 40:
        fail(f"{label}: shorter than FDT header")
    fields = struct.unpack_from(">10I", data, 0)
    magic, totalsize, off_struct, off_strings, off_rsv, version, last_ver, boot_cpu, size_strings, size_struct = fields
    if magic != 0xD00DFEED:
        fail(f"{label}: bad FDT magic 0x{magic:08x}")
    if totalsize != len(data):
        fail(f"{label}: FDT totalsize {totalsize} != file size {len(data)}")
    if off_struct + size_struct > len(data) or off_strings + size_strings > len(data):
        fail(f"{label}: FDT struct/strings outside file")
    strings = data[off_strings:off_strings + size_strings]
    end = off_struct + size_struct
    p = off_struct
    root: FdtNode | None = None
    stack: list[FdtNode] = []
    node_count = 0
    prop_count = 0

    def cstr(buf: bytes, start: int) -> str:
        if start < 0 or start >= len(buf):
            fail(f"{label}: string offset {start} outside buffer")
        e = buf.find(b"\0", start)
        if e < 0:
            fail(f"{label}: unterminated string")
        return buf[start:e].decode("utf-8", "replace")

    while p + 4 <= end:
        token, = struct.unpack_from(">I", data, p)
        p += 4
        if token == 1:  # FDT_BEGIN_NODE
            name = cstr(data, p)
            # FDT node names are NUL-terminated and padded to 4-byte alignment.
            raw = name.encode("utf-8", "replace")
            consumed = len(raw) + 1
            # Re-scan the raw bytes after node name to handle non-ASCII safely.
            term = data.find(b"\0", p)
            if term < 0:
                fail(f"{label}: unterminated node name")
            consumed = (term - p) + 1
            p = (p + consumed + 3) & ~3
            node = FdtNode(name)
            node_count += 1
            if stack:
                stack[-1].children.append(node)
            elif root is None:
                root = node
            else:
                fail(f"{label}: multiple root nodes")
            stack.append(node)
        elif token == 2:  # FDT_END_NODE
            if not stack:
                fail(f"{label}: unexpected FDT_END_NODE")
            stack.pop()
        elif token == 3:  # FDT_PROP
            if not stack:
                fail(f"{label}: property outside node")
            if p + 8 > end:
                fail(f"{label}: truncated property")
            plen, nameoff = struct.unpack_from(">2I", data, p)
            p += 8
            if p + plen > end:
                fail(f"{label}: property value truncated")
            name = cstr(strings, nameoff)
            value = data[p:p + plen]
            p = (p + plen + 3) & ~3
            stack[-1].props[name] = value
            prop_count += 1
        elif token == 4:  # FDT_NOP
            continue
        elif token == 9:  # FDT_END
            break
        else:
            fail(f"{label}: unknown FDT token 0x{token:x} at offset {p - 4}")
    if root is None:
        fail(f"{label}: no root node")
    return {
        "totalsize": totalsize,
        "version": version,
        "last_comp_version": last_ver,
        "root": root,
        "node_count": node_count,
        "prop_count": prop_count,
    }


def find_child(node: FdtNode, name: str) -> FdtNode | None:
    for child in node.children:
        if child.name == name:
            return child
    return None


def walk(node: FdtNode):
    yield node
    for child in node.children:
        yield from walk(child)


def find_path(root: FdtNode, path: str) -> FdtNode | None:
    if path == "/":
        return root
    node: FdtNode | None = root
    for part in [p for p in path.split("/") if p]:
        if node is None:
            return None
        node = find_child(node, part)
    return node


def symbols_of(root: FdtNode) -> dict[str, str]:
    symbols_node = find_child(root, "__symbols__")
    if symbols_node is None:
        return {}
    return {label: prop_first(value) for label, value in symbols_node.props.items()}


def compatibles_of(root: FdtNode) -> set[str]:
    result: set[str] = set()
    for node in walk(root):
        if "compatible" in node.props:
            result.update(prop_strings(node.props["compatible"]))
    return result


def overlay_info(root: FdtNode, base_root: FdtNode, label: str) -> dict:
    base_symbols = symbols_of(base_root)
    fixups_node = find_child(root, "__fixups__")
    fixups: dict[str, list[list[str]]] = {}
    if fixups_node is not None:
        for fixup_label, value in fixups_node.props.items():
            fixups[fixup_label] = [entry.split(":") for entry in prop_strings(value)]

    root_fragments = [c for c in root.children if c.name.startswith("fragment@")]
    all_fragment_nodes = sum(1 for n in walk(root) if n.name.startswith("fragment@"))
    all_overlay_nodes = sum(1 for n in walk(root) if n.name == "__overlay__")

    resolved_targets: list[tuple[str, str]] = []
    unresolved_fragments: list[str] = []
    for fragment in root_fragments:
        target: str | None = None
        if "target-path" in fragment.props:
            target_path = prop_first(fragment.props["target-path"])
            if find_path(base_root, target_path) is not None:
                target = f"path:{target_path}"
            else:
                unresolved_fragments.append(f"{fragment.name} target-path={target_path!r} missing in base")
        matching_labels: list[str] = []
        for fixup_label, entries in fixups.items():
            for parts in entries:
                if len(parts) >= 2 and parts[0] == f"/{fragment.name}" and parts[1] == "target":
                    matching_labels.append(fixup_label)
        if matching_labels:
            found = [lab for lab in matching_labels if lab in base_symbols]
            if found:
                target = found[0]
            else:
                unresolved_fragments.append(
                    f"{fragment.name} target label(s) {matching_labels} missing in base /__symbols__"
                )
        if target is None and not matching_labels and "target-path" not in fragment.props:
            unresolved_fragments.append(f"{fragment.name} has neither target label fixup nor target-path")
        if target is not None:
            resolved_targets.append((fragment.name, target))

    missing_fixup_labels: list[str] = []
    bad_fixup_paths: list[str] = []
    total_fixup_entries = 0
    for fixup_label, entries in fixups.items():
        if fixup_label not in base_symbols:
            missing_fixup_labels.append(fixup_label)
        for parts in entries:
            total_fixup_entries += 1
            if not parts or find_path(root, parts[0]) is None:
                bad_fixup_paths.append(f"{fixup_label}:{'/'.join(parts)}")
    if unresolved_fragments:
        fail(f"{label}: unresolved overlay root fragments: {unresolved_fragments}")
    if missing_fixup_labels:
        fail(f"{label}: overlay fixup labels missing from base /__symbols__: {sorted(set(missing_fixup_labels))}")
    if bad_fixup_paths:
        fail(f"{label}: overlay fixup entries reference missing paths: {bad_fixup_paths[:10]}")

    overlay_compatibles: set[str] = set()
    for node in walk(root):
        if node.name == "__overlay__":
            for child in node.children:
                if "compatible" in child.props:
                    overlay_compatibles.update(prop_strings(child.props["compatible"]))
    return {
        "root_fragments": len(root_fragments),
        "all_fragment_nodes": all_fragment_nodes,
        "all_overlay_nodes": all_overlay_nodes,
        "resolved_targets": resolved_targets,
        "total_fixup_entries": total_fixup_entries,
        "overlay_compatibles": overlay_compatibles,
        "base_symbols": base_symbols,
    }


def collect_dt_heaps(base_root: FdtNode) -> dict[str, str]:
    heaps: dict[str, str] = {}
    for node in walk(base_root):
        compatible = prop_strings(node.props.get("compatible", b""))
        if not any(c.startswith("mediatek,dmaheap-mtk-sec-") for c in compatible):
            continue
        heap_name = prop_first(node.props.get("heap-name", b""))
        align_name = prop_first(node.props.get("region-heap-align-name", b""))
        if heap_name:
            heaps[heap_name] = node.name
        if align_name:
            heaps[align_name] = node.name
    return heaps


def check_required(path: Path) -> bytes:
    if not path.is_file():
        fail(f"missing required artifact: {path}")
    data = path.read_bytes()
    if not data:
        fail(f"empty artifact: {path}")
    print(f"OK   {path.name}: {len(data)} bytes sha256={sha256(data)}")
    return data


def align_up(value: int, alignment: int) -> int:
    return (value + alignment - 1) // alignment * alignment


ARTIFACT_LAYOUT = {
    "arch/arm64/boot/Image.gz": "Image.gz",
    "arch/arm64/boot/Image": "Image",
    "System.map": "System.map",
    ".config": ".config",
    "kernel_device_modules-6.6/arch/arm64/boot/dts/mediatek/mt6785.dtb": "mt6785.dtb",
    "kernel_device_modules-6.6/arch/arm64/boot/dts/mediatek/rosemary.dtbo": "rosemary.dtbo",
    "dtbo.img": "dtbo.img",
}


def self_test(artifacts_dir: Path) -> int:
    """Run positive and negative fixture tests against exported artifacts.

    The fixtures are created in temporary directories outside the repository
    so that the patched-source checks are intentionally skipped and only the
    artifact/config/FDT/DTBO validation paths are exercised.
    """
    import os
    import random
    import subprocess
    import tempfile

    artifacts_dir = artifacts_dir.resolve()
    if not artifacts_dir.is_dir():
        fail(f"self-test artifacts directory does not exist: {artifacts_dir}")
    script = Path(__file__).resolve()
    missing_inputs = [
        name for name in ARTIFACT_LAYOUT.values()
        if not (artifacts_dir / name).is_file()
    ]
    if missing_inputs:
        fail(f"self-test artifacts directory lacks flat artifacts: {missing_inputs}")
    original = {
        rel: (artifacts_dir / name).read_bytes()
        for rel, name in ARTIFACT_LAYOUT.items()
    }
    image_rel = "arch/arm64/boot/Image"
    image_gz_rel = "arch/arm64/boot/Image.gz"
    config_rel = ".config"
    system_map_rel = "System.map"
    dtb_rel = "kernel_device_modules-6.6/arch/arm64/boot/dts/mediatek/mt6785.dtb"
    dtbo_rel = "kernel_device_modules-6.6/arch/arm64/boot/dts/mediatek/rosemary.dtbo"
    dtbo_img_rel = "dtbo.img"

    def recompress_image(image_bytes: bytes) -> bytes:
        return gzip.compress(image_bytes, compresslevel=6, mtime=0)

    def mutate_replace(rel: str, old: bytes, new: bytes) -> bytes:
        data = original[rel]
        if len(old) != len(new) or old not in data:
            fail(f"self-test mutation setup error on {rel}: {old!r} -> {new!r}")
        return data.replace(old, new)

    def run_case(
        name: str,
        *,
        mutations: dict[str, bytes] | None = None,
        status: str = "0",
        expect_rc: int,
        must_contain: tuple[str, ...] = (),
        must_not_contain: tuple[str, ...] = (),
    ) -> str:
        with tempfile.TemporaryDirectory(prefix="verify-fixture-") as td:
            root = Path(td)
            out = root / "out"
            for rel in ARTIFACT_LAYOUT:
                dest = out / rel
                dest.parent.mkdir(parents=True, exist_ok=True)
                data = (mutations or {}).get(rel)
                if data is None:
                    os.symlink(artifacts_dir / ARTIFACT_LAYOUT[rel], dest)
                else:
                    dest.write_bytes(data)
            status_file = root / "build-status.txt"
            status_file.write_text(status + "\n", encoding="utf-8")
            proc = subprocess.run(
                [sys.executable, str(script), str(out), str(status_file)],
                cwd=root,
                capture_output=True,
                text=True,
                timeout=180,
            )
            output = proc.stdout + proc.stderr
            failed = False
            reasons: list[str] = []
            if proc.returncode != expect_rc:
                failed = True
                reasons.append(
                    f"exit code {proc.returncode} != expected {expect_rc}"
                )
            for needle in must_contain:
                if needle not in output:
                    failed = True
                    reasons.append(f"missing expected output {needle!r}")
            for needle in must_not_contain:
                if needle in output:
                    failed = True
                    reasons.append(f"unexpected output {needle!r}")
            if failed:
                print(f"SELFTEST FAIL {name}: {'; '.join(reasons)}")
                print("---- verifier output tail ----")
                print("\n".join(output.splitlines()[-30:]))
                fail(f"self-test fixture {name!r} failed")
            print(f"SELFTEST PASS {name}")
            return output

    positive = run_case(
        "baseline-current-artifacts",
        expect_rc=0,
        must_contain=(
            "STATIC VALIDATION PASSED",
            "COMPAT-WARN: stock DTBO adds i2c0/touch@0",
            "COMPAT-WARN: stock DTBO overwrites goodix-gtx8@5d compatible",
            "COMPAT-WARN: stock DTBO overwrites i2c0 pinctrl states",
            "COMPAT-WARN: DMA heap names referenced by stock vendor gralloc",
            "dtbo.img compact stock layout verified",
            "padded_file_size=8388608",
            "COMPAT-WARN: new Image.gz",
            "mtk_svp_page-uncached is registered from DT",
            "all 18 stock DTBO fixup labels resolve",
            "mt6785.dtb scp_dvfs references stock sshub vcore/vsram regulators",
            "OK   System.map contains trusty_gz_log_probe",
        ),
        must_not_contain=("COMPAT-WARN: dtbo.img",),
    )
    if "Compatibility warnings: 12" not in positive:
        fail("self-test baseline warning count changed from the expected 12")

    run_case(
        "nonzero-build-status-skips-validation",
        status="1",
        expect_rc=0,
        must_contain=("Build did not succeed; static artifact validation skipped.",),
    )

    with tempfile.TemporaryDirectory(prefix="verify-fixture-missing-") as td:
        root = Path(td)
        out = root / "out"
        for rel in ARTIFACT_LAYOUT:
            if rel == image_gz_rel:
                continue
            dest = out / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            os.symlink(artifacts_dir / ARTIFACT_LAYOUT[rel], dest)
        status_file = root / "status"
        status_file.write_text("0\n", encoding="utf-8")
        proc = subprocess.run(
            [sys.executable, str(script), str(out), str(status_file)],
            cwd=root,
            capture_output=True,
            text=True,
            timeout=60,
        )
        if proc.returncode == 0 or "missing required artifact" not in proc.stdout + proc.stderr:
            fail("self-test missing-Image.gz fixture did not fail closed")
        print("SELFTEST PASS missing-required-artifact")

    run_case(
        "bad-gzip-Image-gz",
        mutations={image_gz_rel: b"not-a-gzip-image"},
        expect_rc=1,
        must_contain=("Image.gz is not gzip",),
    )
    run_case(
        "image-gz-Image-mismatch",
        mutations={image_rel: original[image_rel] + b"\x00"},
        expect_rc=1,
        must_contain=("does not decompress byte-for-byte to Image",),
    )
    bad_config = original[config_rel].replace(b"CONFIG_MTK_ION_COMPAT=y\n", b"")
    if bad_config == original[config_rel]:
        fail("self-test setup: CONFIG_MTK_ION_COMPAT=y not present in .config")
    run_case(
        "config-missing-required-option",
        mutations={config_rel: bad_config},
        expect_rc=1,
        must_contain=("expected config option missing: CONFIG_MTK_ION_COMPAT=y",),
    )
    bad_gz_config = original[config_rel].replace(
        b"CONFIG_MTK_GZ_LOG=y\n", b"# CONFIG_MTK_GZ_LOG is not set\n"
    )
    if bad_gz_config == original[config_rel]:
        fail("self-test setup: CONFIG_MTK_GZ_LOG=y not present in .config")
    run_case(
        "config-missing-mtk-gz-log",
        mutations={config_rel: bad_gz_config},
        expect_rc=1,
        must_contain=("expected config option missing: CONFIG_MTK_GZ_LOG=y",),
    )
    bad_tz_config = original[config_rel].replace(
        b"CONFIG_MICROTRUST_TZ_LOG=y\n", b"# CONFIG_MICROTRUST_TZ_LOG is not set\n"
    )
    if bad_tz_config == original[config_rel]:
        fail("self-test setup: CONFIG_MICROTRUST_TZ_LOG=y not present in .config")
    run_case(
        "config-missing-microtrust-tz-log",
        mutations={config_rel: bad_tz_config},
        expect_rc=1,
        must_contain=("expected config option missing: CONFIG_MICROTRUST_TZ_LOG=y",),
    )
    system_map_without_probe = original[system_map_rel].replace(
        b" trusty_gz_log_probe\n", b" trusty_gz_log_probX\n"
    )
    if system_map_without_probe == original[system_map_rel]:
        fail("self-test setup: trusty_gz_log_probe symbol not present in System.map")
    run_case(
        "system-map-missing-gz-log-probe",
        mutations={system_map_rel: system_map_without_probe},
        expect_rc=1,
        must_contain=(
            "System.map lacks trusty_gz_log_probe; "
            "CONFIG_MTK_GZ_LOG=y is set but gz-log driver was not linked",
        ),
    )
    run_case(
        "config-debug-info-btf-enabled",
        mutations={config_rel: original[config_rel] + b"CONFIG_DEBUG_INFO_BTF=y\n"},
        expect_rc=1,
        must_contain=("CONFIG_DEBUG_INFO_BTF is still enabled",),
    )

    ion_marker = b"mtk_ion_compat: legacy /dev/ion ABI"
    udc_marker = b"udc lib init"
    image_without_ion = original[image_rel].replace(ion_marker, b"X" * len(ion_marker))
    if image_without_ion == original[image_rel]:
        fail("self-test setup: ION marker not present in Image")
    run_case(
        "image-missing-ion-compat-marker",
        mutations={
            image_rel: image_without_ion,
            image_gz_rel: recompress_image(image_without_ion),
        },
        expect_rc=1,
        must_contain=("Image does not contain the mtk_ion_compat marker string",),
    )
    image_without_udc = original[image_rel].replace(udc_marker, b"X" * len(udc_marker))
    if image_without_udc == original[image_rel]:
        fail("self-test setup: UDC marker not present in Image")
    run_case(
        "image-missing-udc-zlib-marker",
        mutations={
            image_rel: image_without_udc,
            image_gz_rel: recompress_image(image_without_udc),
        },
        expect_rc=1,
        must_contain=("Image does not contain the MTK UDC zlib marker string",),
    )
    run_case(
        "dtb-root-compatible-missing-stock-string",
        mutations={dtb_rel: mutate_replace(dtb_rel, b"mediatek,MT6785", b"mediatek,MT6786")},
        expect_rc=1,
        must_contain=("lacks stock string 'mediatek,MT6785'",),
    )
    run_case(
        "dtb-touch-pinctrl-state-mismatch",
        mutations={dtb_rel: mutate_replace(dtb_rel, b"ts_int_active", b"ts_int_activa")},
        expect_rc=1,
        must_contain=("i2c0 pinctrl-names does not match stock touch states",),
    )
    run_case(
        "dtb-missing-stock-overlay-fixup-label",
        mutations={dtb_rel: mutate_replace(dtb_rel, b"i2c1\x00", b"i2cX\x00")},
        expect_rc=1,
        must_contain=("stock overlay target labels absent from new base",),
    )
    run_case(
        "dtb-scp-dvfs-sshub-regulator-name-mismatch",
        mutations={
            dtb_rel: mutate_replace(
                dtb_rel, b"vcore_sshub\x00", b"vcore_sshuX\x00"
            )
        },
        expect_rc=1,
        must_contain=("buck-vcore-sshub 'regulator-name'",),
    )
    run_case(
        "dtb-missing-dma-heap-name-warning",
        mutations={
            dtb_rel: mutate_replace(
                dtb_rel,
                b"mtk_wfd_region-aligned",
                b"mtk_wfd_region-aligxxx",
            )
        },
        expect_rc=0,
        must_contain=(
            "DMA heap names referenced by stock vendor gralloc or 6.6 kernel drivers "
            "but not registered by current DT/config: ['mtk_2d_fr_region', "
            "'mtk_2d_fr_region-aligned', 'mtk_prot_page-uncached', "
            "'mtk_wfd_page-uncached', 'mtk_wfd_region-aligned']",
        ),
    )
    baseline_dup_warn = (
        "COMPAT-WARN: stock DTBO adds i2c0/touch@0 "
        "(focaltech,fts, reg 0x38) next to base i2c0/touchscreen@38"
    )
    if baseline_dup_warn not in positive:
        fail("self-test setup: duplicate-touch warning missing from baseline")
    run_case(
        "dtb-touch-duplicate-warning-removed-when-base-client-absent",
        mutations={dtb_rel: mutate_replace(dtb_rel, b"touchscreen@38", b"touchscreen@39")},
        expect_rc=0,
        must_not_contain=(baseline_dup_warn,),
    )
    run_case(
        "overlay-missing-fixup-label",
        mutations={
            dtbo_rel: mutate_replace(dtbo_rel, b"pd_adapter", b"pd_adaptXr")
        },
        expect_rc=1,
        must_contain=("overlay fixup labels missing from base /__symbols__",),
    )
    run_case(
        "overlay-without-root-fragments",
        mutations={dtbo_rel: original[dtb_rel]},
        expect_rc=1,
        must_contain=("rosemary.dtbo has no root-level fragment nodes",),
    )
    run_case(
        "dtbo-img-bad-table-magic",
        mutations={
            dtbo_img_rel: b"\x00\x00\x00\x00" + original[dtbo_img_rel][4:]
        },
        expect_rc=1,
        must_contain=("dtbo.img: bad DT table magic",),
    )
    run_case(
        "dtbo-img-missing-rosemary-dtbo-entry",
        mutations={
            dtbo_rel: mutate_replace(dtbo_rel, b"xiaomi-touch", b"xiaomi-toucX")
        },
        expect_rc=1,
        must_contain=("dtbo.img does not contain rosemary.dtbo",),
    )
    good_dtbo_img = original[dtbo_img_rel]
    if len(good_dtbo_img) != STOCK_BOOT_REFERENCE["dtbo_partition_size"]:
        fail(
            "self-test setup: baseline dtbo.img is not padded to stock DTBO "
            f"partition size {STOCK_BOOT_REFERENCE['dtbo_partition_size']}"
        )
    misaligned_dtbo = bytearray(good_dtbo_img)
    struct.pack_into(">I", misaligned_dtbo, 32 + 4, 2048)
    run_case(
        "dtbo-img-compact-entry-offset-violation",
        mutations={dtbo_img_rel: bytes(misaligned_dtbo)},
        expect_rc=1,
        must_contain=(
            "dtbo.img entry 0 offset=2048 differs from stock compact expected offset=64",
        ),
    )
    run_case(
        "dtbo-img-not-padded-to-partition-size",
        mutations={dtbo_img_rel: good_dtbo_img[:16384]},
        expect_rc=1,
        must_contain=(
            "dtbo.img file size 16384 != stock DTBO partition size 8388608",
        ),
    )
    nonzero_padding = bytearray(good_dtbo_img)
    nonzero_padding[-1] = 1
    run_case(
        "dtbo-img-nonzero-padding",
        mutations={dtbo_img_rel: bytes(nonzero_padding)},
        expect_rc=1,
        must_contain=("dtbo.img padding after table total_size is not all zero",),
    )

    # Boot-fit overflow: append incompressible data so Image.gz exceeds the
    # 64 MiB boot partition arithmetic (current headroom is ~7.3 MiB).
    rng = random.Random(1234)
    overflow_suffix = rng.randbytes(9 * 1024 * 1024)
    overflow_image = original[image_rel] + overflow_suffix
    run_case(
        "boot-fit-overflow",
        mutations={
            image_rel: overflow_image,
            image_gz_rel: gzip.compress(
                overflow_image, compresslevel=1, mtime=0
            ),
        },
        expect_rc=1,
        must_contain=("does not fit 64 MiB boot partition",),
    )

    print("SELFTEST PASSED (25 fixtures; baseline + 24 negative/mutation checks)")
    return 0


def main() -> int:
    if len(sys.argv) == 3 and sys.argv[1] == "--self-test":
        return self_test(Path(sys.argv[2]))
    if len(sys.argv) != 3:
        print(
            f"Usage: {sys.argv[0]} <out-dir> <build-status-file>\n"
            f"       {sys.argv[0]} --self-test <flat-artifacts-dir>",
            file=sys.stderr,
        )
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

    system_map_text = check_required(out / "System.map").decode("utf-8", "replace")
    if " trusty_gz_log_probe\n" not in system_map_text:
        fail(
            "System.map lacks trusty_gz_log_probe; "
            "CONFIG_MTK_GZ_LOG=y is set but gz-log driver was not linked"
        )
    print("OK   System.map contains trusty_gz_log_probe (CONFIG_MTK_GZ_LOG=y linked)")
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
        "CONFIG_COMPAT=y",
        "CONFIG_DEVICE_MODULES_ALLOW_BUILTIN=y",
        "CONFIG_DMABUF_HEAPS=y",
        "CONFIG_DEVICE_MODULES_DMABUF_HEAPS_SYSTEM=y",
        "CONFIG_MTK_ION_COMPAT=y",
        "CONFIG_MTK_GZ_LOG=y",
        "CONFIG_MICROTRUST_TZ_LOG=y",
        "CONFIG_MTK_TRUSTED_MEMORY_SUBSYSTEM=y",
        "CONFIG_MTK_SECURE_MEM_SUPPORT=y",
        "CONFIG_MTK_PROT_MEM_SUPPORT=y",
        "CONFIG_MTK_PROT_MEM_SSHEAP_V2=y",
        "CONFIG_TOUCHSCREEN_FOCALTECH_FT3418=y",
        "CONFIG_TOUCHSCREEN_GOODIX_GT9886=y",
        "CONFIG_TOUCHSCREEN_XIAOMI_TOUCHFEATURE=y",
        "CONFIG_FPC_FINGERPRINT=y",
        "CONFIG_GOODIX_FINGERPRINT=y",
        "CONFIG_NFC_CHIP_SUPPORT=y",
        "CONFIG_NFC_ST21NFC=y",
        "CONFIG_DEVICE_MODULES_SCSI_UFS_MEDIATEK=y",
        "CONFIG_DEVICE_MODULES_PHY_MTK_UFS=y",
        "CONFIG_DRM_PANEL_ROSEMARY_S6E8FC0=y",
        "CONFIG_DRM_MEDIATEK_V2=y",
    ]
    for line in required_config:
        if line not in config_lines:
            fail(f"expected config option missing: {line}")
        print(f"OK   .config contains {line}")
    if "CONFIG_DEBUG_INFO_BTF=y" in config_lines:
        fail("CONFIG_DEBUG_INFO_BTF is still enabled despite cloud compile override")
    print("OK   .config has no DEBUG_INFO_BTF (compile-only override active)")

    ion_marker = b"mtk_ion_compat: legacy /dev/ion ABI"
    if ion_marker not in image:
        fail(
            "Image does not contain the mtk_ion_compat marker string; "
            "CONFIG_MTK_ION_COMPAT=y is set but the driver was not linked"
        )
    print("OK   Image contains mtk_ion_compat legacy /dev/ion marker")

    if b"udc lib init" not in image:
        fail(
            "Image does not contain the MTK UDC zlib marker string; "
            "CONFIG_MTK_ECCI_DRIVER=y is set but mediatek_modules/udc "
            "was not linked built-in"
        )
    print("OK   Image contains MTK UDC zlib (udc_lib) built-in marker")

    # Verify reviewed remediation patches were actually applied to the cloud
    # checkouts.  The validation step runs from the repository root, where
    # work/upstream/ exists; skip this only when validating an extracted
    # artifact directory without a source tree.
    dev_heaps = Path.cwd() / "work/upstream/device-modules/drivers/dma-buf/heaps"
    kern_defconfig = (
        Path.cwd()
        / "work/upstream/kernel-6.6/arch/arm64/configs/rosemary_66_defconfig"
    )
    if dev_heaps.is_dir() and kern_defconfig.is_file():
        ion_driver = dev_heaps / "mtk_ion_compat.c"
        if not ion_driver.is_file() or ion_driver.stat().st_size == 0:
            fail(f"patched ION compat driver missing or empty: {ion_driver}")
        driver_text = ion_driver.read_text(encoding="utf-8", errors="replace")
        for needle in (
            'name = "ion"',
            "misc_register(&ion_compat_misc)",
            "dma_heap_find(",
            "dma_heap_buffer_alloc(",
            "ion_compat_ioctl_native",
            "ion_compat_ioctl_compat",
            ".compat_ioctl = ion_compat_compat_ioctl",
            "MODULE_LICENSE(\"GPL v2\")",
        ):
            if needle not in driver_text:
                fail(f"patched ION compat driver lacks expected element: {needle!r}")
        kconfig_text = (dev_heaps / "Kconfig").read_text(encoding="utf-8", errors="replace")
        if "config MTK_ION_COMPAT" not in kconfig_text:
            fail("patched device-modules heaps Kconfig lacks config MTK_ION_COMPAT")
        makefile_text = (dev_heaps / "Makefile").read_text(encoding="utf-8", errors="replace")
        if "obj-$(CONFIG_MTK_ION_COMPAT) += mtk_ion_compat.o" not in makefile_text:
            fail("patched device-modules heaps Makefile lacks mtk_ion_compat.o build rule")
        defconfig_text = kern_defconfig.read_text(encoding="utf-8", errors="replace")
        for expected in (
            "CONFIG_MTK_ION_COMPAT=y",
            "CONFIG_MTK_GZ_LOG=y",
            "CONFIG_MICROTRUST_TZ_LOG=y",
        ):
            if expected not in defconfig_text:
                fail(f"patched rosemary_66_defconfig lacks {expected}")
        mt6785_dts = (
            Path.cwd()
            / "work/upstream/device-modules/arch/arm64/boot/dts/mediatek/mt6785.dts"
        )
        dts_text = mt6785_dts.read_text(encoding="utf-8", errors="replace")
        if 'compatible = "mediatek,MT6785", "mediatek,mt6785";' not in dts_text:
            fail(
                "patched mt6785.dts lacks both stock (mediatek,MT6785) and "
                "6.6-driver (mediatek,mt6785) root compatible strings"
            )
        mt6785_dtsi = (
            Path.cwd()
            / "work/upstream/device-modules/arch/arm64/boot/dts/mediatek/mt6785.dtsi"
        )
        dtsi_text = mt6785_dtsi.read_text(encoding="utf-8", errors="replace")
        dtsi_needles = (
            "ts_int_active: ts_int_active {",
            "ts_reset_active: ts_reset_active {",
            "ts_int_suspend: ts_int_suspend {",
            "ts_reset_suspend: ts_reset_suspend {",
            "ts_i2c_mode: ts_i2c_mode {",
            "ts_eint_high: ts_eint_high {",
            'pinctrl-names = "default", "ts_int_active",',
            "pinctrl-6 = <&ts_eint_high>;",
            "dsi_te: dsi_te {",
            'compatible = "mediatek, DSI_TE-eint", "mediatek, dsi_te-eint";',
            "gpio_usage_mapping: gpio_usage_mapping {",
            "i2c1: i2c@11008000 {",
            "i2c8: i2c@1101b000 {",
            "irq_nfc: irq_nfc {",
            "irtx_pwm: irtx_pwm {",
            "pmic: main_pmic: mt6359p {",
            "dvfsrc-vscp-supply = <&dvfsrc_vscp>;",
            "sshub-vcore-supply = <&mt6359p_vcore_sshub_reg>;",
            "sshub-vsram-supply = <&mt6359p_vsram_others_sshub_ldo>;",
            "mt6359p_vcore_sshub_reg: buck-vcore-sshub {",
            "mt6359p_vsram_others_sshub_ldo: ldo-vsram-others-sshub {",
            "msdc1_ins: msdc1_ins {",
            "subpmic_mtk: mt6360_pmu: mt6360@34 {",
            "mt6360_ldo1: mt_pmic_vfp_ldo_reg: ldo1 {",
            "mt6360_ldo2: mt_pmic_vtp_ldo_reg: ldo2 {",
            "pmic_clock_buffer_ctrl: pmic_clock_buffer_ctrl {",
            "smart_pa: smart_pa {",
            "subpmic_pmu_eint: mt6360_pmu_eint {",
            "tcpc_pd: tcpc_pd {",
            "thermal_message: thermal-message {",
            "touch: touch {",
            "xiaomi_touch: xiaomi-touch {",
        )
        for needle in dtsi_needles:
            if needle not in dtsi_text:
                fail(f"patched mt6785.dtsi lacks expected DT/stock-fixup element: {needle!r}")
        build_sh = Path.cwd() / "work/upstream/kernel-6.6/build.sh"
        build_text = build_sh.read_text(encoding="utf-8", errors="replace")
        for needle in (
            "NBKERNEL safety: never stage dtbo/vendor_dlkm/system_dlkm images.",
            "NBKERNEL safety: reject the unreviewed upstream tuna example template.",
            "NBKERNEL safety: strip generic partition flash calls from upstream",
        ):
            if needle not in build_text:
                fail(f"patched kernel build.sh lacks safety marker: {needle!r}")
        if 'cp "$OUT/dtbo.img" "$stage/dtbo.img"' in build_text:
            fail("patched kernel build.sh still copies dtbo.img into AnyKernel3")
        if build_text.count("--layout=compact --pad_to=8388608") < 2:
            fail(
                "patched kernel build.sh does not invoke mkdtboimg.py with "
                "--layout=compact --pad_to=8388608 in both DTBO pack paths"
            )
        if '--page_size=2048 --id=0 "$dtbo"' in build_text:
            fail(
                "patched kernel build.sh still packs dtbo.img with the old "
                "page-aligned, unpadded mkdtboimg.py invocation"
            )
        mkdtboimg = Path.cwd() / "work/upstream/kernel-6.6/scripts/mkdtboimg.py"
        mkdtboimg_text = mkdtboimg.read_text(encoding="utf-8", errors="replace")
        for needle in (
            'choices=("page", "compact")',
            '"--pad_to"',
            'blob_alignment = 1 if args.layout == "compact" else args.page_size',
            "image += b\"\\x00\" * (args.pad_to - len(image))",
        ):
            if needle not in mkdtboimg_text:
                fail(f"patched mkdtboimg.py lacks expected DTBO layout element: {needle!r}")
        udc_kbuild = (
            Path.cwd() / "work/upstream/mediatek-modules/udc/Kbuild"
        )
        udc_text = udc_kbuild.read_text(encoding="utf-8", errors="replace")
        if "obj-y += udc_lib.o" not in udc_text or "obj-m += udc_lib.o" not in udc_text:
            fail("patched mediatek-modules/udc/Kbuild lacks built-in/module udc_lib rules")
        if "-DZ_PREFIX" not in udc_text:
            fail(
                "patched mediatek-modules/udc/Kbuild lacks -DZ_PREFIX; "
                "zlib crc32 collides with sensorHub nanohub comms.c crc32"
            )
        kern_makefile = Path.cwd() / "work/upstream/kernel-6.6/Makefile"
        kern_make_text = kern_makefile.read_text(encoding="utf-8", errors="replace")
        if "drivers-y += mediatek_modules/udc/" not in kern_make_text:
            fail("patched kernel Makefile lacks mediatek_modules/udc built-in rule")
        print(
            "OK   patched ION compat source, Kconfig, Makefile, defconfig, "
            "mt6785.dts root compatible, mt6785.dtsi touch pinctrl states, "
            "18 stock DTBO fixup labels and SCP DVFS sshub supplies, "
            "stock-layout padded DTBO packer, safe "
            "AnyKernel3 packaging and built-in "
            f"MTK UDC zlib rules verified ({ion_driver.stat().st_size} bytes)"
        )
    else:
        print("NOTE patched upstream source tree not found from workspace; source checks skipped")

    dts_dir = out / "kernel_device_modules-6.6/arch/arm64/boot/dts/mediatek"
    dtb = check_required(dts_dir / "mt6785.dtb")
    dtbo = check_required(dts_dir / "rosemary.dtbo")
    dtb_info = parse_fdt(dtb, "mt6785.dtb")
    dtbo_info = parse_fdt(dtbo, "rosemary.dtbo")
    dtb_root = dtb_info["root"]
    dtbo_root = dtbo_info["root"]
    compat = nice(dtb_root.props.get("compatible", b""))
    model = nice(dtb_root.props.get("model", b""))
    base_symbols = symbols_of(dtb_root)
    print(
        f"mt6785.dtb: model={model!r} compatible={compat!r} "
        f"nodes={dtb_info['node_count']} props={dtb_info['prop_count']} symbols={len(base_symbols)}"
    )
    root_compatibles = prop_strings(dtb_root.props.get("compatible", b""))
    if "mediatek,mt6785" not in root_compatibles:
        fail("mt6785.dtb root compatible lacks 'mediatek,mt6785' used by 6.6 ccci/mdp drivers")
    if STOCK_BASE_COMPATIBLE not in root_compatibles:
        fail(
            "mt6785.dtb root compatible lacks stock string "
            f"{STOCK_BASE_COMPATIBLE!r}; review/apply device-modules-0002 patch"
        )
    print(
        f"OK   mt6785.dtb root compatible carries both stock {STOCK_BASE_COMPATIBLE!r} "
        "and 6.6 driver 'mediatek,mt6785'"
    )

    touch_i2c0 = find_path(dtb_root, "/soc/i2c@11007000")
    touch_pio = find_path(dtb_root, "/soc/pinctrl@10005000")
    touch_names = [
        "default",
        "ts_int_active",
        "ts_reset_active",
        "ts_int_suspend",
        "ts_reset_suspend",
        "ts_i2c_mode",
        "ts_eint_high",
    ]
    if touch_i2c0 is None or touch_pio is None:
        fail("mt6785.dtb lacks i2c0 or pio node needed for touch pinctrl")
    if prop_strings(touch_i2c0.props.get("pinctrl-names", b"")) != touch_names:
        fail(
            "mt6785.dtb i2c0 pinctrl-names does not match stock touch states: "
            f"{prop_strings(touch_i2c0.props.get('pinctrl-names', b''))}"
        )
    phandles: dict[int, FdtNode] = {}
    for node in walk(dtb_root):
        if "phandle" in node.props and len(node.props["phandle"]) == 4:
            phandles[struct.unpack(">I", node.props["phandle"])[0]] = node
    touch_state_expect = {
        "ts_int_active": ((0x100,), {"input-enable", "bias-pull-up"}),
        "ts_reset_active": ((0x200,), {"output-high"}),
        "ts_int_suspend": ((0x100,), {"output-low"}),
        "ts_reset_suspend": ((0x200,), {"output-low"}),
        "ts_i2c_mode": ((0x3301, 0x3401), set()),
        "ts_eint_high": ((0x100,), {"output-high"}),
    }
    for idx, state in enumerate(touch_names):
        prop = f"pinctrl-{idx}"
        raw = touch_i2c0.props.get(prop, b"")
        if len(raw) != 4:
            fail(f"mt6785.dtb i2c0 {prop} missing or not a single phandle")
        target = phandles.get(struct.unpack(">I", raw)[0])
        if state == "default":
            if target is None or target.name != "i2c0-pins":
                fail("mt6785.dtb i2c0 pinctrl-0 does not reference i2c0-pins")
            continue
        if target is None or target.name != state:
            fail(f"mt6785.dtb i2c0 {prop} does not reference expected {state} node")
        pin_node = find_child(target, "pins_cmd_dat")
        if pin_node is None:
            fail(f"mt6785.dtb touch pinctrl state {state} lacks pins_cmd_dat")
        expected_pins, expected_flags = touch_state_expect[state]
        raw_pins = pin_node.props.get("pinmux", b"")
        if len(raw_pins) != 4 * len(expected_pins) or struct.unpack(
            f">{len(expected_pins)}I", raw_pins
        ) != expected_pins:
            fail(f"mt6785.dtb touch pinctrl state {state} has unexpected pinmux")
        for flag in expected_flags:
            if flag not in pin_node.props:
                fail(f"mt6785.dtb touch pinctrl state {state} lacks {flag}")
    print(
        "OK   mt6785.dtb i2c0 carries all stock touch pinctrl states "
        "(ts_int/reset active/suspend, ts_i2c_mode, ts_eint_high)"
    )

    ov = overlay_info(dtbo_root, dtb_root, "rosemary.dtbo")
    print(
        f"rosemary.dtbo: root_fragments={ov['root_fragments']} "
        f"overlay_nodes={ov['all_overlay_nodes']} fragment_named_nodes={ov['all_fragment_nodes']} "
        f"props={dtbo_info['prop_count']} base_symbols={len(ov['base_symbols'])}"
    )
    print(
        f"Overlay resolution: root_fragments_resolved={len(ov['resolved_targets'])}/"
        f"{ov['root_fragments']} fixup_entries={ov['total_fixup_entries']} "
        f"targets={[target for _, target in ov['resolved_targets']]}"
    )
    if ov["root_fragments"] == 0:
        fail("rosemary.dtbo has no root-level fragment nodes")
    missing_stock_targets = sorted(STOCK_OVERLAY_TARGET_LABELS - set(base_symbols))
    if missing_stock_targets:
        fail(
            f"stock overlay target labels absent from new base ({len(missing_stock_targets)}): "
            f"{missing_stock_targets}"
        )
    for label in sorted(STOCK_OVERLAY_TARGET_LABELS):
        symbol_path = base_symbols[label]
        if find_path(dtb_root, symbol_path) is None:
            fail(f"stock overlay fixup label {label!r} resolves to missing path {symbol_path!r}")

    pio_phandle = prop_cells(touch_pio.props.get("phandle", b""))
    if len(pio_phandle) != 1:
        fail("mt6785.dtb pio node lacks single-cell phandle")
    pio_phandle = pio_phandle[0]

    def require_path(path: str) -> FdtNode:
        node = find_path(dtb_root, path)
        if node is None:
            fail(f"mt6785.dtb lacks expected node {path}")
        return node

    def require_cells(node: FdtNode, prop: str, expected: list[int]) -> None:
        actual = prop_cells(node.props.get(prop, b""))
        if actual != expected:
            fail(
                f"mt6785.dtb {node.name} property {prop!r} cells {actual} "
                f"!= expected {expected}"
            )

    def require_compat(node: FdtNode, expected: str) -> None:
        if expected not in prop_strings(node.props.get("compatible", b"")):
            fail(f"mt6785.dtb {node.name} lacks compatible {expected!r}")

    def require_prop_string(node: FdtNode, prop: str, expected: str) -> None:
        if prop_first(node.props.get(prop, b"")) != expected:
            fail(
                f"mt6785.dtb {node.name} {prop!r}={prop_first(node.props.get(prop, b''))!r} "
                f"!= expected {expected!r}"
            )

    def require_pio_irq(node: FdtNode, pin: int, irq_type: int) -> None:
        parent = prop_cells(node.props.get("interrupt-parent", b""))
        if parent != [pio_phandle]:
            fail(f"mt6785.dtb {node.name} interrupt-parent does not reference pio")
        actual = prop_cells(node.props.get("interrupts", b""))
        if actual != [pin, irq_type]:
            fail(
                f"mt6785.dtb {node.name} interrupts {actual} != expected "
                f"2-cell [{pin}, {irq_type}]"
            )

    # Validate the 18 nodes/labels required by the stock HyperOS/Ship DTBO.
    dsi_te = require_path("/dsi_te")
    require_compat(dsi_te, "mediatek, DSI_TE-eint")
    require_prop_string(dsi_te, "status", "okay")
    require_pio_irq(dsi_te, 43, 1)  # IRQ_TYPE_EDGE_RISING

    usage = require_path("/gpio_usage_mapping")
    require_compat(usage, "mediatek,gpio_usage_mapping")
    for prop_name, pin in (
        ("GPIO_SIM1_SIO", 0x80),
        ("GPIO_SIM1_SRST", 0x81),
        ("GPIO_SIM1_SCLK", 0x82),
        ("GPIO_SIM2_SCLK", 0x83),
        ("GPIO_SIM2_SRST", 0x84),
        ("GPIO_SIM2_SIO", 0x85),
        ("GPIO_SIM1_HOT_PLUG", 0x8C),
        ("GPIO_SIM2_HOT_PLUG", 0x8D),
    ):
        require_cells(usage, prop_name, [pio_phandle, pin, 0])

    irq_nfc = require_path("/irq_nfc")
    require_compat(irq_nfc, "mediatek,irq_nfc-eint")
    require_pio_irq(irq_nfc, 31, 4)  # IRQ_TYPE_LEVEL_HIGH

    irtx_pwm = require_path("/irtx_pwm")
    require_compat(irtx_pwm, "mediatek,irtx-pwm")
    require_cells(irtx_pwm, "pwm_ch", [0])
    require_cells(irtx_pwm, "pwm_data_invert", [0])

    msdc1_ins = require_path("/msdc1_ins")
    require_pio_irq(msdc1_ins, 8, 8)  # IRQ_TYPE_LEVEL_LOW

    clkbuf = require_path("/pmic_clock_buffer_ctrl")
    require_compat(clkbuf, "mediatek,pmic_clock_buffer")
    require_cells(clkbuf, "mediatek,clkbuf-quantity", [7])
    require_cells(clkbuf, "mediatek,clkbuf-config", [2, 1, 1, 2, 0, 0, 1])
    require_cells(clkbuf, "mediatek,clkbuf-output-impedance", [4, 4, 4, 4, 0, 0, 4])
    require_cells(clkbuf, "mediatek,clkbuf-controls-for-desense", [0, 4, 0, 3, 0, 0, 0])

    smart_pa = require_path("/smart_pa")
    require_pio_irq(smart_pa, 69, 8)  # IRQ_TYPE_LEVEL_LOW

    subpmic_eint_path = base_symbols["subpmic_pmu_eint"]
    if subpmic_eint_path != "/mt6360_pmu_eint":
        fail(f"subpmic_pmu_eint resolves to {subpmic_eint_path!r}, expected /mt6360_pmu_eint")
    require_pio_irq(require_path(subpmic_eint_path), 16, 2)  # IRQ_TYPE_EDGE_FALLING

    tcpc_pd = require_path("/tcpc_pd")
    require_pio_irq(tcpc_pd, 7, 2)  # IRQ_TYPE_EDGE_FALLING

    thermal = require_path("/thermal-message")
    require_prop_string(thermal, "board-sensor", "VIRTUAL-SENSOR")

    touch_root = require_path("/touch")
    require_compat(touch_root, "goodix,touch")
    require_compat(touch_root, "mediatek,touch")
    require_pio_irq(touch_root, 1, 2)  # IRQ_TYPE_EDGE_FALLING
    require_cells(touch_root, "focaltech,eint-gpio", [pio_phandle, 1, 0])
    require_cells(touch_root, "focaltech,reset-gpio", [pio_phandle, 2, 0])
    require_cells(touch_root, "tpd-resolution", [1080, 2160])
    require_prop_string(touch_root, "tpd-cfg-version", "config19")
    ldo2_node = require_path(base_symbols["mt_pmic_vtp_ldo_reg"])
    touch_vtouch = prop_cells(touch_root.props.get("vtouch-supply", b""))
    ldo2_phandle = prop_cells(ldo2_node.props.get("phandle", b""))
    if touch_vtouch != ldo2_phandle:
        fail("mt6785.dtb /touch vtouch-supply does not reference mt_pmic_vtp_ldo_reg")

    xiaomi_path = base_symbols["xiaomi_touch"]
    if xiaomi_path != "/xiaomi-touch":
        fail(f"xiaomi_touch resolves to {xiaomi_path!r}, expected /xiaomi-touch")
    xiaomi = require_path(xiaomi_path)
    require_compat(xiaomi, "xiaomi-touch")
    require_prop_string(xiaomi, "touch,name", "xiaomi-touch")
    require_prop_string(xiaomi, "status", "okay")

    main_pmic = require_path(base_symbols["main_pmic"])
    if not main_pmic.name.startswith("mt6359p"):
        fail(f"main_pmic resolves to unexpected node {main_pmic.name}")
    require_compat(main_pmic, "mediatek,mt6359p")
    require_pio_irq(main_pmic, 193, 4)  # IRQ_TYPE_LEVEL_HIGH

    mt6360_pmu = require_path(base_symbols["mt6360_pmu"])
    if mt6360_pmu.name != "mt6360@34":
        fail(f"mt6360_pmu resolves to unexpected node {mt6360_pmu.name}")
    require_compat(mt6360_pmu, "mediatek,mt6360")

    vfp = require_path(base_symbols["mt_pmic_vfp_ldo_reg"])
    if vfp.name != "ldo1":
        fail(f"mt_pmic_vfp_ldo_reg resolves to unexpected node {vfp.name}")
    require_prop_string(vfp, "regulator-name", "VFP")

    vtp = require_path(base_symbols["mt_pmic_vtp_ldo_reg"])
    if vtp.name != "ldo2":
        fail(f"mt_pmic_vtp_ldo_reg resolves to unexpected node {vtp.name}")
    require_prop_string(vtp, "regulator-name", "vtp")

    i2c1 = require_path("/soc/i2c@11008000")
    require_compat(i2c1, "mediatek,mt6781-i2c")
    require_compat(i2c1, "mediatek,mt8183-i2c")
    require_cells(i2c1, "reg", [0, 0x11008000, 0, 0x1000, 0, 0x11000100, 0, 0x80])
    require_cells(i2c1, "interrupts", [0, 106, 8])  # GIC_SPI 106 LEVEL_LOW
    require_cells(i2c1, "clock-div", [1])
    require_cells(i2c1, "clock-frequency", [400000])
    require_cells(i2c1, "#address-cells", [1])
    require_cells(i2c1, "#size-cells", [0])
    require_cells(i2c1, "scl-gpio-id", [61])
    require_cells(i2c1, "sda-gpio-id", [62])
    require_prop_string(i2c1, "status", "okay")
    if "i2c1_pins" not in base_symbols:
        fail("stock DTBO fixup requires i2c1 pin state missing from mt6785.dtb")
    i2c1_pins = require_path(base_symbols["i2c1_pins"])
    require_cells(i2c1, "pinctrl-0", prop_cells(i2c1_pins.props.get("phandle", b"")))

    i2c8 = require_path("/soc/i2c@1101b000")
    require_compat(i2c8, "mediatek,mt6781-i2c")
    require_compat(i2c8, "mediatek,mt8183-i2c")
    require_cells(i2c8, "reg", [0, 0x1101b000, 0, 0x1000, 0, 0x11000780, 0, 0x80])
    require_cells(i2c8, "interrupts", [0, 113, 8])  # GIC_SPI 113 LEVEL_LOW
    require_cells(i2c8, "clock-div", [1])
    require_cells(i2c8, "clock-frequency", [400000])
    require_cells(i2c8, "#address-cells", [1])
    require_cells(i2c8, "#size-cells", [0])
    require_prop_string(i2c8, "status", "okay")

    scp_dvfs = require_path(base_symbols["scp_dvfs"])
    require_compat(scp_dvfs, "mediatek,scp_dvfs")
    require_cells(scp_dvfs, "dvfsrc-opp-num", [6])
    for symbol, supply_prop in (
        ("pmic", "pmic"),
        ("dvfsrc_vscp", "dvfsrc-vscp-supply"),
    ):
        target = require_path(base_symbols[symbol])
        target_phandle = prop_cells(target.props.get("phandle", b""))
        if len(target_phandle) != 1:
            fail(f"mt6785.dtb {symbol} lacks single-cell phandle")
        if prop_cells(scp_dvfs.props.get(supply_prop, b"")) != target_phandle:
            fail(
                f"scp_dvfs {supply_prop} does not reference expected {symbol} node"
            )
    for symbol, node_name, reg_name, vmin, vmax, supply_prop in (
        (
            "mt6359p_vcore_sshub_reg",
            "buck-vcore-sshub",
            "vcore_sshub",
            400000,
            1193750,
            "sshub-vcore-supply",
        ),
        (
            "mt6359p_vsram_others_sshub_ldo",
            "ldo-vsram-others-sshub",
            "vsram_others_sshub",
            500000,
            1193750,
            "sshub-vsram-supply",
        ),
    ):
        regulator = require_path(base_symbols[symbol])
        if regulator.name != node_name:
            fail(f"scp_dvfs sshub regulator node {regulator.name!r} != {node_name!r}")
        require_prop_string(regulator, "regulator-name", reg_name)
        require_cells(regulator, "regulator-min-microvolt", [vmin])
        require_cells(regulator, "regulator-max-microvolt", [vmax])
        regulator_phandle = prop_cells(regulator.props.get("phandle", b""))
        if len(regulator_phandle) != 1:
            fail(f"scp_dvfs sshub regulator {symbol} lacks single-cell phandle")
        if prop_cells(scp_dvfs.props.get(supply_prop, b"")) != regulator_phandle:
            fail(
                f"scp_dvfs sshub regulator {supply_prop} does not reference {symbol}"
            )
    print(
        "OK   mt6785.dtb scp_dvfs references stock sshub vcore/vsram regulators, "
        "dvfsrc-vscp supply and pmic phandle"
    )

    if prop_cells(touch_pio.props.get("#interrupt-cells", b"")) != [2]:
        fail("mt6785.dtb pio #interrupt-cells is not 2; 6.6 eint xlate expects 2-cell specs")
    print(
        f"OK   all {len(STOCK_OVERLAY_TARGET_LABELS)} stock DTBO fixup labels resolve "
        "and required base nodes/properties are valid for 6.6 two-cell pio IRQs"
    )

    warn(
        "pio uses #interrupt-cells=<2>; stock DTBO 4-cell pio interrupts become two "
        "2-cell specs (IRQ index 0 preserves pin/type, extra/second spec is ignored or "
        "out-of-range); audited 6.6 consumers request index 0 only but NEEDS_DEVICE_TEST"
    )
    if find_child(touch_i2c0, "touchscreen@38") is not None and find_child(touch_i2c0, "goodix-gtx8@5d") is not None:
        warn(
            "stock DTBO adds i2c0/touch@0 (focaltech,fts, reg 0x38) next to base "
            "i2c0/touchscreen@38 (focaltech,ft3418, reg 0x38); i2c_check_addr_busy "
            "rejects one of the duplicate 0x38 clients and stock 'focaltech,fts' does "
            "not match 6.6 focaltech-ft3418 (only 'focaltech,ft3418'); NEEDS_DEVICE_TEST"
        )
    if "# CONFIG_TOUCHSCREEN_FOCALTECH_TOUCH is not set" in config_lines:
        warn(
            "CONFIG_TOUCHSCREEN_FOCALTECH_TOUCH is unset; stock 4.19 defconfig also "
            "did not enable it (it enabled CONFIG_TOUCHSCREEN_FTS for ft3418_i2c) and "
            "the 6.6 focaltech_touch driver matches root /touch (mediatek,touch/"
            "goodix,touch), not stock DTBO touch@0 focaltech,fts; legacy tpd driver "
            "intentionally not enabled, NEEDS_DEVICE_TEST"
        )
    goodix = find_child(touch_i2c0, "goodix-gtx8@5d")
    if goodix is not None and "goodix,gt9886" in prop_strings(goodix.props.get("compatible", b"")):
        warn(
            "stock DTBO overwrites goodix-gtx8@5d compatible with only 'goodix,gt9885' "
            "(drops 'goodix,gt9886'); 6.6 GT9886 driver matches both strings; "
            "NEEDS_DEVICE_TEST"
        )
    warn(
        "stock DTBO overwrites i2c0 pinctrl states with overlay-local nodes; its "
        "int_active contains malformed 'bias-pill-up' (ignored by 6.6 pinconf parser, "
        "so pull-up is lost); base ts_* states only apply when stock DTBO is absent; "
        "NEEDS_DEVICE_TEST"
    )
    if "# CONFIG_MTK_IRTX_PWM_SUPPORT is not set" in config_lines:
        warn(
            "irtx_pwm exists for stock DTBO fixup compatibility; "
            "CONFIG_MTK_IRTX_PWM_SUPPORT is unset and 6.6 mtk_irtx_pwm expects "
            "pwm-ch/pwm-data-invert/pwm-supply while stock uses pwm_ch/pwm_data_invert"
        )
    if "# CONFIG_MTK_CLKBUF_CTRL is not set" in config_lines:
        warn(
            "pmic_clock_buffer_ctrl uses stock compatible 'mediatek,pmic_clock_buffer'; "
            "CONFIG_MTK_CLKBUF_CTRL is unset and 6.6 clkbuf matches "
            "'mediatek,mt6359p-clkbuf' under the PMIC mfd; node is fixup-passive"
        )
    if "CONFIG_NFC_ST21NFC=y" in config_lines:
        print(
            "NOTE irq_nfc root node is fixup-passive; 6.6 st21nfc binds i2c3/st21nfc@8 "
            "and uses irq-gpios GPIO31 directly (NEEDS_DEVICE_TEST)"
        )

    dt_heaps = collect_dt_heaps(dtb_root)
    dynamic_heaps = set(DYNAMIC_SYSTEM_HEAPS) if "CONFIG_DEVICE_MODULES_DMABUF_HEAPS_SYSTEM=y" in config_lines else set()
    available_heaps = set(dt_heaps) | dynamic_heaps
    missing_heaps = sorted(EXPECTED_DMABUF_HEAPS - available_heaps)
    print(f"DMA heaps from DT: {sorted(dt_heaps)}")
    print(f"DMA heaps dynamic: {sorted(dynamic_heaps)}")
    if missing_heaps:
        warn(
            f"DMA heap names referenced by stock vendor gralloc or 6.6 kernel drivers "
            f"but not registered by current DT/config: {missing_heaps}"
        )
    legacy_heap_coverage = {
        "system(0)": {"system", "system-uncached"},
        "multimedia(10)/camera(12)": {"mtk_mm", "mtk_mm-uncached"},
        "multimedia_sec(13)": {"mtk_svp_region", "mtk_svp_region-aligned"},
        "multimedia_prot(16)": {"mtk_prot_region", "mtk_prot_region-aligned"},
        "multimedia_2d_fr(17)": {"mtk_2d_fr_region", "mtk_2d_fr_region-aligned"},
        "multimedia_wfd(18)": {"mtk_wfd_region", "mtk_wfd_region-aligned"},
    }
    for legacy_id, backing in legacy_heap_coverage.items():
        present = sorted(backing & available_heaps)
        if present:
            print(f"Legacy ION heap {legacy_id}: backed by {present}")
        else:
            print(
                f"Legacy ION heap {legacy_id}: UNSUPPORTED on this build/DT "
                "(allocations fail explicitly with -ENODEV)"
            )
    legacy_ion_cfg = "CONFIG_ION=y" in config_lines or "CONFIG_MTK_ION=y" in config_lines
    compat_ion_cfg = "CONFIG_MTK_ION_COMPAT=y" in config_lines
    if not legacy_ion_cfg and not compat_ion_cfg:
        warn(
            "legacy ION is absent from the 6.6 config (stock has CONFIG_ION=y, CONFIG_MTK_ION=y); "
            "vendor/system libs import ion_open/mt_ion_open and open /dev/ion"
        )
    elif compat_ion_cfg and not legacy_ion_cfg:
        print(
            "OK   legacy /dev/ion ABI provided by CONFIG_MTK_ION_COMPAT on top of "
            "6.6 MTK DMA-BUF heaps (runtime ABI compatibility still NEEDS_DEVICE_TEST)"
        )
        warn(
            "MTK_ION_COMPAT limitations: secure INIT_ZERO (6.6 mtk_sec_heap has no zero path), "
            "ION_SYS_GET_PHYS, ION_MM_CONFIG_BUFFER/GET_IOVA and USE_PA cache sync return "
            "explicit errors; legacy 2d_fr/prot-page/wfd-page heaps remain unbacked "
            "(2D_FR hardcoded off in SSMR, PROT/WFD page SSMR sizes absent from DT)"
        )
        for cfg_line, desc in (
            ("# CONFIG_MICROTRUST_TUI_DRIVER is not set", "TUI driver disabled"),
            ("# CONFIG_MTK_CAM_SECURITY_SUPPORT is not set", "2D_FR camera security symbol disabled"),
            ("# CONFIG_TRUSTONIC_TRUSTED_UI is not set", "Trustonic TUI disabled"),
        ):
            if cfg_line in config_lines:
                print(f"NOTE {desc} ({cfg_line}); secure ION paths needing it remain NEEDS_DEVICE_TEST")
    if "mtk_svp_page-uncached" in available_heaps:
        warn(
            "mtk_svp_page-uncached is registered from DT, but the base DTB has no 'ssheap' "
            "platform node (only 'ssmr'), so ssheap_dev is never initialized and page-based "
            "secure allocations fail in ssheap_alloc_non_contig; NEEDS_DEVICE_TEST"
        )
    if "CONFIG_MTK_CAM_SECURITY_SUPPORT=y" not in config_lines:
        warn(
            "CONFIG_MTK_CAM_SECURITY_SUPPORT is not enabled; SSMR 2D_FR enable string in "
            "memory_ssmr_module.c stays off and vendor gralloc references mtk_2d_fr_region/ion_sec_heap_2d_fr"
        )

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
    layout = STOCK_DTBO_LAYOUT
    if header_size != layout["header_size"] or entry_size != layout["entry_size"] or count < 1:
        fail("dtbo.img: unexpected header/entry layout")
    if entries_offset != layout["entries_offset"]:
        fail(
            f"dtbo.img entries_offset={entries_offset} differs from stock compact "
            f"layout {layout['entries_offset']}"
        )
    if page_size != layout["page_size"]:
        fail(f"dtbo.img page_size={page_size} differs from stock {layout['page_size']}")
    if table_version != layout["version"]:
        fail(f"dtbo.img version={table_version} differs from stock {layout['version']}")
    if total_size > len(dtbo_img):
        fail("dtbo.img: table total_size exceeds file size")
    if total_size < entries_offset + count * entry_size:
        fail("dtbo.img: table total_size smaller than header and entries")
    matches_dtbo = False
    expected_offset = entries_offset + count * entry_size
    if count == 1 and expected_offset != layout["first_dt_offset"]:
        fail(
            f"dtbo.img expected first blob offset {expected_offset} != stock "
            f"compact {layout['first_dt_offset']}"
        )
    for i in range(count):
        off = entries_offset + i * entry_size
        if off + entry_size > len(dtbo_img):
            fail("dtbo.img: entry outside file")
        dt_size, dt_offset, entry_id, rev, *_ = struct.unpack_from(">8I", dtbo_img, off)
        if dt_offset != expected_offset:
            fail(
                f"dtbo.img entry {i} offset={dt_offset} differs from stock compact "
                f"expected offset={expected_offset}"
            )
        if dt_offset + dt_size > total_size:
            fail("dtbo.img: DT blob outside table total_size")
        blob = dtbo_img[dt_offset:dt_offset + dt_size]
        parse_fdt(blob, f"dtbo.img entry {i}")
        print(f"dtbo.img entry {i}: size={dt_size} offset={dt_offset} id={entry_id} rev={rev} sha256={sha256(blob)}")
        if blob == dtbo:
            matches_dtbo = True
        expected_offset += dt_size
    if expected_offset != total_size:
        fail(
            f"dtbo.img total_size={total_size} differs from compact blob end="
            f"{expected_offset}"
        )
    if not matches_dtbo:
        fail("dtbo.img does not contain rosemary.dtbo")
    partition_size = STOCK_BOOT_REFERENCE["dtbo_partition_size"]
    if len(dtbo_img) != partition_size:
        fail(
            f"dtbo.img file size {len(dtbo_img)} != stock DTBO partition size "
            f"{partition_size} (must be zero-padded to partition size)"
        )
    if any(dtbo_img[total_size:]):
        fail("dtbo.img padding after table total_size is not all zero")
    print(
        f"OK   dtbo.img compact stock layout verified: entries_offset={entries_offset} "
        f"first_dt_offset={entries_offset + entry_size} logical_total_size={total_size} "
        f"padded_file_size={len(dtbo_img)} (stock ref logical total_size="
        f"{STOCK_DTBO_REFERENCE['total_size']} dt_size={STOCK_DTBO_REFERENCE['dt_size']})"
    )

    ref = STOCK_BOOT_REFERENCE
    page = ref["page_size"]
    if page <= 0:
        fail("internal error: invalid reference page size")
    kernel_offset = ref["kernel_offset"]
    ramdisk_offset = align_up(kernel_offset + len(image_gz), page)
    dtb_offset = align_up(ramdisk_offset + ref["ramdisk_size"], page)
    aligned_end = align_up(dtb_offset + ref["dtb_size"], page)
    headroom = ref["partition_size"] - aligned_end
    print(
        "Boot v2 fit check (stock page/ramdisk/DT-table reference): "
        f"Image.gz={len(image_gz)} kernel_offset={kernel_offset} "
        f"ramdisk_offset={ramdisk_offset} dtb_offset={dtb_offset} "
        f"aligned_end={aligned_end} headroom={headroom} bytes ({headroom / 1048576:.3f} MiB)"
    )
    if headroom < 0:
        fail("Image.gz + stock ramdisk + stock DT table does not fit 64 MiB boot partition")
    if len(image_gz) > ref["kernel_size"]:
        warn(
            f"new Image.gz ({len(image_gz)} bytes) exceeds stock boot kernel section "
            f"({ref['kernel_size']} bytes) by {len(image_gz) - ref['kernel_size']} bytes; "
            "boot v2 repack/DT-table layout and bootloader acceptance are unverified"
        )
    else:
        warn("boot v2 repack/DT-table layout and bootloader acceptance remain unverified")

    ko_files = sorted(p for p in out.rglob("*.ko") if p.is_file())
    print(f"Built .ko files under out/: {len(ko_files)}")
    for p in ko_files[:20]:
        print(f"  {p.relative_to(out)}")
    print(f"Compatibility warnings: {WARNINGS}")
    print("STATIC VALIDATION PASSED (format/config only; boot compatibility NOT proven)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
