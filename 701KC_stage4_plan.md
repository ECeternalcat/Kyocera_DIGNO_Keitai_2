# 701KC 第四階段推進計畫：解鎖、Root 與恢復能力

- 對象：Kyocera DIGNO Keitai 2 **NP701KC**（MSM8909／PM8916，Android 5.1.1，build `102.0.2900`）
- 日期：2026-12-25（TST）
- 性質：**規劃與公開資料查證**；本文件不執行任何裝置操作。
- 目前狀態：完整 User Area 備份已取得並驗證；裝置運行正常 Android；SBL1/ABOOT/GPT 未修改；EDL `NOTPUSH` 入口已確認可用。

## 0. 對既有結論的修正

1. **902KC 解鎖的驗證範圍**：使用者指出 garahowiki 收錄並驗證 j4ln 的 902KC 方法，且 garahowiki 認為 **Keitai 3 系列（902KC/903KC/904KC）** 都可使用。此點接受並更正先前只寫「僅 902KC」的過窄表述。
   - 來源：<https://garahowiki.com/phones:kyocera_digno:kyocera_digno_keitai_3:rooting_the_kyocera_digno_keitai_3>（頁面註明幾乎完全基於 j4ln 文章，work in progress）、<https://j4ln.com/blog/unlocking-and-rooting-the-kyocera-digno-keitai-3-902kc/>。
   - 但 **garahowiki 的 DIGNO Keitai 2 頁面目前沒有 rooting/解鎖指南**（Notes／Guides 空白）：<https://www.garahowiki.com/phones:kyocera_digno:kyocera_digno_keitai_2>。所以 Keitai 3 方法仍不能直接套用到 701KC。
2. **B5 SecureBoot 不可靠**：SBL1 B5 handler 高度可能恆回 0；第二階段「SecureBoot OFF」僅是「B5 回應 0」。
3. **現有 EDL 工具不能安全還原**：原 `flash --full` 會因 AB 32-bit byte_count 溢位而失敗；即使修補也缺 readback、嚴格回應檢查、大小檢查與 rollback。

## 1. 目前沒有的東西（事實）

- 701KC 沒有公開的 bootloader 解鎖、Root、TWRP、Magisk 或完整原廠映像操作紀錄。
- garahowiki Keitai 2 頁面沒有 root 指南。
- 901KC（DIGNO BX）也沒有可稽核的公開解鎖／Root 方法；所謂「901KC OEM unlocking 教學」查無原始出處。
- 701KC 的 `devinfo.is_unlocked=0`；`config`（/frp）全 0；ABOOT 有完整 boot_verifier／unlock 邏輯；SBL1/ABOOT 帶測試憑證鏈，但實際 fuse 狀態未確認。

## 2. 新發現的三條可行技術路線

### 路線 A（推薦優先）：Kyocera EDL 直接修改 `devinfo` + Magisk-patched boot

**核心構想**：701KC 的 SBL1 Sahara EDL（`NOTPUSH` → `0482:0a7f`）已確認能讀寫 User Area；而 701KC 的 ABOOT 反組譯確認：

- `devinfo + 0x10` = `is_unlocked`；
- `is_unlocked != 0` 時走 `Device is unlocked! Skipping verification...`，跳過 boot 映像驗證；
- Sharp AQUOS Keitai 3 805SH（同為 MSM8909）已用 CVE-2026-25262 取得 eMMC 寫入後，**僅把 `devinfo` 的 `is_unlocked` 設為 1 + 刷入 Magisk-patched boot**，即成功 Root，無需修改 SBL1/ABOOT，也未觸發永久 fuse（只顯示 Orange state）。
  - 來源：<https://blog.shuumaku.net/posts/cve-2026-25262-sharp-805sh/>（2026-11-07）
  - 805SH 的 `devinfo` 解鎖後 dump 為 `ANDROID-BOOT!... 01 00 00 00 ...`，`is_unlocked` 在 `+0x10`；與 701KC ABOOT 反組譯的 `+0x10` 一致。

