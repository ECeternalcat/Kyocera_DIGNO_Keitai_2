# 701KC 第二階段：EDL 唯讀連接與完整 User Area 備份報告

- 對象：Kyocera NP701KC，Android serial `920208309388`
- 執行日期：2026-12-24 23:52 – 2026-12-25 00:39 TST（UTC+8）
- 授權：使用者已明確指示開始第二階段，並指出 `Tools/kyocera-edl-main.zip` 為 `https://github.com/coara-chocomaru/kyocera-edl` 專案 ZIP
- 證據等級定義同 `701KC_hardware_report.md`（已確認／高度可能／未確認／不可行／受限）

## 0. 執行摘要

| 項目 | 結果 | 證據等級 |
|---|---|---|
| SD 觸發檔 | 在外接 microSD 根目錄寫入 `NOTPUSH`（內容 `DEVKEYDL\n`，md5 `85b8e90c72c9f9761d055e44995fd598`） | 已確認 |
| 重新開機後模式 | 裝置進入 **Kyocera EDL**：USB `0482:0a7f`，Windows PnP 名稱為 `KYOCERA_Android` | 已確認 |
| 主機接管方式 | 安裝 `usbipd-win 5.3.0`，將 USB 裝置 `1-4`（`0482:0a7f`）轉接到 WSL2 Debian；由 Linux libusb 直接存取，避開 Windows 缺少驅動的問題 | 已確認 |
| EDL 通訊 | Sahara `HELLO_REQ` version 2、mode 2；EDL serial bytes `7e6ca40c`（decimal `212102270`，與 Android serial `920208309388` 不同） | 已確認 |
| SecureBoot | B5 回應 `0`（第三階段更正：SBL1 B5 handler 高度可能恆回 0，實際 fuse/SecureBoot 狀態未確認） | B5 回應 0：已確認；實際狀態：未確認 |
| GPT | `Total Sectors=15269888`（7.28 GiB）；41 個分區與第一階段 sysfs 完全一致 | 已確認 |
| 完整 User Area dump | 第一次與第二次各自完整讀取 7,818,182,656 bytes，無讀取錯誤 | 已確認 |
| 主備份 | `backups/701KC_full_emmc_20261225.img`，SHA-256 `e03ae32c90ce073d076da9f2f779b4c535b33327fff35df61657a7ce0228f23d` | 已確認 |
| 二次驗證 | 第二次 dump 除 `bootwork` 的 3 個 4 KiB block（開機日誌計數）外，其餘 40 分區＋GPT 全部 byte-identical；排除 `bootwork` 後兩者 SHA-256 同為 `513020bc14224aa277a01a6e8cd6c642778f8f2657a36c18525adade565aab3d` | 已確認 |
| 寫入 eMMC | 全程未送出 erase（A5）、clear write-protect（AB）、write raw（BA）；只送出 B5/B9 讀取與 Sahara reset | 已確認（日誌稽核） |
| 裝置目前狀態 | **已退出 EDL，回到 Android**（2026-12-25 00:52 TST 確認）；microSD 已取出，41 分區與 build 不變（見第 9 節） | 已確認 |

## 1. 主機準備與工具稽核

### 1.1 本地工具來源核對

- `Tools/kyocera-edl-main.zip` SHA-256：`fde3b901578a4c5d0eaeb1a1cbbf7f03b1e863304a5a715fec409949b657906a`
- zip 註解 commit：`32e9e39bb21e8d6c32748b72c71bf268119bf1ff`，與 GitHub 專案 `coara-chocomaru/kyocera-edl` 最新 commit 相符（2026-12-20 封存）【已確認】
- 原始 `tool.py` SHA-256：`6cd450fad79db72ae056eca49afc2d3147a370166485d2ea92695bc3b5340430`
- 解壓後置於 `stage2/kyocera-edl-main/`，全程**未執行**原始 `tool.py` 的 `flash`／`erase`／`verify` 以外功能；實際只用 `info` 與 `dump`。

