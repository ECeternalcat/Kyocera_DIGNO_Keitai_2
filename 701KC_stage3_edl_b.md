# 701KC 第三階段研究報告（Agent B）：Kyocera EDL 協定、boot0/boot1 唯讀可能性與寫入／驗證可靠度稽核

- 對象：Kyocera DIGNO Keitai 2 **NP701KC**（Android 5.1.1 / build `102.0.2900` / MSM8909）
- 工作目錄：`D:/Projects/Kyocera_DIGNO_Keitai_2`
- 性質：**唯讀靜態分析與網路文獻查證**；本階段未執行任何 adb／reboot／EDL／`tool.py flash|erase|verify`，未修改 `backups/` 映像或既有報告。
- 證據等級定義同前階段：**已確認**（本機日誌、映像位元組、原始碼或反組譯直接證實）／**高度可能**（多項間接證據一致但未實測）／**未確認**（公開或本機資料不足）／**不可行**（現有方法或命令面已證明無法達成）／**受限**（需 root/特定模式/未證實之救援路徑）。
- 支撐檔案：`stage3/b_analysis/`（見第 8 節）。

---

## 0. 執行摘要

| 項目 | 結論 | 證據等級 |
|---|---|---|
| Kyocera EDL USB 模式 | `0482:0a7f`（KYOCERA_Android），CDC（Interface Class `0x02`）＋bulk IN/OUT；Sahara v2 HELLO_REQ（mode=2），主機切 mode=3（COMMAND）後執行 `SERIAL_NUM_READ` | 已確認（`stage2/logs/tool_info_try1.txt`、`tool.py` 1635–1741、1289–1386；SBL1 反組譯 `0x80169c8`/`0x8016a4a`） |
| SBL1 是否含 SD 觸發 EDL 邏輯 | 是。SBL1 `0x8012d50` 讀 `/mmc1/NOTPUSH`、`DEVKEYDL`、`/mmc1/CHKCODE`、`/mmc1/CHKCDDEL` | 已確認（SBL1 反組譯，`sbl1_analysis_notes.md` §1） |
| **B5/B9 能否讀 boot0/boot1** | **不可行（就現有命令面而言）**。B9 只有 32-bit LBA＋sectors，無分區/LUN/boot area 參數；SBL1 B9 handler 直接把 lba/sectors 交給 User Area MMC 讀取；boot0/boot1 需 CMD6 切換 EXT_CSD[179] PARTITION_CONFIG；SBL1 Sahara 分派表無此命令，B9/BA handler 也未呼叫分區切換 | 已確認（SBL1 反組譯，`sbl1_analysis_notes.md` §2–§4、§7） |
| SBL 是否有未公開命令可讀 boot0/boot1 | **未確認**（無法窮盡證明；目前可見分派器無此命令） | 未確認 |
| boot0/boot1 在 701KC 是否存在／內容 | **未確認**（Linux sysfs 未列 `mmcblk0boot0/1`，dmesg 僅列 `mmcblk0rpmb`；EXT_CSD 被 SELinux 拒絕，無法確認 boot partition size/啟用狀態） | 未確認／受限 |
| B5 SecureBoot=OFF 的意義 | 工具確實收到 `0xB6/len=12/status=0`；但 SBL1 B5 handler（`0x8017482`）回傳的 status 暫存器 `r7` 在分派函式入口設 0 後未再被寫入 → **此 SBL1 的 B5 恆回 0**，不可當成 aboot 驗證狀態的可靠證據 | 已確認（SBL1 反組譯）；解讀：高度可能為硬編碼 |
| 唯讀取得啟動驗證資訊 | 可行者：GPT attrs/CRC、`aboot` 字串（boot_verifier 狀態 GREEN/YELLOW/ORANGE/RED、unlocked/tampered 檢查、`oem unlock` 訊息）、Android props（`ro.boot.authorized_kernel=true` 等）、dmesg cmdline、A7 checksum（弱）、B9 分區內容。**無法**以唯讀 EDL 讀 EXT_CSD/實際 boot state | 已確認（本機映像/ADB 日誌、SBL1/aboot 反組譯與字串） |
| 工具寫入可靠度 | **不具備可靠還原能力**：無逐 chunk readback、無全碟 verify、A7 是 32-bit 加法非 CRC、AB/erase 失敗被忽略、BA 回應可假成功、分區大小未檢查、`--full` 在 AB 7.8GB 32-bit 溢位即失敗、無 resume/rollback | 已確認（`tool.py` 靜態稽核，`tool_audit.md`） |
| 覆寫 SBL1 的風險 | SBL1 是 NOTPUSH/EDL 觸發所在；寫壞可能永久失去 Kyocera EDL，只能靠未確認的 9008/硬體救援 | 高度可能 |
| 建議 | **現階段不得執行 flash/erase/full**；需先補強工具並確認 9008/救援路徑，見第 4.4 節 | — |

---

## 1. Kyocera EDL USB 模式與協定流程

### 1.1 USB 身分與介面

