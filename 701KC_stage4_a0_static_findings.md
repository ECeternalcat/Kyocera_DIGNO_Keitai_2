# 701KC 第四階段 A0 靜態調查紀錄（不寫入裝置）

- 日期：2026-12-25（TST）
- 性質：唯讀靜態分析、公開來源查證；**未執行任何裝置操作**。
- 相關文檔：`701KC_stage4_plan.md`、`701KC_stage4_cve_kyopwna_research.md`、`701KC_stage3_report.md`
- 新增本機檔案：
  - `stage4/Kyopwna/`（唯讀 clone，未執行任何腳本/映像）
  - `stage4/sbl1_full_disasm.txt`（701KC SBL1 code segment 全反組譯，ARM Thumb-2）
  - `stage4/sbl1_usbdl_disasm.txt`（0x8012a00–0x8012d50 節錄）
  - `stage4/sbl1_code.bin`（SBL1 code segment 抽取）

## 1. Kyocera 701KC 官方開源碼取得狀況

> **更新（2026-12-25）**：使用者已提供 `Sources/` 內 6 個官方 tar（102.0.2900、105.0.3100 的 opensource/kernel/chromium）。完整分析見 `701KC_stage4_source_analysis.md`：`opensource` 不含 LK/aboot/SBL1/TZ/RPM 原始碼；kernel 完整，且確認 boot0/boot1 被 `MMC_CAP2_BOOTPART_NOACC` 隱藏。以下 1.1–1.2 保留為當初取得過程紀錄。

### 1.1 Wayback Machine 存檔確認

- 官方頁面：`http://android-dev.kyocera.co.jp/source/versionSelect_DIGNO_701KC.html`
  - 直接連線（Windows/WSL curl）目前回空回應或 502；官網下載頁不可達。
  - Wayback Machine 存檔（2025-11-04）可讀：
    `http://web.archive.org/web/20251104234940id_/http://android-dev.kyocera.co.jp/source/versionSelect_DIGNO_701KC.html`
- 存檔頁面列出 701KC 各 build 的下載項目（共 6 個 build）：
  - Build `105.0.3100`、`104.0.3017`、`103.0.3010`、**`102.0.2900`（本機 build）**、`101.0.2700`、`100.3.2640`
  - 每個 build 有：
    - `opensource_701KC_<build>.tar.gz`
    - `kernel_701KC_<build>.tar.gz`
    - `chromium_701KC_<build>.tar.gz`
  - 下載入口（表單 action）：`download.php?id=<filename>`（POST 同意條款後下載）。
- 嘗試直接從 Wayback 取得 `opensource_701KC_102.0.2900.tar.gz`：
  - Wayback snapshot 的 `download.php?id=...` 回應是 **50,008 bytes 的 HTML（軟體使用許諾契約頁）**，不是 tar.gz。
  - 表單 action 仍是 `download.php?id=opensource_701KC_102.0.2900.tar.gz`；Wayback 沒有捕獲實際 tar 二進位內容（或需 POST 同意，不在快照中）。
- 搜尋摘要提供檔案大小參考（Build 105.0.3100）：`opensource_701KC_105.0.3100.tar.gz` 246,340,643 bytes、`kernel_701KC_105.0.3100.tar.gz` 122,206,468 bytes。
- **結論**：官方 701KC opensource/kernel 套件確實存在（含 build 102.0.2900），但目前尚未成功下載二進位檔；列為 A0 待辦（可嘗試其他網路環境、POST 同意流程、鏡像或社群存檔）。取得後需分析是否包含 LK/aboot 或 boot 打包原始碼。

## 2. 701KC SBL1 Boot Mode／USB Download 觸發靜態分析

### 2.1 已知 SD 觸發檔（確認）

SBL1 函式 `0x8012d50`（B 線已反組譯，見 `stage3/b_analysis/sbl1_sahara_disasm.txt`）依序檢查 `/mmc1/` 下檔案：