### 1.2 唯讀路徑靜態稽核

| 動作 | 送出的 vendor 命令 | 是否改變 eMMC | 證據等級 |
|---|---|---|---|
| `info` | `0xB5` 讀 SecureBoot、`0xB9` 讀 LBA 0–33 | 否（唯讀）；結束時送 Sahara RESET_REQ 重開機 | 已確認（`stage2/kyocera-edl-main/tool.py`） |
| `dump -p` | `0xB9` 讀指定分區 LBA | 否；結束時 RESET | 已確認 |
| `dump --full` | `0xB9` 逐段讀 LBA 0–15,269,887 | 否；結束時 RESET | 已確認 |
| `verify` | `0xA7` 讀裝置端 checksum | 否（未使用） | 已確認 |
| `flash` | `0xAB`、`0xBA`（必要時 `0xA5`） | **會寫入**（未使用） | 已確認（原始碼） |
| `erase` | `0xA5` | **會抹除**（未使用） | 已確認（原始碼） |

- 日誌稽核：`stage2/logs/` 中所有工具日誌僅出現 `vendor_cmd_b5_read_secureboot`、`vendor_cmd_b9_read_raw`；未出現 `vendor_cmd_a5`、`vendor_cmd_ab`、`vendor_cmd_ba`。橫幅文字 `dump / flash / erase` 只是工具選單，不代表執行寫入【已確認】。

### 1.3 為提升速度而建立的本機副本（僅改讀取緩衝）

- 原始工具在 `usb_class.connect()` 把 `self.maxsize` 設為 `EP_IN.wMaxPacketSize`（512 bytes），經 USB/IP 實測僅約 1 MB/s，完整 dump 估計需約 2 小時。
- 建立 `stage2/kyocera-edl-main/tool_fast2.py`，**唯一差異**是把該行改為 `self.maxsize = 262144`（256 KiB），未改任何命令、LBA、位址或寫入邏輯；diff 見 `stage2/tool_fast.diff`（內含 fast 版本差異）與 `stage2/SHA256SUMS_stage2.txt`。
- 等價性驗證：
  - `rpm` 512 KiB：原始工具 dump SHA-256 `ba09b255…`，`tool_fast2.py` dump 同為 `ba09b255…`【已確認】；
  - `boot` 16 MiB：256 KiB 緩衝（`tool_fast2.py`）與 1 MiB 緩衝（`tool_fast3.py`）dump SHA-256 同為 `dfae7113…`【已確認】；
  - `sbl1` 1 MiB：`465cc8d8…`，與完整映像內同一分區一致【已確認】。
- 因此本階段實際完整 dump 使用 `tool_fast2.py`；原始 `tool.py` 保留未修改。

## 2. 進入 Kyocera EDL 的過程

### 2.1 SD 觸發

- 以 `adb push` 將 `NOTPUSH` 放到 `/storage/sdcard1/NOTPUSH`（FAT32 外接 microSD 根目錄）；備份前 SD 根目錄無同名檔案，未覆蓋既有資料【已確認】。
- 內容 9 bytes：`44 45 56 4b 45 59 44 4c 0a`（`DEVKEYDL\n`）；裝置端與本機 md5 均為 `85b8e90c72c9f9761d055e44995fd598`【已確認】。
- 執行 `adb reboot` 後，701KC 的 USB `0482:0a74` 消失；Windows PnP 出現 `USB\VID_0482&PID_0A7F\1234567890ABCDEF`、FriendlyName `KYOCERA_Android`、Problem `CM_PROB_FAILED_INSTALL`【已確認】。
- 進入 EDL 後，未接主機時裝置約每 12 秒重置一次（出現 ~10 秒、消失 ~2.3 秒），與 Web/Windows 缺少驅動及 Sahara 等待握手有關；接上 WSL 並成功握手後正常讀取【已確認（觀察）】。

