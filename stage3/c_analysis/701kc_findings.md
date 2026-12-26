# 701KC（DIGNO ケータイ2 / NP701KC）查證證據

- 調查日期：2026-12-25
- 對象：Kyocera NP701KC，Android 5.1.1／build `102.0.2900`／Linux 3.10.49／MSM8909／SELinux Enforcing
- 本階段未執行任何裝置操作；以下「本地」證據均引用既有報告與日誌，不新增操作。

## 1. 已知條件（背景）

| 項目 | 內容 | 來源 |
|---|---|---|
| 型號 | `NP701KC`、`ro.product.device=701KC` | `701KC_system_report.md`；`raw_adb/01_getprop_all.txt` |
| Android／Build | 5.1.1（API 22）、user/release-keys、`102.0.2900` | 同上 |
| Kernel | Linux 3.10.49、`msm8909`、CAF `LA.BR.1.2.3-10710-8x09.0` | 同上；C16 |
| SELinux | Enforcing；`/dev/block` 全部被 shell 拒絕 | `701KC_system_report.md`；`raw_adb/12,25–30,34` |
| OEM unlocking | **無此選項**（使用者已知條件；本地未進入 fastboot 驗證） | `701KC_system_report.md`、`701KC_backup_feasibility.md` |
| 解鎖／Root 現況 | 無 su；無公開已驗證方法；未嘗試 | `701KC_system_report.md` |
| EDL | SD `NOTPUSH`（`DEVKEYDL`）→ `0482:0a7f`、Sahara HELLO、SecureBoot OFF、41 分區、完整 dump 成功 | `701KC_stage2_backup_report.md`；`stage2/logs/*` |
| 簽章檔案 | 本地 `stage3/main_analysis/` 有 `aboot.img`、`sbl1.img`、`boot_cert0.der`、`recovery_cert0.der`、`boot_sigblock.bin`、`recovery_sigblock.bin` | 本地檔案（由其他分析線產出；本報告僅記錄存在） |

## 2. 逐項查證

### 2.1 Bootloader 解鎖

| 來源 | 內容 | 判定 |
|---|---|---|
| Reddit r/dumbphones `1dc3h0s` | 有人問 701KC root；留言稱 bootloader 可解鎖但**無步驟**，後澄清可能指 Sharp 601SH；另一人 `adb reboot bootloader` 只重開機 | **未確認**（佚名、無技術證據；直接抓取 403） |
| Reddit r/dumbphones `13n2m3i` | 摘要稱 701KC OEM unlocking 灰顯、可進 recovery 但非 bootloader | **未確認**（摘要） |
| AOSP bootloader docs（C23） | OEM unlocking 開關只是前提，解鎖需 bootloader 支援 | 官方背景；不證明 701KC 可解鎖 |
| j4ln（C01） | 902KC 經 SD `FASTBOOT` → `fastboot oem unlock-go` 成功；但明示 902KC/903KC/904KC，非 701KC | **902KC 已確認；701KC 不可套用** |
| note kailua（C03） | BX2（A101KC）OEM unlocking 啟用後仍 `FAILED (remote: 'Flashing Unlock is not allowed')`；靠 chkcode 繞過；非 901KC/701KC | **BX2 已確認；不可套用** |
| 官方 TWRP（C25） | 無 701KC 條目 | **已確認（無官方 TWRP）** |

**結論**：無任何公開 701KC 解鎖成功步驟或證據。701KC 已知無 OEM unlocking；`adb reboot bootloader`  reportedly 只重開機。**未確認／不可行（現有公開路徑）**。

### 2.2 Root／Magisk／TWRP

- 無 701KC 專屬 TWRP／device tree／Magisk 修補包／boot.img patch 教學。
- 官方 TWRP 無 701KC；`j4ln` TWRP 僅 902KC。
- Magisk 需先有可 dump boot.img 的 recovery／可解鎖 bootloader；701KC 兩者皆無公開方法。
- 非 root 替代：`myu10`（C17，2019-02-02）證明 701KC 可用 `adb install` 安裝 APK（SbmApnGetter），需開啟開發者選項與 USB 除錯；這不是 root，也無 OEM unlocking 說明。
- 5ch（C18）僅願望／ADB 應用討論，無 root 成功。

**結論**：**未確認（無公開成功方法）**。

### 2.3 EDL（Kyocera EDL／Qualcomm 9008／Firehose）

| 項目 | 結果 | 判定 |
|---|---|---|
| Kyocera EDL（`0482:0a7f`）公開 701KC 報告 | 無公開報告；但**本地第二階段已確認唯讀可行**：`NOTPUSH` → EDL、SecureBoot OFF、41 分區、full dump 7,818,182,656 bytes | **本地已確認（唯讀）；公開未確認** |
| `kyocera-edl` 機型清單 | README／mode.md 無機型表、無 701KC 測試紀錄；Issues 0／PR 0；2026-12-20 封存 | 工具存在已確認；701KC 相容性本地已確認（唯讀） |
| 9008（Qualcomm Sahara/Firehose） | 無 701KC 公開 9008 紀錄、無 701KC 專屬 Firehose programmer；`kyocera-edl` 不使用 Firehose，而是 Kyocera Sahara vendor 命令（`0xB5`/`0xB9`/`0xA7`/`0xA5`/`0xAB`/`0xBA`） | **未確認（無公開資料）** |
| boot0／boot1／RPMB | `kyocera-edl` 只支援 User Area LBA；無 boot0/boot1/RPMB；本地第一階段已知未暴露／不可讀 | **不可行／受限（目前工具）** |
| SD 觸發檔 | `NOTPUSH` 已在本地 701KC 確認有效；`FASTBOOT`／`CHKCODE`／`NOTPSEDL` 對 701KC **未驗證**（mode.md 明載 FASTBOOT 僅在裝置支援時） | `NOTPUSH` 已確認；其餘未確認 |

