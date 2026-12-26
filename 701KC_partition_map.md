# 701KC eMMC 分區地圖（第一階段・唯讀）

- 調查對象：Kyocera NP701KC，ADB serial `920208309388`
- 採集時間：2026-12-24 23:34–23:41 TST
- 資料來源：
  - `/proc/partitions`（`raw_adb/11_proc_partitions.txt`、`49_proc_partitions_2.txt`）
  - `/sys/class/block/mmcblk0pN/{uevent,size,start,dev,ro}`（`raw_adb/51–53`、`55_extra_props_and_part_ro.txt`）
  - `/sys/class/block/mmcblk0/{uevent,size,ro}`、`mmcblk0rpmb`
  - `/proc/mounts`（`raw_adb/10_proc_mounts.txt`）
  - `dmesg`（`raw_adb/34_dmesg.txt`）
- 證據等級定義同 `701KC_hardware_report.md`

## 1. 磁碟總覽

| 項目 | 值 | 證據等級 |
|---|---|---|
| 裝置 | `mmcblk0`（179:0），控制器 `7824900.sdhci`，mmc0 | 已確認 |
| eMMC product name | `FN62MB` | 已確認 |
| User Area 總扇區 | `15269888`（512-byte sectors） | 已確認 |
| User Area 總容量 | `7,818,182,656` bytes = `7.28125 GiB`（標稱 8 GB） | 已確認 |
| 分割區數 | `41`（`NPARTS=41`） | 已確認 |
| 分區排列 | p1 起於 LBA `2048`；p1–p41 連續無間隙；p41 終於 LBA `15267839` | 已確認（由 `start`/`size` 計算） |
| 前置空間 | LBA 0–2047（2048 sectors = 1 MiB） | 已確認（由 p1 start 推得） |
| 後置空間 | LBA 15267840–15269887（2048 sectors = 1 MiB） | 已確認（由磁碟大小與 p41 end 推得） |
| 分區大小總和 | 15,265,792 sectors；加上前後各 2048 sectors = 15,269,888（完全吻合） | 已確認（計算） |
| `mmcblk0rpmb` | size `1024` sectors = 512 KiB；dev `179:32` | 已確認 |
| boot0 / boot1 | `/sys/class/block`、`/proc/partitions`、`device/block` 均未出現 | 已確認（未暴露） |

### 1.1 GPT 狀態

- `dmesg` 開機訊息【已確認】：

  ```text
  GPT:partition_entry_array_crc32 values don't match: 0xa01ec9c2 != 0xd3517da2
  GPT: Use GNU Parted to correct GPT errors.
  ```

- 依 Linux 3.10 `block/partitions/efi.c` 的 `compare_gpts()` 語意【高度可能（原始碼證據，見 `701KC_sources.md`）】：
  - 此訊息是在 primary GPT header（`pgpt`）與 alternate/backup GPT header（`agpt`）都各自通過 `is_gpt_valid()` 後，比較兩者 header 內記錄的 `partition_entry_array_crc32` 所產生。
  - 因此可解讀為：**primary GPT 的 entry-array CRC 為 `0xa01ec9c2`，backup GPT 的 entry-array CRC 為 `0xd3517da2`；兩份 entry array 內容不一致**。
  - 核心仍成功列舉 41 個分區，且未出現 `Alternate GPT is invalid` 訊息，故 core 使用 primary GPT 完成列舉【高度可能】。
- **未確認**：兩份 GPT 具體哪些 entry 不同、哪一份是「正確」的、是否為 Kyocera 製程修改後未同步備份 GPT 所致。現行 shell 無法讀取 LBA 0/1 或 GPT entry array 位元組，因此無法直接比對。
- 這代表任何「完整原廠備份」都應保存 LBA 0 起算的原始 User Area（含 primary 與 backup GPT 兩份），且還原前不可貿然用 `parted`/`gdisk` 修復而改變原位元組【分析結論；不可行／受限是指目前無法讀取 GPT】。

### 1.2 分區類型 GUID／屬性

- GPT partition type GUID、unique partition GUID、disk GUID、partition attributes、name 以外的 entry 欄位：**未確認**（shell 無法讀取 `/dev/block` 或 GPT entry array）。
- 可由 sysfs 讀到的唯讀旗標：`p15 (system) ro=1`；其餘 p1–p14、p16–p41 `ro=0`【已確認，`55_extra_props_and_part_ro.txt`】。此 sysfs `ro` 不等同 GPT attributes，也不能用來判定 bootloader 層級的寫入保護。

