# 901KC（DIGNO BX）查證與 OEM unlocking 來源追查

- 調查日期：2026-12-25
- 對象：Kyocera **DIGNO BX 901KC**（SoftBank／法人向け，2019-11-15 發售）
- 本階段未執行任何裝置操作；本檔整理公開文獻與搜尋結果。

## 1. 型號釐清（重要）

| 名稱 | 型號 | 平台／OS | 備註 |
|---|---|---|---|
| **DIGNO BX** | **901KC** | Snapdragon 429、Android 9 → 10 | 本節對象；直板智慧型手機 |
| DIGNO BX2 | **A101KC** | Android 10/11？ | **不是 901KC**；有 note.com 解鎖文章（C03） |
| DIGNO ケータイ2 | 701KC／702KC／703KC | MSM8909、Android 5.1.1 | 本案 701KC；與 901KC 完全不同 |
| DIGNO ケータイ3 | 902KC／903KC／904KC | msm8909/8x09、Android 8.1 | j4ln 解鎖／Root 指南對象（C01） |

- C03 的 note 文章下載路徑為 `files.project2by2.jp/misc/KY21L-ST100/...`；第三方資料庫把 `KY21L-ST100` 對應到 BX2／DIGNO SX2，不是 901KC（C29，未確認）。
- 901KC 官方：Android 9 出廠，2020-12-02 提供 Android 10 更新（建置 `3.001RI`；SoftBank 公告／Kyocera 頁，C27）；2019-11-15 發售（S-MAX，C28）。

## 2. 901KC 解鎖／Root／Recovery 搜尋結果

| 主題 | 結果 | 判定 |
|---|---|---|
| `901KC root`／`DIGNO BX root`／`901KC 改造` | 無 901KC 專屬 root 教學、無 Magisk／SuperSU／KingRoot 成功報告 | **未確認（無成功證據）** |
| `901KC bootloader`／`901KC unlock`／`DIGNO BX OEM unlocking` | 無 901KC 專屬解鎖步驟或截圖；結果多為 SIM 網路解鎖商業頁（unlocklocks、expressunlocks、mobileunlocks）與商品頁 | **未確認（無方法）** |
| `901KC fastboot`／`901KC EDL`／`901KC TWRP` | 無 901KC fastboot／EDL／TWRP 紀錄；無 901KC device tree／kernel 解鎖 repo | **未確認（無公開資料）** |
| GitHub `901KC` | 僅裝置資料庫／CSV 型號字串；無 root／TWRP／unlock repo | **未確認** |
| ChimeraTool（C21） | 型號表列 `Kyocera Digno Bx 901KC`，支援功能只有 `Get Info`；**無 Bootloader Unlock／Factory Reset／FRP** | 商業工具未宣稱可解鎖（側面證據） |
| 硬體 ISP（C19、C20） | `software-injinia`（2025-02）標題〈Digno kyocera 901kc ISP Pin out〉；YouTube〈DIGNO KYOCERA 901KC ISP PINOUT〉；為 eMMC ISP 飛線／硬體讀寫，非軟體解鎖；內文未取得步驟／成功截圖 | **未確認（硬體維修路線，高風險）** |
| Reddit `1waonsd`／`1waolzs`（C11） | 901KC vs 701KC 僅討論美國 T-Mobile 頻段相容性；無 root／解鎖內容 | **未確認（無關）** |

## 3. 「901KC OEM unlocking」來源追查

### 3.1 追查方法

- 以中／日／英文查詢：`"901KC" "OEM unlocking"`、`"901KC" "OEM unlock"`、`"901KC" "OEMアンロック"`、`"901KC" "OEMロック解除"`、`"901KC" "developer options"`、`"901KC" "開発者向けオプション"`、`"DIGNO BX" "OEM unlocking"`、`901kc oem解锁 bootloader`、`京瓷 901KC 解锁 root 教程`
- 搜尋範圍：Reddit（含 r/dumbphones、r/flipphones）、JTech Forums、Google 支援社群、GitHub、note、Qiita、5ch、日文部落格、中文站點、商業解鎖頁
- 結果：**找不到任何 901KC 專屬教學、貼文、影片說明或截圖**提到 901KC 有 OEM unlocking 選項或提供其操作步驟／成功證據。

### 3.2 最接近的公開資料（但都不是 901KC）

#### A. DIGNO BX2（A101KC）— note.com／kailua（2026-11-29，C03）