### 2.2 主機 USB 接管

- 安裝 `usbipd-win 5.3.0`（winget id `dorssel.usbipd-win`）；以管理員權限 `usbipd bind --hardware-id 0482:0a7f`，辨識為 busid `1-4`【已確認】。
- 啟動 WSL2 Debian（`wsl -u root`），Linux 核心 `6.18.58.1-microsoft-standard-WSL2`，`vhci_hcd` 可用；`usbipd attach --wsl Debian --busid 1-4 --auto-attach` 後，WSL 看到：
  ```text
  Bus 001 Device 010: ID 0482:0a7f Kyocera Corp. KYOCERA_Android
  ```
  `lsusb -t` 顯示 Interface 0 Class=Communications（CDC），Driver=[none]【已確認】。
- WSL 安裝 `python3-usb 1.2.1-2`、`usbutils`；`libusb` 直接存取成功。Windows 端未安裝任何第三方驅動 EXE，僅使用微軟 winget 套件庫的 usbipd-win【已確認】。
- 主機狀態變更：
  - 安裝 PyUSB 1.3.1 至 Windows Python 3.14；
  - 安裝 usbipd-win 5.3.0；
  - WSL Debian 安裝 `python3-usb`、`usbutils`；
  - `usbipd` 將 `0482:0a7f` 設為 Shared，背景 auto-attach 程序（Windows PID 20544）與 WSL keepalive `sleep 7200` 執行中。
  - 以上皆為**主機端**變更，未改動 Android 系統或 eMMC（除 SD 卡新增 `NOTPUSH` 外）。

## 3. EDL 唯讀 `info` 結果

執行：`python3 tool.py --debug info`（WSL，2026-12-24 23:59:42；日誌 `stage2/logs/tool_info_try1.txt`）

```text
RX: SAHARA_HELLO_REQ(cmd=1, len=48, version=2, version_supported=1, cmd_packet_length=16384, mode=2)
シリアル番号 (bytes): b'~l\xa4\x0c' [b'7e6ca40c']
シリアル番号: 212102270
SecureBoot    : OFF
Total Sectors : 15269888
Disk Size     : 7.28 GiB
Partition Table: 41 entries
```

- B5 回應 status=`0`。**第三階段更正**：B 線反組譯顯示 SBL1 B5 handler（`0x8017482`）回傳的第三個 word 來自入口即設為 0、之後未再寫入的 `r7`，高度可能為硬編碼 0，不能當成實際 SecureBoot/fuse 狀態（見 `701KC_stage3_report.md`、`701KC_stage3_edl_b.md`）。
- 總扇區與第一階段 `mmcblk0` 一致；41 個名稱、LBA、sectors 與 sysfs 完全一致【已確認】。
- `modem` partition attributes = `1152921504606846976` = `0x1000000000000000`（bit 60）；其餘 40 個 partition attrs = 0【已確認】。
- 工具在 `info` 結束後送出 Sahara RESET_REQ 重開機。首次重試 `dump` 時遇到前次殘留 `RESET_RSP`；工具會自動重試並成功（見日誌）【已確認】。

## 4. 小分區測試與獨立交叉驗證

| 測試 | 命令／工具 | 大小 | SHA-256 | 結果 |
|---|---|---:|---|---|
| `sbl1` | 原始 `tool.py`，`dump -p sbl1` | 1,048,576 | `465cc8d819f4d5123fd0ac2c55a1f23e9410fcaae6a40f1cc8732d4dfe18e77d` | ELF header；與完整映像內 `sbl1` 一致【已確認】 |
| `rpm` | 原始 `tool.py` | 524,288 | `ba09b255250d1883e9bedf731c06df490d6caafc4d02de38ce4312089f4ed24d` | 與 `tool_fast2.py` 輸出及完整映像一致【已確認】 |
| `boot` | `tool_fast2.py`／`tool_fast3.py` | 16,777,216 | `dfae71137bf12b4ff678e9835ecbdcb841997a9b6bb6555c91f336b7f0812af3` | `ANDROID!` boot image；兩版本一致，且與完整映像一致【已確認】 |