## 2. 完整分區表（41 個 GPT 分割區）

> `start`/`end` 為 512-byte LBA；`MiB` 為分區大小（sectors × 512 / 1048576）。所有名稱、大小、起點皆來自核心 sysfs，未經修改。

| # | 名稱 | dev | start LBA | end LBA | sectors | MiB | ro |
|---:|---|---|---:|---:|---:|---:|---:|
| 1 | `modem` | 179:1 | 2048 | 133119 | 131072 | 64 | 0 |
| 2 | `sbl1` | 179:2 | 133120 | 135167 | 2048 | 1 | 0 |
| 3 | `sbl1bak` | 179:3 | 135168 | 137215 | 2048 | 1 | 0 |
| 4 | `tz` | 179:4 | 137216 | 139263 | 2048 | 1 | 0 |
| 5 | `tzbak` | 179:5 | 139264 | 141311 | 2048 | 1 | 0 |
| 6 | `rpm` | 179:6 | 141312 | 142335 | 1024 | 0.5 | 0 |
| 7 | `rpmbak` | 179:7 | 142336 | 143359 | 1024 | 0.5 | 0 |
| 8 | `aboot` | 179:8 | 143360 | 147455 | 4096 | 2 | 0 |
| 9 | `abootbak` | 179:9 | 147456 | 151551 | 4096 | 2 | 0 |
| 10 | `boot` | 179:10 | 151552 | 184319 | 32768 | 16 | 0 |
| 11 | `recovery` | 179:11 | 184320 | 217087 | 32768 | 16 | 0 |
| 12 | `fota` | 179:12 | 217088 | 249855 | 32768 | 16 | 0 |
| 13 | `fotabk` | 179:13 | 249856 | 282623 | 32768 | 16 | 0 |
| 14 | `splash` | 179:14 | 282624 | 290815 | 8192 | 4 | 0 |
| 15 | `system` | 179:15 | 290816 | 3440639 | 3149824 | 1538 | **1** |
| 16 | `devinfo` | 179:16 | 3440640 | 3457023 | 16384 | 8 | 0 |
| 17 | `cache` | 179:17 | 3457024 | 5506047 | 2049024 | 1000.5 | 0 |
| 18 | `userdata` | 179:18 | 5506048 | 14162943 | 8656896 | 4227 | 0 |
| 19 | `reserve1` | 179:19 | 14162944 | 15021055 | 858112 | 419 | 0 |
| 20 | `DDR` | 179:20 | 15021056 | 15022079 | 1024 | 0.5 | 0 |
| 21 | `misc` | 179:21 | 15022080 | 15024127 | 2048 | 1 | 0 |
| 22 | `fsg` | 179:22 | 15024128 | 15028223 | 4096 | 2 | 0 |
| 23 | `fsc` | 179:23 | 15028224 | 15029247 | 1024 | 0.5 | 0 |
| 24 | `ssd` | 179:24 | 15029248 | 15030271 | 1024 | 0.5 | 0 |
| 25 | `keystore` | 179:25 | 15030272 | 15031295 | 1024 | 0.5 | 0 |
| 26 | `config` | 179:26 | 15031296 | 15032319 | 1024 | 0.5 | 0 |
| 27 | `oem` | 179:27 | 15032320 | 15033343 | 1024 | 0.5 | 0 |
| 28 | `log` | 179:28 | 15033344 | 15074303 | 40960 | 20 | 0 |
| 29 | `logwork` | 179:29 | 15074304 | 15115263 | 40960 | 20 | 0 |
| 30 | `bootwork` | 179:30 | 15115264 | 15148031 | 32768 | 16 | 0 |
| 31 | `sec` | 179:31 | 15148032 | 15149055 | 1024 | 0.5 | 0 |
| 32 | `chkcode` | 259:0 | 15149056 | 15151103 | 2048 | 1 | 0 |
| 33 | `fotamng` | 259:1 | 15151104 | 15153151 | 2048 | 1 | 0 |
| 34 | `dnand` | 259:2 | 15153152 | 15169535 | 16384 | 8 | 0 |
| 35 | `sysprop` | 259:3 | 15169536 | 15185919 | 16384 | 8 | 0 |
| 36 | `persist` | 259:4 | 15185920 | 15218687 | 32768 | 16 | 0 |
| 37 | `modemst1` | 259:5 | 15218688 | 15222783 | 4096 | 2 | 0 |
| 38 | `modemst2` | 259:6 | 15222784 | 15226879 | 4096 | 2 | 0 |
| 39 | `bfss1` | 259:7 | 15226880 | 15235071 | 8192 | 4 | 0 |
| 40 | `bfss2` | 259:8 | 15235072 | 15251455 | 16384 | 8 | 0 |
| 41 | `reserve2` | 259:9 | 15251456 | 15267839 | 16384 | 8 | 0 |

