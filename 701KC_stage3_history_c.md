# 701KC／901KC 解鎖、Root、Recovery 歷史方法查證報告（第三階段・Agent C）

- 調查對象：Kyocera **DIGNO ケータイ2 NP701KC**（主要）、**DIGNO BX 901KC**（比較／來源追查），以及 902KC/903KC/904KC、A202KC/A203KC、KYF31/KYF34/KYF39、KY-42C、E4810 等比較型號
- 調查日期：2026-12-25（TST）
- 調查性質：**僅網路文獻查證與本地文件整理**；本階段**未執行任何裝置操作**（無 adb／reboot／EDL／`tool.py`／任何寫入），未修改既有報告或備份
- 語言：繁體中文
- 證據檔：`stage3/c_analysis/`（索引見該目錄 `README.md`）
- 證據等級：**已確認／高度可能／未確認／不可行（受限）**；來源另區分「官方／自述／截圖／程式碼／論壇／二手摘要」

---

## 0. 結論摘要（直接回答）

| 問題 | 結論 | 判定 |
|---|---|---|
| 701KC 有公開已驗證的 Bootloader 解鎖方法嗎？ | **沒有**。公開網路無 701KC 解鎖步驟、成功截圖或可重現紀錄；701KC 已知沒有 OEM unlocking 選項（使用者已知條件）；`adb reboot bootloader` 只會重開機（Reddit 佚名回報）。 | **未確認（無公開證據）／不可行（現有公開路徑）** |
| 701KC 有公開已驗證的 Root（Magisk/SuperSU/KingRoot）嗎？ | **沒有**。無 701KC 專屬 boot.img 修補流程、無 701KC TWRP、無 701KC Magisk 教學；只有 ADB 安裝 APK 的非 root 操作紀錄。 | **未確認** |
| 701KC 有 701KC 專屬 TWRP／Magisk／EDL loader／Firehose programmer／factory firmware 嗎？ | **均未找到**。官方 TWRP 無 701KC；j4ln TWRP 僅 902KC；`kyocera-edl` 無機型清單、無 701KC 公開測試，且不使用 Firehose programmer；無 701KC 公開原廠完整映像。 | **未確認（無公開資料）** |
| 701KC 的 Kyocera EDL 可行嗎？ | **本地第二階段已確認可行（唯讀）**：SD 卡 `NOTPUSH`（內容 `DEVKEYDL`）觸發 Kyocera EDL（USB `0482:0a7f`）、Sahara HELLO、`SecureBoot = OFF`，可 `info`／`dump` 完整 User Area。但**公開網路無 701KC 測試紀錄**，且工具無 boot0/boot1/RPMB 支援。 | **已確認（本地唯讀）／公開來源未確認** |
| 901KC 有公開已驗證的解鎖／Root／Recovery 方法嗎？ | **沒有**。無 901KC 專屬 fastboot 解鎖、TWRP、Magisk、EDL 或成功 root 紀錄；商業工具 ChimeraTool 對 901KC 僅列 `Get Info`；僅有 SIM 網路解鎖商業頁與硬體 ISP pinout 資料。 | **未確認（無公開成功證據）** |
| 「901KC 教學所述 OEM unlocking 選項」原始出處為何？ | **查無可稽核的公開來源**。本次中／日／英文搜尋未找到任何 901KC 專屬教學提供 OEM unlocking 操作步驟或成功證據。最接近的只有：**902KC** 的 j4ln 指南（2026-06-05，要求先啟用 OEM unlocking）與 **DIGNO BX2（A101KC，非 901KC）** 的 note 解鎖紀錄（2026-11-29，明言啟用 OEM unlocking 後 `fastboot flashing unlock` 仍被拒）。此說法最可能是與 BX2／902KC 混淆，或僅為口述記憶。 | **未確認（無公開出處）** |
| 701KC 可以套用 902KC／901KC／BX2／KYF31 等方法嗎？ | **不可**。不同世代、Android／核心版本、簽章與分割區配置不同；902KC 指南只涵蓋 902KC/903KC/904KC；BX2 檔案為 A101KC 專屬；E4810 依靠 E4810 專屬 signed aboot；均無 701KC 驗證。 | **不可行（跨型號）** |

> **最可信來源排序**
> 1. **902KC**：`j4ln`〈Unlocking and Rooting the Kyocera DIGNO Keitai 3 (902KC)〉（2026-06-05，作者自述＋截圖＋公開 TWRP repo／CI；本機有全文副本）＝**902KC 已確認**。
> 2. **701KC 本地**：`701KC_stage2_backup_report.md`（2026-12-25，本地 EDL `info`/`dump` 成功、SecureBoot OFF）＝**701KC EDL 唯讀已確認（本地）**；但這不是公開網路來源，也不是解鎖／Root。
> 3. **工具原始碼**：`coara-chocomaru/kyocera-edl`、`kc_diag_shell`（2026-12-20 封存）＝工具存在已確認；**無 701KC/901KC 公開驗證**。
> 4. **901KC／701KC 負面證據**：Reddit r/dumbphones `1dc3h0s`、`13n2m3i`（僅搜尋摘要，直接抓取 403）＝**未確認（佚名、無步驟）**。

---

## 1. 701KC 查證（DIGNO ケータイ2 / NP701KC）

### 1.1 已知條件（背景）

- 型號：Kyocera `NP701KC`，`ro.product.device=701KC`，SoftBank 版
- Android 5.1.1（API 22）、user build、`release-keys`、build `102.0.2900`
- Kernel Linux `3.10.49`、`msm8909`、CAF `LA.BR.1.2.3-10710-8x09.0`
- SELinux Enforcing、ADB shell `uid=2000(shell)`、`/dev/block` 全部被拒讀
- 已知**沒有** 901KC 教學所述的 OEM unlocking 選項；使用者未進入過 fastboot
- 本地第二階段（`701KC_stage2_backup_report.md`）：SD `NOTPUSH` 可進 Kyocera EDL（`0482:0a7f`）、SecureBoot OFF、41 分區、完整 User Area dump 成功（7,818,182,656 bytes，兩次一致，僅 `bootwork` 日誌差異）
- 本地 `stage3/main_analysis/` 已抽出 `boot_cert0.der`、`recovery_cert0.der`、`boot_sigblock.bin`、`recovery_sigblock.bin`、`aboot.img`、`sbl1.img` 等（由其他分析線產出；本報告僅記錄檔案存在，密碼學結論由該線負責）

### 1.2 查證結果（日文／英文／中文）

| 搜尋主題 | 找到什麼 | 是否可用於 701KC | 判定 |
|---|---|---|---|
| `701KC root`／`701KC 改造`／`DIGNO ケータイ2 root化` | 無 701KC root 教學；結果多為商品頁、SIM unlock、規格頁；5ch 僅「rootできたら最高」級別願望；一則 Mercari 賣家稱曾用 ADB 改系統導致功能異常（非 root 成功） | 否 | **未確認（無成功證據）** |
| `701KC bootloader`／`701KC fastboot`／`701KC unlock` | Reddit `1dc3h0s`：有人問 701KC root；留言稱 bootloader 可解鎖但**無步驟**，隨後澄清可能是指 Sharp 601SH；另一人稱 `adb reboot bootloader` 只是重開機。Reddit `13n2m3i`：摘要稱 701KC OEM unlocking 灰顯、可進 recovery 但非 bootloader | 否 | **未確認（佚名討論）** |
| `701KC EDL`／`701KC 9008`／`701KC TWRP`／`701KC Magisk` | 無 701KC 專屬 EDL／9008／TWRP／Magisk 紀錄。`coara` 的 `mode.md` 只說 `FASTBOOT` 檔「端末が対応していれば」可進 fastboot，`NOTPUSH` 進 EDL；未列機型、無 701KC 測試 | 僅可作候選；未驗證 | **未確認** |
| 701KC 專屬 kernel 原始碼 | `saga0324/android_kernel_kyocera_afp`：README 列表列 701KC（Android 5.1.1、Linux 3.10.49、SW `103.0.3010`、CAF `LA.BR.1.2.3-10710-8x09.0`、`701KC_defconfig`）。為核心原始碼整理，**不是 root／解鎖工具** | 僅編譯/研究參考 | **已確認（README 內容）；非 root 方法** |
| 701KC 專屬 TWRP／device tree／GitHub repo | 只有上述 kernel repo；無 701KC TWRP、無 device tree、無 Magisk 修補包、無 701KC 專屬 EDL loader | 否 | **未確認（無公開資料）** |
| 701KC 專屬 factory firmware／OTA 完整映像 | 只有 SoftBank／Kyocera 更新公告（例如建置 `102.0.2900` 公告；二手商品頁提及後續 `104.0.3017`，未逐頁確認）；**無公開完整 factory image** | 否 | **未確認（無公開映像）** |
| 701KC 的 Kyocera EDL | **公開網路無 701KC 成功報告**；但本機第二階段已以 `NOTPUSH`（`DEVKEYDL`）成功進入 `0482:0a7f`、Sahara HELLO、`SecureBoot OFF`、完成唯讀 `info`/`dump` | **是（唯讀）；寫入未驗證** | **本地已確認；公開未確認** |
| 701KC 的 Kyocera DIAG／Factory Mode／`kcpermissive` | 無 701KC/702KC/703KC/KYF31 的公開 DIAG 成功報告；工具 `kc_diag_shell` 會寫 Factory flag `0x04` 並要求重啟；`Kyocera-Diag-Interface` 僅測 E4610/E4810/C7642 | 否（未驗證且非唯讀） | **未確認；且屬狀態修改** |