- 獨立小分區 dump 與完整映像的對應區段 SHA-256 相同，排除「完整 dump 位址錯位」或「工具緩衝導致資料錯誤」【已確認】。
- 小分區檔案保留於 `backups/test/`（`test_sbl1.img`、`test_rpm.img`、`test_boot_f2.img`，含 `SHA256SUMS.txt`）。

## 5. 完整 User Area dump（第一次，主備份）

- 命令：`python3 tool_fast2.py dump --full --chunk 512 -o /root/701KC_backup/701KC_full_emmc.img`（WSL，Linux 模式無延遲；`--chunk 512` 經 `boot` 測試驗證）
- 開始實際讀取：2026-12-25 00:04:40 TST；完成：00:17:50 TST（約 13 分 10 秒）
- 檔案大小：`7,818,182,656` bytes（15,269,888 × 512；7.28125 GiB）【已確認】
- 日誌：`stage2/logs/full_dump.log`（無 error／エラー／失敗／timeout／切斷字樣）【已確認】
- SHA-256（WSL 原檔）：`e03ae32c90ce073d076da9f2f779b4c535b33327fff35df61657a7ce0228f23d`
- 複製到 Windows：`backups/701KC_full_emmc_20261225.img`
- SHA-256（Windows 副本）：`e03ae32c90ce073d076da9f2f779b4c535b33327fff35df61657a7ce0228f23d`（與 WSL 原檔一致）【已確認】
- SHA-256 檔：`backups/701KC_full_emmc_20261225.img.sha256`
- 複製耗時約 1 分 54 秒；Windows 端重新計算約 1 分 27 秒，無讀取錯誤【已確認】。

## 6. 第二次完整 dump 與兩位元驗證

- 為驗證全碟讀取可重現，再次執行完整 dump 至 `/root/701KC_backup/701KC_full_emmc_verify.img`（WSL，另一次 EDL session）：
  - 開始：2026-12-25 00:23:42 TST；完成：00:36:41 TST（約 13 分）
  - 大小：`7,818,182,656` bytes；無讀取錯誤【已確認】
  - SHA-256：`8c7a82b4a815e341e20a0f003996ac0148d888ed6f100a0aa4f227a6fc78a4cc`
- **注意：兩份完整映像的整體 SHA-256 不同，但差異已完全定位**：
  - 與第一次映像相比，第二次映像僅有 **3 個 4 KiB block** 不同，全部位於 `bootwork`（index 29，LBA 15115264–15148031）【已確認】：
    - `bootwork + 0x100000`（映像 offset `0x1CD580000`）：`@BOOTLOG ... Index:0155` → `Index:0156`，counter `0x9b` → `0x9c`
    - `bootwork + 0x2FB000`（offset `0x1CD77B000`）：`SBL1 ... Loop:0005` → `Loop:0006`
    - `bootwork + 0x2FC000`（offset `0x1CD77C000`）：第一次全 0，第二次出現 `SBL1DDR ... Index:0156 Loop:0006` 日誌 block
  - 其餘 **40 個分區、primary GPT、backup GPT、所有 gap 與保留區**逐 block 完全相同（40/41 分區 SHA-256 相同）【已確認】。
  - 原因：`bootwork` 是開機工作／日誌區，SBL 每次開機或進入 EDL 都會寫入新的開機日誌（`@BOOTLOG`、`SBL1`、`SBL1DDR`）；並非 EDL 讀取錯誤或映像損毀【已確認】。
  - 排除 `bootwork` 的 16 MiB（16,777,216 bytes）後，兩份映像其餘 7,801,405,440 bytes 的 SHA-256 **完全相同**：
    ```text
    513020bc14224aa277a01a6e8cd6c642778f8f2657a36c18525adade565aab3d
    ```
    【已確認】