【已確認】上表 41 個名稱、start、size、dev、ro 均直接來自 `raw_adb/53_partition_map_clean.txt` 與 `55_extra_props_and_part_ro.txt`。p32–p41 的 major 為 259（動態配置 minor），不影響順序與大小。

## 3. 已掛載分區與角色證據

| 分區 | 掛載點 | 類型／選項 | 證據／角色 | 證據等級 |
|---|---|---|---|---|
| p1 `modem` | `/firmware` | vfat，`ro`，context `firmware_file` | 基帶韌體分割區（由 `/proc/mounts` 直接確認） | 已確認（掛載與名稱） |
| p15 `system` | `/system` | ext4，`ro,seclabel,data=ordered`；sysfs `ro=1` | Android 系統分割區 | 已確認 |
| p17 `cache` | `/cache` | ext4，`rw,discard` | cache 分割區 | 已確認 |
| p18 `userdata` | `/data` | ext4，`rw,discard,noauto_da_alloc`；`ro.crypto.state=unencrypted` | 使用者資料分割區 | 已確認 |
| p35 `sysprop` | `/pstore` | ext4，`rw,data=journal` | 系統屬性持久化分割區（由 by-name/sysprop 掛載確認） | 已確認（掛載）；用途細節高度可能 |
| p36 `persist` | `/persist` | ext4，`rw,discard` | persist 分割區 | 已確認 |
| p28 `log` | 未掛載 | — | `dmesg: KCJLOG: found log partition, partno=28, major=179, minor=28, start_sect=15033344, nr_sects=40960` | 已確認（dmesg 明確標示為 Kyocera log 分割區） |
| p34 `dnand` | 未掛載 | — | `dmesg: DNANDDRV: found dnand partition, partno=34, major=259, minor=2, start_sect=15153152, nr_sects=16384` | 已確認（dmesg 明確標示） |

## 4. 未掛載分區的角色推測

> 以下「角色」只根據分割區名稱與 Qualcomm/Kyocera 常見命名推測；本階段未讀取分區內容，除已標示者外均非直接驗證。

| 分區 | 大小 | 推測角色 | 證據等級 |
|---|---:|---|---|
| p2 `sbl1` / p3 `sbl1bak` | 1 MiB ×2 | Secondary Bootloader（Qualcomm SBL1）與備份 | 高度可能（名稱＋平台慣例） |
| p4 `tz` / p5 `tzbak` | 1 MiB ×2 | TrustZone 韌體與備份 | 高度可能 |
| p6 `rpm` / p7 `rpmbak` | 512 KiB ×2 | RPM 韌體與備份 | 高度可能 |
| p8 `aboot` / p9 `abootbak` | 2 MiB ×2 | Qualcomm aboot / LK bootloader 與備份 | 高度可能 |
| p10 `boot` | 16 MiB | Android boot image（kernel + ramdisk） | 高度可能（名稱；`diskstats` 有讀取活動） |
| p11 `recovery` | 16 MiB | Recovery image | 高度可能（名稱；`diskstats` 有讀取活動） |
| p12 `fota` / p13 `fotabk` | 16 MiB ×2 | FOTA 更新映像與備份 | 高度可能 |
| p14 `splash` | 4 MiB | 開機動畫／splash | 高度可能 |
| p16 `devinfo` | 8 MiB | 裝置資訊（devinfo） | 高度可能 |
| p19 `reserve1` | 419 MiB | 保留區；具體用途不明 | 未確認（僅名稱） |
| p20 `DDR` | 512 KiB | DDR 訓練／校正資料？ | 未確認 |
| p21 `misc` | 1 MiB | Android misc 控制區塊 | 高度可能 |
| p22 `fsg` / p23 `fsc` | 2 MiB / 512 KiB | 基帶檔案系統（FSG/FSC） | 高度可能 |
| p24 `ssd` | 512 KiB | 用途不明（可能與 secure software/download 有關） | 未確認 |
| p25 `keystore` | 512 KiB | Keystore 相關資料 | 高度可能 |
| p26 `config` / p27 `oem` | 512 KiB ×2 | 設定／OEM 資料 | 未確認（僅名稱） |
| p29 `logwork` | 20 MiB | 日誌工作區 | 高度可能 |
| p30 `bootwork` | 16 MiB | 開機工作區／暫存映像 | 未確認 |
| p31 `sec` | 512 KiB | 安全相關資料 | 未確認 |
| p32 `chkcode` | 1 MiB | 名稱與 Kyocera 工具 `CHKCODE` 觸發檔相同；是否相關不明 | 未確認（不可據此推定） |
| p33 `fotamng` | 1 MiB | FOTA manager 資料 | 高度可能 |
| p37 `modemst1` / p38 `modemst2` | 2 MiB ×2 | 基帶 NV/EFS 與備份（Qualcomm modemst） | 高度可能 |
| p39 `bfss1` / p40 `bfss2` | 4 MiB / 8 MiB | 基帶檔案系統備份區？ | 未確認 |
| p41 `reserve2` | 8 MiB | 保留區 | 高度可能（僅名稱） |