### 1.3 701KC 判定

- **已確認**：
  - 701KC 可透過 SD `NOTPUSH`（內容 `DEVKEYDL`）進入 Kyocera EDL（`0482:0a7f`），SecureBoot OFF，可用 `kyocera-edl` 唯讀 `info`/`dump`（本地第二階段）。
  - 701KC 的 ADB 可安裝 APK（`myu10` 2019-02-02 有 `adb install` 成功輸出）；這不是 root。
  - 701KC 存在市售／流通的 `701KC` kernel 原始碼 repo（`701KC_defconfig`）。
  - 官方 TWRP 裝置清單沒有 701KC；無 701KC 專屬 TWRP／Magisk 套件。
- **高度可能**：
  - 701KC 的 boot/recovery 仍受簽章鏈保護（`boot_cert0.der`、`recovery_cert0.der`、`*_sigblock.bin` 存在於本機抽取映像；且 Android 5.1.1 `release-keys`、SELinux enforcing）。即使 EDL 可寫入 raw 分區，「寫入後可開機」不等於簽章可通過；未驗證。
  - 701KC 與 702KC/703KC/KYF31/KYF34/KYF37/KYF39 等 2017–2020 年 MSM8909 功能型 Android 5.1.1 裝置共用相近平台與 SD 觸發機制（`NOTPUSH` 已在本機 701KC 生效）；但**沒有任何公開報告證明** `FASTBOOT`、`CHKCODE`、`NOTPSEDL` 在 701KC 有效。
- **未確認**：
  - 701KC 是否可用 SD `FASTBOOT` 進入 fastboot；是否可 `fastboot oem unlock`；是否有 OEM unlocking 開關（使用者已知沒有）。
  - 701KC 是否有隱藏 fastboot／9008／DIAG 入口。
  - 701KC 的 bootloader 鎖定狀態、實際防滾降（anti-rollback）與 SecureBoot 政策細節（EDL 讀到 SecureBoot OFF，但不等於 bootloader 已解鎖或可刷非簽章映像）。
- **不可行／受限**：
  - 以目前公開已驗證方法解鎖 701KC bootloader、Root 或安裝 TWRP：**不可行（無方法）**。
  - 套用 902KC j4ln 流程、BX2 `chkcode_unlock.img`、E4810 magic aboot、KY-42C MTK exploit：**不可行（型號/平台/簽章不符）**。
  - 701KC boot0/boot1/RPMB 備份：目前 `kyocera-edl` 不支援（本地已知）。
  - 701KC `kc_diag_shell`：**未驗證**，且會改 Factory Mode flag／需重啟／非唯讀，不建議在無備份與還原方案下嘗試。

### 1.4 為什麼 902KC 方法不能套用到 701KC

| 項目 | 701KC（DIGNO ケータイ2） | 902KC（DIGNO ケータイ3） | 影響 |
|---|---|---|---|
| Android | 5.1.1 | 8.1.0 | 分割區、SELinux、OTA、fastboot 行為不同 |
| Kernel | 3.10.49 | 3.18.71 | 驅動／核心介面不同 |
| 平台 | msm8909（CAF `LA.BR.1.2.3-10710-8x09.0`） | msm8909/8x09（CAF `LA.UM.6.7.r1-08500-8x09.0`） | 同為 Qualcomm，但 BSP 世代不同 |
| 建置 | `102.0.2900`（本地）；kernel repo 表列 `103.0.3010` | `1.010AN`（902KC）/`1.010FO`（903KC）/`1.010DE`（904KC） | 韌體與簽章不同 |
| 已公開解鎖流程 | 無 | j4ln 2026-06-05：SD `FASTBOOT`（`DEVKEYDL`）→ `fastboot oem unlock-go` → TWRP → Magisk | 僅 902KC 實測；TWRP/repo 僅 902KC |
| TWRP | 無 | `j4ln/Action-TWRP-Builder-Kyocera_902KC`、`j4ln/android_device_kyocera_902KC` | 刷 902KC recovery 到 701KC 風險極高 |
| OEM unlocking | 使用者已知無此選項 | j4ln 指南要求在設定中啟用 | 前提不同，不能假設 701KC 可走同一條路 |

> 注意：`j4ln` 文章標題與內文明確寫 902KC，並提及 902KC/903KC/904KC；文中「SBL 有 OEM SAHARA debug 協定、Kyocera 其他 Qualcomm 裝置很可能也有」是**推測語句**（原文 `highly likely`），沒有 701KC 實測，**不能當 701KC 證據**。

---

## 2. 901KC 查證（DIGNO BX）

### 2.1 型號與版本背景

- 型號：Kyocera **DIGNO BX 901KC**（SoftBank／法人向け，2019-11-15 發售）
- SoC：Snapdragon 429（第三方資料）；RAM 3GB／ROM 32GB；Android 9 出廠，後續可升 Android 10（SoftBank／Kyocera 官方更新公告；Android 10 更新建置 `3.001RI`，2020-12-02）
- **與 DIGNO BX2（A101KC）不同型號**；BX2 才是 note.com kailua 解鎖文章的對象。`KY21L-ST100` 此一代號亦與 BX2／DIGNO SX2 有關（第三方資料，未確認），不是 901KC。
- 與 701KC 完全不同：701KC 是 Android 5.1.1 掀蓋式功能型 Android（MSM8909）；901KC 是 Android 9/10 直板智慧型手機（SDM429）。

### 2.2 901KC 是否有解鎖／Root／Recovery 方法？

| 搜尋方向 | 結果 | 判定 |
|---|---|---|
| `901KC root`／`901KC unlock`／`901KC bootloader`／`DIGNO BX root`／`901KC 改造` | **無 901KC 專屬解鎖／root 教學或成功報告**。結果多為 SIM 網路解鎖商業頁（unlocklocks、expressunlocks、mobileunlocks）與商品頁 | **未確認（無成功證據）** |
| `901KC fastboot`／`901KC EDL`／`901KC TWRP`／`901KC Magisk` | 無 901KC 專屬 fastboot／EDL／TWRP／Magisk 紀錄；無 GitHub device tree／kernel 解鎖 repo | **未確認（無公開資料）** |
| 901KC OEM unlocking | **找不到任何 901KC 專屬教學或貼文**提供 OEM unlocking 操作步驟、截圖或成功證據；找不到「最初提到 901KC OEM unlocking」的可稽核來源 | **未確認（無公開出處）** |
| 第三方商業工具 | `ChimeraTool` 型號表列 `Kyocera Digno Bx 901KC`，支援功能僅 `Get Info`，**沒有** Bootloader Unlock／Factory Reset／FRP | 商業工具未宣稱可解鎖 |
| 硬體 ISP | `software-injinia`（2025-02）〈Digno kyocera 901kc ISP Pin out〉、YouTube〈DIGNO KYOCERA 901KC ISP PINOUT〉；為 eMMC 直接 ISP 飛線／讀寫，需拆機焊接；內文未取得成功步驟截圖 | **未確認；硬體維修路線，非軟體解鎖** |
| 與 902KC 混淆 | 2026 j4ln 指南是 **902KC/903KC/904KC**，不是 901KC；902KC 指南要求 OEM unlocking，且 TWRP/boot.img 均為 902KC | **不可套用** |

### 2.3 關於「901KC OEM unlocking」的來源追查

本次以中、日、英文及站內搜尋（Reddit、JTech、Google支援社群、GitHub、note、Qiita、5ch、部落格）追查，結果：