- Stage 2 已確認：SD 卡根目錄放 `NOTPUSH`（9 bytes `DEVKEYDL\n`）→ 重新開機後 USB ID `0482:0a7f`，Windows PnP 名稱 `KYOCERA_Android`；`lsusb` 顯示 `Kyocera Corp. KYOCERA_Android`，Interface 0 Class=Communications（CDC），WSL 以 libusb 直接存取【已確認：`701KC_stage2_backup_report.md` §2、`stage2/logs/tool_info_try1.txt`】。
- `tool.py` `usb_class.connect`（1289–1386）自動選 `bInterfaceClass == 0x02`（1333–1348），取得 bulk `EP_OUT`/`EP_IN`；預設 `self.maxsize = EP_IN.wMaxPacketSize`（1351）；`tool_fast2.py` 僅把此值改為 262144 以提升吞吐，協定未改（`stage2/tool_fast2.diff`、Stage 2 等價性驗證）【已確認】。
- SBL1 內可見 USB/Sahara 相關字串：`sbl1_sahara.c`、`Sahara: Hello pkt sent`、`Enter boot Sahara`（`stage3/b_analysis/sbl1_relevant_strings.txt`）【已確認（靜態）】。

### 1.2 Sahara 握手與序列號（標準 Qualcomm 流程）

| 步驟 | 方向 | 封包／內容 | 證據 |
|---|---|---|---|
| 1 | device→host | `SAHARA_HELLO_REQ`：cmd=0x1、len=48、version=2、version_supported=1、cmd_packet_length=16384、mode=2 | `stage2/logs/tool_info_try1.txt` 第 2 行；`tool.py` 709–728、1569–1587 |
| 2 | host→device | `SAHARA_HELLO_RSP`：cmd=0x2、len=0x30、version=2、version_min=1、max_cmd_len=0、mode=3（COMMAND） | `tool.py` 1660–1669、1691–1701；SBL1 `0x80169c8` 驗證 len=0x30/0x14、mode∈{0..3}，mode=3 時於 `0x8016a4a` 送 CMD_READY |
| 3 | device→host | `CMD_READY`：cmd=0xB | SBL1 `0x8016a4a–0x8016a60`（送 cmd=0xB,len=8）；`tool.py` 1694–1697 |
| 4 | host→device | `EXECUTE_REQ` cmd=0xD、len=0xC、client_cmd=0x01（`SERIAL_NUM_READ`） | `tool.py` 1709–1718、1728–1731；Sahara 標準定義（qdl/PyUSB 參考） |
| 5 | device→host | `EXECUTE_RSP` cmd=0xE（含 data_len=4） | `tool.py` 1714–1718；SBL1 `0x8016b08–0x8016b66` 建構 cmd=9/len=0x10 回應封包 |
| 6 | host→device | `EXECUTE_DATA` cmd=0xF、len=0xC、mcmd=0x01 | `tool.py` 1715–1717 |
| 7 | device→host | 4 bytes 序列號（LE）：`7e 6c a4 0c` → `212102270`（與 Android serial `920208309388` 不同） | `stage2/logs/tool_info_try1.txt`；`tool.py` 1728–1731 |
| 結束 | host→device | `RESET_REQ` cmd=0x7、len=8；之後裝置重開機（`RESET_RSP` 0x8） | `tool.py` 1671–1679；日誌「リセットコマンド送ったよ」 |

- **Sahara 標準錯誤封包**：`END_TRANSFER` cmd=0x04（工具 `parse_pkt` 只解析 cmd/len 或 `ImageEnd` image_id/status）；`ErrorDesc` 表（tool.py 約 600–650）對應 Qualcomm status code；Sahara 格式化 HDLC/CRC 僅用於其他 Qualcomm 模式，**本機 Kyocera 命令模式為裸 little-endian 封包**（`cmd_reset` 直接 `struct.pack("<II")`；B5/B9/A7 亦然）【已確認：`tool.py` 1654–1735、1762–2002 與日誌】。
- SBL1 反組譯顯示 mode=2 會走 memory debug 分支（`0x8016a16–0x8016a1e` → `0x8017608`），mode=3 才是 Kyocera vendor command 模式；本機實際走 mode=3【已確認（靜態＋日誌）】。

### 1.3 Kyocera vendor commands（由工具實作＋SBL1 反組譯交叉確認）

封包格式皆為 little-endian 32-bit words；請求前 2 words 為 `(cmd, len)`，len 包含 8-byte 標頭。SBL1 分派器只讀命令低 8 位元（`0x8017272 ldrb`）。詳細反組譯見 `stage3/b_analysis/sbl1_sahara_disasm.txt`。