- 差異分析檔案：
  - `stage2/logs/compare_two_dumps.txt`
  - `stage2/logs/bootwork_diff_details.txt`
  - `stage2/logs/excluding_bootwork_sha256.txt`
- 結論：**主備份所有區段（除每次開機都會變動的 bootwork 日誌外）已通過第二次獨立讀取位元級驗證；全碟 GPT 與 40 個分區內容可重現**【已確認】。

## 7. GPT 解析結果（第二階段新確認）

完整解析檔：`stage2/gpt_analysis.json`、`stage2/logs/gpt_analysis.txt`。

- MBR：`55AA` 簽章、protective partition type `0xEE`、start LBA 1、sectors `0xFFFFFFFF`【已確認】。
- Primary GPT header（LBA 1）：
  - `EFI PART`、修訂 1.0、header size 92、header CRC32 `0x1DC998C3`（驗證正確）
  - `my_lba=1`、`alternate_lba=15269887`
  - `first_usable_lba=34`、`last_usable_lba=15269854`
  - Disk GUID `98101B32-BBE2-4BF2-A06E-2BB33D000C20`
  - `partition_entry_lba=2`、`num_partition_entries=44`、`sizeof_partition_entry=128`
  - entry array CRC32 `0xA01EC9C2`（與 dmesg 相符；實際計算驗證正確）
  - 實際使用 41 個 entry（index 0–40），其餘 3 個 slot 全 0
- Backup GPT header（LBA 15269887）：
  - `EFI PART`、header CRC32 `0x9DFDB494`（驗證正確）
  - `my_lba=15269887`、`alternate_lba=1`、`partition_entry_lba=15269855`
  - `num_partition_entries=44`、entry array CRC32 `0xD3517DA2`（與 dmesg 相符；實際計算驗證正確）
- **CRC 不一致原因【已確認】**：primary 與 backup 的名稱、unique GUID、LBA、sectors、attrs 全部相同；唯一差異是 index 1–8 的 `type_guid` 成對互換：
  - `sbl1` ↔ `sbl1bak`
  - `tz` ↔ `tzbak`
  - `rpm` ↔ `rpmbak`
  - `aboot` ↔ `abootbak`
- primary 的 41 個分區（名稱、first LBA、sectors）與第一階段 `/sys/class/block/mmcblk0pN` 資料程式化比對 **MATCH**（`stage2/logs/verify_against_sysfs.txt`）。
- 完整 41 列 type GUID／unique GUID／attrs 表已追加至 `701KC_partition_map.md` 第 9 節。
- `modem` 的 attrs `0x1000000000000000`（bit 60）；因其 type GUID 為 Microsoft Basic Data，依 UEFI 定義為 read-only 屬性【高度可能；未測試寫入保護行為】。其餘分區 attrs 0。

## 8. 映像內容與各分區特徵

逐分區 SHA-256：`backups/manifest/partition_sha256.txt`、`backups/manifest/partition_manifest.json`；零值／0xFF 掃描：`stage2/logs/partition_content_scan.txt`。