1. **沒有找到任何 901KC 專屬教學、文章、影片或論壇貼文**明確說明「901KC 開發者選項有 OEM unlocking」並提供操作步驟或成功截圖。
2. 唯一詳細描述 Kyocera 裝置「已啟用 OEM unlocking 仍無法解鎖」的公開文章，是 **DIGNO BX2（A101KC）** 的 note.com／kailua（2026-11-29）：
   - 文章說一般 Android 可在啟用 OEM unlocking 後用 `fastboot flashing unlock`，但京セラ端末會出現：
     `FAILED (remote: 'Flashing Unlock is not allowed')`
   - BX2 的繞過方式：SD 卡放 `FASTBOOT`（檔案來自 `files.project2by2.jp/misc/KY21L-ST100/FASTBOOT`）→ 重開進 bootloader → `fastboot flash chkcode chkcode_unlock.img`（`files.project2by2.jp/misc/KY21L-ST100/chkcode_unlock.img`）→ `fastboot flashing unlock` → 選 `UNLOCK THE BOOTLOADER` → 刷回原廠 `chkcode.img` → `fastboot reboot`。
   - 文中感謝 `coara_choco` 發現 SD `FASTBOOT` 路徑。
   - **這是 BX2（A101KC）專屬檔案與流程，不是 901KC，也不是 701KC。**
3. 另一篇詳細文章是 **902KC** 的 j4ln（2026-06-05）：要求在 `Settings > More settings > Developer options > OEM unlocking` 啟用 OEM unlocking，再用 SD `FASTBOOT`（內容 `DEVKEYDL`）進 fastboot，執行 `fastboot oem unlock-go` 等。**這是 902KC，不是 901KC。**
4. 舊的 lagomor（2023-12-05）也提到 902KC **可以**在開發者設定打開 OEM unlocking 開關，但 bootloader 完全無法進入，Kyocera 官方回覆「基本手機不提供 bootloader」。這說明「有 OEM unlocking 開關」也不等於「可解鎖」。
5. 因此，背景所述「901KC 教學所述 OEM unlocking 選項」在本階段**無法追溯到任何公開原始出處**；最合理解釋是：
   - 與 **DIGNO BX2（A101KC）** 的 note 教學混淆（該文有 OEM unlocking 與 `fastboot flashing unlock` 失敗紀錄）；
   - 或與 **902KC** j4ln 指南混淆（該指南要求啟用 OEM unlocking）；
   - 或使用者記憶中的「901KC 教學」來自未公開／未索引的影片、賣家說明或封閉社群；
   - 或只是把「SIM 解鎖」與「OEM／bootloader 解鎖」混為一談。
   - **以上皆列為未確認，不能作為 701KC 或 901KC 可解鎖的依據。**

### 2.4 901KC 判定

- **已確認**：901KC = DIGNO BX，Android 9→10，SoftBank 法人向；SIM 解鎖與 bootloader 解鎖是不同概念；無 901KC 專屬 TWRP／root／裝置樹公開資料；ChimeraTool 對 901KC 僅 Get Info。
- **未確認**：901KC 是否有 OEM unlocking 選項、能否進 fastboot、能否解鎖 bootloader、是否有 9008／Kyocera EDL 入口、是否有 root／Magisk／TWRP 方法；硬體 ISP pinout 的實際成功與適用範圍。
- **不可行／受限**：以目前公開資料解鎖或 Root 901KC；套用 BX2 的 `FASTBOOT`／`chkcode_unlock.img` 到 901KC（不同型號，可能變磚）；套用 902KC 的 TWRP／boot.img；把 901KC 的 ISP pinout 當成 701KC 的方法（不同 SoC/eMMC/電路板）。

---

## 3. 比較型號：已知方法與不能套用到 701KC 的原因

| 型號 | 裝置／平台 | 已知解鎖／Root 方法（公開） | 證據強度 | 為何不能套用到 701KC／901KC |
|---|---|---|---|---|
| **701KC**（DIGNO ケータイ2） | Android 5.1.1、Linux 3.10.49、MSM8909 | **無公開解鎖／Root／TWRP／Magisk**；本地 `NOTPUSH` → Kyocera EDL 唯讀成功 | 本地 EDL 已確認；解鎖/Root 未確認 | 本體 |
| **702KC**（Y!mobile DIGNO ケータイ2） | Android 5.1.1、Linux 3.10.49、MSM8909、SW 103.0.5c00 | 無公開解鎖／Root／EDL／TWRP 報告 | 未確認 | 同平台但為不同型號／韌體；無任何 702KC 成功證據可證明 701KC；不互推 |
| **703KC**（DIGNO ケータイ2 for Biz） | Android 5.1.1、Linux 3.10.49、MSM8909、SW 103.0.ad00 | 無公開解鎖／Root／EDL／TWRP 報告 | 未確認 | 同上；法人版韌體可能不同 |
| **902KC／903KC／904KC**（DIGNO ケータイ3） | Android 8.1.0、Linux 3.18.71、msm8909/8x09、SW 1.010AN/FO/DE | **j4ln 2026-06-05**：SD `FASTBOOT`（`DEVKEYDL`）→ fastboot → `fastboot oem unlock-go` → 清 userdata/cache → `fastboot boot recovery.img`（TWRP 902KC）→ 取 boot.img → Magisk patch → `fastboot flash boot`。**902KC 已實測；TWRP 僅 902KC**；903KC/904KC 僅被列為同家族，無獨立公開成功紀錄 | 902KC 已確認；903KC/904KC 未確認 | 不同 Android／核心／BSP／建置；902KC TWRP 與 boot.img 不相容；j4ln 未對 701KC 測試；SBL OEM SAHARA 對 701KC 僅推測 |
| **A202KC／A203KC**（DIGNO ケータイ4） | MediaTek Helio A22（MT6761 系列） | A202KC/A203KC 可用 MTKClient／BROM 讀寫與 root；A203KC 有 `*` 鍵開機進 bootloader → `fastboot oem unlock`；Magisk patch boot；部分版本（1.090）有修補／vbmeta 差異與變磚回報 | 部分已確認（A203KC/A202KC 有社群成功） | 平台是 MediaTek，不是 Qualcomm MSM8909；Kyocera EDL（`0482:0a7f`）／SD `NOTPUSH`／MSM8909 分區佈局不適用；不可把 A20xKC 的 boot.img 或 vbmeta 流程套到 701KC |
| **KY-42C**（DIGNO ケータイ4） | MediaTek MT6761 | `shomykohai/kyocera-ky-42c-unlock`：利用 Preloader `CMD_SEND_IMAGE`/`CMD_BOOT_IMAGE` 取得 EL3 執行程式碼，解鎖 bootloader／關閉 preloader 檢查／dump & write 分區（測試 112.0.0153） | KY-42C 已確認（開源 exploit） | 同為 MediaTek，與 701KC Qualcomm 平台完全不同；不可用 |
| **KYF31／KYF34／KYF39**（au GRATINA） | Android 5.1.1、Linux 3.10.49、MSM8909（KYF31/KYF34/KYF39 同 CAF 分支） | **無公開解鎖／Root／EDL／TWRP 方法**；JTech E4810 討論頁 11 僅提到有人想 root KYF31，並稱日本版缺少 CD-ROM／System Update 模式；官方手冊警告改造不保固且可能違反技術基準 | 未確認 | 同世代的 MSM8909 不等於同韌體／同簽章；KYF31 無成功證據；不可將 KYF31 的任何假設套到 701KC |
| **E4810／E4610／C7642**（美國 Kyocera Dura 系列） | 美國市場 Kyocera Android | E4810：JTech 指南用 E4810 專屬 signed `magic-aboot.mbn` 降級 → `fastboot oem unlock` → 清 `chkcode` → Magisk patch `boot_a/boot_b`；E4610/E4810/C7642 可用 5E7EN DIAG 工具（C7642 Android 5.1.1 可透過 `##DIAG#` + MSL） | E4810 已確認（指南＋使用者回報）；DIAG 工具已確認（測 E4610/E4810/C7642） | 不同市場／型號／韌體／簽章；E4810 的 magic aboot 與 chkcode 流程沒有 701KC 版本；DIAG 工具未列 701KC/702KC/703KC/KYF31 |
| **901KC**（DIGNO BX） | Android 9→10、Snapdragon 429 | **無公開解鎖／Root／Recovery**；僅 SIM 解鎖商業頁、硬體 ISP pinout、ChimeraTool Get Info | 未確認 | 不同平台與世代，且本身無已驗證方法 |

---

## 4. Kyocera DIAG／Factory Mode／`kcpermissive`／`kyocera-edl` 查證

### 4.1 `coara-chocomaru/kyocera-edl`（EDL）