**為什麼對 701KC 可能比 CVE 路線更簡單**：

- 805SH 需要先用 PBL CVE 取得任意 eMMC 寫入，因為它當時沒有可用的 Kyocera SBL EDL 寫入路徑。
- 701KC 已經有 **Kyocera EDL**（SBL1 vendor commands `B9` 讀、`BA` 寫、`AB` clear WP），且 SBL1/ABOOT 不會被更動；即使修改 `devinfo` 或 `boot` 後無法開機，**SBL1 仍完整，仍可用同一張 `NOTPUSH` SD 卡進入 EDL 還原**。這是相對安全的實驗結構。
- **但尚未驗證**：
  1. 現有 EDL 寫入協定是否可在清除 WP 後可靠寫入 `devinfo`（p16）與 `boot`（p10）；
  2. `devinfo.is_unlocked=1` 是否足以讓 ABOOT 跳過驗證（ABOOT 程式碼高度支持，但 701KC 未實測）；
  3. Magisk-patched boot 能否保留 701KC 的 appended QCDT 與 boot 結構並正常開機（需離線驗證）；
  4. TZ/QFPROM 是否有其他 tamper 檢查（805SH 經驗顯示僅改 devinfo 可行，但 701KC 未實測）。

**路線 A 分階段（每一階段都有停止點，需你逐步批准）**：

1. **A0（不寫入，先做）**
   - 下載／分析 Kyocera 701KC 官方開源碼（見第 3 節），尋找 LK/aboot、kernel、ramdisk 打包與 Magisk 修補資訊。
   - 以 701KC 完整映像離線製作 Magisk-patched boot candidate（保留 kernel、ramdisk、QCDT、簽章區塊結構；先只驗證格式，不寫入）。
   - 建立獨立、嚴格檢查回應的 EDL 寫入腳本（不直接使用原始 `tool.py flash`）：
     - BA 檢查 `0xBB` echo lba/sectors；AB 檢查 `0xAC`；A5 檢查 `0xA6`；逾時／非 16 bytes 立即失敗；
     - 修正 AB 32-bit 溢位；所有 lba/sectors 邊界檢查；
     - 每次寫入後讀回（B9）並在主機比對 SHA-256；
     - 只允許指定分區、禁止 `--full`、禁止碰 GPT/SBL1/ABOOT；先做 dry-run 與唯讀測試。
2. **A1（第一次寫入測試，需明確批准）**
   - 目標：未使用的 `logwork`（p29，20 MiB，目前全 0）。
   - 寫入已知 pattern → 讀回驗證 SHA-256 → 再寫回原全 0 → 讀回驗證 SHA-256。
   - 若失敗或回應異常：立即停止，不再碰其他分區；此時只影響 logwork，SBL1/ABOOT 完整、EDL 仍可用。
3. **A2（修改 `devinfo`，需再次批准）**
   - 從備份取出原 `devinfo`（p16），只改 offset `+0x10` 為 `01 00 00 00`，其餘 bytes（含 `+0x14` tamper=0、`+0x1c`=1）不變。
   - 以 A0 的嚴格 EDL 寫入腳本寫入 `devinfo`（先 AB clear WP 該分區，範圍 512 KiB，符合 32-bit）；讀回 SHA-256 確認與修改後映像一致。
   - 重開機回 Android；確認：
     - 仍可正常開機進 Android；
     - 再次以 EDL 讀回 `devinfo`，`is_unlocked=1` 仍保持（未被 ABOOT/系統還原）；
     - `sys.boot_completed=1`、build/partition 不變。
   - 若無法開機：取出 SD 卡前先用 `NOTPUSH` 進 EDL，以備份原 `devinfo` 還原；SBL1/ABOOT 未動，EDL 入口仍在。
4. **A3（刷入 Magisk-patched boot，需再次批准）**
   - 寫入 `boot`（p10，16 MiB）→ 讀回 SHA-256 → 重開機。
   - 若成功：Magisk app 顯示已安裝、可取得 root；bootloader 可能顯示 Orange state（與 805SH 類似）。
   - 若失敗（bootloop）：進 EDL 還原原 `boot`（以及必要時原 `devinfo`）。
