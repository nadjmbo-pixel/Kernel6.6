# Secure memory remediation — ION, DMA-BUF heaps, SSMR and TEE

**Branch:** `remediation/6.6-rosemary`  
**Latest cloud-verified source:** `ceee944` (project commit `ceee944c648e579be68a46fd313ce757e3a4e845`), GitHub Actions run [https://github.com/nadjmbo-pixel/Kernel6.6/actions/runs/52498979003](https://github.com/nadjmbo-pixel/Kernel6.6/actions/runs/52498979003); verifier-only follow-up `4cc1c41` is locally self-tested 25/25 against run 16 artifacts  
**Evidence sources:** owner's stock ROM (`work/rom/pixeldrain/stock-kernel.config`, `/tmp/opencode/mt6785_419.dts`, `/tmp/opencode/stock_base.dtb`, `/tmp/opencode/stock_overlay.dtb`), pinned 6.6 source and device modules, seven pinned read-only references in `work/manifest.lock.md`, and run 16 artifacts/validation (commit `ceee944`, which verified the TEE log configs).  
**Source links:** [ION patch](https://github.com/nadjmbo-pixel/Kernel6.6/blob/4cc1c41/scripts/patches/device-modules-0001-mtk-ion-compat.patch), [config patch](https://github.com/nadjmbo-pixel/Kernel6.6/blob/4cc1c41/scripts/patches/kernel-6.6-0001-enable-mtk-ion-compat.patch), [TEE log config patch](https://github.com/nadjmbo-pixel/Kernel6.6/blob/4cc1c41/scripts/patches/kernel-6.6-0005-enable-mtk-tee-logs.patch), [6.6 `mt6785.dtsi`](https://github.com/nadjmbo-pixel/Kernel6.6/blob/4cc1c41/work/upstream/device-modules/arch/arm64/boot/dts/mediatek/mt6785.dtsi), [6.6 trusted_mem](https://github.com/nadjmbo-pixel/Kernel6.6/tree/4cc1c41/work/upstream/device-modules/drivers/misc/mediatek/trusted_mem), [Realme MT6785 `f957aea`](https://github.com/realme-mt6785-devs/android_kernel_realme_mt6785/tree/f957aea259276cf05288ffa13dc3167dd5f2183d/drivers/misc/mediatek/trusted_mem), [Motorola `4cbe43f`](https://github.com/MotorolaMobilityLLC/kernel-mtk/tree/4cbe43fe20dc19b9c5218553468efb3b868567c5/drivers/dma-buf/heaps), [rosemary 4.19 `73e4193`](https://github.com/ramabondanp/kernel_xiaomi_rosemary/tree/73e4193336fa468af3e3952fb933fb2bbd1e5943/arch/arm64/boot/dts/mediatek).  
**Verdict:** legacy `/dev/ion` source compatibility is implemented, cloud-compiled and statically validated; runtime compatibility is **NEEDS_DEVICE_TEST**. Page-based secure heaps, `ssheap`, 2D_FR, TUI and several secure operations remain **BLOCKED_BY_MISSING_FIRMWARE_OR_EVIDENCE**. Overall compatibility remains **BLOCKED / NO-GO**.

Status labels: `SOURCE_FIXED`, `CLOUD_COMPILED`, `STATICALLY_VALIDATED`, `RUNTIME_DEVICE_TEST_REQUIRED`, `BLOCKED_BY_MISSING_FIRMWARE_OR_EVIDENCE`.

## 1. Stock and target configuration evidence

### 1.1 Stock ROM kernel config

From `work/rom/pixeldrain/stock-kernel.config`:

| Config | Stock value | Meaning |
|---|---|---|
| `CONFIG_MTK_ION` | `y` (line 4150) | legacy MediaTek ION enabled |
| `CONFIG_ION` | `y` | legacy ION enabled |
| `CONFIG_MTK_ION_SEC_HEAP` | not set (line 4149) | stock does not build the separate MTK ION secure-heap path |
| `CONFIG_MTK_SECURE_MEM_SUPPORT` | `y` (1825) | SVP secure memory support |
| `CONFIG_MTK_WFD_SMEM_SUPPORT` | `y` (1826) | WFD secure memory support |
| `CONFIG_MTK_SEC_VIDEO_PATH_SUPPORT` | `y` (1581) | secure video path support |
| `CONFIG_MTK_TRUSTED_MEMORY_SUBSYSTEM` | `y` (1830) | trusted-memory subsystem |
| `CONFIG_MTK_SSMR` | `y` (1831) | SSMR region management |
| `CONFIG_MTK_GZ_KREE` | `y` (1843) | MediaTek GenieZone/KREE TEE |
| `CONFIG_MTK_TEE_GP_SUPPORT` | `y` (1824) | GP TEE support |
| `CONFIG_MTK_CAM_SECURITY_SUPPORT` | not set (1681) | camera security/2D_FR feature gate off |
| `CONFIG_TRUSTONIC_TEE_SUPPORT` | not set (4789) | Trustonic TEE not used |
| `CONFIG_MTK_PROT_MEM_SUPPORT` / `CONFIG_MTK_PROT_MEM_SSHEAP_V2` | not set | no explicit stock protect-memory / page-heap config |

Stock `/memory-ssmr-features` and `/ssmr` in `/tmp/opencode/mt6785_419.dts` /
`/tmp/opencode/stock_base.dtb`:

```dts
reserved_memory: reserved-memory {
    ssmr_cma_mem: ssmr-reserved-cma_memory {
        compatible = "shared-dma-pool";
        reusable;
        size = <0 0x10000000>;          /* 256 MiB CMA */
        alignment = <0 0x1000000>;      /* 16 MiB */
        alloc-range = <0 0xc0000000 0 0x10000000>;
    };
};
memory_ssmr_features: memory-ssmr-features {
    compatible = "mediatek,memory-ssmr-features";
    svp-region-based-size = <0 0x10000000>;
    iris-recognition-size = <0 0x10000000>;
    2d_fr-size = <0 0x8000000>;
    tui-size = <0 0x4000000>;
    wfd-size = <0 0x4000000>;
    prot-region-based-size = <0 0x8000000>;
    ta-elf-size = <0 0x1000000>;
    ta-stack-heap-size = <0 0x6000000>;
    sdsp-tee-sharedmem-size = <0 0x1000000>;
    sdsp-firmware-size = <0 0x1000000>;
};
ssmr {
    compatible = "mediatek,trusted_mem";
    memory-region = <&ssmr_cma_mem>;    /* stock phandle 0x80 */
};
```

Stock base also contains `ion-carveout-heap` (size `0xc000`, alignment
`0x1000`). Stock base has **no** `SecureVideoPath`, `mtkheap-region-*`,
`mtkheap-page-*`, `wfd-region-based-size`, `svp-page-based-size`, or `ssheap`
node. The stock property name is singular `alloc-range` (not `alloc-ranges`);
a search of the pinned rosemary 4.19 `drivers/of` and `memory-ssmr` sources
found no consumer of that property name.

### 1.2 Target 6.6 config and DT

`arch/arm64/configs/rosemary_66_defconfig` (lines 863-868, 943-945, 951):

```text
CONFIG_MTK_GZ_KREE=y
CONFIG_MTK_TRUSTED_MEMORY_SUBSYSTEM=y
CONFIG_MTK_PROT_MEM_SUPPORT=y
CONFIG_MTK_SECURE_MEM_SUPPORT=y
CONFIG_MTK_WFD_SMEM_SUPPORT=y
CONFIG_MTK_PROT_MEM_SSHEAP_V2=y
CONFIG_TEE=y
CONFIG_MICROTRUST_TEE_SUPPORT=y
CONFIG_MICROTRUST_TEE_VERSION="400"
CONFIG_MTK_TEE_GP_SUPPORT=y
```

Run 16 validation confirms those options in built `.config`, plus
`CONFIG_MTK_GZ_LOG=y` and `CONFIG_MICROTRUST_TZ_LOG=y` added by patch
`kernel-6.6-0005-enable-mtk-tee-logs.patch` (verified in run 16), and
reports `# CONFIG_MTK_CAM_SECURITY_SUPPORT is not set` and
`# CONFIG_MICROTRUST_TUI_DRIVER is not set`.

New `mt6785.dtsi` (lines ~655-720 and 993-1060 in the staged 6.6 source)
contains:

- `ssmr_cma_mem: ssmr-reserved-cma_memory` with `compatible = "shared-dma-pool"`,
  `reusable`, size `0x10000000`, alignment `0x1000000`, and
  `alloc-ranges = <0 0 0 0xffffffff>` (a valid 6.6 property, unlike stock's
  singular `alloc-range`). Current run 16 DTB phandle resolves to `0x39`
  (shifted from `0x35` by added SCP/regulator nodes).
- `ssmr` with `compatible = "mediatek,trusted_mem"`, `memory-region = <&ssmr_cma_mem>`.
- `/memory-ssmr-features` with the stock sizes plus extra
  `svp-page-based-size = <0 0x10000000>` and
  `wfd-region-based-size = <0 0x4000000>`.
- `svp: SecureVideoPath` (`mediatek,mtk_sec_video_path_support`).
- Region heap nodes (`compatible = "mediatek,dmaheap-mtk-sec-region"`,
  `iommus = <&iommu M4U_PORT_DISP_OVL0>`):
  - `mtkheap-region-prot`: heap `mtk_prot_region`, aligned
    `mtk_prot_region-aligned`, `trusted-mem-type = <1>`
  - `mtkheap-region-svp`: heap `mtk_svp_region`, aligned
    `mtk_svp_region-aligned`, `trusted-mem-type = <0>`
  - `mtkheap-region-wfd`: heap `mtk_wfd_region`, aligned
    `mtk_wfd_region-aligned`, `trusted-mem-type = <2>`
  - `mtkheap-region-tui`: heap `mtk_tui_region`, aligned
    `mtk_tui_region-aligned`, `trusted-mem-type = <8>`
- Page heap node (`compatible = "mediatek,dmaheap-mtk-sec-page"`):
  - `mtkheap-page-svp`: heap `mtk_svp_page-uncached`,
    `trusted-mem-type = <9>`

No `ssheap` platform node exists in the new base DTB or in the stock base DTB.

## 2. Heap-by-heap trace and decision

Registered heaps in run 16 artifacts (from verifier output):

- DT heaps: `mtk_prot_region`, `mtk_prot_region-aligned`, `mtk_svp_page-uncached`,
  `mtk_svp_region`, `mtk_svp_region-aligned`, `mtk_tui_region`,
  `mtk_tui_region-aligned`, `mtk_wfd_region`, `mtk_wfd_region-aligned`
- Dynamic 6.6 heaps: `mtk_mm`, `mtk_mm-uncached`, `system`, `system-uncached`
- Names referenced by stock vendor gralloc or 6.6 kernel drivers but absent:
  `mtk_2d_fr_region`, `mtk_2d_fr_region-aligned`, `mtk_prot_page-uncached`,
  `mtk_wfd_page-uncached`

| Heap / ABI name | Source / registration | Backing, compatible, region | SSMR/feature, type, alignment, cache | Allocator / TEE path | Consumer / legacy ION mapping | Status and decision |
|---|---|---|---|---|---|---|
| `system`, `system-uncached` | 6.6 dynamic DMA-BUF system heap (`CONFIG_DMABUF_HEAPS`, `DEVICE_MODULES_DMABUF_HEAPS_SYSTEM=y`) | Ordinary CMA/buddy system memory, non-secure | Non-secure; legacy ION heap 0 (`ION_HEAP_TYPE_SYSTEM`); uncached variant selected by flags | 6.6 system heap `dma_heap_buffer_alloc` | gralloc, generic `libion`/`libdmabufheap` system buffers | `STATICALLY_VALIDATED`; runtime `RUNTIME_DEVICE_TEST_REQUIRED` |
| `mtk_mm`, `mtk_mm-uncached` | 6.6 MTK multimedia DMA-BUF heap driver | Ordinary multimedia/MM memory, non-secure; iommu expected at consumer mapping stage | Non-secure; legacy ION multimedia(10) and camera(12) map here | 6.6 MTK MM heap allocation | gralloc/camera/codec multimedia buffers | `STATICALLY_VALIDATED`; runtime `RUNTIME_DEVICE_TEST_REQUIRED` |
| `mtk_svp_region`, `mtk_svp_region-aligned` | DT `mtkheap-region-svp` (`mediatek,dmaheap-mtk-sec-region`) | SSMR CMA `ssmr_cma_mem` (256 MiB, 16 MiB alignment), region requested through SSMR; aligned heap uses `region-heap-align-name`; IOMMU `M4U_PORT_DISP_OVL0` | SSMR `SSMR_FEAT_SVP_REGION`, DT `svp-region-based-size` (256 MiB); `trusted-mem-type = <0>`; cache/secure handling by 6.6 secure heap/SSMR; legacy ION heap 13 (`multimedia_sec`) maps to region or aligned by alignment | `mtk_sec_heap`/`trusted_mem` SSMR region require/release proxy toward MicroTrust KREE/TEE secure memory | Vendor codec, DRM, secure video/display userspace via legacy ION | Heap registration and DT binding `STATICALLY_VALIDATED`; secure allocation/TEE ABI `RUNTIME_DEVICE_TEST_REQUIRED`; stock TEE protocol compatibility not proven |
| `mtk_prot_region`, `mtk_prot_region-aligned` | DT `mtkheap-region-prot` | SSMR CMA via SSMR; stock/new `prot-region-based-size = 0x8000000` (128 MiB); IOMMU `M4U_PORT_DISP_OVL0` | SSMR `SSMR_FEAT_PROT_REGION`, `.enable = "on"` because `CONFIG_MTK_PROT_MEM_SUPPORT=y`; `trusted-mem-type = <1>`; legacy ION heap 16 (`multimedia_prot`) maps here or aligned | SSMR protected-memory require/release through 6.6 trusted-memory driver | Vendor camera/secure UI userspace if it requests protect heap | `STATICALLY_VALIDATED` registration; runtime/TEE `RUNTIME_DEVICE_TEST_REQUIRED` |
| `mtk_wfd_region`, `mtk_wfd_region-aligned` | DT `mtkheap-region-wfd` | SSMR CMA via SSMR; stock/new `wfd-size = 0x4000000` (64 MiB); new adds `wfd-region-based-size = 0x4000000`; IOMMU `M4U_PORT_DISP_OVL0` | SSMR `SSMR_FEAT_WFD_REGION`, DT property is `wfd-region-based-size` (new DT supplies it; stock supplies only `wfd-size`); `.enable = "on"` via `MICROTRUST_TEE_SUPPORT=y`; `trusted-mem-type = <2>`; legacy ION heap 18 maps here | SSMR WFD secure memory require/release through TEE proxy | Wireless display/DRM secure buffers | Registration `STATICALLY_VALIDATED`; stock lacks `wfd-region-based-size` while 6.6 requires it, so runtime `RUNTIME_DEVICE_TEST_REQUIRED` and stock-feature mismatch documented |
| `mtk_tui_region`, `mtk_tui_region-aligned` | DT `mtkheap-region-tui` | SSMR CMA region; `tui-size = 0x4000000`; `trusted-mem-type = <8>` | SSMR `SSMR_FEAT_TUI` `.enable = "off"` in 6.6 because neither `CONFIG_TRUSTONIC_TRUSTED_UI` nor `CONFIG_BLOWFISH_TUI_SUPPORT` is set; `# CONFIG_MICROTRUST_TUI_DRIVER is not set` | TUI heap cannot obtain backing/feature enable in current config; no TUI driver | TUI/trusted UI userspace (if any) | **BLOCKED_BY_MISSING_FIRMWARE_OR_EVIDENCE**; runtime `RUNTIME_DEVICE_TEST_REQUIRED`; do not enable/fake TUI without firmware protocol proof |
| `mtk_svp_page-uncached` | DT `mtkheap-page-svp` (`mediatek,dmaheap-mtk-sec-page`) | Page-based allocation requires registered `ssheap` platform device, `memory-region` phandle and CMA region; `proc.c` only calls `ssheap_init(pdev)` when device name starts `ssheap` or matches `mediatek,trusted_mem_ssheap`; **no such node exists**, so `ssheap_dev` stays NULL and `ssheap_alloc_non_contig()` cannot allocate | SSMR `SSMR_FEAT_SVP_PAGE`, DT `svp-page-based-size` (256 MiB); `.enable = "on"` via MicroTrust TEE; `trusted-mem-type = <9>`; no legacy ION heap ID maps here in current compat table | `ssheap`/`trusted_mem` page allocator; currently fails because `ssheap_dev` is uninitialized | No proven vendor consumer in supplied ROM evidence; page heap is not stock-required | **BLOCKED_BY_MISSING_FIRMWARE_OR_EVIDENCE**; do not invent `ssheap` node, region or firmware op; verifier warns that `mtk_svp_page-uncached` is registered but unbacked |
| `mtk_prot_page-uncached` | Not registered by DT | No `prot-page-based-size` DT property and no heap node; would also require `ssheap` device | SSMR `SSMR_FEAT_PROT_PAGE` exists in table but DTB lacks `prot-page-based-size`; no backing | Unbacked | Referenced by stock/6.6 code paths per verifier list; no legacy ION mapping | **BLOCKED_BY_MISSING_FIRMWARE_OR_EVIDENCE**; allocations fail explicitly because heap absent |
| `mtk_wfd_page-uncached` | Not registered by DT | No `wfd-page-based-size` DT property and no heap node; would also require `ssheap` device | SSMR `SSMR_FEAT_WFD_PAGE` exists in table but DTB lacks `wfd-page-based-size`; no backing | Unbacked | Referenced by stock/6.6 code paths per verifier list | **BLOCKED_BY_MISSING_FIRMWARE_OR_EVIDENCE**; allocations fail explicitly because heap absent |
| `mtk_2d_fr_region`, `mtk_2d_fr_region-aligned` | Not registered by DT | DT has `2d_fr-size = 0x8000000` (128 MiB) in `/memory-ssmr-features`, but no `mtkheap-region-2d_fr` node | `ssmr_internal.h` hardcodes `[SSMR_FEAT_2D_FR].enable = "off"`; `CONFIG_MTK_CAM_SECURITY_SUPPORT` is unset/absent; `memory_ssmr_module.c` is not built; legacy ION heap 17 (`multimedia_2d_fr`) returns `-ENODEV` | No real 2D_FR allocator/backing in current build | Stock vendor gralloc references `mtk_2d_fr_region` / `ion_sec_heap_2d_fr` (per static ROM evidence) | **BLOCKED_BY_MISSING_FIRMWARE_OR_EVIDENCE**; keep explicitly unavailable; never map to ordinary heaps |

### 2.1 Legacy ION compatibility mapping and explicit failures

`device-modules-0001-mtk-ion-compat.patch` (SHA-256
`0dfeef5c1a58071363b9f7bd33dd3b6bcfe48a7e6445e53dfb42ae935fa3b3f6`) adds
`mtk_ion_compat.c`, Kconfig `CONFIG_MTK_ION_COMPAT`, Makefile wiring and
`rosemary_66_defconfig` enablement. Cloud run 16 applies the patch
and validation confirms the marker `mtk_ion_compat: legacy /dev/ion ABI` in
`Image.gz`/`Image`.

Mapping and behavior (verified in source/patch and validation output):

- `/dev/ion` is a real misc device (`name = "ion"`, mode `0666`) using
  `dma_heap_find`, `dma_heap_buffer_alloc`, `dma_buf_fd`, `dma_buf_get`,
  `dma_buf_put`; no ordinary-heap fallback for secure requests.
- Legacy heap IDs map as:
  - system(0) -> `system` / `system-uncached`
  - multimedia(10) / camera(12) -> `mtk_mm` / `mtk_mm-uncached`
  - multimedia_sec(13) -> `mtk_svp_region` / `mtk_svp_region-aligned`
  - multimedia_prot(16) -> `mtk_prot_region` / `mtk_prot_region-aligned`
  - multimedia_2d_fr(17) -> **unsupported**, explicit `-ENODEV`
  - multimedia_wfd(18) -> `mtk_wfd_region` / `mtk_wfd_region-aligned`
- Missing target heap -> explicit error; secure alignment must be power of two
  and <= 1 MiB; secure allocation length > 1 GiB -> `-ENOMEM`; system/mm
  alignment/size sanity checks applied.
- Legacy ABI: native 32-byte ALLOC, compat 20-byte ALLOC, modern 24-byte ALLOC;
  `.compat_ioctl` for 32-bit; struct layouts/ioctl numbers pinned by
  `static_assert`; per-client IDR handles and handle ref semantics.
- Implemented operations: alloc/free/map/unmap/import/share/sync,
  `ION_SYS_CACHE_SYNC` via `dma_buf_vmap_unlocked`/`dma_buf_vunmap_unlocked`
  plus `dcache_*_poc` with VMA/dmabuf validation, `ION_IOC_SYNC` via
  `dma_buf_end_cpu_access` (clean for system/mm), `ION_MM_ACQ_CACHE_POOL` via
  `dma_heap_pool_prefill`, query paths via page-pool size.
- Explicitly unsupported (return errors, never fake success):
  - secure `ION_FLAG_MM_HEAP_INIT_ZERO` -> `-EOPNOTSUPP` (6.6 `mtk_sec_heap`
    has no zero/clean path);
  - `ION_SYS_GET_PHYS`;
  - `ION_MM_CONFIG_BUFFER` / `ION_MM_CONFIG_BUFFER_EXT`;
  - `ION_MM_GET_IOVA` / `ION_MM_GET_IOVA_EXT`;
  - `USE_PA` cache sync.

Security settings were not weakened and warnings were not removed.

## 2.2 TEE / GenieZone logging parity (run 16)

Stock config enabled `CONFIG_MTK_GZ_LOG=y`, `CONFIG_MICROTRUST_TZ_LOG=y` and
`CONFIG_MICROTRUST_TZ_DRIVER_MTK_BOOTPROF=y`; the 6.6 config already had
`CONFIG_TEE=y`, `CONFIG_MICROTRUST_TEE_SUPPORT=y` (version 400),
`CONFIG_MTK_ENABLE_GENIEZONE=y`, `CONFIG_GZ_MAIN/GZ_VIRTIO/GZ_VIRTIO_IPC/GZ_IRQ/GZ_KREE/GZ_TZ_SYSTEM=y`,
`CONFIG_MTK_TRUSTED_MEMORY_SUBSYSTEM=y` and `CONFIG_MTK_TEE_GP_SUPPORT=y`, but
left the two logging options off. Source audit found:

- `drivers/misc/mediatek/geniezone/gz-trusty/gz-log.c` matches
  `android,trusty-gz-log-v1`, dynamically allocates `TRUSTY_LOG_SIZE` when no
  `mediatek,gz-log` reserved memory is present (stock base DTB has none), and
  probes gracefully through `arch_initcall(trusty_gz_log_init)`;
- Microtrust `drivers/tee/teei/400/tz_driver/tz_log.c` already compiled into
  `isee.o`; `CONFIG_MICROTRUST_TZ_LOG` starts the `teei_log_task` kthread path
  in `teei_client_main.c` (stock parity);
- `CONFIG_MICROTRUST_TZ_DRIVER_MTK_BOOTPROF` depends on `MTPROF`, which is
  disabled in the 6.6 defconfig, so it was not forced.

Patch `kernel-6.6-0005-enable-mtk-tee-logs.patch` (SHA-256
`95103d016bbe1d353d028643054d397e3b9ec830f2f8b1d15efde3c41a05d00c`, commit
`ceee944`) enables `CONFIG_MTK_GZ_LOG=y` and `CONFIG_MICROTRUST_TZ_LOG=y` in
`rosemary_66_defconfig`. Run 16 built `.config` contains both
options; `System.map` contains `trusty_gz_log_probe`, `get_gz_log_buffer`,
`trusty_gz_log_driver`, `gz_log_open/read/poll` and the Microtrust
`tz_log_probe` symbols. `scripts/verify-artifacts.py` now requires both config
options and the `trusty_gz_log_probe` symbol, with negative fixtures
`config-missing-mtk-gz-log`, `config-missing-microtrust-tz-log`, and
`system-map-missing-gz-log-probe`. Runtime TEE/GZ logging and TEE firmware
protocol compatibility remain
`RUNTIME_DEVICE_TEST_REQUIRED`; no TEE registers/commands or reserved-memory
sizes were invented.

## 3. End-to-end allocation trace (what is proven vs not)

1. **Legacy userspace ioctl**: vendor `libion` / `libion_mtk` calls
   `/dev/ion` `ION_IOC_ALLOC` (native or compat struct) with heap mask/flags/
   alignment/size.
2. **Compat layer**: `mtk_ion_compat.c` decodes struct, validates heap ID and
   flags, selects heap name from heap ID + alignment; secure flags that cannot
   be honored fail immediately with explicit errno; no fallback to
   `system`/`mtk_mm`.
3. **DMA-BUF heap**: `dma_heap_find(name)` fails with `-ENODEV` if the heap is
   not registered. Registered DT heaps are probed from
   `mediatek,dmaheap-mtk-sec-region`/`mediatek,dmaheap-mtk-sec-page`; dynamic
   heaps `system`/`mtk_mm` come from 6.6 drivers.
4. **Secure region allocation**: 6.6 `mtk_sec_heap` calls trusted-memory/SSMR
   require/release, which requests memory from the SSMR CMA pool and performs
   the MicroTrust/GZ/KREE TEE secure-memory handoff; no TEE opcode or reserved
   base was invented by this project. Whether the 6.6 TEE protocol matches this
   phone's stock TEE firmware/userspace is **not proven** and requires device
   test.
5. **Page secure allocation**: `ssheap` page path requires an `ssheap`
   platform device to initialize `ssheap_dev` and a valid `memory-region` CMA
   backing. Neither stock nor current base DTB contains that device; therefore
   `mtk_svp_page-uncached` cannot allocate today. Adding invented node/region
   values is prohibited and would not prove firmware compatibility.
6. **Import/sync/mmap**: imported/exported DMA-BUF fds use standard 6.6
   dma-buf ops. `ION_IOC_SYNC` maps to CPU access begin/end; cache flush uses
   vmap + dcache ops. Vendor gralloc/codec/camera/DRM/APU expectations for
   flags, IOMMU attachment, physical addresses and sync semantics remain
   **RUNTIME_DEVICE_TEST_REQUIRED**.

## 4. Reference comparison (comparison only; no code copied)

- **rosemary 4.19 (`73e4193…`)**: `drivers/misc/mediatek/trusted_mem/` and
  `memory-ssmr/` confirmed stock DTS SSMR feature names and `alloc-range`
  singular; its `drivers/misc/mi-memory/` is only an open-source stub. No
  `drivers/staging/android/mtk_ion/` directory at that commit.
- **Realme MT6785 (`f957aea…`)**: `trusted_mem/` has SSMR but no
  `ssheap/ssheap_lib.c`; `RM6785.config` has secure/WFD memory enabled,
  matching the stock-required feature set.
- **Motorola `kernel-mtk` (`4cbe43f…`)**: `drivers/dma-buf/heaps/mtk_sec_heap.c`
  and `trusted_mem/ssheap/ssheap_lib.c` show the newer secure heap/SSHEAP
  design pattern, but platform/TEE protocol differs and it was not adapted.
- **6.6 base (`2e2a418…`)**: current target source. `ssmr/memory_ssmr.c`/`ssmr_internal.h`
  provide the feature table and gating; `proc.c`/`ssheap_proc.c` require a
  platform device to initialize `ssheap_dev`; `ssmr_reserved_mem_alloc`/CMA
  path uses the `/ssmr` `memory-region` phandle.

## 5. Decisions and required follow-up

1. Keep the legacy ION compat driver mapped only to registered, real 6.6
   DMA-BUF heaps with explicit failure for unsupported operations/heaps.
2. Keep `mtk_2d_fr_region(+aligned)`, `mtk_prot_page-uncached`,
   `mtk_wfd_page-uncached`, `mtk_svp_page-uncached` backing and TUI explicitly
   blocked/unavailable. Do not invent reserved-memory sizes, heap aliases,
   `ssheap` DT nodes, TEE commands or secure IDs.
3. Do not modify stock-matching CMA size/alignment (`0x10000000`/`0x1000000`).
   Note the new `alloc-ranges = <0 0 0 0xffffffff>` vs stock singular
   `alloc-range = <0 0xc0000000 0 0x10000000>` difference; stock's singular
   property has no parser in pinned 4.19/6.6 `drivers/of` or `memory-ssmr`
   sources, and no evidence justifies narrowing the 6.6 window without
   runtime proof.
4. Run `scripts/verify-artifacts.py` with its self-test (25 fixtures) after
   artifact changes; keep the missing-heap/backing and TUI/CAM warnings visible
   in validation output. These remaining compatibility warnings are the
   documented reasons the verdict stays **BLOCKED / NO-GO**, not green lights.
5. Before any device-side test, obtain (a) server/TEE firmware protocol
   evidence for page/2D_FR/TUI heaps if they must be enabled, (b) exact
   userspace heap consumers/flags from vendor gralloc/camera/codec/DRM/APU,
   (c) a verified stock restore path and explicit owner approval, then test
   allocation/mmap/sync/import on a controlled device boot.