| 分區 | 確認內容 | 證據等級 |
|---|---|---|
| `modem` | VFAT／FAT16（label `NO NAME`，簽章 `55AA`）；含檔案 | 已確認 |
| `sbl1`、`sbl1bak`、`tz`、`tzbak`、`rpm`、`rpmbak`、`aboot`、`abootbak` | 全部為 ELF header；主／備份內容不同（各有獨立 SHA-256） | 已確認 |
| `boot`、`recovery`、`fota`、`fotabk` | 全部為 `ANDROID!` boot image；kernel size 6,866,624 bytes；ramdisk 分別 686,344／1,139,547／2,314,884／2,314,881 bytes；page size 2048 | 已確認 |
| `system`、`cache`、`userdata`、`sysprop`、`persist` | ext4 magic `0xEF53`、block size 4096、label 空、UUID 全為 `57f8f4bc-abf4-655f-bf67-946fc0f9f25b`；superblock 的 block 數與分區大小完全吻合 | 已確認 |
| `splash` | 開頭 `SPLASH!!`；4 MiB 中 17 個非零 4 KiB block | 已確認 |
| `reserve1` | 開頭 `BufferCount: 000...`；439,353,344 bytes 中僅 1 個非零 4 KiB block（其餘全 0） | 已確認 |
| `reserve2` | 開頭 `KC_SUM_LIST_DATA...`；僅 3 個非零 4 KiB block | 已確認 |
| `dnand` | 開頭 `DNAND\0`；含非零資料 | 已確認 |
| `bootwork` | 含 `FIRST_BOOT_SUM_W...`、`@BOOTLOG`、`SBL1`、`SBL1DDR` 開機日誌；跨 dump 會變動 | 已確認 |
| `log` | 開頭 `v3.0.0...`，含 log 字串與 0xFF 區 | 已確認 |
| `fotamng` | 開頭 `FOTA_MNG_MAGICID`；64 個非零 4 KiB block | 已確認 |
| `modemst1`、`modemst2`、`bfss1`、`bfss2` | 含非零資料（modem NV/EFS 相關；功能依名稱／慣例） | 已確認（非零）；功能高度可能 |
| `devinfo` | 100% 零位元組（僅 1 個非零 4 KiB block） | 已確認 |
| `DDR`、`misc`、`fsg`、`fsc`、`ssd`、`keystore`、`config`、`oem`、`sec`、`chkcode`、`logwork` | 整個分區皆為 `0x00` | 已確認 |

> 備註：`keystore` 分區在 User Area 中全為 0；實際密鑰可能存於 TEE／其他安全儲存，未在本階段驗證，不下結論。

## 9. 裝置狀態與退出 EDL（已完成）

- 2026-12-25 00:40–00:52 TST：使用者取出 microSD 卡並重新開機。
- 2026-12-25 00:52:19 TST 唯讀確認（完整輸出：`stage2/logs/android_return_check.txt`）【已確認】：
  - `adb devices -l`：`920208309388 product:701KC model:NP701KC device:701KC` 回到線上。
  - `sys.boot_completed = 1`。
  - `ro.product.model = NP701KC`、`ro.product.device = 701KC`。
  - `ro.build.id = 102.0.2900`、`ro.build.version.release = 5.1.1`。
  - `ro.build.fingerprint = KYOCERA/701KC/701KC:5.1.1/102.0.2900/102.0.2900:user/release-keys`。
  - `ro.serialno = 920208309388`。
  - `ro.crypto.state = unencrypted`、SELinux `Enforcing`。
  - `/proc/mounts` 無 `sdcard1`／`mmcblk1` 掛載；`/proc/partitions` 中 `mmcblk0` 仍為 7,634,944 KiB，41 個分區與 p1–p41 大小完全同上；`mmcblk0rpmb` 存在。
  - 電池 99%、Charging。
- 裝置已退出 EDL 並恢復正常 Android 運作，build、分區與 SELinux 狀態未變【已確認】。
- 注意：microSD 卡已取出，`NOTPUSH` 觸發檔仍在卡上；若日後要插回同一張卡，請先在電腦或 Android 上刪除該檔，否則下次開機可能再次進入 EDL。

### 主機端清理