| 命令 | 請求 `struct.pack` | SBL1 handler／驗證 | 回應格式 | 性質／限制 |
|---|---|---|---|---|
| **B5** read SecureBoot | `<II` `(0xB5, 8)`（tool.py 1828） | `0x8017482`：狀態須 0xB；len 須 8、header len 須 8 | `<III` `(0xB6, 0xC, status)`（tool.py 1832–1836） | 唯讀；**此 SBL1 status 恆 0**（r7=0 未再寫入，`0x8017246`、`0x8017498–0x801749e`） |
| **B9** raw read | `<IIII` `(0xB9, 16, lba32, sectors32)`（tool.py 1864） | `0x80165ec`：len 須 16；讀 `[+8]=lba`、`[+0xC]=sectors`；呼叫 `0x801bb44`（SDCC 讀 `0x8032668`） | 資料串 `sectors*512` bytes；錯誤時首 16 bytes 為 Sahara `END_TRANSFER`(0x04) 或 `0x04` 錯誤 | 唯讀；SBL 限制 sectors **< 0x10000（最大 65535 sectors）**；主機限制 `lba+sectors <= 2^32`（tool.py 1852–1860）；無分區選擇欄位 |
| **A7** checksum | `<IIII` `(0xA7, 16, lba32, byte_count32)`（tool.py 1796–1801；chunk 512 對齊、最大 8 MiB） | `0x8016458`：len 須 16；`byte_count` 轉 sectors；每次最多 0x100 sectors 讀取，將 dword 累加 | `<IIIII` `(0xA8, 20, lba, bytes, sum32)`（tool.py 1805–1818） | 唯讀；**32-bit 加法總和，非 CRC**；工具未比對回應 lba/bytes |
| **A5** erase | `<IIII` `(0xA5, 16, lba32, sectors32)`（tool.py 1929） | `0x8016590`：len 須 16；檢查 `lba<=end`；呼叫 `0x801baf0`（8192 sectors 分段 `0x80321d4`） | `<IIII` `(0xA6, 16, …)` 或 `0x04` 錯誤 | **會抹除**；無驗證；主機未檢查 32-bit 範圍與回應長度 |
| **AB** clear write-protect | `<IIII` `(0xAB, 16, lba32, byte_count32)`（tool.py 1765） | `0x8016880`：len 須 16；`byte_count` 轉 ceil sectors；呼叫 `0x801bbcc(lba, sectors, 1)` | `<IIII` `(0xAC, 16, lba, byte_count)` 或 `0x04` 錯誤 | **會改 WP 狀態**；32-bit byte_count（>4GiB 溢位）；實際 WP 範圍未實測 |
| **A9** set write-protect | 工具未實作 | `0x8016824`：同 AB，但 `r2=0` | `(0xAA, 16, lba, byte_count)` | 會改 WP；唯讀階段不使用 |
| **BA** raw write | `<IIII` `(0xBA, 16, lba32, sectors32)`（tool.py 1962） | `0x8016640`：讀 lba/sectors；以 `0x8016ed4` 收資料（每次最多 1 MiB = `0x100000`）、`0x801bb8c` 寫入（`0x803274c`） | 先 16-byte 準備回應（工具只檢查非 `0x04`錯誤）；完成後 `(0xBB, 16, lba, sectors)`（SBL `0x80166ba`） | **會寫入**；無 readback；工具 chunk 1 MiB（1952）與 SBL 相符 |
| 0xAD/0xAF/0xB1/0xB3 | 工具未實作 | `0x80160d4`/`0x8015f78`/`0x8015fe0`/`0x8016c44` | 回應 0xB0/0xB2 等 | 存在於 SBL 分派表，用途未在公開資料/工具出現（未確認；本階段不推測） |
| 0x02/0x05/0x07/0x0A/0x0C/0x0D/0x0F/0x11/0xA1/0xA3 | 部分為 Sahara 標準命令 | 明確比較分支（`0x8017274–0x80172b2`） | 標準回應 | 非工具主要使用 |

- **命令 ID 範圍**：分派器先處理 `0x02..0xA7` 特定值，再以 `subs r0,#0xA9; cmp r0,#0x12; bhs default` + TBB 處理 `0xA9..0xBA`（`0x80172b4–0x80172ba`）；其餘落 default 錯誤。故「可見的命令面」就是上述集合。
- **32-bit LBA 限制**：工具 B9 強制 `0xFFFFFFFF` 上界（tool.py 1852–1860）；SBL B9 handler 只有 32-bit lba/sectors；701KC User Area 總 sectors = 15,269,888（約 0xE90000），遠小於 2^32。boot0/boot1 不是 User Area LBA 的一部分，無法以任何 LBA 值（含 > 2^32）選取。
- **錯誤封包**：SBL 錯誤路徑 `bl 0x80168dc` 送 Sahara `END_TRANSFER` 風格封包（cmd 0x04 + status）；工具 B9 首包/尾包檢查（1900–1919），B5/AB/A5/BA 各自寬鬆解析（見第 4 節）。

---

## 2. 明確回答：EDL 的 B5/B9 能否讀取 boot0/boot1？

**結論：就目前可確認的命令與 SBL1 實作，B5/B9 不能讀取 boot0/boot1（不可行）；SBL1 是否另有未公開命令則為未確認。**

論證如下：

### 2.1 命令參數面

- B9 請求只有 `lba32`、`sectors32` 兩個參數（`tool.py` 1864；SBL1 `0x80165ec–0x801660a`）；沒有分區選擇、LUN、area、boot partition 旗標。
- B5 請求只有 `(0xB5, 8)`，僅回傳 12-byte 狀態，無位址（`tool.py` 1825–1841；SBL1 `0x8017482–0x80174aa`）。
- 工具與 SBL1 也沒有任何「切換 boot0/boot1」的 vendor 命令。