- 專案：`https://github.com/coara-chocomaru/kyocera-edl`，作者 `コアラ (coara-chocomaru)`；commits 2026-10-21 至 2026-12-20；**2026-12-20 封存（Public archive）**；本機 `Tools/kyocera-edl-main.zip` 註解 commit `32e9e39bb21e8d6c32748b72c71bf268119bf1ff` 與 GitHub 最新 commit 相符（第一階段已確認）。
- `mode.md` 內容：
  - FAT32 SD 卡放 `NOTPUSH` → 重開 → Kyocera EDL（VID `0x0482`、PID `0x0a7f`）
  - `FASTBOOT` → 「端末が対応していれば」進 Fastboot
  - 兩者失敗時加放 `CHKCODE`
  - `CHKCDDEL`：Kyocera EDL 找不到 EFI 時讀取
  - `NOTPSEDL`：對應時可進 9008 EDL
  - 實際檔案內容（本機解壓）：`NOTPUSH`／`FASTBOOT`／`CHKCODE`／`NOTPSEDL` 皆為 `DEVKEYDL`；`CHKCDDEL` 為 `KEYDLDEL`
- 工具實作（本機靜態閱讀）：Sahara HELLO → 自訂 vendor 命令：
  - `0xB5` 讀 SecureBoot
  - `0xB9` 依 LBA/sector 讀 raw
  - `0xA7` 計算 device-side checksum
  - `0xA5` erase、`0xAB` clear write-protect、`0xBA` write raw（破壞性）
  - 讀 GPT（LBA 0–33）求 `total_sectors`；不支援 boot0/boot1/RPMB；**不使用 Firehose programmer**（不是標準 Qualcomm 9008 Firehose；是 Kyocera 擴充 Sahara vendor 命令）
- README 顯示 `flash`／`erase`／`verify`／`guard-start` 等；`flash --full` 會改寫整顆 eMMC；`--clear-wp` 會嘗試解除寫入保護（本機第二階段已知 `modem` attr bit 60 為 read-only）。
- **支援機型**：README／mode.md **均未列機型**；Issues 0、PR 0（第一階段）；無 701KC／702KC／703KC／KYF31 公開測試紀錄。
- **本地成功**：701KC 以 `NOTPUSH` 進入 EDL、`info` 顯示 SecureBoot OFF、41 分區；`dump --full` 成功 7,818,182,656 bytes；詳細見 `701KC_stage2_backup_report.md`。
- **判定**：工具存在／701KC 唯讀 EDL 已確認（本地）；對 702KC/703KC/KYF31/901KC **未確認**；寫入功能對 701KC **未驗證且高風險**。

### 4.2 `coara-chocomaru/kc_diag_shell`（DIAG／Factory Mode／`kcpermissive`）

- 專案：`https://github.com/coara-chocomaru/kc_diag_shell`，同作者，Public archive（2026-12-20 更新）。
- README 重點：
  - 「スナドラ端末限定」（Snapdragon 限定）
  - 啟動時讀 Factory Mode flag（指令 `0x20C1`）、備份成 JSON、寫入 `kcpermissive` 旗標值 `0x04`（指令 `0x20C0`），並重讀；寫入後需**重啟**才能取得完整 root shell（`--shell`，shell 指令 `0x2081`；reboot `0x2012`；block device `0x2000`）
  - USB VID/PID：`05C6:9091`、`0482:0A8D`（可依機型修改）
  - `mode.md` 進入 DIAG 的方式：`persist.vendor.qfunc.mode=1` → `05C6:9091`；Java 反射 `rw_qfunc_mode=1`；`setprop sys.usb.config mass_storage,diag,modem,adb` → `0482:0a7a`；`rndis,diag,modem,none,adb` → `0482:0a8d`；實際值依 `init.kc.usb.rc`
- **是否唯讀**：否。會讀／寫 Factory Mode flag、改 SELinux 狀態（`kcpermissive`）、要求重啟；屬狀態修改工具。
- **對 701KC／702KC／703KC／KYF31**：README／mode.md 未列機型，無公開成功或失敗報告；是否支援 `persist.vendor.qfunc.mode`／`sys.usb.config` 的 diag 組合未驗證。
- **判定**：工具存在已確認；對 701KC **未確認**；風險高（改 flag、可能影響 OTA/認證/SELinux）。
- 旁證：JTech E4810 討論頁 9 提到 Kyocera E4610 的 factory flag「4」會以 `androidboot.mode=kcpermissive` 開機（SELinux permissive）；此為 E4610 韌體討論，不能推定 701KC 相同。

### 4.3 `5E7EN/Kyocera-Diag-Interface`

- `https://github.com/5E7EN/Kyocera-Diag-Interface`：GUI 工具，透過 ADB 與 diag mode 操作 Kyocera 裝置。
- README 明載：
  - **已測 E4610、E4810**；另測過舊 C7642（Android 5.1.1），「shares the diag protocol」；C7642 需透過隱藏撥號選單 `##DIAG#` + MSL code 認證切換。
  - 切換 diag：ADB/CDROM 自動（依工具），diag mode USB VID/PID `0482 0A9D 00`（Windows 驅動 `KYOCERA_Android (Interface 0)`）。
  - 使用裝置上 `/vendor/bin/*_diag` 與 `libdiag.so` 的 `diagpkt_tbl_reg()`；目前只實作 `kdiag_common` 命令。
  - 警告：在鎖定 bootloader 下用 Shell 分頁寫 `/system` 或 verified 分區會**變磚**。
- **對 701KC**：未測試、未列機型；701KC 是 Android 5.1.1（與 C7642 同版），但不同型號／廠商 diag 二進位；**未確認**。且此工具需切 diag mode，非唯讀。
- **判定**：E4610/E4810/C7642 已確認；701KC/702KC/703KC/KYF31 未確認。

### 4.4 其他 Kyocera DIAG／Factory／社群資料

- **JTech Forums**〈Can you unlock and root Kyocera E4810?〉（thread 4227）：
  - 頁 9 討論 `DEVKEYDL`／`NOTPUSH`／`CHKCODE` 與 `kcpermissive`／Factory flag 4（摘要）。
  - 頁 11 提到有人想 root **KYF31**，稱日本版缺少 CD-ROM／System Update mode；**沒有提供 KYF31 方法**。
  - 直接抓取 `jtechforums.org`／`forums.jtechforums.org` 回 403，本報告僅採用搜尋摘要，全部列為「未確認」。
- **JTech**〈Kyocera E4810: bootloader unlock and root guide〉（thread 6167）：
  - 摘要：E4810 專屬 signed `magic-aboot.mbn` → `fastboot oem unlock` → erase `chkcode` → Magisk patch `boot_a/boot_b`；清資料；有 bootloop／brick 回報。**E4810 only**，非 701KC/901KC。
- **JTech**〈How to modify the ROM of Kyocera phones〉（thread 259）、〈Kyocera Phones Master Thread〉（thread 128）：搜尋摘要存在，但未取得 701KC/901KC 的具體成功步驟；列為背景/未確認。
- **5ch（lavender.5ch）**：搜尋 `701KC`／`DIGNOケータイ2`／`KYF31` root，僅見「root できたら最高」等願望與 ADB 應用討論，無成功報告（未確認）。
- **4pda／cryptoworld 等通用「root Kyocera」頁**：無型號專屬、無 701KC/901KC 證據，品質低，不採用。

### 4.5 701KC／702KC／703KC／KYF31 的實際成功／失敗報告彙整

| 型號 | `kyocera-edl` 公開成功 | `kyocera-edl` 公開失敗 | `kc_diag_shell` 公開成功 | DIAG／Factory 公開成功 | TWRP／Magisk／解鎖公開成功 |
|---|---|---|---|---|---|
| 701KC | 無公開；**本機第二階段唯讀成功（本地）** | 無公開失敗 | 無 | 無 | 無 |
| 702KC | 無 | 無 | 無 | 無 | 無 |
| 703KC | 無 | 無 | 無 | 無 | 無 |
| KYF31 | 無 | 無 | 無 | 無 | 無（JTech 僅稱想 root） |
| 901KC | 無 | 無 | 無 | 無 | 無 |

> 結論：**這四個型號在公開網路均沒有 `kyocera-edl`／`kc_diag_shell` 的成功或失敗報告**；唯一成功紀錄是本地 701KC 的 EDL 唯讀（第二階段）。`kc_diag_shell` 的公開 README 也沒列任何測試型號，僅說明 Snapdragon 限定與需重啟。

### 4.6 701KC 專屬 TWRP／Magisk／EDL loader／Firehose programmer／factory firmware 檢查