- 已停止 `usbipd` attach loop（Windows PID 20544）與 WSL keepalive `sleep 7200`；`usbipd` Windows 服務（PID 10652）仍為系統服務正常運作。
- `usbipd list` 目前：`1-4 0482:0a74 NP701KC, ADB Interface / Not shared`；`Persisted` 清單仍保留 `KYOCERA_Android` 綁定項目（GUID `ae2a06f3-0b1a-44b6-b1e8-a2e92884b0a4`）。此綁定只在 `0482:0a7f` 出現時才有作用，目前不影響 Android 模式；若不再需要，可由管理員執行 `usbipd unbind`（需 UAC）清除。
- 本次安裝的主機套件：Windows PyUSB 1.3.1、usbipd-win 5.3.0、WSL Debian `python3-usb`、`usbutils`。未安裝任何來源不明 EXE。
- WSL 內 `/root/701KC_backup/701KC_full_emmc_verify.img`（第二次驗證映像）與小分區測試檔仍在；主要備份已完整複製到 Windows `backups/`。

## 10. 備份可用性與限制

### 10.1 本備份已包含

- eMMC User Area 全部 15,269,888 sectors：
  - MBR、primary GPT、primary entry array；
  - backup entry array、backup GPT header；
  - 41 個分區全部內容（含 bootloader 分區 `sbl1`/`tz`/`rpm`/`aboot` 及其備份、`boot`、`recovery`、`fota`/`fotabk`、`system`、`userdata`、`cache`、`persist`、`modem`、`modemst1/2`、`fsg`、`fsc`、`keystore`、`dnand`、`sysprop` 等）；
  - 分區前後保留空間與 gap。
- 兩次獨立完整讀取驗證與逐分區 SHA-256 manifest。

### 10.2 本備份**不包含**／仍受限

| 區域 | 狀態 | 證據等級 |
|---|---|---|
| boot0 / boot1 | `kyocera-edl` 工具只讀 User Area LBA；本階段未取得；大小與內容仍未知 | 已確認（工具限制）；不可行／受限 |
| RPMB | 512 KiB 獨立認證區域；不在 User Area LBA；未取得，亦無 key | 已確認（不含）；不可行／受限 |
| eMMC EXT_CSD／partition config／write-protect 狀態 | 未透過 EDL 讀出；目前僅知 `info` 的 GPT attrs | 未確認 |
| 跨裝置還原 | `modemst`、`persist`、`keystore` 等含裝置個別資料；不建議／不可直接還原到其他 701KC | 分析／不可行 |
| 原廠未修改的「乾淨」狀態 | 本映像含目前 `userdata`、`cache` 等使用者資料與目前 build `102.0.2900`；不是 factory reset 後的空白映像 | 已確認（內容觀察） |

### 10.3 還原注意事項（尚未執行任何還原）

- 主映像 GPT 中 primary 與 backup 的 type GUID 不一致；若使用會「修復 GPT」的工具（如 parted/gdisk）可能改變原廠 bytes，不建議自動修復。若以 raw full image 寫回，應原樣寫回 LBA 0 起算的全部 bytes。
- `modem` attr bit 60 為 read-only；`kyocera-edl` 的 `flash --full` 會先送 `0xAB` clear write-protect。本階段未執行，也不建議在未經完整風險評估前執行。
- 還原前需確認工具版本、連線穩定性、備份映像 SHA-256 與儲存媒體；還原後需驗證 GPT 與開機。這些屬後續階段，需另行取得使用者批准。

## 11. 第二階段結論

1. **已確認**：701KC 可用 `NOTPUSH`（`DEVKEYDL\n`）SD 觸發進入 Kyocera EDL（USB `0482:0a7f`），B5 回應 `0`（第三階段更正：B5 可能為硬編碼，實際 SecureBoot 狀態未確認）。
2. **已確認**：透過 WSL＋usbipd 的 Linux libusb，可與該模式完成 Sahara 握手並使用 `kyocera-edl` 的唯讀 B5/B9 命令。
3. **已確認**：已取得完整 User Area 映像 7,818,182,656 bytes，SHA-256 `e03ae32c…`，並以第二次獨立 dump 驗證除 `bootwork` 開機日誌計數外所有位元完全一致。
4. **已確認**：`bootwork` 於每次開機/EDL 進入會寫入新日誌，是兩次 dump 唯一差異來源；不是讀取錯誤。
5. **已確認**：GPT primary/backup 差異原因為 4 對主/備份分區的 type GUID 互換；primary 的 41 分區與第一階段 sysfs 完全一致。
6. **未完成／不可行**：boot0/boot1 與 RPMB 仍未備份；RPMB 需 key；本階段沒有執行任何寫入／抹除／解鎖／Root。
7. **已完成**：使用者已取出 microSD 卡並重開機；2026-12-25 00:52 TST 以 ADB 唯讀確認為 Android 5.1.1／build `102.0.2900`／41 分區不變（`stage2/logs/android_return_check.txt`）。