### 2.2 SBL1 實作面

- SBL1 B9 handler（`0x80165ec`）直接以 `lba/sectors` 呼叫 `0x801bb44` → `0x8032668`（SDCC User Area 讀取），沒有 CMD6/PARTITION_CONFIG 呼叫。
- SBL1 內**確實有** SDCC 層 `mmc_set_partition`（`0x8032a88`），會建構 CMD6 SWITCH 參數 `0x03B30000 | value<<8`（EXT_CSD index 0xB3 = 179 = PARTITION_CONFIG，`0x8032aaa–0x8032ab6`），但它只被 SDCC 驅動層 `0x8032ade`、`0x80330ea` 引用，**沒被 Sahara 分派器（`0x8017240`）或 B9/BA handler 呼叫**。
- SBL1 全字串無 `boot0`、`boot1`、`ext_csd`、`EXT_CSD`、`partition_config`；Sahara 分派表只覆蓋上述命令（含 TBB 0xA9–0xBA），無分區存取相關命令。
- 因此，即使驅動層有 CMD6 能力，也無法由公開的 Sahara vendor 命令觸發。

### 2.3 eMMC 架構面

- eMMC 的 boot0/boot1 是**獨立硬體分區**，不在 User Area 的 LBA 位址空間內；要存取必須以 CMD6（SWITCH）寫 EXT_CSD[179] `PARTITION_CONFIG` 的 `PARTITION_ACCESS` bits（bits 2:0；boot0=1、boot1=2、user=0），並由 EXT_CSD[226]/[227] 定義 boot partition size；也有 `PARTITION_ENABLE`（bit 6）與 boot ack 等欄位。
- 701KC User Area 只有 15,269,888 sectors（`info`/GPT、sysfs `size`）；B9 讀到的 LBA 0–34 就是 MBR/GPT，LBA 結尾是 backup GPT（15269887），沒有任何 boot0/boot1 的鏡像。
- 本機 Linux 端觀察：`/sys/block/mmcblk0/` 只列 `mmcblk0p1..p41` 與 `mmcblk0rpmb`，**沒有 `mmcblk0boot0`/`mmcblk0boot1`**（`raw_adb/22_mmc0_device_listing.txt`）；dmesg 也只出現 `mmcblk0rpmb: ... partition 3 512 KiB`（`raw_adb/34_dmesg.txt` 571–572 行）。這可能表示 boot partitions 未啟用/大小為 0，或 kernel 3.10 未展開（dmesg 568 行 `unrecognised EXT_CSD revision 8`）；總之**無法確認 boot0/boot1 是否存在或內容**（未確認）。EXT_CSD debugfs 為 root-only，shell 讀取被拒（`raw_adb/54–57`）【已確認：本機日誌】。

### 2.4 未公開命令的界線

- 本機可讀的 SBL1 只有 `sbl1` 分區（1 MiB）；其命令分派器沒有 boot0/boot1 相關命令。但靜態分析無法窮盡證明 SBL1 其他狀態／模式（例如未來/未使用的 0xAD/0xAF/0xB1/0xB3 或其他 boot mode）沒有未公開路徑；公開網路資料（W1–W17）也沒有任何 701KC boot0/boot1 存取文件。
- 因此：**「SBL 是否另有未公開命令可讀 boot0/boot1」= 未確認；不捏造命令。** 現階段不應嘗試以猜測命令探測（且本階段禁止裝置操作）。

---

## 3. 不寫入 eMMC 取得 Bootloader 狀態與啟動驗證資訊

> 注意：即使只送 B5/B9（不寫資料），進入 EDL 與 B5/B9 讀取仍會讓 SBL 寫入 `bootwork` 日誌（每次開機/進 EDL 的 `@BOOTLOG`/`SBL1`/`SBL1DDR` counter；兩次 dump 僅 3 個 4 KiB block 不同，`stage2/logs/compare_two_dumps.txt`）【已確認】。除此之外 GPT 與 40 分區不變。

### 3.1 已在本機確認（唯讀可取得）