| SD 檔案 | 比對內容 | 回傳值 |
|---|---|---:|
| `/mmc1/NOTPUSH` | `DEVKEYDL`（8 bytes） | 2 |
| `/mmc1/CHKCODE` | `DEVKEYDL`（8 bytes） | 1 |
| `/mmc1/CHKCDDEL` | `KEYDLDEL`（8 bytes） | 3 |
| 無匹配 | — | 0 |

- 第二階段已實測：SD 卡根目錄 `NOTPUSH`（內容 `DEVKEYDL\n`）→ Kyocera EDL USB `0482:0a7f`。
- SBL1 字串中**沒有** `/mmc1/FASTBOOT`、`/mmc1/NOTPSEDL`、`boot0`、`boot1`、`EXT_CSD`。這與 902KC 的 `FASTBOOT` SD 觸發不同；701KC 的 SBL1 目前只確認 `NOTPUSH`/`CHKCODE`/`CHKCDDEL`/`SDDLFLAG`/`delta.bin`/`sdupdate`。

### 2.2 新增發現：`boot_dload.c`／USB DLOAD 觸發字串

在 SBL1 code segment 反組譯（`stage4/sbl1_full_disasm.txt`）發現：

- 函式 `0x8012b90`（位於 `boot_dload.c` 範圍，字串 `0x8012b80 "boot_dload.c"`）讀取某個 4-sector 結構（透過 `0x80324d8`/`0x8032668`）並比對常數，對應字串：
  - `0x8012c54`：`MSOFKCWAKEUPFUSBCHECKCODE is MASOFF_USBDL`
  - `0x8012c80`：`FORCCHECKCODE is FORCE_USBDL`
  - `0x8012ca0`：`KEYUSBDLCHECKCODE is KEY_USBDL`
  - 回傳值 3／2／1（依序對應上述三種 CHECKCODE）。
- 呼叫端 `0x8026acc`：
  - 先呼叫 `0x8012b90`，若回傳 2 或 3 → `0x8012e8c`（SBL1 進入 Sahara/下載路徑，B 線標示 0x8012e9c 為 Sahara entry）。
  - 否則呼叫 `0x8012d50`（SD 檔觸發）；回傳 1 且 `0x8021f1c(1)` 非 0 時，印出 `0x8026b20 "DLOAD key is pushed"`，再呼叫 `0x8012e8c`。
  - 回傳 2 或 3 也呼叫 `0x8012e8c`。
  - 另有字串 `0x8026b34 "USB D+ line is grounded"`。
- 相關 SBL1 字串（`stage3/main_analysis/strings_sbl1.txt`）：
  - `MSOFKCWAKEUPFUSBCHECKCODE is MASOFF_USBDL`
  - `FORCCHECKCODE is FORCE_USBDL`
  - `KEYUSBDLCHECKCODE is KEY_USBDL`
  - `DLOAD key is pushed`
  - `USB D+ line is grounded`
  - `Enter boot Sahara`
  - `Sahara: Hello pkt sent`

### 2.3 初步解讀（尚未驗證）

- 701KC SBL1 內建 Qualcomm/ Kyocera 的 **DLOAD 觸發邏輯**：
  - `DLOAD key is pushed` 可能對應按鍵組合／SD `CHKCODE` 觸發；
  - `USB D+ line is grounded` 可能對應 USB D+ 對地短路（deep flash cable／硬體觸發）；
  - `MASOFF_USBDL`／`FORCE_USBDL`／`KEY_USBDL` 可能是不同 CHECKCODE/USB DL 模式。
- **未確認**：這些路徑進入的是 SBL1 Kyocera Sahara（`0482:0a7f`）還是 PBL Qualcomm EDL 9008（`05C6:9008`）；SBL1 `0x8012e8c` 看起來是 SBL1 自己的 Sahara entry（列印 `Enter boot Sahara`、`Sahara: Hello pkt sent`），因此**較可能是 SBL1 Sahara，而非 PBL 9008**。仍需靜態追蹤 `0x8012e8c` 呼叫鏈才能確認。
- **未執行**：未嘗試 `CHKCODE` 其他內容、未短路 USB D+、未按鍵觸發、未進 9008；這些屬裝置操作，且可能進入未知模式，須另行批准。
- 對路線 B 的意義：若未來能確認某個不寫 eMMC 的觸發可進入 **PBL 9008**，則 805SH 的 generic MSM8909 CVE patched programmer 路線可能可用；目前尚無證據。

