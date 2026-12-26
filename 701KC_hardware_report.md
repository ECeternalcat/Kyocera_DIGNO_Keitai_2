# 701KC 硬體調查報告（第一階段・唯讀）

- 調查對象：Kyocera DIGNO Keitai 2 **NP701KC**（product/device `701KC`），ADB serial `920208309388`
- 採集時間：2026-12-24 23:34–23:41 TST（UTC+8）／15:34–15:41 UTC
- 方法：僅透過 `adb -s 920208309388 shell` 執行唯讀命令（`getprop`、`ls`、`cat`、`dd ... of=/dev/null`）；未執行 Root、Unlock、Flash、Erase、Wipe、重啟、模式切換或任何寫入
- 原始輸出：`raw_adb/`（未修改，索引見 `raw_adb/README.md`）
- 主機上同時連接其他 Android 裝置，所有命令均以 `-s 920208309388` 明確指定，未對其他裝置操作

## 證據等級定義

- **已確認**：有本機唯讀命令輸出或可靠原始資料支持
- **高度可能**：有多個獨立證據，但未在本機直接確認
- **未確認**：只有網路說法、名稱推測或間接資料
- **不可行／受限**：有明確權限、硬體或協定限制

## 1. 裝置識別

| 項目 | 值 | 證據等級 | 依據 |
|---|---|---|---|
| 型號 | `NP701KC` | 已確認 | `getprop ro.product.model` |
| 產品／裝置代號 | `701KC` | 已確認 | `ro.product.device`、`ro.product.name`、`ro.product.board` |
| 品牌／製造商 | `KYOCERA` | 已確認 | `ro.product.brand`、`ro.product.manufacturer` |
| 序號（ADB/Android） | `920208309388` | 已確認 | `ro.serialno`、`ro.boot.serialno`、`adb devices -l` |
| 建置指紋 | `KYOCERA/701KC/701KC:5.1.1/102.0.2900/102.0.2900:user/release-keys` | 已確認 | `ro.build.fingerprint` |
| 建置類型 | `user` / `release-keys` | 已確認 | `ro.build.type`、`ro.build.tags` |
| 建置日期 | `Thu Jul 12 02:55:31 JST 2018`（UTC epoch `1531331731`） | 已確認 | `ro.build.date`、`ro.build.date.utc` |
| 建置主機／使用者 | `AMATERAS` / `build` | 已確認 | `ro.build.host`、`ro.build.user` |
| 軟體版本 | `102.0.2900` | 已確認 | `ro.build.id`、`ro.build.display.id`、`ro.build.version.incremental` |

> 對照：SoftBank 官方 2018-08-21 更新公告的 701KC 更新後建置編號正是 `102.0.2900`【已確認（官方公告，見 `701KC_sources.md`）】。外部公開的 Kyocera 核心原始碼整理表另列 701KC 後續軟體版本 `103.0.3010`（2019-05-23）；本機目前不是該版本【高度可能（外部整理表，未在本機驗證該版本存在）】。

## 2. SoC／平台

| 項目 | 值 | 證據等級 | 依據 |
|---|---|---|---|
| SoC | Qualcomm **MSM8909** | 已確認 | `/proc/cpuinfo` 的 `Hardware : Qualcomm Technologies, Inc MSM8909`；`dmesg` 的 `Machine: Qualcomm Technologies, Inc. MSM 8909 ...` |
| 行銷名稱 | Snapdragon 210 | 高度可能 | MSM8909 對應 Snapdragon 210（公開規格資料）；本機僅直接確認 MSM8909 |
| `soc_id` | `245` | 已確認 | `/sys/devices/soc0/soc_id` |
| `build_id` | `8909A-DAASANAZA-40000000` | 已確認 | `/sys/devices/soc0/build_id` |
| `raw_id` / `revision` | `2400` / `2.0` | 已確認 | `/sys/devices/soc0/raw_id`、`revision` |
| `image_variant` / `image_version` | `DAASANAZA` / `00:BOOT.BF.3.1.2.C2-00016` | 已確認 | `/sys/devices/soc0/image_variant`、`image_version` |
| `vendor` / `machine` | `Qualcomm` / `Snapdragon` | 已確認 | `/sys/devices/soc0/vendor`、`machine` |
| `hw_platform` | `MTP` | 已確認 | `/sys/devices/soc0/hw_platform` |
| `platform_subtype` | `strange`（`platform_subtype_id=2`） | 已確認 | `/sys/devices/soc0/platform_subtype*` |
| `platform_version` | `65536` | 已確認 | `/sys/devices/soc0/platform_version` |
| `foundry_id` | `2` | 已確認 | `/sys/devices/soc0/foundry_id` |
| PMIC 型號 | `pmic_model=65547`；`dmesg` 顯示 `MSM8909-PM8916 1GB MTP` | 已確認（原始值） | `/sys/devices/soc0/pmic_model`、`raw_adb/34_dmesg.txt` |
| 平台裝置樹模型 | `Qualcomm Technologies, Inc. MSM8909-PM8916 1GB MTP` | 已確認 | `dmesg` |