| 資訊 | 取得方式 | 結論 | 證據 |
|---|---|---|---|
| GPT 分區表、attrs、CRC | B9 讀 LBA 0–34（`read_gpt`，tool.py 2084–2138） | 41 分區；`modem` attrs=`0x1000000000000000`（bit 60），其餘 0；primary/backup entry CRC 不同，4 對主備份 type GUID 互換 | `stage2/logs/tool_info_try1.txt`、`stage2/gpt_analysis.json`、`701KC_stage2_backup_report.md` §7【已確認】 |
| B5 SecureBoot 值 | B5 | 回報 `OFF`（status=0） | `tool_info_try1.txt`【已確認讀值】；但 SBL1 handler 恆回 0，**不能**當真實驗證狀態【已確認靜態；解讀受限】 |
| aboot boot_verifier 能力 | 唯讀抽取 aboot 分區做字串分析（`stage3/b_analysis/aboot.img`） | 內含 `boot_verifier: Device is in GREEN/YELLOW/ORANGE/RED boot state.`、`Device is unlocked! Skipping verification...`、`use_signed_kernel=%d, is_unlocked=%d, is_tampered=%d.`、`Device verification failed. Rebooting into recovery.`、`Device is tampered. Asserting..`、`signed kernel`/`unsigned kernel`、`VERIFIED_BOOT_SIG` 等 | `stage3/b_analysis/aboot_bootstate_strings.txt`【已確認（靜態字串）】 |
| aboot 鎖定/unlock 政策 | 同上 | `oem unlock is not allowed`、`oem unlock is been issued`、`Need wipe userdata. Do 'fastboot oem unlock-go'`、`device is locked. Cannot flash images`、`unlock device to use this command`、`Device unlocked: %s`；`androidboot.authorized_kernel=true` 被寫入 kernel cmdline | `aboot_bootstate_strings.txt`、aboot offset `0x4f1c0`【已確認（靜態）】 |
| Android 屬性 | ADB 唯讀（`raw_adb/47_prop_boot.txt`、`01_getprop_all.txt`） | `ro.boot.authorized_kernel=true`、`ro.bootloader=unknown`、`ro.bootmode=unknown`、`ro.secure=1`、`ro.adb.secure=1`、`ro.crypto.state=unencrypted`、SELinux Enforcing、`ro.build.tags=release-keys`；**無** `ro.boot.verifiedbootstate`（Android 5.1.1 未導出） | 【已確認】 |
| Kernel cmdline / 開機訊息 | dmesg（`raw_adb/34_dmesg.txt`） | `androidboot.authorized_kernel=true`、`androidboot.emmc=true`、`androidboot.bootdevice=7824900.sdhci`、`androidboot.serialno=...`、`GPT: partition_entry_array_crc32 values don't match: 0xa01ec9c2 != 0xd3517da2`、`mmc0: unrecognised EXT_CSD revision 8`、`mmcblk0rpmb ... partition 3 512 KiB` | 【已確認】 |
| SBL1 行為/設定字串 | 唯讀抽取 sbl1（`stage3/b_analysis/sbl1.img`） | `/mmc1/NOTPUSH`、`DEVKEYDL`、`CHKCODE`、`CHKCDDEL`、`Enter boot Sahara`、`Start write protect set/clr`、`Get Write-Protect-Status`、`eMMC is Write-Protected!!`、`boot_authenticator.c`、`boot_secure_watchdog.c`、`FIRST_BOOT_SUM_WAS_SAVED` | `sbl1_relevant_strings.txt`【已確認（靜態）】 |
| 分區內容初步比對 | A7 checksum（工具 `verify`） | 唯讀，可算 32-bit 加法 sum；但弱、只支援單分區，未在 701KC 實際執行 | `tool.py` 1789–1823、2255–2297；SBL1 `0x8016458`【已確認（實作）】 |

### 3.2 未確認／受限

- **eMMC EXT_CSD 狀態**（`PARTITION_CONFIG`、boot partition size、write-protect group 狀態、`BOOT_PARTITION_ENABLE`、RPMB 設定）：Android shell 無法讀 `/sys/kernel/debug/mmc0/mmc0:0001/ext_csd`（Permission denied，`raw_adb/54–57`）；EDL vendor 命令無讀 EXT_CSD 者 → **未確認／受限**。
- **目前 aboot boot state 是 GREEN/YELLOW/ORANGE/RED 哪一個、是否 `is_unlocked`/`is_tampered`**：Android 5.1.1 無 `ro.boot.verifiedbootstate`，`ro.bootloader=unknown`；aboot 字串只證明有檢查邏輯，不是目前狀態。要取得可能需 fastboot（`fastboot getvar`/`oem` 命令）或 UART/aboot log；701KC 的 `FASTBOOT` SD 觸發（mode.md 說「対応してれば」）**未確認**（僅 902KC 有公開成功紀錄；Stage 3 禁止裝置操作）→ **未確認**。
- **B5 是否代表 SoC secure boot fuse**：B5 handler 恆回 0（見 §2、§3.1），且 `aboot` 有 boot_verifier；B5 只能視為「該命令回應 0」→ 真實 secure boot/驗證狀態 **受限/未確認**。
- **boot0/boot1 存在性與內容**：見第 2 節 → **未確認**。
- **RPMB**：獨立認證區域，無 key，B5/B9 不含 → **不可行/受限**。
- **fastboot/aboot 的其他唯讀命令**：`aboot` 字串顯示 fastboot 命令處理（`oem unlock`、erase/flash 權限、keystore、frp-unlock 等），但 701KC 是否能進入 fastboot、是否鎖定，**未確認**；本階段不操作。

### 3.3 唯讀 vendor 命令的界線

- 在 SBL1 分派表中，明確唯讀的是 **B5（讀 SecureBoot）**、**B9（讀 raw）**、**A7（checksum）**；A9/AB/A5/BA 會改狀態/寫入。
- B9 可讀 GPT 與任一 User Area 分區（含 sbl1/aboot/tz/rpm/sbl1bak/abootbak 等），可用來做 bootloader 版本/簽章憑證/字串分析與備份比對；但**不能**改變 eMMC 分區存取模式，因此讀不到 boot0/boot1/RPMB/EXT_CSD。
- 本機 aboot 字串顯示存在 boot_verifier 與 lock state 邏輯；若未來要取得目前 boot state，需另尋可讀介面（fastboot getvar 等），但不在本階段允許範圍且對 701KC 未確認。