5. **A4（後續，另行批准）**
   - 可選：自訂 recovery/TWRP（依 stock recovery ramdisk 與 kernel 移植）或只使用 Magisk root。
   - root 後讀取 `/sys/kernel/debug/mmc0/mmc0:0001/ext_csd`（root 可讀？需驗證）或自寫 ioctl 工具，確認 boot0/boot1 大小與 enable，並研究 boot0/boot1 備份（仍不保證能寫回）。
   - 建立更完整的恢復能力：分區級備份、驗證 manifest、可能需要硬體救援（見路線 D）。

**路線 A 的主要風險**：

- `devinfo` 可能被 eMMC 寫入保護阻擋；AB clear WP 是否成功未實測。若 AB 失敗或讀回不一致，立即停止。
- 701KC 的 ABOOT 可能有 TZ/QFPROM 額外檢查（不同於 805SH）；若設 `is_unlocked=1` 後不開機或觸發 tamper，需用 EDL 還原 `devinfo`。
- Magisk 修補 boot 可能破壞 701KC 的 QCDT/簽章結構；必須離線驗證 boot header、kernel/ramdisk/QCDT 完整性，且保留原 boot 備份。
- 任何寫入都有極小機率因設備斷電/USB 異常造成問題；但只碰 `logwork`/`devinfo`/`boot`，不碰 SBL1/ABOOT/GPT，EDL 救援路徑理論上保留。

### 路線 B（備援／研究）：CVE-2026-25262 + Kyopwna 移植

- **CVE-2026-25262**：Qualcomm PBL（Boot ROM）Sahara ELF 處理的 write-what-where／驗證繞過；影響清單包含 **MSM8909**（NVD、Kaspersky、Black Hat Asia 2026）。
  - 來源：<https://nvd.nist.gov/vuln/detail/cve-2026-25262>、<https://www.kaspersky.com/blog/qualcomm-cve-2026-25262/55811/>、<https://github.com/5E7EN/Kyopwna>。
- **Kyopwna（5E7EN）**：目前公開 PoC 針對 Kyocera E4610（MSM8909）；README 明言「其他 MSM8909 裝置可用，但 payload 需修改」。
  - 流程：SD `NOTPUSH` → SBL1 Sahara（E4610 PID `0482:0AA4`；701KC 為 `0482:0A7F`）→ 以 SBL flasher 刷入 patched `aboot`/`sbl1`（強制進入 EDL 9008）→ 用 CVE exploit 繞過 PBL auth、載入 `KyopwnaLoader.mbn`（EL3 peek/poke）→ fastboot `oem unlock` → 還原 stock sbl1/aboot → 刷 Magisk boot。
  - 目前 repo 的 `sbl1_stock.mbn` 為 E4610 版本：`BOOT.BF.3.1.2.C2-00035`、OEM `0087d8b71d61`；701KC 是 `BOOT.BF.3.1.2.C2-00016`、OEM `96578d527068`。**不能直接刷入**；需移植 patched SBL1/aboot 或使用 Sharp 805SH 的通用 MSM8909 方法。
- **Sharp 805SH 方法（2026-11-07）**：已驗證 MSM8909 PBL（validator `0x00104d1c`，Sahara 分派 caller）可用 CVE 寫入 IMEM、毒化 PBL auth function table、載入 generic MSM8909 Firehose programmer（含 peek/poke）取得 eMMC 讀寫；然後只改 `devinfo.is_unlocked=1` + Magisk boot 即 root。文中列出 MSM8909 PBL init table 位址與 IMEM layout；並提到 `mxpro1996/re-Colletion` 有通用研究。
  - 若路線 A 的 EDL 寫入被 WP 阻擋，路線 B 可用 CVE 繞過並取得更完整寫入能力；但需要先進入 **PBL 9008** 模式（805SH 如何進 9008 見原文；701KC 目前只確認 SBL1 EDL，尚未確認 9008 入口）。
  - 若採用 Kyopwna 路線，可參考其 `flasher.py`（E4610 PID/命令 0xA3/0xBA）與 `exploit.py`（PBL shellcode 內含 E4610 SBL1 auth patch 位址，需改成 701KC 位址）。

