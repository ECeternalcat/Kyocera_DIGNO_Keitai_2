# 比較型號：已知方法與不可套用到 701KC 的原因

- 調查日期：2026-12-25
- 本檔整理各型號公開方法／證據與平台差異；未執行任何裝置操作。

## 1. 快速對照表

| 型號 | 裝置名／市場 | SoC／平台 | OS／Kernel | 公開已知解鎖／Root 方法 | 證據強度 | 對 701KC 可用？ |
|---|---|---|---|---|---|---|
| **701KC** | DIGNO ケータイ2／SoftBank | MSM8909 | Android 5.1.1／3.10.49 | 無公開解鎖／Root／TWRP／Magisk；本地 Kyocera EDL 唯讀 | 本地 EDL 已確認；解鎖/Root 未確認 | 本體 |
| **702KC** | DIGNO ケータイ2／Y!mobile | MSM8909 | Android 5.1.1／3.10.49 | 無公開方法 | 未確認 | 否（不同型號／韌體，無成功證據） |
| **703KC** | DIGNO ケータイ2 for Biz／SoftBank Biz | MSM8909 | Android 5.1.1／3.10.49 | 無公開方法 | 未確認 | 否 |
| **902KC** | DIGNO ケータイ3／SoftBank | msm8909/8x09 | Android 8.1.0／3.18.71 | j4ln 2026-06-05：SD `FASTBOOT`（`DEVKEYDL`）→ fastboot → `fastboot oem unlock-go` → TWRP 902KC → boot.img → Magisk → `fastboot flash boot` | **已確認（902KC）** | 否（世代／Android／核心／簽章不同） |
| **903KC** | DIGNO ケータイ3／Y!mobile | msm8909/8x09 | Android 8.1.0／3.18.71 | j4ln 文章將其列為同家族；**TWRP／流程僅 902KC 實測**；無獨立公開成功紀錄 | 未確認（同家族） | 否 |
| **904KC** | DIGNO ケータイ3 for Biz／SoftBank Biz | msm8909/8x09 | Android 8.1.0／3.18.71 | 同上 | 未確認 | 否 |
| **A202KC** | DIGNO ケータイ4／Y!mobile | MediaTek Helio A22 | Android 10／？ | 社群稱可用 MTKClient／BROM 讀寫與 root（版本有修補差異） | 部分已確認（社群） | 否（MediaTek 平台） |
| **A203KC** | DIGNO ケータイ4／Y!mobile | MediaTek Helio A22 | Android 10／？ | Reddit 184f2jm：`*` 鍵開機進 bootloader → `fastboot oem unlock`；Magisk patch boot；部分版本需處理 vbmeta／boot | 已確認（A203KC，社群自述） | 否（MediaTek 平台） |
| **KY-42C** | DIGNO ケータイ4／docomo | MediaTek MT6761 | Android 10／？ | `shomykohai/kyocera-ky-42c-unlock`：Preloader `CMD_SEND_IMAGE`/`CMD_BOOT_IMAGE` → EL3 code exec → unlock／patch／dump／write；測試 112.0.0153 | 已確認（開源 exploit） | 否（MediaTek，與 Qualcomm 不同） |
| **KYF31** | GRATINA 4G／au | MSM8909 | Android 5.1.1／3.10.49 | 無公開解鎖／Root／EDL／TWRP；JTech 頁 11 僅稱有人想 root、日版缺 CD-ROM/System Update mode | 未確認 | 否（無成功證據；不同韌體） |
| **KYF34** | GRATINA 4G／au | MSM8909 | Android 5.1.1／3.10.49 | 無公開方法；官方手冊警告改造不保固／可能違反技術基準 | 未確認 | 否 |
| **KYF39** | GRATINA／au | MSM8909 | Android 5.1.1／3.10.49 | 無公開方法；僅 SIM 解鎖資料 | 未確認 | 否 |
| **E4810／E4810NC** | DuraXV Extreme／美國 | Qualcomm（未詳查） | Android（多版本） | JTech 指南：E4810 專屬 signed `magic-aboot.mbn` 降級 → `fastboot oem unlock` → erase `chkcode` → Magisk patch `boot_a/boot_b` | 已確認（E4810，社群指南＋回報） | 否（型號／市場／簽章不同） |
| **E4610／C7642** | 美國 Kyocera | Qualcomm（未詳查） | 多版本（C7642 Android 5.1.1） | 5E7EN DIAG 工具測過（C7642 需 `##DIAG#`＋MSL）；非 bootloader 解鎖 | 已確認（DIAG 工具） | 否（未測 701KC；且非解鎖） |
| **901KC** | DIGNO BX／SoftBank | Snapdragon 429 | Android 9→10 | 無公開解鎖／Root／Recovery；僅 SIM 解鎖商業頁、硬體 ISP pinout、ChimeraTool `Get Info` | 未確認 | 否（不同平台／世代，且自身無方法） |

