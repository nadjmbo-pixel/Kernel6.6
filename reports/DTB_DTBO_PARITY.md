# DTB / DTBO parity — stock HyperOS rosemary vs Linux 6.6 build

**Branch:** `remediation/6.6-rosemary`  
**Latest cloud-verified source:** `ceee944` (project commit `ceee944c648e579be68a46fd313ce757e3a4e845`), GitHub Actions run [https://github.com/nadjmbo-pixel/Kernel6.6/actions/runs/52498979003](https://github.com/nadjmbo-pixel/Kernel6.6/actions/runs/52498979003); verifier-only follow-up `4cc1c41` is locally self-tested 25/25 against run 16 artifacts  
**Stock evidence:** owner-supplied ROM under `work/rom/pixeldrain/` (`boot.img`, `dtbo.img`, extracted stock base/overlay DTBs); parsed copies at `/tmp/opencode/stock_base.dtb` and `/tmp/opencode/stock_overlay.dtb`; source reference `/tmp/opencode/mt6785_419.dts`; `android_device_xiaomi_rosemary/BoardConfig.mk`.  
**New evidence:** run 16 artifacts `/tmp/opencode/ci-results-run16/latest/artifacts/` (`mt6785.dtb`, `rosemary.dtbo`, `dtbo.img`, `Image.gz`) and `validation.txt` (run 16 at commit `ceee944` produced identical DTB/DTBO identities).  
**Source links:** [patch 0002](https://github.com/nadjmbo-pixel/Kernel6.6/blob/4cc1c41/scripts/patches/device-modules-0002-mt6785-stock-compatible.patch), [patch 0003](https://github.com/nadjmbo-pixel/Kernel6.6/blob/4cc1c41/scripts/patches/device-modules-0003-mt6785-touch-pinctrl.patch), [patch 0004](https://github.com/nadjmbo-pixel/Kernel6.6/blob/4cc1c41/scripts/patches/device-modules-0004-mt6785-stock-overlay-fixup-nodes.patch), [patch 0005](https://github.com/nadjmbo-pixel/Kernel6.6/blob/4cc1c41/scripts/patches/device-modules-0005-mt6785-scp-dvfs-supplies.patch), [DTBO packer patch](https://github.com/nadjmbo-pixel/Kernel6.6/blob/4cc1c41/scripts/patches/kernel-6.6-0004-dtbo-stock-layout.patch), [6.6 `mt6785.dtsi`](https://github.com/nadjmbo-pixel/Kernel6.6/blob/4cc1c41/work/upstream/device-modules/arch/arm64/boot/dts/mediatek/mt6785.dtsi), [6.6 `rosemary.dtso`](https://github.com/nadjmbo-pixel/Kernel6.6/blob/4cc1c41/work/upstream/device-modules/arch/arm64/boot/dts/mediatek/rosemary.dtso), [stock 4.19 `mt6785.dts`](https://github.com/ramabondanp/kernel_xiaomi_rosemary/blob/73e4193336fa468af3e3952fb933fb2bbd1e5943/arch/arm64/boot/dts/mediatek/mt6785.dts), [device `BoardConfig.mk`](https://github.com/xiaomi-mt6785-dev/android_device_xiaomi_rosemary/blob/ebc22a8b6b6035477b928db23b1d42542781317f/BoardConfig.mk), [verifier](https://github.com/nadjmbo-pixel/Kernel6.6/blob/4cc1c41/scripts/verify-artifacts.py).  
**Verdict:** structural fixes are cloud/static verified, but significant overlay, DTBO layout and boot-fit parity gaps remain **OPEN / BLOCKED**. Overall decision remains **BLOCKED / NO-GO**.

## 1. Input identities and summary statistics

| Image / FDT | Size (bytes) | SHA-256 | Nodes | Properties | Root children | `__symbols__` | Overlay root fragments | Total fragment/overlay nodes | Fixup labels | Fixup entries |
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Stock base DTB | 168,385 | `149276262a1b7f387c7266aac3ae0e3e77d26fe8b64f1830fc55136366eb96ea` | 865 | 3,932 | 588 | 313 | — | — | — | — |
| New base `mt6785.dtb` (run 16) | 153,136 | `96865c0d168407edaa05438aa5500d8cecd4131c0354f8ac479d7a1a82e3fc00` | 657 | 3,770 | 107 | 445 | — | — | — | — |
| Stock overlay DTB | 50,448 | `278566f972847449c1db20d01270c5c80c7521885f8a3beaea23a29bb3c90b44` | 363 | 1,127 | 69 | 123 | 66 | 74 | 49 | 113 |
| New overlay `rosemary.dtbo` (run 16) | 15,985 | `d9390f58317da170ee6b97ba6b41775a8ac6b039d227bd5fbe5df95c2b0c18ff` | 70 | 255 | 14 | 25 | 11 | 14 | 11 | 12 |

Stock base/overlay compatible strings vs new:

- Base: stock 612 distinct compatible strings; new 275; common 148; stock-only 464; new-only 127.
- Overlay: stock 42 distinct compatible strings; new 10; 33 stock-overlay compatibles have no new-overlay counterpart; **13 are absent from both the new overlay and new base** (Table 3).
- The new base uses a modernized layout (including an `/soc` wrapper and renamed nodes); raw path absence is not proof that hardware is missing and must be mapped node-by-node. All 49 stock overlay fixup labels now resolve in the new base after patch 0004 (previously 18 were missing), while the stock overlay still contains conflicting nodes over the new base.

## 2. Base DTB differences

### 2.1 Root compatible (fixed)

- Stock base root: `model = "MT6785"`, `compatible = "mediatek,MT6785"`.
- Original new base: `mediatek,mt6785` only.
- **Patch 0002** (`device-modules-0002-mt6785-stock-compatible.patch`, SHA-256 `6400be73a759f55aa480f57a7dd0f0514b75e87695ee58e928da4105ff46ca75`) sets `compatible = "mediatek,MT6785", "mediatek,mt6785"` so the stock string is first while 6.6 drivers testing lowercase still match.
- Run 16 verification: `mt6785.dtb: model='MediaTek MT6785' compatible='mediatek,MT6785, mediatek,mt6785'`. Bootloader acceptance remains unverified (`NEEDS_DEVICE_TEST`).

### 2.2 SSMR / reserved memory / secure heap nodes

| Item | Stock base | New base (run 16) | Assessment |
|---|---|---|---|
| `/ssmr` | `compatible = "mediatek,trusted_mem"`; `memory-region` phandle `0x80` | Same compatible; `memory-region` phandle `0x39` | Both resolve to `/reserved-memory/ssmr-reserved-cma_memory`; static parity confirmed |
| `/reserved-memory/ssmr-reserved-cma_memory` | `compatible = "shared-dma-pool"`, `reusable`, `size = <0 0x10000000>`, `alignment = <0 0x1000000>`, `alloc-range = <0 0xc0000000 0 0x10000000>` | `compatible = "shared-dma-pool"`, `reusable`, same `size`/`alignment`, `alloc-ranges = <0 0 0 0xffffffff>` | Size/alignment match; property name and placement window differ. Stock singular `alloc-range` has no parser in pinned 4.19/6.6 `drivers/of` or `memory-ssmr` sources; 6.6 uses valid plural `alloc-ranges`. **OPEN/NEEDS_DEVICE_TEST**, no unjustified narrowing applied |
| `/memory-ssmr-features` | `svp-region-based-size 0x10000000`, `iris-recognition-size 0x10000000`, `2d_fr-size 0x8000000`, `tui-size 0x4000000`, `wfd-size 0x4000000`, `prot-region-based-size 0x8000000`, `ta-elf-size 0x1000000`, `ta-stack-heap-size 0x6000000`, `sdsp-tee-sharedmem-size 0x1000000`, `sdsp-firmware-size 0x1000000` | Same stock properties plus `svp-page-based-size = <0 0x10000000>` and `wfd-region-based-size = <0 0x4000000>` | Extra modern properties enable page/region features not evidenced in stock DTB; documented blocker, no further DT invention |
| `SecureVideoPath` | absent | `mediatek,mtk_sec_video_path_support` | New node for 6.6 SVP; no matching stock node |
| `mtkheap-region-prot/wfd/tui/svp` | absent (stock `ion-carveout-heap` exists instead) | Present: `dmaheap-mtk-sec-region` nodes with heap names and aligned names | New DMA-BUF heap registration; region heaps register, but 2D_FR/page/TUI gaps remain |
| `mtkheap-page-svp` | absent | Present: `heap-name = "mtk_svp_page-uncached"`, `trusted-mem-type = <9>` | Registered but unbacked: no `ssheap` platform device in stock or new base; page allocation cannot succeed |
| `ssheap` platform node | absent | absent | **BLOCKED_BY_MISSING_FIRMWARE_OR_EVIDENCE**; do not invent |
| `ion-carveout-heap` | present (`size = <0 0xc000>`, alignment 0x1000) | absent (legacy ION compat maps to 6.6 DMA-BUF heaps) | Intentional replacement; runtime compatibility `NEEDS_DEVICE_TEST` |

### 2.3 Stock overlay fixup labels and patch 0004

Stock overlay `__fixups__` has 49 labels. Before patch 0004, 18 target labels
needed by the stock overlay were absent from the new base symbol table. Patch
0004 (`device-modules-0004-mt6785-stock-overlay-fixup-nodes.patch`, SHA-256
`bfb8d7d085aedb8f444084a92eca3c22042b36d935d64600022dd26fb94da1e0`) adds:

- 12 new root nodes with stock-compatible names: `dsi_te`, `gpio_usage_mapping`,
  `irq_nfc`, `irtx_pwm`, `msdc1_ins`, `pmic_clock_buffer_ctrl`, `smart_pa`,
  `subpmic_pmu_eint`, `tcpc_pd`, `thermal_message`, `touch`, `xiaomi_touch`.
- `i2c1_pins`, `i2c1@11008000`, `i2c8@1101b000` under `/soc`.
- Four label aliases on existing nodes: `main_pmic` (alias of `pmic`),
  `mt6360_pmu` (alias of `subpmic_mtk`), `mt_pmic_vfp_ldo_reg` (alias of
  `mt6360_ldo1`), `mt_pmic_vtp_ldo_reg` (alias of `mt6360_ldo2`).

The 18 stock overlay target labels are:
`dsi_te`, `gpio_usage_mapping`, `i2c1`, `i2c8`, `irq_nfc`, `irtx_pwm`,
`main_pmic`, `msdc1_ins`, `mt6360_pmu`, `mt_pmic_vfp_ldo_reg`,
`mt_pmic_vtp_ldo_reg`, `pmic_clock_buffer_ctrl`, `smart_pa`,
`subpmic_pmu_eint`, `tcpc_pd`, `thermal_message`, `touch`, `xiaomi_touch`.

Run 16 validation confirms all 18 resolve and all 49 stock overlay
fixup labels exist in the new base `__symbols__`. The current base DTB has 445
symbols and 657 nodes/3,770 properties (after SCP DVFS regulator/supply nodes
from patch 0005; 443 symbols and 655 nodes/3,756 properties were verified in
run 14, before that patch).

These base nodes are compatibility carriers only: several remain
fixup-passive or mismatched with 6.6 bindings (see §3.3).

## 3. Overlay differences

### 3.1 Structure and targets

- Stock overlay: 66 root-level fragments (74 total fragment/overlay nodes),
  targeting root-level buses/devices including `i2c0`–`i2c9`, `spi0`, `spi3`,
  `pmic`, `charger`, `chosen`, `pio`, `reserved_memory`, `keypad`, `touch`,
  `xiaomi_touch`, `dsi_te`, `irtx_pwm`, `mt6360_*`, `tcpc_pd`, `subpmic_pmu_eint`,
  `fpsensor_*`, camera/audio/charging nodes, and more.
- New overlay (`rosemary.dtso` → `rosemary.dtbo`): 11 root-level fragments
  (14 total), resolving 11/11 root fragments. Targets:
  `path:/`, `mt6360_typec`, `i2c7`, `charger`, `chosen`, `lk_charger`,
  `keypad`, `odm`, `pio`, `mtkfb`, `gpio`.
- New overlay fixup labels (11): `charger`, `chosen`, `gpio`, `i2c7`,
  `keypad`, `lk_charger`, `mt6360_typec`, `mtkfb`, `odm`, `pd_adapter`, `pio`
  (12 fixup entries). All resolve against the new base.
- New overlay adds nodes/properties such as `xiaomi_touch`, charging pump
  `ln8000`/`bq2597x`, JEITA limits, `chosen` LCM `dsi_panel_k7_38_0c_0a_fhdp_video`,
  `keypad` map, LED/vibrator nodes, keypad/LCD-bias/panel-reset pinctrl states,
  `mtkfb` pinctrl names, and `gpio_init_default`.
- Stock overlay's chosen/LCM name is `nt35695_fhd_dsi_cmd_truly_rt5081_drv`;
  new LCM `dsi_panel_k7_38_0c_0a_fhdp_video` is not proven to match the actual
  panel hardware (`NEEDS_DEVICE_TEST`).

### 3.2 Stock-overlay compatibles missing from new overlay/base

33 of 42 stock overlay compatibles have no new-overlay counterpart. The 13
absent from **both** new overlay and new base are:

1. `focaltech,fts`
2. `mediatek,CAMERA_MAIN_AF`
3. `mediatek,adc_channel`
4. `mediatek,ccu_sensor_i2c_7_hw`
5. `mediatek,i2c_lcd_bias`
6. `mediatek,mtk-usb`
7. `mediatek,nfc`
8. `mediatek,subpmic`
9. `mediatek,subpmic_ldo`
10. `mediatek,subpmic_pmic`
11. `mediatek,usb_c_pinctrl`
12. `mediatek,usb_type_c`
13. `mediatek,vproc_buck`

Relevant missing/different bindings include USB Type-C/dual-role/pinctrl,
sub-PMIC/LDO/PMIC buck, NFC, camera AF/CCU sensor, ADC channel, LCD bias, and
the legacy FTS touchstring. They must be mapped to 6.6 bindings/drivers with
hardware evidence; blind copying is prohibited and not done.

### 3.3 Known stock-overlay collisions with the new base (run 16 warnings)

1. **Duplicate touch client at `i2c0` address `0x38`:** new base has
   `touchscreen@38` (`focaltech,ft3418`, reg `0x38`); stock overlay adds
   `i2c0/touch@0` (`focaltech,fts`, reg `0x38`). `i2c_check_addr_busy` rejects
   one of the duplicate clients, and `focaltech,fts` does not match the 6.6
   `focaltech-ft3418` driver (which matches only `focaltech,ft3418`).
   `CONFIG_TOUCHSCREEN_FOCALTECH_TOUCH` is unset, so the legacy FTS/`tpd` nodes
   have no matching 6.6 touch driver. `NEEDS_DEVICE_TEST` / unresolved variant.
2. **Goodix compatible overwrite:** stock overlay sets `goodix-gtx8@5d`
   compatible to only `goodix,gt9885`, dropping `goodix,gt9886`; the 6.6
   GT9886 driver matches both strings, so this is not immediately fatal but
   leaves variant binding unproven (`NEEDS_DEVICE_TEST`).
3. **Touch pinctrl overwrite / malformed property:** stock overlay overwrites
   `i2c0` pinctrl states with overlay-local nodes whose `ts_int_active`
   contains malformed `bias-pill-up` (6.6 pinconf ignores it, losing pull-up).
   Patch 0003's standard base states apply only when the stock DTBO is absent.
   `NEEDS_DEVICE_TEST`.
4. **pio interrupt cells:** 6.6 `pio` uses `#interrupt-cells = <2>`; stock
   DTBO 4-cell pio interrupts become two 2-cell specs (IRQ index 0 preserves
   pin/type; extra second spec is ignored or out of range). Audited 6.6
   consumers request index 0 only, but `NEEDS_DEVICE_TEST`.
5. **IRTX binding/config mismatch:** `irtx_pwm` base node exists for stock
   fixup compatibility; `CONFIG_MTK_IRTX_PWM_SUPPORT` is unset and 6.6
   `mtk_irtx_pwm` expects `pwm-ch`/`pwm-data-invert`/`pwm-supply` while stock
   uses `pwm_ch`/`pwm_data_invert`. Node is fixup-passive.
6. **Clock buffer config mismatch:** `pmic_clock_buffer_ctrl` uses stock
   compatible `mediatek,pmic_clock_buffer`; `CONFIG_MTK_CLKBUF_CTRL` is unset
   and 6.6 clkbuf matches `mediatek,mt6359p-clkbuf` under the PMIC mfd; node is
   fixup-passive.
7. **NFC IRQ node:** root `irq_nfc` is fixup-passive; 6.6 `st21nfc` binds
   `i2c3/st21nfc@8` and uses `irq-gpios` GPIO31 directly. Hardware/HAL parity
   `NEEDS_DEVICE_TEST`.

## 4. DTBO image layout and boot v2 fit

### 4.1 DTBO table layout

| Field | Stock `dtbo.img` | New `dtbo.img` (run 16) | Difference / status |
|---|---|---|---|
| File size | 8,388,608 bytes (8 MiB partition, padded) | 8,388,608 bytes (padded, zero after logical table) | **matches stock partition padding** |
| Magic | `0xd7b7ab1e` | `0xd7b7ab1e` | valid DT table magic |
| Header size | 32 | 32 | match |
| `total_size` | 50,512 | 16,049 | differs (logical overlay content is smaller; warned/informational) |
| Entry count | 1 | 1 | match |
| Entry size | 50,448 | 15,985 | differs (content size; warned) |
| Entry offset | 64 | 64 | **matches stock compact layout** |
| Entries offset field | 32 | 32 | match |
| Page size | 2,048 | 2,048 | match |
| Version | 0 | 0 | match |
| Embedded rosemary payload | — | `rosemary.dtbo` SHA-256 `d9390f58…` verified | identity checked |
| `BoardConfig.mk` DTBO partition | `BOARD_DTBOIMG_PARTITION_SIZE := 8388608` | new file 8,388,608 | layout/padding matches; bootloader acceptance still unverified |

### 4.2 Boot header v2 arithmetic

Stock boot reference from owner ROM `boot.img`:

- Android boot header v2, page size 2,048, total file/partition 64 MiB
  (`67,108,864` bytes; `BoardConfig.mk` `BOARD_BOOTIMAGE_PARTITION_SIZE :=
  67108864`, `BOARD_BOOT_HEADER_VERSION := 2`, `BOARD_KERNEL_PAGESIZE := 2048`).
- Kernel section size `16,670,459` bytes at offset `2,048`.
- Ramdisk section size `39,688,659` bytes at offset `16,672,768`.
- DT table offset `56,363,008`, size `168,449` (standalone stock base DTB is
  168,385 bytes; 64-byte DT-table header accounts for the difference).
- Stock `dtbo.img` is separately partitioned (8 MiB).

New run 16 fit check:

- `Image.gz` = `19,560,952` bytes, SHA-256
  `93b836ca614a70f7d8c1a0a40073a14810d1b54aaa2aa30de20236353e100781`

- Exceeds stock kernel section by **2,890,493 bytes**.
- With stock page/ramdisk/DT-table reference: kernel offset 2,048,
  ramdisk offset 19,564,544, dtb offset 59,254,784, aligned end 59,424,768,
  headroom under 64 MiB = 7,684,096 bytes (7.328 MiB).
- This is arithmetic only; boot v2 repacking, DT-table construction,
  bootloader acceptance and runtime behavior are **unverified**
  (`BLOCKED_BY_MISSING_FIRMWARE_OR_EVIDENCE` / `NEEDS_DEVICE_TEST`).

## 5. Stock properties vs new overlay targets (summary)

- New overlay keeps only a subset (11 root fragments) of stock overlay's 66
  root fragments; 33 stock overlay compatibles have no new-overlay counterpart,
  13 are absent from both new overlay/base.
- Stock overlay includes touch/Goodix/FTS, fingerprint (FPC/Goodix), PMIC
  (MT6360 sub-PMIC/PIO), USB-C/TCPC, charger/charge pumps, camera/CCU/AF, NFC,
  IRTX, clock buffer, keypad, display/panel, smart PA/audio, LED/vibrator,
  thermal, SIM hotplug, MSDC/SD, MD1 SIM EINT, sdcard, mrdump, reserved memory
  and security device fragments.
- New base/overlay supplies equivalents for some (PIO/touch pinctrl, MT6360
  PMIC typec, keypad, charger, display panel, LED/vibrator, thermal message,
  GPIO usage map, xiaomi touch, dsi_te) but leaves the collision/passive
  binding issues in §3.3 and the missing compatible groups in §3.2 unresolved.
- No blind copy of stock fragments was performed; no `ssheap`/reserved memory
  was invented.

## 6. Verifier and negative-fixture coverage

`scripts/verify-artifacts.py` validates run 16 artifacts (with the new
`System.map` `trusty_gz_log_probe` check) and exits 0 with **12 compatibility
warnings** (format/config checks pass; this is not runtime or boot acceptance).
DT/DTBO-related checks include:

- root stock-compatible `mediatek,MT6785` present and first;
- `i2c0` touch pinctrl names and six state nodes;
- 18 required stock-overlay fixup labels/nodes present with valid 6.6 two-cell
  pio IRQs;
- duplicate touch client, missing FTS driver config, GT9886 overwrite,
  malformed bias property, pio cell-size, IRTX/CLKBUF, NFC, DMA heap gaps,
  missing secure backing, and boot-fit excess warnings;
- overlay resolution (11/11 root fragments, 12 fixup entries all resolve);
- SCP DVFS sshub regulator/supply references and `pmic`/`dvfsrc-vscp-supply`;
- `dtbo.img` magic, entry identity vs `rosemary.dtbo`, compact layout
  (`entries_offset=32`, entry offset 64, logical `total_size=16049`), zero
  padding to 8 MiB, and boot v2 fit arithmetic;
- `.config` `CONFIG_MTK_GZ_LOG=y`/`CONFIG_MICROTRUST_TZ_LOG=y` and `System.map`
  `trusty_gz_log_probe` presence.

Self-test via `python3 scripts/verify-artifacts.py --self-test
/tmp/opencode/artifacts-run16` passes **25 fixtures** (baseline + 24
negative/mutation fixtures), including:

`nonzero-build-status-skips-validation`, `missing-required-artifact`,
`bad-gzip-Image-gz`, `image-gz-Image-mismatch`,
`config-missing-required-option`, `config-missing-mtk-gz-log`,
`config-missing-microtrust-tz-log`, `config-debug-info-btf-enabled`,
`system-map-missing-gz-log-probe`,
`image-missing-ion-compat-marker`, `image-missing-udc-zlib-marker`,
`dtb-root-compatible-missing-stock-string`,
`dtb-touch-pinctrl-state-mismatch`,
`dtb-missing-stock-overlay-fixup-label`,
`dtb-scp-dvfs-sshub-regulator-name-mismatch`,
`dtb-missing-dma-heap-name-warning`,
`dtb-touch-duplicate-warning-removed-when-base-client-absent`,
`overlay-missing-fixup-label`, `overlay-without-root-fragments`,
`dtbo-img-bad-table-magic`, `dtbo-img-missing-rosemary-dtbo-entry`,
`dtbo-img-compact-entry-offset-violation`,
`dtbo-img-not-padded-to-partition-size`, `dtbo-img-nonzero-padding`,
`boot-fit-overflow`.

Fixtures use temporary symlink directories outside the repository, skip
patched-source checks by design, and create no repo artifacts; `__pycache__`
was removed.

## 7. Remaining DT/DTBO blockers and decision

1. Stock overlay duplicate `i2c0/touch@0` vs base `touchscreen@38`, legacy
   `focaltech,fts` mismatch, `CONFIG_TOUCHSCREEN_FOCALTECH_TOUCH` unset and
   GT9886 compatible overwrite remain unresolved pending hardware/variant
   confirmation (`NEEDS_DEVICE_TEST`).
2. Stock overlay pio 4-cell interrupts, overlay-local pinctrl with malformed
   `bias-pill-up`, IRTX property-name mismatch, CLKBUF compatible/config gap,
   and NFC node arrangement require either driver/config alignment with
   evidence or explicit device test.
3. The 13 stock-overlay compatibles absent from both new overlay and base need
   node-by-node mapping (USB-C/sub-PMIC/charging/NFC/camera/ADC/LCD bias) with
   6.6 binding and hardware evidence; not safe to copy blindly.
4. DTBO table layout/padding now matches stock (8 MiB file, `entries_offset=32`,
   entry offset 64, logical `total_size=16,049` with 15,985-byte overlay; stock
   logical `total_size=50,512`/50,448-byte overlay differs in content size),
   but boot `Image.gz` (19,560,952 B) exceeds the stock kernel section by
   2,890,493 B (headroom 7,684,096 B under 64 MiB), and bootloader
   acceptance/repacking are unverified; packaging stays disabled.
5. `ssmr` CMA `alloc-range`/`alloc-ranges` difference and missing page/2D_FR
   secure backing are documented in `reports/SECURE_MEMORY_REMEDIATION.md`;
   do not invent reserved memory/firmware values.

**Decision: BLOCKED / NO-GO for packaging, flashing or device testing until
the above are resolved or explicitly proven non-required with device evidence
and owner approval.**