### 路線 C：Android 5.1.1 / Linux 3.10.49 本地提權（研究用）

- 701KC 是 Android 5.1.1、kernel 3.10.49（2018 建置）、SELinux Enforcing；歷史上 DirtyCOW（CVE-2016-5195）等可提權，但 2018 build 可能已修補；且有 Kyocera LSM/自訂安全模組（日系機常見 `unlock_security_module` 類手法）。
- 若能取得 root，可唯讀取得 EXT_CSD、測試 boot0/boot1 存取、讀取更多系統資訊；但 root 不等於 bootloader unlock，仍須處理 boot 驗證（除非 root 能直接寫 devinfo/boot，但難度不一定低）。
- 建議只作為輔助研究，不優先；任何 exploit 測試需另行批准。

### 路線 D：硬體救援與離線 eMMC（必要時）

- 確認 701KC 的 9008/Firehose 入口、測試點、ISP pinout 或 eMMC 離線讀取方式；這是路線 B 與任何 SBL1/ABOOT 寫入的前置。
- 目前 701KC 僅確認 Kyocera SBL1 EDL（`0482:0a7f`），未確認 PBL 9008 入口或硬體 pinout。
- 901KC 有第三方 ISP pinout 資料，但不同 SoC/主機板，不能套用 701KC。

## 3. 官方 701KC 開源碼（高價值、零風險的下一步）

搜尋結果顯示 Kyocera 官方開源碼下載頁存在 701KC 多個 build 的檔案（搜尋摘要，頁面目前從本機網路無法直接連線）：

- 頁面：`http://android-dev.kyocera.co.jp/source/versionSelect_DIGNO_701KC.html`
- 範例檔案（Build `105.0.3100`，2021-10-29）：
  - `opensource_701KC_105.0.3100.tar.gz`（246,340,643 bytes）
  - `kernel_701KC_105.0.3100.tar.gz`（122,206,468 bytes）
  - 另有 chromium 等
- 下載入口：`http://android-dev.kyocera.co.jp/source/download.php?id=opensource_701KC_105.0.3100.tar.gz`
- 目前 build `102.0.2900` 也應有對應檔案（頁面列表含 100.3.2640/101.0.2700/102.0.2900/103.0.3010/104.0.3017/105.0.3100）。
- **價值**：若 opensource 包內含 bootloader/LK/aboot 或 kernel/ramdisk 打包原始碼，可用於：
  - 確認 `devinfo`、ABOOT 驗證路徑、`is_allow_unlock`；
  - 編譯/修補 LK、產生 boot image、Magisk 修補與自訂 recovery；
  - 比對 701KC 與 E4610/805SH 的 SBL1/aboot 差異，評估 Kyopwna 移植。
- **下一步只需下載與解壓分析，不需動裝置**（可能受網路連線限制；若官網不可達，可搜尋鏡像/archive）。

## 4. 建議的推進順序（我建議這樣做）