**結論**：701KC 的 Kyocera EDL 唯讀是**目前唯一已確認的底層存取路徑**（本地），但這不是 bootloader 解鎖，也不是 Root；寫入功能（`flash`/`erase`/`--clear-wp`）未經風險評估與授權，不得執行。

### 2.4 Kyocera DIAG／Factory Mode／`kcpermissive`

- 無 701KC/702KC/703KC/KYF31 的公開 DIAG 成功或失敗報告。
- `kc_diag_shell`（C05）：Snapdragon 限定；讀 Factory flag（`0x20C1`）、寫 `kcpermissive=0x04`（`0x20C0`）、需重啟；USB `05C6:9091`／`0482:0A8D`；`mode.md` 需改 `persist.vendor.qfunc.mode`／`sys.usb.config`。**非唯讀、未在 701KC 驗證**。
- `Kyocera-Diag-Interface`（C06）：測過 E4610/E4810/C7642（C7642 Android 5.1.1 用 `##DIAG#`＋MSL）；未列 701KC；警告鎖定 bootloader 下寫 `/system` 會變磚。
- JTech E4810 頁 9（C08）：E4610 的 Factory flag「4」→ `androidboot.mode=kcpermissive`（SELinux permissive）；僅 E4610 韌體討論，不能推定 701KC。

**結論**：**未確認**；且屬狀態修改工具，不建議在無備份／還原方案與授權下嘗試。

### 2.5 701KC 專屬 TWRP／Magisk／EDL loader／Firehose／factory firmware

| 項目 | 701KC 專屬存在？ | 說明 |
|---|---|---|
| TWRP | 否 | 無官方／非官方 701KC 映像；j4ln 僅 902KC |
| Magisk 修補包／教學 | 否 | 無 701KC boot.img dump 流程 |
| EDL loader（701KC 專屬） | 否（通用 `kyocera-edl` 本地可唯讀操作） | 工具無機型表；本地成功 |
| Firehose programmer | 否 | 無 701KC 公開 `.mbn`／`.elf`；`kyocera-edl` 不用 Firehose |
| Factory firmware（完整映像） | 否 | 僅更新公告／OTA 版本；無公開完整 factory image |
| `chkcode_unlock.img` | 否 | 只有 BX2（A101KC）／E4810 等型號專屬；本地 701KC `chkcode` 分區為 0x00（第二階段報告） |
| Kernel source | 是（原始碼） | `saga0324/android_kernel_kyocera_afp` 列 701KC／`701KC_defconfig`；非 root 方法 |

### 2.6 701KC 版本線索

- 本地 build：`102.0.2900`（2018-07-12 建置；SoftBank 2018-08-21 更新公告）。
- Kernel repo 表列：Android 5.1.1、Linux 3.10.49、SW `103.0.3010`（發布日 2019-05-23）。
- 二手商品頁（eco-sty，搜尋摘要）提及 2021-02-16 更新至 `104.0.3017`（未逐頁確認）。
- 無公開完整韌體映像、無降級／防滾降資訊；隨意刷舊版 bootloader 風險高。

## 3. 701KC 判定總結

| 能力 | 判定 |
|---|---|
| 公開已驗證 Bootloader 解鎖 | **未確認（無方法）／不可行（現有公開路徑）** |
| 公開已驗證 Root／Magisk | **未確認（無方法）／不可行** |
| 公開已驗證 TWRP／custom recovery | **未確認（無方法）／不可行** |
| 本地 Kyocera EDL 唯讀 | **已確認（本地第二階段）** |
| 本地 Kyocera EDL 寫入 | **未驗證；高風險；本階段禁止** |
| 9008／Firehose | **未確認（無公開資料）／不可行（目前無 programmer）** |
| KYOCERA DIAG／`kcpermissive` | **未確認；狀態修改；不建議** |
| boot0/boot1/RPMB | **不可行／受限（現有工具不支援）** |
| OEM unlocking 選項 | **無（已知條件）** |
| 可套用 902KC／BX2／E4810／A203KC／KY-42C 方法 | **不可行（型號／平台／簽章不符）** |

## 4. 引用之本地檔案（未修改）

- `701KC_sources.md`（第一階段來源表）
- `701KC_system_report.md`（第一階段系統／權限）
- `701KC_stage2_backup_report.md`（第二階段 EDL 唯讀）
- `701KC_backup_feasibility.md`（第一階段可行性分析）
- `raw_adb/`（第一階段唯讀採集）
- `stage2/kyocera-edl-main/`（工具原始碼，靜態閱讀；未執行）
- `stage3/main_analysis/`（其他分析線產出之抽取映像；本報告僅記錄存在）