---

## 4. 現有工具寫入／驗證能力稽核（唯讀程式碼，未執行）

> 完整逐函式分析與行號見 `stage3/b_analysis/tool_audit.md`；以下為重點。

### 4.1 稽核結果

| 函式（tool.py 行號） | 發現 | 影響 |
|---|---|---|
| `vendor_cmd_ba_write_raw`（1954–2002） | 資料需 512 對齊；1 MiB chunk 送資料；**無 lba/sectors 上界檢查**；第一段回應非 16 bytes 不報錯；只拒絕 `0x04 && p3!=0`；送完後回應非 16 bytes **仍回 True**；未知 ID 也當成功；無 readback/retry | 可能「假成功」；分區/碟越界風險 |
| `vendor_cmd_ab_clear_write_protect`（1762–1784） | `byte_count` 為 32-bit；>4GiB 必 `struct.error`；回應錯誤回 False | 呼叫端 `raw_write_emmc` 2216 與 `handle_flash` 2543 **忽略回傳值**；`--full` 7,818,182,656 bytes 直接溢位失敗（未送出寫入） |
| `vendor_cmd_a5_erase_region`（1922–1950） | 無 32-bit 範圍檢查；未檢查 `len(hdr)==16` 就 unpack；`0x04 status=0` 會 continue 重讀；無 post-drain；`--erase` 回傳被忽略（2544–2546） | 超時/錯誤可能中斷或誤判；先 erase 後寫失敗即清空分區 |
| `raw_write_emmc`（2203–2252） | 不檢查映像大小 == 裝置總 sectors；比裝置小仍印「完了」回 True；AB 失敗忽略；1 MiB chunks；無寫後驗證；無 resume/rollback；Linux 模式無 connected 檢查/delay | 部分/錯誤還原可能被回報成功；中斷後只能從 LBA 0 重來 |
| `handle_flash`（2510–2552） | 分區寫入一次 `read_bytes()`；**不檢查映像 > 分區大小**（`write_partition` 2070–2080 只補零不截斷）→ 可覆寫後續分區/GPT；`--clear-wp`/`--erase` 結果忽略；寫後不 verify | 嚴重越界覆寫風險；成功訊息不可信 |
| `handle_verify`（2569–2593） | 僅單分區，無 `--full`；本地檔案全長 vs 分區全 sectors（不檢查大小）；標示「CRC」實為 32-bit 加法 sum；[NG] 仍 exit 0 | 驗證能力弱、不能自動化把關 |
| `vendor_cmd_a7_checksum`（1789–1823） | 8 MiB 分段、512 對齊；未比對回應 lba/bytes；無重試；超時 3–60s；SBL 為 dword 加法總和 | 碰撞容易（等和替換不變），不能當 SHA 等級驗證 |
| `handle_erase`（2555–2566） | 無範圍/WP/確認/驗證 | 直接 A5 抹除 |
| `raw_dump_emmc`（2143–2201） | 直接寫入目標檔（非暫存）；chunk 1–512 sectors；讀取有錯誤檢查；分區 dump 使用 `.part` + `os.replace`（handle_dump） | 讀取路徑在 Stage 2 已用兩次 dump 驗證；與寫入路徑風險不對稱 |

### 4.2 重點：GPT primary/backup type GUID 不一致的影響

- 已確認（Stage 2）：primary/backup entry CRC 不同；差異為 `sbl1↔sbl1bak`、`tz↔tzbak`、`rpm↔rpmbak`、`aboot↔abootbak` 四對 type GUID 互換（`701KC_stage2_backup_report.md` §7）。
- 工具 `read_gpt()`（2084–2138）只讀 primary、只驗 primary entry CRC；分區名稱/LBA 與 sysfs 一致，故不影響 B9/BA 對分區的定位（已確認）。
- `flash --full` 若可用會原樣寫回兩份 GPT（保留不一致）；但現行程式在 AB 溢位就先終止（靜態確認）。
- **風險**：若使用 gdisk/parted 自動「修復 GPT」，會把 backup type GUID 改掉，破壞原廠 bytes；還原時應避免修復 GPT，僅做 raw 寫回與逐位元比對。

### 4.3 覆寫 SBL1 的位置與失去 EDL 的風險

- `sbl1`：LBA 133120–135167（offset `0x4100000`，1 MiB）；`sbl1bak`：LBA 135168–137215（1 MiB）。
- SBL1 內含 `/mmc1/NOTPUSH`→`DEVKEYDL` 判斷（`0x8012d50`）與 Sahara vendor command 實作（`0x8017240` 起）。
- 若 `sbl1` 寫壞或中途斷電：
  - SD 觸發 EDL 失效（無法再以已知方法進 Kyocera EDL）→ **高度可能**（SBL1 反組譯直接證明觸發邏輯在 SBL1）。
  - PBL 是否自動 fallback `sbl1bak`：**未確認**（無公開文件/未測試）。
  - `NOTPSEDL` 強制 9008（`mode.md` 稱「対応してれば」）：701KC **未確認**；EDL 9008/Firehose programmer 對 701KC 未知，硬體測試點/救援未驗證。
  - 因此：**有能力讀取不代表有能力安全還原；目前工具不具備安全寫入/還原能力。** 在未補強與未確認救援路徑前，禁止 `flash`/`erase`/`--full`。