| 順序 | 工作 | 是否動裝置 | 目的 |
|---:|---|---|---|
| 1 | 下載並分析 Kyocera 701KC 官方開源碼（opensource/kernel 105 或 102） | 否 | 找 LK/aboot/kernel/打包原始碼，確認 devinfo、boot 驗證與 Magisk 修補方式 |
| 2 | 靜態分析 Kyopwna 與 Sharp 805SH CVE 流程，比對 701KC PBL/SBL1/aboot；評估 9008 入口 | 否 | 建立路線 B 備援；確認 701KC PBL 是否可能受 CVE 影響 |
| 3 | 在 `stage4/` 建立嚴格 EDL 寫入/讀回驗證工具（不執行寫入） | 否 | 修正現有工具缺陷，確保任何寫入都有 ACK+readback SHA-256 |
| 4 | 離線製作 Magisk-patched `boot` candidate（保留 QCDT/signature 結構） | 否 | 為路線 A 準備；用 magiskboot/手動 patch 皆可，先驗證格式 |
| 5 | **A1：在 `logwork` 做第一次寫入/讀回/還原測試** | **是（需明確批准）** | 驗證 EDL BA/AB/讀回可靠度；只影響全 0 的 logwork，SBL1/ABOOT 不動 |
| 6 | **A2：寫入修改後的 `devinfo`（is_unlocked=1）並驗證** | **是（需明確批准）** | 測試 ABOOT 是否跳過驗證；若失敗可立即用 EDL 還原原 devinfo |
| 7 | **A3：寫入 Magisk-patched `boot` 並測試 root** | **是（需明確批准）** | 取得 root；失敗可還原 stock boot |
| 8 | 若 A 路線被 WP 或驗證阻擋：轉路線 B（CVE/Kyopwna 移植）或路線 C（本地提權研究） | 是（另案批准） | 備援 |
| 9 | root 後：讀 EXT_CSD、測試 boot0/boot1 存取、建立分區級還原工具、研究自訂 recovery/debloat | 是（另案批准） | 完成「其他」目標與提升恢復能力 |

## 5. 為什麼我認為路線 A 值得先試

1. **已確認的相同構造**：701KC ABOOT 的 `is_unlocked` 在 `devinfo+0x10`，且 `is_unlocked != 0` 直接跳過 boot verification；這與 Sharp 805SH 的 ABOOT 邏輯一致。805SH 已用「只改 devinfo + Magisk boot」成功 Root。
2. **不需要先碰 SBL1/ABOOT**：701KC 已有 Kyocera EDL 寫入路徑；只改 `devinfo`/`boot`，SBL1/ABOOT 保持原樣，因此 **EDL 救援入口一直存在**。
3. **失敗可還原**：原 `devinfo`（512 KiB? 8 MiB partition, first 4KiB content）與 `boot`（16 MiB）都在完整備份內；即使 Android 無法開機，插入 `NOTPUSH` SD 卡仍可進 EDL 還原。
4. **風險可控**：先用 `logwork` 驗證寫入工具；再改 `devinfo`；再刷 boot。每一步都先讀回 SHA-256，且不碰 GPT/SBL1/ABOOT/config。
5. **與 CVE 路線互補**：若 EDL 寫入被 eMMC WP 或 SBL1 vendor command 限制，CVE-2026-25262/Kyopwna/805SH 方法提供已驗證於 MSM8909 的繞過能力；但實作較複雜（需進入 9008、移植 payload）。

## 6. 目前建議的「第一步」

**先做零風險的靜態準備（第 1–4 項）**：
- 下載 Kyocera 701KC 官方開源碼並分析 LK/aboot/boot 打包；
- 完成嚴格 EDL 寫入/讀回工具設計與程式碼審核；
- 離線製作 Magisk-patched boot candidate；
- 整理 Kyopwna/805SH 的 701KC 移植評估。

**在第一次寫入測試（A1）之前，需要你明確批准**，並確認：
- 能接受在 `logwork` 做可逆寫入測試；
- 能接受後續修改 `devinfo` 與 `boot`（僅這兩個分區，不碰 SBL1/ABOOT/GPT）；
- 若你希望先研究 CVE/Kyopwna 路線而非 EDL direct route，也可調整順序。

---

## 7. 主要新增來源