## 2. 關鍵差異

### 2.1 701KC vs 902KC（最常被混淆）

| 項目 | 701KC | 902KC |
|---|---|---|
| Android | 5.1.1 | 8.1.0 |
| Kernel | 3.10.49 | 3.18.71 |
| CAF | `LA.BR.1.2.3-10710-8x09.0` | `LA.UM.6.7.r1-08500-8x09.0` |
| Build | `102.0.2900`（本地）／`103.0.3010`（kernel repo 表） | `1.010AN`（902KC）／`1.010FO`（903KC）／`1.010DE`（904KC） |
| 解鎖 | 無公開方法；無 OEM unlocking 選項（已知） | j4ln 2026-06-05 公開流程（SD `FASTBOOT` + `DEVKEYDL` + `fastboot oem unlock-go`） |
| TWRP | 無 | `j4ln/Action-TWRP-Builder-Kyocera_902KC`、`j4ln/android_device_kyocera_902KC` |
| OEM unlocking | 無（已知） | 指南要求先啟用 |

**不可套用理由**：不同 Android／核心／BSP／建置；TWRP 與 boot.img 為 902KC 專屬；j4ln 標題與內文明示 902KC/903KC/904KC，未對 701KC 測試；文中 SBL OEM SAHARA 段落是推測。

### 2.2 701KC vs 901KC（常被名稱混淆）

- 701KC：Android 5.1.1、MSM8909、掀蓋功能型 Android（DIGNO ケータイ2）。
- 901KC：Android 9/10、Snapdragon 429、直板智慧型（DIGNO BX）。
- 兩者無共通韌體、分割區、簽章或工具；901KC 本身也無公開解鎖／Root 方法。

### 2.3 701KC vs A202KC/A203KC/KY-42C（MediaTek）

- A202KC/A203KC/KY-42C 為 MediaTek（Helio A22／MT6761），使用 BROM／Preloader／MTKClient／preloader exploit。
- 701KC 為 Qualcomm MSM8909；Kyocera EDL（`0482:0a7f`）與 MTK BROM／Preloader 完全不同的協定與分區。
- 即使 701KC 有 Qualcomm EDL，MTK 的 `boot.img`／`vbmeta`／DA／scatter 流程也不適用。

### 2.4 701KC vs KYF31/KYF34/KYF39（同平台）

- 同為 2017–2020 年 MSM8909、Android 5.1.1、Linux 3.10.49、CAF `LA.BR.1.2.3-10710-8x09.0`。
- 但無任何 KYF31/KYF34/KYF39 公開解鎖／Root／EDL 成功報告；JTech 僅提及有人想 root KYF31，且日版缺 CD-ROM/System Update mode。
- 同平台不等於同 bootloader 簽章／分區／型號字串；不可互推或互刷。

### 2.5 701KC vs E4810（美國 Kyocera）

- E4810 依靠 E4810 專屬 signed `magic-aboot.mbn` 與 chkcode 清除流程；這是美國型號與其韌體簽章漏洞／降級路徑。
- 701KC 無對應的「magic aboot」或 signed 降級映像；E4810 檔案不可用於 701KC。
- 5E7EN DIAG 工具雖測過 C7642（Android 5.1.1），但未測 701KC；且 DIAG 不是 bootloader 解鎖。

### 2.6 701KC vs 902KC 歷史時間線

| 時間 | 事件 | 來源 |
|---|---|---|
| 2023-10 | Lagomorph 稱 A202KC/A203KC 可用 MTKClient root、902KC 不行 | C15 |
| 2023-12-05 | Lagomorph 稱 902KC OEM unlocking 可開但 bootloader 不可進；Kyocera 官方稱基本手機無 bootloader | C14 |
| 2025-07 | Reddit r/flipphones 傳聞有人成功（無公開步驟） | C34（C01 轉述） |
| 2026-06-05 | j4ln 公開 902KC 解鎖＋Root 指南（SD `FASTBOOT` + TWRP + Magisk） | C01 |
| 2026-11-29 | kailua note 公開 DIGNO BX2（A101KC）bootloader unlock（OEM unlocking 後仍被拒 → chkcode 繞過） | C03 |
| 2026-12 | coara 的 `kyocera-edl`、`kc_diag_shell` 封存（2026-12-20） | C04、C05 |
| 2026-12-25 | 本地 701KC 第二階段 EDL 唯讀／full dump 成功 | C30 |

> 701KC 不在上述任何公開成功事件中；901KC 也不在。