### 2.4 SBL1 每次開機的 eMMC 寫入保護範圍（重要）

`bootwork` 內每次開機的 SBL1 日誌（`stage3/a_analysis/parts/bootwork.img`）重複出現：

```text
Start write protect set
WPG_SIZE is 0x4000 sectors.
LastWpgSec is 0x344000 .
START Get Write-Protect-Status.
Status is 01 .
eMMC is Write-Protected!!
END Get Write-Protect-Status.
End write protect set
```

- `WPG_SIZE = 0x4000` sectors = 16,384 sectors = 8 MiB（eMMC write-protect group 大小）。
- `LastWpgSec = 0x344000` sectors = 3,424,256；依 WPG_SIZE 對齊，最後一個受保護 group 覆蓋 `0x344000`–`0x347FFF`。
- `0x348000` sectors = 3,440,640 = **p16 `devinfo` 的起始 LBA**（p15 `system` 結束於 3,440,639）。
- **高度可能**：SBL1 每次開機設定 eMMC WP 的範圍是 **LBA 0 – 0x347FFF（即 LBA 0 – 3,440,639）**，剛好在 `devinfo`（p16）之前結束。此範圍涵蓋：
  - p1 `modem` … p15 `system`（含 GPT、sbl1/sbl1bak、tz、rpm、aboot、boot、recovery、fota、splash、system）；
  - **不包含** p16 `devinfo`、p17 `cache`、p18 `userdata`、……、p29 `logwork`、p30 `bootwork` 等後段分區。
- 推論（尚未實測）：
  - A1 的 `logwork`（p29）在 WP 範圍外，BA 寫入**理論上不需要 AB clear WP**；
  - A2 的 `devinfo`（p16）剛好在 WP 範圍外，EDL 模式下 ABOOT 未執行（ABOOT 的 `write protect dev info` 未套用），因此 BA 寫入**可能也不需要 AB clear WP**；
  - A3 的 `boot`（p10，LBA 151552–184319）在 WP 範圍內，**需要 AB clear WP**（範圍 16 MiB ≤ 32-bit）。
- 以上仍需 A1/A2/A3 實測；在 A1 不會使用 `--clear-wp`，若 BA 被拒即停止並重新評估，不擅自清除 WP。
- 注意：ABOOT 在正常開機時另有 `devinfo` write-protect 邏輯（`Failed to write protect dev info`），但 EDL 模式由 SBL1 直接進 Sahara，不載入 ABOOT；此點與「devinfo 可能未被 WP」一致，但仍屬高度可能。

## 3. Kyopwna E4610 與 701KC 差異摘要（詳細見 CVE 研究文檔）

| 項目 | E4610（Kyopwna repo） | 701KC | 結論 |
|---|---|---|---|
| VID:PID（SBL1 Sahara） | `0482:0AA4` | `0482:0A7F` | 需修改工具 VID/PID |
| SBL1 版本 | `BOOT.BF.3.1.2.C2-00035` | `BOOT.BF.3.1.2.C2-00016` | 不同映像，不可直接刷 |
| SBL1 OEM version | `0087d8b71d61` | `96578d527068` | 不同簽署/版本 |
| sbl1_patched 差異 | 與 stock 差 1 byte（0x2e0ae: `0x74→0x54`） | 無對應 701KC patch | 需移植分析 |
| aboot_patched | 448,444→447,468 bytes，E4610 專用 | 701KC aboot 2,097,152 bytes ELF | 不可直接刷 |
| exploit shellcode | 內含 E4610 SBL1 auth patch 位址 | 需依 701KC SBL1 改寫，或改走 805SH generic programmer 路線 | 需移植 |
| devinfo `is_unlocked` | E4610/805SH `+0x10`（805SH 實證） | 701KC ABOOT 反組譯 `+0x10` | 高度一致 |
| 9008 入口 | Kyopwna 先刷 patched sbl1/aboot 強制 9008；805SH 可用 `adb reboot edl` | 目前僅確認 SBL1 EDL `0482:0a7f` | 路線 B 前置未解 |