| 項目 | 是否存在 701KC 專屬版本 | 依據 |
|---|---|---|
| TWRP | **無** | 官方 TWRP Kyocera 頁無 701KC；GitHub 無 701KC device tree；`j4ln` TWRP 只建 902KC |
| Magisk 修補包／教學 | **無** | 無 701KC boot.img dump／patch 流程；Magisk 官方不提供機型專屬映像；需先有可解鎖 bootloader 與可 dump boot 的 recovery |
| EDL loader／tool | 無 701KC 專屬；**通用 `kyocera-edl` 本地已可唯讀操作 701KC** | 本地 `kyocera-edl` 原始碼無機型表；本機第二階段 `info`/`dump` 成功；但無公開 701KC 測試 |
| Firehose programmer（`.mbn`／`.elf`） | **無 701KC 專屬公開 programmer** | `kyocera-edl` 不使用 Firehose，而是 Kyocera Sahara vendor 命令；公開網路無 701KC 9008／Firehose 紀錄 |
| Factory firmware（完整原廠映像） | **無公開** | 只有 SoftBank／Kyocera 更新公告與 OTA 版本資訊；無完整 eMMC／factory image；本地備份為本機自行 dump（第二階段） |
| `chkcode`／`chkcode_unlock.img` | 只有 BX2（A101KC）與 902KC 相關；**無 701KC 版本** | note BX2 連結 `KY21L-ST100/chkcode_unlock.img`；j4ln 902KC 流程未提 chkcode 解鎖映像；本地 701KC `chkcode` 分區為 1 MiB，第二階段報告記載全 0x00（若記載為 zero，見報告） |

> 備註：本地第二階段報告列出 `chkcode` 分區「整個分區皆為 0x00」。這與 BX2／E4810 使用 `chkcode` 映像解鎖的機制不同；不能把其他型號的 `chkcode_unlock.img` 寫入 701KC。

---

## 5. 來源總表（含 URL、作者／日期、適用型號、證據種類、實際操作、可重現性、風險）

> 證據種類代碼：**官方**＝廠商／電信／AOSP；**自述**＝作者第一人稱操作紀錄；**截圖**＝文章附圖；**程式碼**＝可稽核原始碼／repo；**論壇**＝討論區；**摘要**＝僅搜尋引擎摘要（直接抓取失敗）；**本地**＝本機唯讀採集或既有報告。
> 「可重現」是對該來源**指定型號**而言，不代表對 701KC 可重現。