- 寫入順序風險：`raw_write_emmc` 從 LBA 0 線性寫，先覆寫 MBR/primary GPT（LBA 0–2047），後續才會到 sbl1/aboot；若中途失敗，可能同時留下 GPT 與 bootloader 不一致狀態；無 rollback。

### 4.4 若要安全還原，需要的前置與補強

1. **修正工具缺陷**：AB 32-bit 溢位（分段 ≤4GiB 或改傳 sectors）；所有 lba/sectors/byte_count 做 32-bit 與裝置總 sectors 檢查；分區寫入強制 `len(image)==partition_size`（或明確 pad 且不得超過）；`--full` 強制 `file_size==total_sectors*512`；寫入前驗 SHA-256。
2. **嚴格回應檢查**：BA 準備包與 0xBB、AB 0xAC、A5 0xA6、A7 0xA8（含 lba/bytes）逐一驗證 ID/len/echo；短讀/超時/未知 ID 立即失敗；AB/erase 失敗立即停止。
3. **真實驗證**：每個 chunk 或分區寫後以 B9 讀回 + 主機 SHA-256（A7 只作快速預檢）；新增全分區/全碟 verify 且失敗回非零 exit code；核對 GPT/backup CRC 與備份一致。
4. **雙備份與完整性**：保留現有完整映像（SHA-256 `e03ae32c…`）並建立第二份不同實體載體的備份、核對 SHA-256；保留 sbl1/aboot/tz/rpm 等小分區副本；還原前先重新 dump GPT/關鍵分區確認現況。
5. **救援路徑先行**：在寫 sbl1/aboot 或 full 前，先確認 9008/QDL/Firehose 或硬體測試點救援可行（目前 **未確認**），以及 sbl1bak/abootbak fallback 行為（**未確認**）；否則不可寫 bootloader。
6. **主機/電源穩定**：電量充足接電、避免 hub、關閉 USB 自動休眠；優先原生 Linux libusb（WSL+usbipd 曾見重枚舉與 `Errno 5/19`，`stage2/logs/tool_dump_boot_f2.txt` 前段）；加 write delay/重試策略；MountGuard 只防 Windows 自動掛載，不防斷電。
7. **Resume/rollback**：以 chunk 記錄已驗證進度，支援續傳；先寫低風險 Android 分區並驗證，bootloader 分區最後；無 A/B 硬體驗證前不可假設可回滾。
8. **GPT 保留**：不要用 parted/gdisk 自動修 GPT；以 raw bytes 還原；分區寫入不得跨越分區邊界。

---

## 5. 公開網路資料查證摘要

> 完整表（URL／作者／日期／型號／操作證據／證據等級）見 `stage3/b_analysis/sources_online.md`。

- **`coara-chocomaru/kyocera-edl`**（W1）：作者コアラ；repo 2026-12-20 封存；README 未列支援機型、未說明 B5/B9（僅工具原始碼實作）；無 701KC 公開操作紀錄，但本機 Stage 2 已以唯讀方式驗證其 B5/B9 可用【工具存在：已確認；原 repo 701KC 宣稱：無】。
- **`coara-chocomaru/kc_diag_shell`**（W3）：同作者；DIAG（`05C6:9091`/`0482:0A8D`），會讀寫 Factory Mode flag（0x20C0/0x20C1）與寫 `kcpermissive=0x04`；**會改狀態，非唯讀、非 EDL**；701KC 未確認。
- **coara-chocomaru 其他 repo**（W4）：`procinfo`、`mtk-fileoperation-tool`、`mtk-kyocera-dnand`、`mtk-preloader-mode`、`meta-dump`、`js202-twrp`、`CoaraUnpack` 等；未見 701KC EDL 專屬工具。
- **902KC 的 OEM SAHARA debug 說法**（W5）：j4ln「Unlocking and Rooting the Kyocera DIGNO Keitai 3 (902KC)」2026-06-05；**有 902KC 操作證據**（SD `FASTBOOT`/`DEVKEYDL`→fastboot、`fastboot oem unlock-go`、TWRP、Magisk）；文末稱 SBL1 有「OEM SAHARA debug protocol（full read/write eMMC）」、另有一篇 SBL1 反組譯專文，並推測「highly likely」Kyocera 其他 Qualcomm 裝置也有；本次搜尋**未找到**該專文；**對 701KC 未確認**（且 701KC 為 Android 5.1.1/MSM8909，與 902KC 不同世代）。
- **型號區分**：701KC/702KC（W10、W11、W12：MSM8909、Android 5.1.1、kernel 3.10.49）≠ 902KC/903KC/904KC（W5）≠ KYF31 GRATINA 4G（W13）；不可互相套用 fastboot/unlock/TWRP/EDL 參數。
- **其他論壇**（W7 JTech E4810、W8/W9 Reddit 701KC 討論）：無 701KC 成功步驟；部分直接抓取 403，僅摘要，皆列未確認/背景。
- **通用 Qualcomm 資料**（W14–W15）：Sahara 標準命令與 `SERIAL_NUM_READ=0x01` 可對照；但**沒有** Kyocera vendor B5/B9/A5/A7/AB/BA 文件，也沒有 boot0/boot1 存取文件。
- **結論**：沒有任何公開來源證明 701KC 可用 EDL 讀 boot0/boot1，或證明 701KC 有可用的 OEM SAHARA 隱藏命令；亦無 701KC 的 9008/Firehose programmer 公開紀錄（未確認）。