| 來源 | URL | 適用／重點 | 證據等級 |
|---|---|---|---|
| Garaho Wiki — Rooting the DIGNO 3 | https://garahowiki.com/phones:kyocera_digno:kyocera_digno_keitai_3:rooting_the_kyocera_digno_keitai_3 | Keitai 3（902/903/904KC）；基於 j4ln；使用者指出已收錄驗證 | 官方 wiki 收錄／使用者確認；Keitai 2 不適用 |
| Garaho Wiki — DIGNO Keitai 2 | https://www.garahowiki.com/phones:kyocera_digno:kyocera_digno_keitai_2 | 701KC/702KC 規格；**無 root/解鎖指南** | 已確認（頁面無指南） |
| j4ln — Unlocking and Rooting 902KC | https://j4ln.com/blog/unlocking-and-rooting-the-kyocera-digno-keitai-3-902kc/ | 902KC/903KC/904KC；SD FASTBOOT + fastboot oem unlock-go + TWRP + Magisk | 902KC/Keitai 3 有操作證據；對 701KC 未確認 |
| 5E7EN/Kyopwna | https://github.com/5E7EN/Kyopwna | Kyocera E4610 等 MSM8909；SD NOTPUSH→SBL1 Sahara；patched sbl1/aboot + CVE exploit + Magisk | E4610 已確認（作者 PoC）；701KC 需移植（未確認） |
| Sharp 805SH CVE-2026-25262 root | https://blog.shuumaku.net/posts/cve-2026-25262-sharp-805sh/ | MSM8909 PBL CVE；IMEM layout；devinfo is_unlocked=1 + Magisk boot 成功 root | 805SH 實作紀錄；701KC 高度可能相似但未確認 |
| CVE-2026-25262 | https://nvd.nist.gov/vuln/detail/cve-2026-25262 ；https://www.kaspersky.com/blog/qualcomm-cve-2026-25262/55811/ | Qualcomm PBL Sahara memory corruption；影響 MSM8909 等 | 已確認（漏洞公告） |
| sonic011gamer/kedl | https://github.com/sonic011gamer/kedl | Kyocera hidden EDL 工具；KYF31 同 VID/PID `0482:0a7f`；支援 info/dump/flash/AB/A5/A7 | 工具存在；701KC 未測試 |
| Kyocera 701KC 開源碼 | http://android-dev.kyocera.co.jp/source/versionSelect_DIGNO_701KC.html | 701KC build 100.3.2640–105.0.3100 的 opensource/kernel 套件 | 搜尋摘要；頁面目前無法直接連線，待下載確認內容 |

## 8. 路線圖執行狀態（2026-12-25）

| 階段 | 內容 | 狀態 | 備註 |
|---|---|---|---|
| 4.0 | 設計路線圖文檔 | **已完成** | 本文件 `701KC_stage4_plan.md` |
| 4.0b | 完整確認 CVE/Kyopwna 對 701KC 的幫助與限制 | **已完成** | `701KC_stage4_cve_kyopwna_research.md` |
| A0 | 靜態準備：Kyocera 701KC 開源碼分析、嚴格 EDL writer、mock 測試、Magisk-patched boot candidate、9008 入口靜態調查 | **已完成** | 見 `701KC_stage4_source_analysis.md`、`701KC_stage4_a0_static_findings.md`、`stage4/magisk/README.md` |
| A1 | 在 `logwork` 做第一次可逆寫入/讀回測試 | **已完成（2026-12-26，PASS）** | 見 `701KC_stage4_a1_result.md`、`stage4/logs/a1_probe.log`；未用 `--clear-wp`，已還原原始全 0 |
| A2 | 修改 `devinfo`（`+0x10=1`）並驗證 | **已完成（2026-12-26，寫入+讀回 PASS）** | 見 `701KC_stage4_a2_result.md`、`stage4/logs/a2_run2.log`；未用 `--clear-wp`；待重開 Android 驗證 |
| A3 | 刷 Magisk-patched `boot` 並測試 root | **未開始（需明確批准）** | 失敗可用 EDL 還原 stock boot |
| B | CVE-2026-25262 / Kyopwna 移植備援 | **未開始（備援）** | 需先確認 701KC 的 PBL 9008 入口；不直接使用 E4610 images |
| C/D | Android 本地提權研究／硬體救援 | **未開始（輔助）** | 另行批准 |

### 8.1 CVE/Kyopwna 研究後的路線決定