| ID | 原始 URL | 標題／作者／日期 | 適用型號 | 證據種類 | 實際操作證據 | 可重現性 | 風險／限制 | 判定 |
|---|---|---|---|---|---|---|---|---|
| C01 | https://j4ln.com/blog/unlocking-and-rooting-the-kyocera-digno-keitai-3-902kc/ ；本機副本 `Docs/Unlocking and Rooting the Kyocera DIGNO Keitai 3 (902KC).md` | 〈Unlocking and Rooting the Kyocera DIGNO Keitai 3 (902KC)〉／j4ln／2026-06-05 | **902KC**（內文列 902KC/903KC/904KC；實測 902KC） | 自述＋截圖＋程式碼（TWRP repo/CI） | **有（902KC）**：SD `FASTBOOT`（`DEVKEYDL`）→ `fastboot oem unlock-go` → erase/format userdata/cache → `fastboot boot recovery.img` → dump boot → Magisk patch → `fastboot flash boot` | 高（902KC，需 SD 卡、TWRP、Magisk） | 解鎖清資料；刷錯 boot/recovery 變磚；SBL OEM SAHARA 段落為推測；**非 701KC/901KC** | **902KC 已確認；701KC/901KC 不可套用** |
| C02 | https://github.com/j4ln/Action-TWRP-Builder-Kyocera_902KC ；https://github.com/j4ln/android_device_kyocera_902KC | TWRP build repo／j4ln／未標日期 | 902KC | 程式碼＋CI 產物 | 有建置流程與 Releases；作者在 C01 使用 | 可稽核（902KC only） | 僅 902KC；刷 902KC recovery 到 701KC 會失敗／變磚 | **902KC 已確認；其他未確認** |
| C03 | https://note.com/kailua26_dev/n/n23253785bb33 | 〈DIGNO BX2のbootloader unlock〉／kailua／2026-11-29（搜尋結果顯示） | **DIGNO BX2（A101KC）** | 自述＋截圖＋檔案下載連結 | **有（BX2）**：OEM unlocking 啟用後 `fastboot flashing unlock` 仍 `FAILED (remote: 'Flashing Unlock is not allowed')`；SD `FASTBOOT`（`KY21L-ST100/FASTBOOT`）→ `fastboot flash chkcode chkcode_unlock.img` → `fastboot flashing unlock` → 刷回 `chkcode.img` | 僅 BX2（需專屬檔案） | 寫 `chkcode`、解鎖清資料、變磚；**不是 901KC/701KC** | **BX2 已確認；901KC/701KC 不可套用** |
| C04 | https://github.com/coara-chocomaru/kyocera-edl ；本機 `stage2/kyocera-edl-main/` | `kyocera-edl`／coara-chocomaru／commits 2026-10-21～2026-12-20；2026-12-20 封存 | 未列機型（Kyocera Qualcomm EDL `0482:0a7f`）；**本機 701KC 唯讀成功** | 程式碼＋本地日誌 | 701KC：本地 `info`（SecureBoot OFF、41 分區）／`dump --full` 成功；公開無 701KC 測試 | 工具可重現；701KC 需 SD 觸發／WSL+usbipd／EDL 驅動 | 含 `flash`/`erase`/`--clear-wp` 等破壞性命令；無 boot0/boot1/RPMB；無機型表；封存 | **工具存在已確認；701KC 唯讀本地已確認；其他機型未確認** |
| C05 | https://github.com/coara-chocomaru/kc_diag_shell ；`mode.md` | `kc_diag_shell`／coara-chocomaru／2026-12-20 封存 | 未列機型；Snapdragon 限定 | 程式碼／README | 無 701KC/702KC/703KC/KYF31 報告；會讀寫 Factory flag、`kcpermissive=0x04`、需重啟 | 未確認（需 diag 模式） | **非唯讀**：改 flag、改 SELinux、重啟；可能影響 OTA／認證；風險高 | **未確認（且不建議直接嘗試）** |
| C06 | https://github.com/5E7EN/Kyocera-Diag-Interface | `Kyocera-Diag-Interface`／5E7EN（作者署名）／未取得日期 | **E4610、E4810、C7642**（C7642 Android 5.1.1） | 程式碼＋README | 有（測過 E4610/E4810/C7642）；C7642 用 `##DIAG#`+MSL | 可重現（需 diag 驅動） | 警告鎖定 bootloader 下寫 `/system` 會變磚；未測 701KC 等 | **E4610/E4810 已確認；701KC/702KC/703KC/KYF31 未確認** |
| C07 | https://jtechforums.org/t/kyocera-e4810-bootloader-unlock-and-root-guide/6167 | 〈Kyocera E4810: bootloader unlock and root guide〉／JTech Forums／未取得日期 | **E4810/E4810NC** | 論壇教學＋使用者回報（摘要） | 有（E4810）：signed `magic-aboot.mbn` → `fastboot oem unlock` → erase `chkcode` → Magisk patch `boot_a/boot_b` | E4810 可重現（需專屬 aboot） | 清資料、bootloop／brick 回報；**非 701KC/901KC**；直接抓取 403，僅摘要 | **E4810 已確認；701KC/901KC 不可套用** |
| C08 | https://jtechforums.org/t/can-you-unlock-and-root-kyocera-e4810/4227?page=9 ；`?page=11` | 〈Can you unlock and root Kyocera E4810?〉／JTech Forums／未取得日期 | E4810/E4610；頁 11 提及 **KYF31** | 論壇（摘要） | 頁 9 討論 `DEVKEYDL`/`NOTPUSH`/`CHKCODE`、`kcpermissive`/Factory flag 4；頁 11 僅稱想 root KYF31、日本版缺 CD-ROM/System Update mode；**無 KYF31 方法** | 未確認 | 直接抓取 403；不可推定 701KC/KYF31 | **未確認** |
| C09 | https://www.reddit.com/r/dumbphones/comments/1dc3h0s | 〈Rooting Kyocera 701KC or Sharp 601SH?〉／Reddit r/dumbphones／未取得日期 | 701KC、Sharp 601SH | 論壇（摘要） | 無成功；有人稱 bootloader 可解鎖但無步驟，後澄清可能指 601SH；另一人稱 `adb reboot bootloader` 只是重開機 | 未確認 | 佚名、無技術證據；直接抓取 403 | **未確認** |
| C10 | https://www.reddit.com/r/dumbphones/comments/13n2m3i | 〈Japanese phone workarounds (or, the irony of using more tech for less)〉／Reddit r/dumbphones／未取得日期 | 多款日本功能型 Android（含 701KC） | 論壇（摘要） | 無成功；摘要稱 701KC OEM unlocking 灰顯、可進 recovery 但非 bootloader | 未確認 | 直接抓取 403；僅摘要 | **未確認** |
| C11 | https://www.reddit.com/r/flipphones/comments/1waonsd ；https://www.reddit.com/r/dumbphones/comments/1waolzs | 〈Kyocera 901KC or 701KC and why?〉／Reddit／未取得日期 | 901KC vs 701KC | 論壇（摘要） | 僅美國 T-Mobile 頻段相容性討論；無 root／解鎖內容 | 未確認 | 與 root 無關 | **未確認（僅型號比較）** |
| C12 | https://www.reddit.com/r/dumbphones/comments/184f2jm | 〈Keitai Digno A203KC: Bootloader unlocked! Let's unleash the power of this phone :)〉／Reddit／未取得日期 | **A203KC**（DIGNO ケータイ4） | 論壇（摘要） | 有（A203KC）：`*` 鍵開機進 bootloader → `fastboot oem unlock`；Magisk root（部分版本需處理 vbmeta／boot） | A203KC 可重現（風險高） | MediaTek 平台，與 701KC/901KC 無關；版本差異／變磚 | **A203KC 已確認；701KC/901KC 不可套用** |
| C13 | https://www.reddit.com/r/dumbphones/comments/1ltbmhx ；https://www.reddit.com/r/dumbphones/comments/1lt9u6x | 〈Rooting/GPS tools on the A202KC/902KC/A203KC/903KC〉／〈The A202KC/902KC/A203KC/903KC Master Guide (Update)〉／Reddit／未取得日期 | A202KC、902KC、A203KC、903KC | 論壇整理（摘要） | 提及 MTK root／GPS tools；902KC 當時無 root；未含 701KC | 未確認／部分 | 僅摘要；不可推定 701KC | **未確認** |
| C14 | https://lagomor.ph/indieweb/20231205/1530-note/ | 〈Unlocking the Bootloader on the Kyocera 902KC〉／Lagomorph／2023-12-05 | 902KC | 部落格／研究 | 稱 902KC 當時無法解鎖／root；開發者設定可打開 OEM unlocking，但 bootloader 完全無法進入；Kyocera 官方稱基本手機不提供 bootloader | 未確認（已被 C01 推翻） | 歷史參考；說明「OEM 開關存在≠可解鎖」；非 701KC | **歷史參考（902KC 舊狀態）** |
| C15 | https://lagomor.ph/2023/10/digital-minimalism-kyocera-902kc/ | 〈Digital Minimalism: Kyocera 902KC〉／Lagomorph／2023-10（後續有更新） | 902KC、A202KC/A203KC | 部落格 | 稱 A202KC/A203KC 可用 MTKClient root、902KC 不能（文章後段提及 2026 更新） | 未確認 | 非 701KC；摘要為主 | **未確認（僅背景）** |
| C16 | https://github.com/saga0324/android_kernel_kyocera_afp | `android_kernel_kyocera_afp`／saga0324／未標日期 | 701KC、702KC、703KC、902KC、903KC、904KC、KYF31/KYF34/KYF37/KYF39、501KC/502KC 等 | 程式碼／README | **無 root／解鎖**；列表提供 701KC Android 5.1.1、Linux 3.10.49、SW `103.0.3010`、CAF branch、`701KC_defconfig`；902KC 為 8.1/3.18.71/`90234KC_defconfig` | 原始碼可下載編譯 | 僅 kernel source；非解鎖／root 證據 | **README 已確認；非方法** |
| C17 | https://myu10.hatenadiary.jp/entry/20190202/1549117771 | 〈ガラホ携帯「DIGNO ケータイ2(701KC)」に SbmApnGetter をインストールする〉／MYU／2019-02-02 | 701KC | 部落格操作紀錄 | **有**：設定→端末情報→ビルド番号連打→開發者→USB 除錯→`adb install SbmApnGetter.apk` 成功 | 可重現（需 APK／USB） | 非 root；無 OEM unlocking 說明；僅證明 ADB 安裝可行 | **已確認（ADB 安裝）；非 root** |
| C18 | https://lavender.5ch.io/test/read.cgi/keitai/1456195670 等 | 5ch（2ch）行動電話板多串／佚名／未取得日期 | 501KC、701KC、KYF31 等 | 論壇（摘要） | 無 root 成功；僅「root できたら最高」、ADB 應用／野良アプリ討論 | 未確認 | 摘要；無技術步驟 | **未確認** |
| C19 | https://www.software-injinia.com/2025/02/digno-kyocera-901kc-isp-pin-out-reset.html | 〈Digno kyocera 901kc ISP Pin out〉／Software Injinia／2025-02 | 901KC | 部落格（硬體 ISP） | 標題與 ISP pinout 為主；內文未取得具體步驟／成功截圖（抓取僅見熱門文章） | 未確認 | 需拆機焊接 eMMC ISP；高風險；非軟體 root／unlock | **未確認** |
| C20 | https://www.youtube.com/watch?v=nBHmAKfH0so | 〈DIGNO KYOCERA 901KC ISP PINOUT〉／YouTube／未取得日期 | 901KC | 影片（標題） | 未取得內容 | 未確認 | 硬體維修導向；非 bootloader 解鎖 | **未確認** |
| C21 | https://chimeratool.com.cn/ja/models/kyocera | ChimeraTool 対応モデル／ChimeraTool／未取得日期 | 多款 Kyocera（含 901KC） | 商業工具支援表 | 901KC 僅 `Get Info`；無 Bootloader Unlock／Factory Reset／FRP／Update Firmware | 不適用 | 商業工具；非成功證據；未見 701KC | **901KC 無解鎖支援（側面證據）** |
| C22 | https://unlocklocks.com/blog/unlock-kyocera-digno-bx-901kc/ ；https://unlocklocks.com/blog/unlock-kyocera-digno-keitai-2-701kc-702kc/ | SIM unlock 商業頁／UnlockLocks／未取得日期 | 901KC、701KC/702KC | 商業頁 | 只做 SIM／網路解鎖 | 不適用 | 與 bootloader／OEM unlocking 無關 | **排除（SIM 解鎖）** |
| C23 | https://source.android.com/docs/core/architecture/bootloader/locking_unlocking | 〈Lock and unlock the bootloader〉／Android AOSP／未取得日期 | 通用 Android | 官方 | OEM unlocking 開關只是前提；是否可解鎖取決於裝置 bootloader | 通用背景 | 不保證任何 Kyocera 型號 | **官方背景已確認** |
| C24 | https://github.com/shomykohai/kyocera-ky-42c-unlock | `kyocera-ky-42c-unlock`／shomykohai／未標日期（README 測試 112.0.0153） | **KY-42C**（DIGNO ケータイ4） | 程式碼／exploit | 有（KY-42C）：Preloader `CMD_SEND_IMAGE`/`CMD_BOOT_IMAGE` → EL3 code execution → unlock／patch／dump／write | KY-42C 可重現（開源） | MediaTek MT6761；與 701KC（MSM8909）無關；高風險 | **KY-42C 已確認；701KC 不可套用** |
| C25 | https://twrp.me/Devices/Kyocera/ | TWRP Kyocera 裝置清單／TWRP／未取得日期 | Kyocera 裝置 | 官方清單 | 無 701KC／901KC／902KC 官方 TWRP | 不適用 | 無 701KC TWRP；j4ln 為非官方 | **已確認（無 701KC 官方 TWRP）** |
| C26 | https://jtechforums.org/t/how-to-modify-the-rom-of-kyocera-phones/259 ；https://forums.jtechforums.org/t/kyocera-phones-master-thread/128 | JTech Kyocera 社群串／JTech Forums／未取得日期 | 多款 Kyocera（主要美版 E 系列） | 論壇（摘要） | 未取得 701KC/901KC 具體成功步驟 | 未確認 | 摘要；不可推定 | **未確認** |
| C27 | https://www.softbank.jp/mobile/info/personal/software/20201202-01/ ；https://www.kyocera.co.jp/prdct/telecom/office/phone/lineup/digno-bx/android10.html | DIGNO BX Android 10 更新公告／SoftBank・Kyocera／2020-12-02 | 901KC | 官方 | 無 root 資訊；證實 901KC 型號、Android 9→10、更新建置 `3.001RI`（建置號為搜尋摘要） | 不適用 | 非 root／解鎖證據 | **已確認（機型／版本）** |
| C28 | https://s-max.jp/archives/1782840.html | 〈ソフトバンク、法人向けスマホ「DIGNO BX」を発表！〉／S-MAX／未取得日期（2019-11） | 901KC | 媒體 | 901KC 2019-11-15 發售、Android Enterprise Recommended、Snapdragon 429 等 | 不適用 | 規格／型號背景 | **已確認（型號背景）** |
| C29 | https://files.project2by2.jp/misc/KY21L-ST100/ （下載來源見 C03）；Telegram/Play 相容性資料 | KY21L-ST100 檔案目錄／未知作者／未取得日期 | 與 **BX2（A101KC）／DIGNO SX2** 關聯（第三方） | 檔案下載／第三方資料庫 | 下載檔名 `FASTBOOT`、`chkcode_unlock.img`、`chkcode.img` | 未確認 | **不可用於 901KC/701KC**；提醒勿以代號混淆 | **未確認（BX2 專屬）** |
| C30 | 本地：`701KC_stage2_backup_report.md`、`stage2/logs/tool_info_try1.txt`、`stage2/logs/full_dump.log`、`stage3/main_analysis/` | 701KC 第二階段 EDL 報告／本機／2026-12-25 | 701KC | 本地操作日誌＋映像 | **有**：`NOTPUSH` → `0482:0a7f`、Sahara HELLO mode 2、SecureBoot OFF、41 分區、full dump 7,818,182,656 bytes（兩次一致）；`main_analysis` 有 `aboot.img`、`sbl1.img`、`boot_cert0.der`、`recovery_cert0.der`、`*_sigblock.bin` | 本地可重現（唯讀） | 唯讀；未寫入；boot0/boot1/RPMB 不支援；`bootwork` 每次開機/EDL 會變；含本機敏感序號／映像（勿外流） | **已確認（本地 EDL 唯讀）；解鎖／Root 未確認** |
| C31 | https://kyoex.com/... ；https://www.y2kphones.com/... ；https://item.rakuten.co.jp/... 等 | 商品／SIM 解鎖狀態頁／多家賣家／未取得日期 | 701KC、702KC、901KC | 商品頁 | 僅「SIM解鎖済み／SIMロック解除」標示；無 bootloader／root | 不適用 | 與 bootloader 解鎖無關 | **排除** |
| C32 | 4pda Kyocera 串、cryptoworld「root Kyocera」等 | 通用 root 討論／未知作者／未取得日期 | 多款 Kyocera（未標） | 論壇／低品質頁 | 無 701KC/901KC 專屬成功證據 | 未確認 | 來源品質低；不採用 | **排除／未確認** |
| C33 | C01 文章末段（`highly likely Kyocera ships this functionality across their other Qualcomm devices`） | j4ln／2026-06-05 | 推測為 Kyocera 其他 Qualcomm 裝置 | 自述推測 | 無 701KC 實測；作者稱另文將說明 SBL 反編譯與 OEM SAHARA debug 協定 | 未確認 | 推測語句；不可當 701KC 證據 | **未確認（推測）** |
| C34 | https://www.reddit.com/r/flipphones/comments/1lrodew | 〈Original developer for some special things here…〉／Reddit／2025-07（C01 提及） | 902KC | 論壇（C01 轉述） | 無公開步驟；C01 稱「allegedly sharing their success」 | 未確認 | 傳聞；已被 C01 的 2026 公開指南取代 | **未確認（傳聞）** |