## 5. GPT 結構推論（未直接讀取）

- 由 p1 `start=2048` 可知 GPT `first_usable_lba` 至少為 2048，且 LBA 0–2047 共 1 MiB 未分配給任何分區【已確認（推得）】。
- 由 p41 結束於 `15267839`、磁碟結束於 `15269887`，可知末端保留 2048 sectors（1 MiB）【已確認（推得）】。
- 標準 GPT 通常位於 LBA 0（protective MBR）、LBA 1（primary header）、LBA 2 起（primary entry array）；備份 entry array 與 header 位於磁碟最後數個 sectors。**實際 entry array 起始 LBA、entry 數量／大小、header 內容與 GUID 均未讀取，故屬高度可能的標準佈局，而非本機確認。**
- `kyocera-edl` 的 `read_gpt()` 會先讀 LBA 0–33（34 sectors）並檢查 LBA1 的 `EFI PART` 簽章；此假設與上述標準佈局一致。但在本機未執行該工具，對 701KC 是否可通過 EDL 讀取仍屬未確認，詳見 `701KC_backup_feasibility.md`。

## 6. boot0、boot1 與 RPMB 可見性

| 區域 | Linux 可見性 | 可讀取性（目前 shell） | 證據等級 |
|---|---|---|---|
| User Area（`mmcblk0`） | 可見；41 分區全數出現 | 不可讀；SELinux 拒絕 `/dev/block` | 已確認 |
| boot0 | 未出現於 `/sys/class/block`、`/proc/partitions`、`device/block`；核心 driver 未建立 `mmcblk0boot0` | 無節點可讀；不可行 | 已確認（未暴露）；大小／內容未確認 |
| boot1 | 同上；未建立 `mmcblk0boot1` | 無節點可讀；不可行 | 已確認（未暴露）；大小／內容未確認 |
| RPMB | `mmcblk0rpmb` 存在，512 KiB（1024 sectors，179:32） | `/dev/block/mmcblk0rpmb` `Permission denied`；且屬 RPMB 認證區域 | 已確認（節點／大小／被拒） |

> 核心 `mmc0: unrecognised EXT_CSD revision 8` 與 debugfs `ext_csd` 存在但 root-only 讀取被拒，使本機無法從 EXT_CSD 取得 boot partition size、partition config、RPMB size 以外資訊【已確認（不可讀）】。

## 7. 與分區相關的核心日誌原文（節錄）

```text
mmcblk0: mmc0:0001 FN62MB 7.28 GiB
mmcblk0rpmb: mmc0:0001 FN62MB partition 3 512 KiB
GPT:partition_entry_array_crc32 values don't match: 0xa01ec9c2 != 0xd3517da2
GPT: Use GNU Parted to correct GPT errors.
mmcblk0: p1 p2 p3 p4 p5 p6 p7 p8 p9 p10 p11 p12 p13 p14 p15 p16 p17 p18 p19 p20 p21 p22 p23 p24 p25 p26 p27 p28 p29 p30 p31 p32 p33 p34 p35 p36 p37 p38 p39 p40 p41
DNANDDRV: found dnand partition, partno=34, major=259, minor=2, start_sect=15153152, nr_sects=16384
KCJLOG: found log partition, partno=28, major=179, minor=28, start_sect=15033344, nr_sects=40960
```