## 3. CPU 與 RAM

| 項目 | 值 | 證據等級 | 依據 |
|---|---|---|---|
| CPU 架構 | ARMv7 (v7l)，32-bit | 已確認 | `/proc/cpuinfo`、`ro.product.cpu.abi=armeabi-v7a`、`abilist64` 空 |
| CPU 核心 | 4 核（present/possible `0-3`） | 已確認 | `/sys/devices/system/cpu/present`、`possible` |
| 本機採集時 online 核心 | `0,3`（其餘可能休眠／hotplug） | 已確認 | `/sys/devices/system/cpu/online` |
| CPU part | `0xc07`（Cortex-A7），revision 5 | 已確認（part ID） | `/proc/cpuinfo` |
| 最高頻率 | 1,094,400 kHz（1.0944 GHz） | 已確認 | `cpu0/cpufreq/cpuinfo_max_freq` |
| 最低頻率 | 200,000 kHz | 已確認 | `cpu0/cpufreq/cpuinfo_min_freq` |
| 可用頻率 | 200000、400000、533333、800000、998400、1094400 kHz | 已確認 | `scaling_available_frequencies` |
| RAM 總量 | `MemTotal: 916988 kB`（約 895.5 MiB；標稱 1 GB） | 已確認 | `/proc/meminfo`；`dmesg` 亦顯示 `1GB MTP` |
| Swap / zram | zram0 disksize `536870912` bytes（512 MiB）；`SwapTotal: 524284 kB` | 已確認 | `/sys/block/zram0/disksize`、`/proc/meminfo` |
| 核心記憶體配置 | `Memory: 882764K/944128K available`（highmem 266240K） | 已確認 | `dmesg` |

> 說明：`MemTotal` 小於 1 GB 是 Linux 保留核心、CMA、modem 等區域所致；標稱 1 GB RAM 與本機 `dmesg` 一致【已確認】。

## 4. 內建 eMMC