### 5.1 搜尋中出現但**不採用**的說法

- **「901KC 有 OEM unlocking 選項，所以 701KC 也能用同一方法」**：不採用。找不到 901KC 專屬原始出處；即使有開關，也不等於 bootloader 可解鎖（見 C14 對 902KC 的舊紀錄）。
- **「DIGNO BX2 的 `chkcode_unlock.img` 可以解鎖 901KC／701KC」**：不採用。BX2=A101KC，檔案與 bootloader 簽章為 BX2 專屬；`KY21L-ST100` 路徑亦非 901KC。
- **「902KC 的 SD `FASTBOOT` 觸發／`fastboot oem unlock-go` 可用於 701KC」**：不採用。C01 只涵蓋 902KC/903KC/904KC（且 TWRP 只 902KC）；701KC 是不同世代，無實測。
- **「Kyocera 全系列都有 OEM SAHARA debug 協定」**：C01 僅為 `highly likely` 推測，未發表；對 701KC 未確認。
- **「`kyocera-edl` 支援 701KC／702KC／703KC／KYF31」**：公開 README／mode.md 無機型表、無測試紀錄。**僅本地 701KC 唯讀成功**；其餘未確認。
- **「`kc_diag_shell` 可用於 701KC」**：工具未列機型、無公開測試；且會寫 Factory flag／改 SELinux／需重啟，非唯讀，**不可在無備份方案下嘗試**。
- **「901KC 的 ISP pinout 可用來 root」**：ISP 是硬體 eMMC 讀寫／維修路線，需拆機焊接；與軟體 bootloader 解鎖／Magisk 不同；無成功步驟證據。
- **「某商業工具支援 901KC，所以可解鎖」**：ChimeraTool 對 901KC 僅 `Get Info`；unlocklocks 等是 SIM 解鎖，非 bootloader。
- **「A203KC／KY-42C／E4810 的 root 方法可推及 701KC」**：平台／市場／簽章不同（MediaTek vs Qualcomm、美版 vs 日版），不採用。
- **「KYF31 與 701KC 同為 MSM8909／Android 5.1.1，所以方法相同」**：無任何 KYF31 成功證據；同平台不等於同韌體／簽章，不採用。

---

## 6. 風險評估

### 6.1 解鎖清資料

- 任何可行的 bootloader 解鎖（若未來找到 701KC 路徑）通常會清除 `userdata`／`cache`，並可能因加密設定而無法保留資料。C01（902KC）與 C03（BX2）都明確要求先備份、解鎖後會初始化。
- 701KC 本地目前 `ro.crypto.state=unencrypted`（第一階段），但解鎖仍可能清資料；且第二階段已有完整唯讀備份，可用於事後比對／還原（唯讀備份不等於可開機還原）。

### 6.2 變磚風險

- **寫錯 boot／recovery／aboot／sbl／chkcode**：可能無法開機、無法進 Android，甚至無法進 EDL。C01、C03、C07 均有失敗／變磚警告。
- **EDL 寫入**：`kyocera-edl` 的 `flash`／`erase` 可改寫 GPT 與任意分區；本機 GPT primary/backup CRC 已不一致（第二階段），若工具或人為重寫 GPT，可能改變原廠分區佈局、破壞開機。
- **`--clear-wp`（0xAB）**：會解除寫入保護；第二階段已知 `modem` attr bit 60 為 read-only，若清除保護後寫入錯誤數據，可能影響基帶／IMEI／RF 校正，甚至不可回復。
- **`chkcode` 分區**：本地第二階段報告顯示 701KC `chkcode` 全為 0x00；寫入其他型號的 `chkcode_unlock.img` 可能破壞 bootloader 判定。
- **SD 觸發卡殘留**：第二階段提醒 `NOTPUSH` 仍留在 microSD；若日後插回同卡，可能再次進入 EDL（或未知模式）。操作後應移除／刪除觸發檔。

### 6.3 保固、法律與認證

- Kyocera／au 取扱説明書（KYF31/KYF34/KYF39 等）明載：改造品不保證修理、可能違反技術基準（無線電法）；日本官方亦提醒不要分解／改造。
- Bootloader 解鎖、刷機、改 SELinux／Factory flag 可能使保固失效、影響 OTA、SafetyNet／Play Integrity（較新機型）與企業 MDM 相容性。
- 701KC 為 SoftBank 法人／個人流通的中古機，解鎖後轉售價值與後續 OTA 風險需自行承擔。
- 本階段未執行任何裝置操作，以上為風險分析，不是操作建議。

### 6.4 簽章／SecureBoot／防滾降