- **維持路線 A 為第一優先**：CVE/805SH 研究提供了「MSM8909 只改 `devinfo+0x10=1` + Magisk boot 即可 root」的獨立實證，支持 701KC 的路線 A；且 701KC 的 Kyocera EDL 已可用，不需要先移植 CVE payload。
- **路線 B 作為備援**：若 A1/A2 被 WP 或驗證阻擋，且能取得 701KC 的 9008 入口，可採用 805SH 的 generic MSM8909 CVE patched programmer（而非直接移植 E4610 的 patched SBL1/aboot）。
- **禁止事項不變**：在 A0 完成並取得 A1 明確批准前，不對裝置執行任何寫入；不刷 E4610 的 sbl1/aboot/boot；不執行原始 `tool.py flash`/`erase`；不碰 GPT/SBL1/ABOOT。

### 8.2 A0 待辦清單（已完成）

1. 嘗試取得 Kyocera 701KC 官方 `opensource_701KC_*`/`kernel_701KC_*` 套件（官網目前回 502/空回應；可找鏡像或舊版 102.0.2900 連結）；若取得，確認是否含 LK/aboot/打包原始碼。
2. 靜態分析 701KC SBL1 的 `CHKCODE`/`FORCE_USBDL`/`KEY_USBDL`/`MASOFF_USBDL`/`SDDLFLAG` 路徑，評估是否有不寫 eMMC 的 9008 入口。
3. 比對 701KC 與 805SH/E4610 的 MSM8909 PBL／SBL1 差異；評估 generic MSM8909 CVE programmer 可用性（僅分析）。
4. 建立 strict EDL writer（預設 dry-run；只允許白名單分區；嚴格檢查 AB 0xAC / BA 0xBB echo / A5 0xA6；寫後 B9 readback SHA-256；修正 AB 32-bit 溢位與分區大小檢查）。
5. 離線製作 Magisk-patched 701KC `boot` candidate（保留 kernel/ramdisk/QCDT/簽章結構；先檢查格式與大小，不寫入）。
6. 將上述結果寫入 `stage4/` 文檔與 SHA-256 紀錄，完成 A0 檢查點後再請求 A1 批准。

### 8.3 A0 目前進度（2026-12-25）

已完成（見 `701KC_stage4_a0_static_findings.md`）：

1. **Sources/ 已取得並完成分析**（見 `701KC_stage4_source_analysis.md`）：102.0.2900 與 105.0.3100 的 opensource/kernel/chromium tar 已取得；`opensource` **不含 LK/aboot/SBL1/TZ/RPM 原始碼**（只有 external 與 WLAN driver）；kernel 為完整 3.10 原始碼；102 的 `HowToBuild` 分區大小與本機 GPT 完全吻合；105 tar 內部標示 702KC（同平台兄弟機）。
2. 靜態分析 SBL1 觸發路徑：`NOTPUSH`/`CHKCODE`/`CHKCDDEL` 分別回傳 2/1/3；新增發現 `boot_dload.c` 的 `DLOAD key is pushed`、`USB D+ line is grounded`、`MASOFF_USBDL`/`FORCE_USBDL`/`KEY_USBDL` 字串，可能與 DLOAD 觸發有關；但目前 0x8012e8c 較像 SBL1 Sahara 入口，是否可進 PBL 9008 未確認（未觸發）。
3. 完成 Kyopwna/E4610 與 701KC 的映像/版本/位址差異比對（詳見 CVE 研究文檔）。
4. 分析 SBL1 WP：`bootwork` 日誌顯示 `WPG_SIZE=0x4000` sectors、`LastWpgSec=0x344000`；推得 SBL1 每次開機保護 LBA 0–0x347FFF（p1–p15，含 GPT/SBL1/ABOOT/boot/recovery/system），`devinfo`（p16）與 `logwork`（p29）在 WP 範圍外，`boot`（p10）在 WP 範圍內（高度可能，待 A1/A2/A3 實測）。
5. 已實作 `stage4/tools/edl_strict.py`（strict writer）：預設 dry-run、白名單 `logwork`/`devinfo`/`boot`、精確分區大小、GPT profile 驗證、A3 readback SHA-256、BA/AB 嚴格 echo、無 A5 erase；已通過 `py_compile` 與 dry-run 檢查（未連接裝置）。
6. SBL1 `0x8012e8c` 靜態追蹤：設定一個 flag，非直接跳 9008；DLOAD 字串路徑也走此 flag，較可能進 SBL1 Sahara；PBL 9008 入口仍未確認。