| 項目 | 值 | 證據等級 | 依據 |
|---|---|---|---|
| 區塊裝置 | `mmcblk0`（major:minor `179:0`） | 已確認 | `/proc/partitions`、`/sys/class/block/mmcblk0/uevent` |
| 控制器 | `7824900.sdhci`（mmc0） | 已確認 | `/sys/class/block/mmcblk0` symlink、`ro.boot.bootdevice`、`dmesg` |
| eMMC 型號（product name） | **`FN62MB`** | 已確認 | `/sys/block/mmcblk0/device/name`、`dmesg: mmcblk0: mmc0:0001 FN62MB 7.28 GiB` |
| 廠商 ID | `manfid=0x000015`、`oemid=0x0100` | 已確認（原始值） | `/sys/block/mmcblk0/device/manfid`、`oemid` |
| 廠商對應 | JEDEC `0x15` 通常對應 Samsung | 高度可能 | 原始 `manfid` 已確認；Samsung 對應依 JEDEC 廠商碼解讀，未由 Samsung 原廠文件驗證此料號 |
| 序號 | `0x2eebf2bb` | 已確認 | `/sys/block/mmcblk0/device/serial` |
| CID | `150100464e36324d42032eebf2bb9400` | 已確認 | `/sys/block/mmcblk0/device/cid` |
| CSD | `d02701320f5903fff6dbffef8e404000` | 已確認 | `/sys/block/mmcblk0/device/csd` |
| 製造日期（sysfs 顯示） | `09/2001` | 未確認 | `/sys/block/mmcblk0/device/date`；此欄位由舊核心解碼，與其他欄位可能有解讀差異，不作為實際生產日期依據 |
| fwrev / hwrev | `0x0` / `0x0` | 已確認 | `/sys/block/mmcblk0/device/fwrev`、`hwrev` |
| 介面／速度 | HS200 MMC（`mmc0: new HS200 MMC card`） | 已確認 | `dmesg` |
| EXT_CSD 版本 | `unrecognised EXT_CSD revision 8` | 已確認（dmesg 訊息）；世代意義未確認 | `dmesg`。`revision 8` 依 eMMC 規格可能對應較新世代，但本機核心不識別；外部 PhoneDB 寫 eMMC 4.5，兩者不一致，故不採信單一說法 |
| User Area 容量 | `15269888` sectors × 512 B = **7,818,182,656 bytes = 7.28125 GiB**（標稱 8 GB） | 已確認 | `/sys/block/mmcblk0/size`、`/proc/partitions`（`7634944` 個 1 KiB blocks，相等） |
| 分割區數 | 41（`NPARTS=41`） | 已確認 | `/sys/class/block/mmcblk0/uevent`、`/proc/partitions`、`dmesg` |
| 區塊唯讀旗標 | `/sys/block/mmcblk0/ro = 0` | 已確認 | sysfs（僅表示核心該裝置唯讀狀態，不代表可被 shell 讀取） |
| `removable` | `0`（內建不可移除） | 已確認 | sysfs |
| 抹除大小 | `erase_size=524288`、`preferred_erase_size=524288` bytes | 已確認 | `/sys/block/mmcblk0/device/erase_size`、`preferred_erase_size` |
| `rel_sectors` | `0x1` | 已確認 | sysfs |
| 增強區域（enhanced area） | `enhanced_area_offset` = 2^64−22、`enhanced_area_size` = 2^32−22（等於未設定／無效值） | 已確認（原始值）；未設定為推論 | `/sys/block/mmcblk0/device/enhanced_area_offset`、`enhanced_area_size` |
| RPMB | `mmcblk0rpmb`，`size=1024` sectors = **512 KiB**；`raw_rpmb_size_mult=0x4`（4×128 KiB） | 已確認 | `/sys/class/block/mmcblk0rpmb/size`、`uevent`、`/sys/block/mmcblk0/device/raw_rpmb_size_mult`、`dmesg: mmcblk0rpmb ... 512 KiB` |
| boot0 / boot1 | 未在 `/sys/class/block`、`/proc/partitions`、`device/block` 中出現；`device/block` 僅有 `mmcblk0`；`/dev` 目錄無法由 shell 列舉，故未直接確認 `/dev` 節點 | 已確認（核心未暴露）；是否存在／大小未確認 | `raw_adb/22_mmc0_device_listing.txt`、`24_platform_blocks.txt`、`11_proc_partitions.txt`、`54/56/57_debugfs*` |
| EXT_CSD 讀取 | `/sys/kernel/debug/mmc0/mmc0:0001/ext_csd` 存在但為 `0400 root:root`，shell 讀取 `Permission denied` | 已確認（不可讀） | `raw_adb/56_debugfs_mmc0_card.txt`、`57_debugfs_mmc0_read_test.txt` |

### 4.1 eMMC 可見性與讀取限制（摘要）

- shell 對 `/dev`、`/dev/block`、`/dev/block/platform/.../by-name` 的 `ls`、`cat`、`dd` 全部被 SELinux 拒絕【已確認，見 `30_block_read_test.txt`、`34_dmesg.txt` 的 `avc: denied`】。
- RPMB 裝置節點存在於核心拓撲中（`mmcblk0rpmb`，512 KiB），但 shell 同樣無法讀取；且 RPMB 屬獨立認證區域，不在 User Area 線性 LBA 內【已確認（節點與大小）；協定限制見 `701KC_backup_feasibility.md`】。
- `boot0`/`boot1` 未由目前核心暴露；在 Android 端無法確認其存在、大小或內容【已確認（未暴露）；內容／大小未確認】。