（完整日誌見 `raw_adb/34_dmesg.txt`。）

## 8. 分區調查結論

1. **已確認**：User Area 為 7,818,182,656 bytes，41 個 GPT 分割區，名稱／起點／大小完整取得；p1–p41 連續，前後各保留 1 MiB。
2. **已確認**：`system`、`userdata`、`cache`、`persist`、`sysprop`、`modem` 的掛載關係；`log`（p28）與 `dnand`（p34）由 dmesg 確認。
3. **已確認**：primary 與 backup GPT 的 entry-array CRC 不一致（`0xa01ec9c2` vs `0xd3517da2`），核心使用 primary GPT 完成列舉；差異內容未確認。
4. **已確認**：RPMB 節點存在（512 KiB）但 shell 不可讀；boot0/boot1 未由核心暴露，大小與內容未確認。
5. **不可行／受限**：目前 shell 無法讀取任何分區內容、GPT bytes、GUID 或 partition attributes；欲取得完整分區內容與 GPT 原貌，必須先取得更高權限或可用的 EDL／自訂 recovery／硬體讀取路徑。

## 9. 第二階段補充（由完整 User Area 映像確認）

第二階段已透過 Kyocera EDL（`0482:0a7f`）取得完整 User Area raw image（`backups/701KC_full_emmc_20261225.img`，7,818,182,656 bytes），以下為直接從映像解析的確認結果；第一階段第 1–8 節保留為當時唯讀調查紀錄。

### 9.1 GPT header 實際內容

| 項目 | Primary GPT | Backup GPT | 證據等級 |
|---|---|---|---|
| Header LBA | `1` | `15269887` | 已確認 |
| 簽章／修訂 | `EFI PART`／1.0（`0x00010000`） | 同左 | 已確認 |
| Header size | 92 bytes | 92 bytes | 已確認 |
| Header CRC32 | `0x1DC998C3`（驗證通過） | `0x9DFDB494`（驗證通過） | 已確認 |
| `first_usable_lba` | `34` | `34` | 已確認 |
| `last_usable_lba` | `15269854` | `15269854` | 已確認 |
| Disk GUID | `98101B32-BBE2-4BF2-A06E-2BB33D000C20` | 同左 | 已確認 |
| Entry array LBA | `2` | `15269855` | 已確認 |
| Entry 數量／大小 | `44` × 128 bytes（實際使用 41 個） | `44` × 128 bytes（實際使用 41 個） | 已確認 |
| Entry array CRC32 | `0xA01EC9C2`（驗證通過） | `0xD3517DA2`（驗證通過） | 已確認 |
| Entry array SHA-256 | `236699ff55ad6ee0ceb7a24cc8c93d5fc8609e74ec28e7153c51f5be83d2c7f6` | `ceba6f93b218b46e510481aaa99c03b84fc2f4fcaa65e672ec31f21ffeeafede` | 已確認 |

- MBR：offset 510 簽章 `55AA`；LBA 446 起 protective partition type `0xEE`、start LBA 1、sectors `0xFFFFFFFF`【已確認】。
- **GPT CRC 不一致原因已確認**：primary 與 backup 的 partition name、unique GUID、first/last LBA、sectors、attrs 全部相同；唯一差異是 **index 1–8 的 `type_guid` 在 primary/backup 中成對互換**（`sbl1`↔`sbl1bak`、`tz`↔`tzbak`、`rpm`↔`rpmbak`、`aboot`↔`abootbak`）【已確認】。
- 詳細 diff 與 binary 解析見 `stage2/gpt_analysis.json`、`stage2/logs/gpt_analysis.txt`、`stage2/logs/verify_against_sysfs.txt`。

### 9.2 完整 GPT 分區表（primary，含 type GUID／unique GUID／attributes）