7. **kernel 原始碼新發現（已確認）**：`drivers/mmc/host/sdhci-msm.c` 固定設定 `MMC_CAP2_BOOTPART_NOACC`，`include/linux/mmc/host.h` 的 `mmc_boot_partition_access()` 因此永遠回 false；`drivers/mmc/core/mmc.c` 只有在 access 為真時才建立 `boot0`/`boot1` block device → **boot0/boot1 不是不存在，而是被 kernel driver 主動隱藏**；未來需自訂 kernel（移除 NOACC）或 kernel module/其他方式才能讀取。

8. **A0 已完成項目（2026-12-25）**：
   - `Sources/` 官方源碼分析（`701KC_stage4_source_analysis.md`）：opensource 無 LK/aboot；kernel 完整；`MMC_CAP2_BOOTPART_NOACC` 解釋 boot0/1 隱藏。
   - `edl_strict.py` 完成並通過 mock USB 測試（`stage4/tools/mock_test_output.txt`）：握手、GPT profile、A3 讀取、AB 清 WP、BA 寫入、readback SHA-256、完整 test-logwork 流程、錯誤 echo/hash 拒絕全部 PASS；**未連接實機**。
   - Magisk 候選：Magisk v30.7 官方最低 Android 6.0，**不適用**（已標記 `DO_NOT_USE`）；改用最後支援 Lollipop 的 **Magisk v25.2** 製作 `stage4/magisk/candidate/701KC_boot_magisk25_2_candidate.img`（SHA-256 `0f964ca7…`）；驗證 kernel 解壓後與 stock 相同、QCDT extra 相同、ramdisk 含 v25.2 magiskinit/magisk32；**未實機測試**。
   - 選配的 kernel 編譯尚未執行；不阻擋 A1，可作為 A3 之後的研究項（未來自訂 kernel 移除 `BOOTPART_NOACC`）。

### 8.4 A1 結果（2026-12-26，已完成）

- [x] 使用者明確批准 A1（`logwork` 可逆寫入測試）。
- [x] microSD `NOTPUSH` 觸發 EDL `0482:0a7f`，Sahara serial `7e6ca40c`。
- [x] 唯讀 GPT/profile 驗證：41 分區、15,269,888 sectors。
- [x] `logwork` pattern 寫入（SHA-256 `51f7c8da…`）→ 全區讀回一致。
- [x] 還原原始全 0 → 最終讀回 `cd52d81e…50c973cc`。
- [x] 未使用 `--clear-wp`；其他分區未動。
- 實測協定修正：BA ready 後需延遲 0.2 秒；512-byte OUT pieces；`0xBB` 不 echo lba/sectors（固定 `07 00 00 00 00 00 00 00`）。詳見 `701KC_stage4_a1_result.md`。
- 下一步：取出 microSD 後重開回 Android 並唯讀確認；A2 需另行明確批准。
- [ ] 完成後退出 EDL 回 Android，並唯讀確認分區/ build 不變。

### 8.6 R（stock boot 還原驗證）結果（2026-12-26）

- 第三方審查裁決先執行 R；已實機完成：對齊 AB clear-WP（lba=147456, 24 MiB）→ stock boot BA 寫入 16 MiB（256 × 64 KiB，ready 延遲 1.0 秒）→ 全區讀回 `dfae7113…812af3` → 重開 Android 成功。
- 證明 WP 範圍內 boot 寫入與原廠 boot 還原路徑可行；詳見 `701KC_stage4_r_result.md`、`stage4/logs/r_finish.log`。
- A3 仍未執行，需另行明確批准；A3 將使用相同對齊 AB range 與 1.0 秒 ready 延遲。