---

## 6. 證據等級總表

| 結論 | 等級 | 主要證據 |
|---|---|---|
| 701KC EDL = `0482:0a7f` CDC + Sahara v2 + mode=3 + serial `212102270` | 已確認 | `stage2/logs/tool_info_try1.txt`；`tool.py` 1289–1741；SBL1 反組譯 |
| B5/B9/A5/A7/AB/BA 請求/回應格式 | 已確認（工具原始碼）／已確認（SBL1 靜態反組譯） | `tool.py` 1762–2002；`sbl1_sahara_disasm.txt` |
| SBL1 含 NOTPUSH/DEVKEYDL EDL 觸發 | 已確認（靜態反組譯） | SBL1 `0x8012d50–0x8012e18` |
| B5 handler 回傳 status 恆 0 | 已確認（靜態反組譯） | SBL1 `0x8017246`、`0x8017482–0x80174aa` |
| B9 不能讀 boot0/boot1（命令面/實作面） | 不可行 | 第 2 節；B9 handler `0x80165ec`；命令表無切換；eMMC PARTITION_CONFIG |
| SBL 另有未公開命令 | 未確認 | 無公開文件；僅能說可見分派器無此命令 |
| boot0/boot1 存在性/內容 | 未確認 | sysfs 無 boot0/1；EXT_CSD 不可讀；B9 無面積 |
| aboot 有 boot_verifier/lock 邏輯與相關字串 | 已確認（靜態字串） | `aboot_bootstate_strings.txt` |
| 目前 boot state（GREEN/YELLOW/ORANGE/RED） | 未確認 | Android 5.1.1 無 verifiedbootstate；fastboot 未證實 |
| 工具寫入/驗證不可靠、不具安全還原能力 | 已確認（原始碼靜態稽核） | `tool_audit.md`；`tool.py` 行號 |
| `--full` 因 AB 32-bit 溢位在寫入前失敗 | 已確認（靜態推導；未執行） | `tool.py` 1765、2216；file_size 7,818,182,656 > 0xFFFFFFFF |
| 寫壞 sbl1 可能永久失去 EDL | 高度可能 | SBL1 觸發邏輯在 sbl1；fallback/9008 未確認 |
| 兩次 dump 僅 bootwork 不同、唯讀路徑不改 GPT | 已確認 | `stage2/logs/compare_two_dumps.txt`、`bootwork_diff_details.txt` |

---

## 7. 對第三階段後續的建議（不執行）

1. 維持唯讀：以 B9/A7/GPT/aboot 字串與 Android props 做現況記錄即可；**不要**為了驗證 boot0/boot1 而嘗試猜測 vendor 命令。
2. 若要進一步研究 boot0/boot1，需先取得其他可信唯讀介面（例如已確認可用的 fastboot? 未確認；或 root 後讀 sysfs EXT_CSD? 目前無 root；或 vendor 文件/原廠工具），並在隔離環境評估；本階段不執行。
3. 若要實作還原，先按第 4.4 節補強工具並在非關鍵分區/備用機驗證，且先確認 9008/硬體救援；完整映像應維持原樣保存。

---

## 8. 產出檔案清單

| 路徑 | 內容 |
|---|---|
| `701KC_stage3_edl_b.md` | 本報告 |
| `stage3/b_analysis/sbl1_analysis_notes.md` | SBL1 反組譯重點與 boot0/boot1 論證 |
| `stage3/b_analysis/tool_audit.md` | 工具寫入/驗證逐函式稽核與補強建議 |
| `stage3/b_analysis/sources_online.md` | 網路來源表（URL/型號/作者/操作證據） |
| `stage3/b_analysis/sbl1_sahara_disasm.txt` | SBL1 Sahara 分派器、B5/B9/BA/AB/A9/A5/A7、mmc_set_partition、NOTPUSH 觸發反組譯節錄 |
| `stage3/b_analysis/sbl1_relevant_strings.txt` | SBL1 相關字串（含 offset/VA） |
| `stage3/b_analysis/aboot_bootstate_strings.txt` | aboot boot_verifier/lock 相關字串 |
| `stage3/b_analysis/sbl1.img`、`sbl1bak.img`、`aboot.img`、`abootbak.img` | 自備份映像唯讀抽取（SHA-256 見 `sha256sums.txt`，與 manifest 一致） |
| `stage3/b_analysis/sha256sums.txt` | 支撐檔案與抽取映像 SHA-256 |

> 未修改：`backups/701KC_full_emmc_20261225.img`、`backups/manifest/`、既有 `*.md` 報告、`stage2/` 全部檔案。