- 本地 EDL `info` 顯示 **SecureBoot = OFF**（701KC）；但 `stage3/main_analysis` 存在 `boot_cert0.der`、`recovery_cert0.der`、`boot_sigblock.bin`、`recovery_sigblock.bin`，且 Android build 為 `user`／`release-keys`。**SecureBoot OFF 不等於 bootloader 已解鎖，也不等於可刷入非簽章 boot/recovery**；Android verified boot／aboot 簽章驗證是否啟用，需由 `aboot` 分析線確認（本報告不宣稱）。
- 701KC 沒有 OEM unlocking 選項（已知條件）；aboot 是否硬編碼禁止 `fastboot flashing unlock`／`oem unlock`，未驗證。
- **防滾降（anti-rollback）**：目前無 701KC 公開資料。701KC 已知建置線索 `102.0.2900`（本地）→ `103.0.3010`（kernel repo 表）→ `104.0.3017`（二手商品頁提及 2021-02 更新，未確認）。隨意降級 bootloader／sbl／aboot 可能觸發防滾降或簽章錯誤而變磚；在未確認前 **不可降級刷寫**。
- 901KC（SDM429、Android 9/10）的 SecureBoot／anti-rollback 狀態未調查；不同 SoC 世代，風險未知。

### 6.5 DIAG／Factory flag 修改

- `kc_diag_shell` 會把 Factory Mode flag 寫成 `0x04`（`kcpermissive`），並要求重啟才能取得完整 shell；`mode.md` 需改 `persist.vendor.qfunc.mode` 或 `sys.usb.config`。這些都是**狀態修改**，可能：
  - 使 SELinux 變 permissive（降低系統防護）；
  - 影響開機流程／OTA／企業政策／硬體認證；
  - 寫錯 flag 後無法進入正常模式或無法還原（工具雖有 JSON 備份／`--restore`，但未在 701KC 驗證）；
  - 與 `kyocera-edl` 的 SD 觸發／EDL 模式互相影響。
- 在取得 **701KC 專屬** 的 flag 讀取、寫入與還原驗證之前，不應把 `kc_diag_shell` 當成唯讀調查工具；本階段亦無執行。

### 6.6 跨型號刷機風險

- 902KC TWRP／boot.img／Magisk patched boot、BX2 `chkcode_unlock.img`、E4810 `magic-aboot.mbn`、A203KC／KY-42C 的 MediaTek 流程、901KC ISP pinout 都**不能**套到 701KC（反之亦然）。
- 即使同為 MSM8909 + Android 5.1.1（702KC/703KC/KYF31/KYF34/KYF39），bootloader 簽章、分區大小、GPT、modem／persist 內容與型號字串不同；刷錯會導致不開機、IMEI 遺失、無法註冊網路。
- 901KC 與 701KC 連 Android 版本（9/10 vs 5.1.1）、SoC（SDM429 vs MSM8909）與形態（直板智慧型 vs 掀蓋功能型）都不同；任何 901KC 檔案都不能給 701KC，反之亦然。

---

## 7. 最終結論與後續建議（唯讀）

1. **701KC：公開歷史上沒有已驗證的解鎖、Root、TWRP、Magisk、EDL loader、Firehose programmer 或 factory firmware 方法。** 唯一已確認可行的是**本地第二階段的 Kyocera EDL 唯讀存取**（SD `NOTPUSH`、`0482:0a7f`、SecureBoot OFF、完整 dump）。這證明 701KC 的 SD 觸發子系統存在，但不證明 `FASTBOOT`／`CHKCODE`／`NOTPSEDL` 可用，也不證明 bootloader 可解鎖。
2. **901KC：公開歷史上沒有已驗證的解鎖、Root、Recovery 方法。** 「901KC 教學所述 OEM unlocking」**查無可稽核的公開原始出處**，列為未確認；最可能是與 DIGNO BX2（A101KC）或 902KC 混淆。901KC 僅有 SIM 解鎖商業頁、硬體 ISP pinout 與 ChimeraTool `Get Info` 等級資料。
3. **最可信來源**：
   - 902KC：`j4ln`（2026-06-05）＋ TWRP repo＋本機全文副本（902KC 已確認）。
   - 701KC EDL：`701KC_stage2_backup_report.md`（本地已確認唯讀）。
   - 工具：`coara-chocomaru/kyocera-edl`、`kc_diag_shell`（原始碼已確認；無 701KC 公開驗證）。
   - 701KC/901KC 負面證據：Reddit `1dc3h0s`、`13n2m3i`（摘要；未確認）。
4. **後續（唯讀）**：
   - 若仍要推進 701KC 研究，應先由靜態分析確認 `aboot` 是否允許 fastboot／解鎖命令、`sbl1` 是否支援 `FASTBOOT`／`CHKCODE`／`NOTPSEDL` 觸發；在未經密碼學與風險評估前，不應嘗試 `FASTBOOT`／`CHKCODE` 觸發卡或任何寫入。
   - 若要測試 `kc_diag_shell` 或 EDL 寫入，必須先有可還原的完整備份（本地第二階段已有唯讀 dump，但 boot0/boot1/RPMB 與 GPT 修復策略仍缺）與明確授權；本階段禁止且未執行。
   - 若要確認 901KC，需找到實機／可信持有者的 `getprop`、開發者選項截圖、`fastboot devices`／`fastboot getvar all` 等唯讀輸出；目前無公開資料。

---

## 8. 附錄

### 8.1 已搜尋關鍵字（節錄）

- 701KC：`701KC root`、`701KC unlock`、`701KC bootloader`、`701KC fastboot`、`701KC EDL`、`701KC TWRP`、`701KC Magisk`、`701KC 改造`、`701KC リカバリ`、`701KC ファストブート`、`701KC ファームウェア`、`DIGNO ケータイ2 root化`、`DIGNO ケータイ2 EDL`、`DIGNO ケータイ2 改造`、`701KC OEMロック解除`、`701KC 5ch`、`701KC XDA JTech GitHub`
- 901KC：`901KC OEM unlocking`、`901KC unlock bootloader`、`901KC root`、`901KC fastboot`、`901KC EDL`、`901KC TWRP`、`901KC 改造`、`DIGNO BX OEM unlocking`、`DIGNO BX root`、`DIGNO BX bootloader`、`DIGNO BX EDL`、`901KC 解鎖`、`京瓷 901KC 解锁`、`901KC ISP pinout`
- 比較／工具：`903KC 904KC root`、`A202KC MTKClient`、`A203KC bootloader unlock`、`KYF31 root`、`KYF34 KYF39 root`、`E4810 bootloader unlock root`、`coara_choco FASTBOOT`、`kyocera-edl 701KC 702KC 703KC KYF31`、`kcpermissive Kyocera`、`##DIAG# Kyocera`、`Kyocera-Diag-Interface`、`j4ln SBL SAHARA`

### 8.2 存取限制

- Reddit（`reddit.com`、`old.reddit.com`、`api.reddit.com`）：直接抓取 403；僅能使用 web_search 摘要，全部列為「摘要／未確認」。
- JTech Forums（`jtechforums.org`、`forums.jtechforums.org`）：403；僅摘要。
- `twrp.me/Devices/Kyocera/`：JavaScript 動態頁，抓取只取得外框；以搜尋摘要與其他來源交叉確認「無 701KC 官方 TWRP」。
- `note.com` 的 kailua BX2 文章、`lagomor.ph` 文章、`myu10.hatenadiary.jp`、`github.com` raw／API、`tamacoin.net`、`chime...` 等可正常讀取。
- GitHub API 搜尋 `701KC OR 901KC OR kyocera edl` 回傳 5,317 筆但多為無關 `edl` 專案（Electron／alignment 等）；未發現 701KC/901KC 專屬 root/TWRP 專案。
- 本報告未取得任何實機操作證據（除引用本地第二階段已存在日誌）；本階段嚴格唯讀。

### 8.3 證據檔清單（`stage3/c_analysis/`）

- `README.md`：目錄索引、範圍、限制、證據等級定義
- `sources.md`：完整來源表（與主報告第 5 節對應，含更詳細摘錄）
- `sources.json`：同上之結構化 JSON（供程式處理）
- `701kc_findings.md`：701KC 逐項證據與判定
- `901kc_findings.md`：901KC／OEM unlocking 來源追查詳細紀錄
- `model_comparison.md`：型號比較與不可套用原因
- `tools_diag_edl.md`：`kyocera-edl`／`kc_diag_shell`／`Kyocera-Diag-Interface`／`kcpermissive`／Factory Mode 詳細
- `risk_assessment.md`：風險評估詳細
- `search_log.md`：查詢與存取紀錄
- `local_refs.md`：本地檔案引用與不修改聲明

> 本報告與 `stage3/c_analysis/` 均為新增檔案；未修改 `701KC_sources.md`、`701KC_system_report.md`、`701KC_stage2_backup_report.md`、`Docs/`、`backups/` 或任何既有報告。