| idx | name | first_lba | last_lba | sectors | attrs | type GUID | unique GUID |
|---:|---|---:|---:|---:|---|---|---|
| 0 | `modem` | 2048 | 133119 | 131072 | `0x1000000000000000` | `EBD0A0A2-B9E5-4433-87C0-68B6B72699C7` | `00000001-0000-0000-0000-000000000000` |
| 1 | `sbl1` | 133120 | 135167 | 2048 | `0x0000000000000000` | `DEA0BA2C-CBDD-4805-B4F9-F428251C3E98` | `00000002-0000-0000-0000-000000000000` |
| 2 | `sbl1bak` | 135168 | 137215 | 2048 | `0x0000000000000000` | `EBD0A0A2-B9E5-4433-87C0-68B6B72699C7` | `00000003-0000-0000-0000-000000000000` |
| 3 | `tz` | 137216 | 139263 | 2048 | `0x0000000000000000` | `A053AA7F-40B8-4B1C-BA08-2F68AC71A4F4` | `00000004-0000-0000-0000-000000000000` |
| 4 | `tzbak` | 139264 | 141311 | 2048 | `0x0000000000000000` | `E676A41E-DD64-4434-A548-C16E5C6710D0` | `00000005-0000-0000-0000-000000000000` |
| 5 | `rpm` | 141312 | 142335 | 1024 | `0x0000000000000000` | `098DF793-D712-413D-9D4E-89D711772228` | `00000006-0000-0000-0000-000000000000` |
| 6 | `rpmbak` | 142336 | 143359 | 1024 | `0x0000000000000000` | `C2B54572-0764-4191-9967-31FE7F1E047B` | `00000007-0000-0000-0000-000000000000` |
| 7 | `aboot` | 143360 | 147455 | 4096 | `0x0000000000000000` | `400FFDCD-22E0-47E7-9A23-F16ED9382388` | `00000008-0000-0000-0000-000000000000` |
| 8 | `abootbak` | 147456 | 151551 | 4096 | `0x0000000000000000` | `7DF37026-7E69-48B3-9CEC-6DD73D159F88` | `00000009-0000-0000-0000-000000000000` |
| 9 | `boot` | 151552 | 184319 | 32768 | `0x0000000000000000` | `20117F86-E985-4357-B9EE-374BC1D8487D` | `0000000A-0000-0000-0000-000000000000` |
| 10 | `recovery` | 184320 | 217087 | 32768 | `0x0000000000000000` | `9D72D4E4-9958-42DA-AC26-BEA7A90B0434` | `0000000B-0000-0000-0000-000000000000` |
| 11 | `fota` | 217088 | 249855 | 32768 | `0x0000000000000000` | `93907366-809D-433A-85F4-54D265416693` | `0000000C-0000-0000-0000-000000000000` |
| 12 | `fotabk` | 249856 | 282623 | 32768 | `0x0000000000000000` | `CBFE7959-B8B0-476F-BB90-894AB48D0E06` | `0000000D-0000-0000-0000-000000000000` |
| 13 | `splash` | 282624 | 290815 | 8192 | `0x0000000000000000` | `20117F86-E985-4357-B9EE-374BC1D8487D` | `0000000E-0000-0000-0000-000000000000` |
| 14 | `system` | 290816 | 3440639 | 3149824 | `0x0000000000000000` | `97D7B011-54DA-4835-B3C4-917AD6E73D74` | `0000000F-0000-0000-0000-000000000000` |
| 15 | `devinfo` | 3440640 | 3457023 | 16384 | `0x0000000000000000` | `1B81E7E6-F50D-419B-A739-2AEEF8DA3335` | `00000010-0000-0000-0000-000000000000` |
| 16 | `cache` | 3457024 | 5506047 | 2049024 | `0x0000000000000000` | `5594C694-C871-4B5F-90B1-690A6F68E0F7` | `00000011-0000-0000-0000-000000000000` |
| 17 | `userdata` | 5506048 | 14162943 | 8656896 | `0x0000000000000000` | `1B81E7E6-F50D-419B-A739-2AEEF8DA3335` | `00000012-0000-0000-0000-000000000000` |
| 18 | `reserve1` | 14162944 | 15021055 | 858112 | `0x0000000000000000` | `D4E0D938-B7FA-48C1-9D21-BC5ED5C4B203` | `00000013-0000-0000-0000-000000000000` |
| 19 | `DDR` | 15021056 | 15022079 | 1024 | `0x0000000000000000` | `20A0C19C-286A-42FA-9CE7-F64C3226A794` | `00000014-0000-0000-0000-000000000000` |
| 20 | `misc` | 15022080 | 15024127 | 2048 | `0x0000000000000000` | `82ACC91F-357C-4A68-9C8F-689E1B1A23A1` | `00000015-0000-0000-0000-000000000000` |
| 21 | `fsg` | 15024128 | 15028223 | 4096 | `0x0000000000000000` | `638FF8E2-22C9-E33B-8F5D-0E81686A68CB` | `00000016-0000-0000-0000-000000000000` |
| 22 | `fsc` | 15028224 | 15029247 | 1024 | `0x0000000000000000` | `57B90A16-22C9-E33B-8F5D-0E81686A68CB` | `00000017-0000-0000-0000-000000000000` |
| 23 | `ssd` | 15029248 | 15030271 | 1024 | `0x0000000000000000` | `2C86E742-745E-4FDD-BFD8-B6A7AC638772` | `00000018-0000-0000-0000-000000000000` |
| 24 | `keystore` | 15030272 | 15031295 | 1024 | `0x0000000000000000` | `DE7D4029-0F5B-41C8-AE7E-F6C023A02B33` | `00000019-0000-0000-0000-000000000000` |
| 25 | `config` | 15031296 | 15032319 | 1024 | `0x0000000000000000` | `91B72D4D-71E0-4CBF-9B8E-236381CFF17A` | `0000001A-0000-0000-0000-000000000000` |
| 26 | `oem` | 15032320 | 15033343 | 1024 | `0x0000000000000000` | `7DB6AC55-ECB5-4E02-80DA-4D335B973332` | `0000001B-0000-0000-0000-000000000000` |
| 27 | `log` | 15033344 | 15074303 | 40960 | `0x0000000000000000` | `926FDA37-4CFC-4990-B589-F039C6F82CD4` | `0000001C-0000-0000-0000-000000000000` |
| 28 | `logwork` | 15074304 | 15115263 | 40960 | `0x0000000000000000` | `C237DD7D-6372-4254-A14A-8835BC5914E5` | `0000001D-0000-0000-0000-000000000000` |
| 29 | `bootwork` | 15115264 | 15148031 | 32768 | `0x0000000000000000` | `3875B39B-7AB7-4147-8015-38FBD8E2947D` | `0000001E-0000-0000-0000-000000000000` |
| 30 | `sec` | 15148032 | 15149055 | 1024 | `0x0000000000000000` | `303E6AC3-AF15-4C54-9E9B-D9A8FBECF401` | `0000001F-0000-0000-0000-000000000000` |
| 31 | `chkcode` | 15149056 | 15151103 | 2048 | `0x0000000000000000` | `CF0E85E7-8CBC-456A-8ACF-184ACCD33236` | `00000020-0000-0000-0000-000000000000` |
| 32 | `fotamng` | 15151104 | 15153151 | 2048 | `0x0000000000000000` | `2479F162-6654-4239-906A-D6FA78EDE4E4` | `00000021-0000-0000-0000-000000000000` |
| 33 | `dnand` | 15153152 | 15169535 | 16384 | `0x0000000000000000` | `FE4035EC-B350-4FB2-8199-A2198093C17F` | `00000022-0000-0000-0000-000000000000` |
| 34 | `sysprop` | 15169536 | 15185919 | 16384 | `0x0000000000000000` | `0FC63DAF-8483-4772-8E79-3D69D8477DE4` | `00000023-0000-0000-0000-000000000000` |
| 35 | `persist` | 15185920 | 15218687 | 32768 | `0x0000000000000000` | `6C95E238-E343-4BA8-B489-8681ED22AD0B` | `00000024-0000-0000-0000-000000000000` |
| 36 | `modemst1` | 15218688 | 15222783 | 4096 | `0x0000000000000000` | `EBBEADAF-22C9-E33B-8F5D-0E81686A68CB` | `00000025-0000-0000-0000-000000000000` |
| 37 | `modemst2` | 15222784 | 15226879 | 4096 | `0x0000000000000000` | `0A288B1F-22C9-E33B-8F5D-0E81686A68CB` | `00000026-0000-0000-0000-000000000000` |
| 38 | `bfss1` | 15226880 | 15235071 | 8192 | `0x0000000000000000` | `E3092FC7-74D1-4569-9834-0C6E04051C9D` | `00000027-0000-0000-0000-000000000000` |
| 39 | `bfss2` | 15235072 | 15251455 | 16384 | `0x0000000000000000` | `8BB59B3F-67FD-4203-9577-055EEFDD1CFE` | `00000028-0000-0000-0000-000000000000` |
| 40 | `reserve2` | 15251456 | 15267839 | 16384 | `0x0000000000000000` | `0FC63DAF-8483-4772-8E79-3D69D8477DE4` | `00000029-0000-0000-0000-000000000000` |