### 4.2 外部 microSD（非內建 eMMC）

| 項目 | 值 | 證據等級 | 依據 |
|---|---|---|---|
| 裝置 | `mmcblk1`（mmc1，`7864900.sdhci`） | 已確認 | sysfs、`/proc/partitions` |
| 型號／容量 | `Y016B`，`31293440` sectors = 14.9 GiB（標稱 16 GB） | 已確認 | `/sys/block/mmcblk1/device/name`、`size`、`dmesg` |
| 分割區 | `mmcblk1p1` | 已確認 | `/proc/partitions`、`dmesg` |
| 掛載點 | `/storage/sdcard1`（vfat，rw），`/mnt/media_rw/sdcard1`（vfat，rw） | 已確認 | `/proc/mounts` |
| 狀態 | 已插入並掛載；擷取時 `df` 顯示 14.9G、已用 204.3M | 已確認 | `raw_adb/32_df.txt` |

> 外部 microSD 不屬於本次「原廠 eMMC 完整備份」的內建儲存範圍；僅記錄其存在，未對其寫入。

## 5. 電池／供電狀態（採集時）

| 項目 | 值 | 證據等級 | 依據 |
|---|---|---|---|
| 電量 | 93% | 已確認 | `/sys/class/power_supply/battery/capacity`、`dumpsys battery` |
| 狀態 | Charging（USB powered） | 已確認 | `/sys/class/power_supply/battery/status`、`dumpsys battery` |
| 電壓／溫度 | 4313 mV／217（dumpsys 單位為 0.1°C，即 21.7°C） | 已確認（原始值） | `dumpsys battery` |
| 技術 | Li-ion | 已確認 | `dumpsys battery` |

## 6. 本階段硬體結論

1. **已確認**：本機為 Kyocera NP701KC，Qualcomm MSM8909（4×Cortex-A7，最高 1.0944 GHz），1 GB RAM，內建 eMMC `FN62MB`，User Area 7.28 GiB，41 個 GPT 分割區，RPMB 512 KiB。
2. **已確認**：eMMC 由 `7824900.sdhci` 控制器接出（mmc0），支援 HS200；核心為 Linux 3.10.49，對 EXT_CSD revision 8 顯示未識別但仍正常掛載分割區。
3. **高度可能**：`FN62MB` 為 Samsung eMMC（依 `manfid=0x15`）；確切料號與官方容量規格書未取得。
4. **已確認**：Shell 對所有區塊裝置的讀取路徑被 SELinux 阻擋；RPMB 節點可見但不可讀；boot0/boot1 未暴露。
5. **未確認**：boot0/boot1 是否存在、大小及內容；eMMC 實際世代（EXT_CSD rev 8 vs PhoneDB eMMC 4.5 說法不一致）；實際製造日期。
6. **不可行／受限**：以目前 Android shell 權限無法讀取任何 eMMC 原始資料；需要 Root/核心權限、特殊開機模式（EDL/Fastboot/自訂 recovery）或硬體層存取，詳見 `701KC_backup_feasibility.md`。

## 7. 證據檔案對照

- 裝置與屬性：`raw_adb/01_getprop_all.txt`、`02_build_prop.txt`、`47_prop_boot.txt`
- SoC／CPU／記憶體：`16_soc0.txt`、`06_proc_cpuinfo.txt`、`07_proc_meminfo.txt`、`18_cpu_sysfs.txt`、`19_mem_sysfs.txt`
- eMMC／分區：`20_mmc0_core.txt`、`21_mmc0_device.txt`、`22_mmc0_device_listing.txt`、`11_proc_partitions.txt`、`53_partition_map_clean.txt`、`24_platform_blocks.txt`
- 核心訊息：`05_proc_version.txt`、`34_dmesg.txt`
- 電池：`45_thermal_battery.txt`、`50_dumpsys_battery.txt`