## 4. A0 嚴格 EDL 寫入工具（`stage4/tools/edl_strict.py`）

已建立並通過離線檢查（`py_compile`、`profile`、`write-partition`/`test-logwork` dry-run）；**未執行 `--execute`、未連接 EDL、未寫入裝置**。

設計重點：

- 預設 dry-run；任何裝置操作需 `--execute`；寫入另需 `--confirm-partition NAME` 與 `--partition NAME` 完全一致。
- 白名單僅包含 `logwork`、`devinfo`、`boot`；禁止 `--full`、禁止 GPT/SBL1/ABOOT/config 寫入。
- 連線後以 0xA3 讀 GPT，驗證：磁碟總 sectors = 15,269,888、41 個分區、primary entry array SHA-256 = `236699ff55ad6ee0ceb7a24cc8c93d5fc8609e74ec28e7153c51f5be83d2c7f6`，且白名單分區 LBA/sectors 與已知 701KC profile 一致；不符即中止。
- 映像大小必須精確等於分區大小（logwork 20 MiB、devinfo 8 MiB、boot 16 MiB）；不做自動 pad/截斷。
- 寫入前先讀出目前分區並印 SHA-256；可用 `--expect-current-sha256` 要求相符。
- WP 清除採 opt-in `--clear-wp`：只對指定 lba/byte_count（701KC AB 格式）送出，並嚴格檢查 `0xAC,16,lba,byte_count` echo；A1 不使用。
- 寫入採 0xBA 每 1 MiB（2048 sectors）一個 request；嚴格檢查初始 `0x04,16,status=0` ready 與完成 `0xBB,16,lba,sectors` echo；不用 A5 erase。
- 寫入完成後以 0xA3 全分區讀回並比對 SHA-256；失敗立即報錯，不自動重試。
- `test-logwork`：先驗原 logwork SHA-256 = 全 0 的 `cd52d81e…`，寫入確定性 pattern，讀回比對，再寫回原全 0，再讀回比對；僅此命令用於 A1。
- 0xA3 read 回應格式（已由 701KC SBL1 反組譯確認）：`0xA4, len=byte_count+16, lba, byte_count` + data；單次上限 `0x3E00` bytes（31 sectors）。
- AB handler 使用 **byte_count**（非 sectors）；BA 使用 **sectors**；兩者已分別依 701KC SBL1 反組譯確認。

## 5. A0 下一步（尚未執行）

1. 嘗試取得 Kyocera 701KC 官方 opensource/kernel tar：Wayback 存檔頁有 build 100.3.2640–105.0.3100 清單與 license 頁，但 `download.php` GET/POST 未取得 tar 二進位；可再嘗試其他網路、cookie/session POST 或鏡像。取得後分析是否含 LK/aboot/boot 打包源碼。
2. SBL1 `0x8012e8c` 已分析：它設置一個 flag（`orr r1,#0x10; str`），並非直接跳 9008；`DLOAD key is pushed`/`USB D+ line is grounded` 等路徑也走此 flag，較可能進入 SBL1 Sahara（`0482:0a7f`）而非 PBL 9008。路線 B 仍缺 9008 入口確認。
3. 以 mock USB transport 測試 `edl_strict.py` 的 A3/BA/AB 封包與回應檢查（不連接裝置），確保 A1 前程式邏輯無誤。
4. 離線製作 701KC Magisk-patched boot candidate（保留 kernel/ramdisk/QCDT/簽章結構；先格式檢查，不寫入）。
5. 完成 A0 檢查點後，更新路線圖；在 A1（第一次 logwork 寫入測試）前請求明確批准。