## 12. 第二階段產物清單

| 路徑 | 內容 |
|---|---|
| `backups/701KC_full_emmc_20261225.img` | 完整 User Area 主備份（7,818,182,656 bytes） |
| `backups/701KC_full_emmc_20261225.img.sha256` | 主備份 SHA-256 |
| `backups/manifest/partition_sha256.txt` | 41 分區 SHA-256、大小、attrs、內容型別 |
| `backups/manifest/partition_manifest.json` | 41 分區結構化 manifest |
| `backups/test/` | 獨立小分區 dump（sbl1/rpm/boot）與 SHA-256 |
| `stage2/kyocera-edl-main/` | 原始解壓工具與 `tool_fast2.py`（僅改 maxsize） |
| `stage2/logs/` | `info`、小分區、兩次 full dump、GPT 分析、manifest、比對、USB/attach 日誌 |
| `stage2/gpt_analysis.json` | 完整 primary/backup GPT 結構化解析 |
| `stage2/analyze_gpt.py`、`stage2/make_manifest.py` | 唯讀分析腳本 |
| `stage2/tool_fast.diff`、`stage2/SHA256SUMS_stage2.txt` | 工具差異與 Stage 2 檔案雜湊 |
| `701KC_partition_map.md`（第 9 節） | 追加完整 GPT type GUID／attrs 表與內容特徵 |

## 13. 第三階段更正與補充（2026-12-25）

1. **B5 SecureBoot 解讀更正**：`0xB5` 回應 status=`0` 只代表「B5 回應 0」。SBL1 B5 handler `0x8017482` 使用的 `r7` 在入口 `0x8017246` 被設為 0 後未見更新，高度可能為硬編碼；因此「SecureBoot OFF」不可作為實際 fuse/secure boot 狀態（見 `701KC_stage3_edl_b.md` §2–3、`stage3/b_analysis/sbl1_analysis_notes.md` §3）。
2. **`flash --full` 實際上無法直接還原本備份**：`raw_write_emmc()` 先以 `vendor_cmd_ab_clear_write_protect(0, file_size)` 清除寫入保護；`file_size=7,818,182,656 > 0xFFFFFFFF` 會在 `struct.pack("<IIII", ...)` 引發 `struct.error`，在送出任何寫入前失敗（靜態確認，未執行）。即使修補，工具仍缺 readback、嚴格回應檢查、大小檢查、全碟 verify 與 rollback（見 `701KC_stage3_edl_b.md` §4、`stage3/b_analysis/tool_audit.md`）。
3. **lock state 補充**：`devinfo`（p16）儲存 `is_unlocked=0`、`is_tampered=0`；`config`（p26，Android `/frp`）全 0，高度可能為 `is_allow_unlock=0`（不允許解鎖）；`aboot` 執行政策（見 `701KC_stage3_report.md` §3）。
4. **boot0/boot1**：B5/B9 無法讀取；SBL1 命令面沒有 boot partition 切換（見 `701KC_stage3_report.md` §4）。
5. **結論**：本備份本身完整且可驗證，但現有工具不具備安全還原能力；在建立獨立救援路徑並修補／實測工具前，不應嘗試任何寫入。