- `modem` 的 attrs `0x1000000000000000` 為 bit 60；因其 type GUID 為 Microsoft Basic Data，對應 UEFI 定義的 read-only 屬性【高度可能（依 UEFI 規格；實機寫入保護行為未測試）】。其餘分區 attrs 皆 0。
- primary GPT 41 entries 與第一階段 sysfs 的名稱、first LBA、sectors **完全一致**（程式化比對 `stage2/logs/verify_against_sysfs.txt`）【已確認】。
- backup GPT 與 primary 的唯一差異為上述 8 個 type GUID；兩份 header 各自 CRC 均正確【已確認】。

### 9.3 各分區內容特徵（由完整映像掃描）

| 分區 | 內容特徵 | 證據等級 |
|---|---|---|
| `modem` | VFAT／FAT16（label `NO NAME`，簽章 55AA），含檔案內容 | 已確認 |
| `sbl1`／`sbl1bak`、`tz`／`tzbak`、`rpm`／`rpmbak`、`aboot`／`abootbak` | ELF header；主／備份內容各自不同 | 已確認 |
| `boot`、`recovery`、`fota`、`fotabk` | `ANDROID!` boot image；boot/recovery kernel size 6,866,624；ramdisk 分別 686,344／1,139,547／2,314,884／2,314,881 bytes；page size 2048 | 已確認 |
| `system`、`cache`、`userdata`、`sysprop`、`persist` | ext4（magic `0xEF53`，block size 4096，label 空；五者 UUID 皆為 `57f8f4bc-abf4-655f-bf67-946fc0f9f25b`）；超級區塊 block 數與分區大小完全吻合 | 已確認 |
| `splash` | 開頭 `SPLASH!!`，4 MiB 中僅 17 個非零 4 KiB block | 已確認（內容特徵） |
| `reserve1` | 開頭字串 `BufferCount: 000...`；439,353,344 bytes 中僅 1 個非零 4 KiB block | 已確認 |
| `reserve2` | 開頭 `KC_SUM_LIST_DATA...`；僅 3 個非零 4 KiB block | 已確認 |
| `dnand` | 開頭 `DNAND\0`，含非零資料 | 已確認 |
| `bootwork` | 開頭 `FIRST_BOOT_SUM_W...`，含 `@BOOTLOG`、`SBL1`、`SBL1DDR` 等開機日誌；**每次開機/EDL 進入都會更新，並非靜態** | 已確認（兩次 dump 差異） |
| `log` | 開頭 `v3.0.0...`，含 log 資料與 0xFF 區 | 已確認 |
| `fotamng` | 開頭 `FOTA_MNG_MAGICID`；1 MiB 中 64 個非零 4 KiB block | 已確認 |
| `modemst1`、`modemst2`、`bfss1`、`bfss2` | 含非零資料（modem NV/EFS 相關內容）；非空白 | 已確認（非零）；功能為高度可能 |
| `DDR`、`misc`、`fsg`、`fsc`、`ssd`、`keystore`、`config`、`oem`、`sec`、`chkcode`、`logwork` | 整個分區皆為 `0x00` | 已確認 |
| `devinfo` | 100% 零位元組（僅 1 個非零 4 KiB block） | 已確認 |