- 文章標題：〈DIGNO BX2のbootloader unlock〉
- 內容摘要（原文日文，本檔為意譯）：
  - 一般 Android（如 Pixel）可在開發者選項啟用「OEMアンロック」後執行 `fastboot flashing unlock`。
  - 但京セラ端末執行 `fastboot flashing unlock` 會失敗：
    `FAILED (remote: 'Flashing Unlock is not allowed')`
  - 解法：
    1. 在 FAT32 SD 卡根目錄放 `FASTBOOT`（下載：`https://files.project2by2.jp/misc/KY21L-ST100/FASTBOOT`）
    2. 插卡重開 → 進入 bootloader 畫面
    3. `fastboot flash chkcode chkcode_unlock.img`（下載：`.../KY21L-ST100/chkcode_unlock.img`）
    4. `fastboot flashing unlock` → 選擇 `UNLOCK THE BOOTLOADER`
    5. 解鎖完成後裝置初始化並回到 bootloader；此時無法開機，需刷回原廠 `chkcode.img`（`.../KY21L-ST100/chkcode.img`）
    6. `fastboot reboot`
  - 文末 Credits：SD 卡 `FASTBOOT` 路徑由 `コアラ@(ララ丸)`（`https://x.com/coara_choco`）發現。
  - 提醒：SD 卡可留作日後變磚時進 bootloader 救援。
- **關鍵**：這是 **BX2（A101KC）** 專屬，不是 901KC，也不是 701KC。其「OEM unlocking 啟用後仍被拒絕」的敘述，與「901KC 有 OEM unlocking 教學」的傳聞最可能混淆來源之一。

#### B. 902KC — j4ln（2026-06-05，C01）

- 文章標題：〈Unlocking and Rooting the Kyocera DIGNO Keitai 3 (902KC)〉
- 流程要求：`Settings > More settings > Developer options > OEM unlocking` 啟用；SD 卡建 `FASTBOOT` 檔（內容 `DEVKEYDL`）；插卡重開進 fastboot；`fastboot oem unlock-go`；清 userdata/cache；用 TWRP dump boot.img；Magisk patch；`fastboot flash boot`。
- **關鍵**：這是 **902KC**，標題與內文均非 901KC；TWRP／boot.img 均為 902KC 專屬。

#### C. 902KC 舊紀錄 — lagomor（2023-12-05，C14）

- 文章〈Unlocking the Bootloader on the Kyocera 902KC〉稱：902KC 可在開發者設定打開 OEM unlocking，但 bootloader 完全無法進入；Kyocera 官方回覆基本手機不提供 bootloader。此紀錄說明「有 OEM 開關」不等於可解鎖，且該文已被 2026 j4ln 對 902KC 的公開流程取代。

### 3.3 來源判定

- **「901KC 教學所述 OEM unlocking」無法追溯到任何可稽核的公開原始出處** → **未確認**。
- 可能解釋（依可能性排列，皆未證實）：
  1. 與 **DIGNO BX2（A101KC）** note 文章混淆（該文詳細提到 OEM unlocking 與 `fastboot flashing unlock` 失敗，且有 SD `FASTBOOT`／chkcode 流程）。
  2. 與 **902KC** j4ln 指南混淆（該指南要求先啟用 OEM unlocking）。
  3. 將「SIM 解鎖」商業頁誤認為「OEM／bootloader 解鎖」。
  4. 來自未索引的影片、賣家說明或封閉社群。
- **不可**把此說法當成 901KC 或 701KC 可解鎖的依據；也不能把 BX2 的 `FASTBOOT`／`chkcode_unlock.img` 套到 901KC（不同型號，可能變磚）。

## 4. 901KC 判定總結

| 能力 | 判定 |
|---|---|
| 公開已驗證 Bootloader 解鎖 | **未確認（無公開方法）／不可行（現有資料）** |
| 公開已驗證 Root／Magisk | **未確認（無公開方法）** |
| 公開已驗證 TWRP／Recovery | **未確認（無公開方法）** |
| 公開 fastboot／EDL 入口 | **未確認（無公開資料）** |
| 901KC OEM unlocking 選項／教學 | **未確認（查無公開原始出處）** |
| 商業工具支援 | ChimeraTool 僅 `Get Info`（無解鎖功能） |
| 硬體 ISP pinout | 有標題／影片，但無詳細成功證據；需拆機焊接，高風險；非軟體解鎖 |
| 可套用 902KC／BX2／701KC 方法 | **不可行（型號／平台／簽章不同）** |

## 5. 引用來源

- C01、C03、C11、C14、C19、C20、C21、C22、C23、C27、C28、C29（詳見 `sources.md`）