> 完整逐分區 SHA-256 見 `backups/manifest/partition_sha256.txt` 與 `backups/manifest/partition_manifest.json`；零值／0xFF 分布見 `stage2/logs/partition_content_scan.txt`。

### 9.4 第二階段對第一階段未確認事項的更新

| 第一階段項目 | 第二階段結果 | 證據等級 |
|---|---|---|
| GPT 內容與 GUID | 已從完整映像解析全部 41 entries、header、unique GUID、type GUID、attrs | 已確認 |
| GPT primary/backup CRC 不一致原因 | 4 對主/備份分區的 type GUID 互換，其餘欄位全同 | 已確認 |
| boot0 / boot1 | EDL 工具仍只讀 User Area LBA；boot0/boot1 仍不可見，大小／內容仍未知 | 已確認（工具限制）；仍不可行／受限 |
| RPMB | 完整 User Area dump 不含 RPMB；本階段未取得 RPMB | 已確認；仍不可行／受限 |
| User Area 讀取 | 已取得兩次完整 dump 並驗證；主備份 SHA-256 見下 | 已確認 |

- 主備份：`backups/701KC_full_emmc_20261225.img`（7,818,182,656 bytes），SHA-256 `e03ae32c90ce073d076da9f2f779b4c535b33327fff35df61657a7ce0228f23d`【已確認】。
- 第二階段完整流程與驗證細節見 `701KC_stage2_backup_report.md`。
