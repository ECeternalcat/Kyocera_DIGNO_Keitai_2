# 風險評估（701KC／901KC／跨型號）

- 調查日期：2026-12-25
- 本檔為分析，不是操作指引；本階段未執行任何裝置操作。

## 1. 解鎖清除資料

- 若未來找到 701KC 或 901KC 的 bootloader 解鎖方法，解鎖通常會清除 `userdata`／`cache` 並可能使加密資料無法還原（C01 902KC、C03 BX2 均如此）。
- 701KC 本地目前 `ro.crypto.state=unencrypted`（第一階段），但仍可能因解鎖流程執行 factory reset。
- 本地第二階段已有完整唯讀 User Area 備份（`backups/701KC_full_emmc_20261225.img`），但「有完整 dump」不等於「可還原開機」：bootloader 簽章、GPT primary/backup 不一致、RPMB、裝置唯一金鑰（keystore/modemst/persist）都會影響還原。

## 2. 變磚風險

| 操作 | 風險 | 說明 |
|---|---|---|
| 刷入非 701KC 的 boot／recovery／aboot／sbl | **極高** | 型號／簽章不符 → 無法開機、無法進 recovery/EDL |
| 套用 902KC TWRP／boot.img／Magisk patched boot | **極高** | 902KC 專屬；C01 已警告清資料與刷錯風險 |
| 套用 BX2 `chkcode_unlock.img` | **極高** | A101KC 專屬；寫錯 `chkcode` 可能使 bootloader 判定失敗 |
| 套用 E4810 `magic-aboot.mbn` | **極高** | E4810 專屬 signed aboot；701KC 無對應版本 |
| EDL `flash --full`／`erase` | **高** | 改寫整顆 eMMC／任意分區；可能覆蓋 GPT、modem、persist、keystore |
| EDL `--clear-wp`（`0xAB`） | **高** | 解除寫入保護；第二階段已知 `modem` attr bit 60 為 read-only，誤寫可能影響 RF／IMEI |
| 重寫 GPT | **高** | 本地 GPT primary/backup CRC 已不一致；`parted`/`gdisk` 自動修復可能改變原廠佈局 |
| `kyocera-edl` `verify`／`dump` | 低（唯讀） | 但需進入 EDL（重開機、SD 觸發），會寫 `bootwork` 日誌（第二階段觀察） |
| `kc_diag_shell` 寫 Factory flag | **中高** | 改 `kcpermissive=0x04`、需重啟、改 SELinux；寫錯／失敗可能無法正常開機或還原 |
| DIAG 工具寫 `/system` 或 verified 分區 | **高** | C06 明載鎖定 bootloader 下會變磚 |
| SD 觸發卡殘留 | **中** | 第二階段提醒 `NOTPUSH` 仍在卡上；插回可能再次進 EDL（或意外模式） |
| 硬體 ISP（拆機飛線） | **高** | 需焊接 eMMC 線路；可能損壞主機板；901KC 的 ISP pinout 無 701KC 對應 |

## 3. 保固、法律與認證

- Kyocera／au 取扱説明書（KYF31/KYF34/KYF39 等）明載：改造品不予修理、可能違反技術基準（無線電法）；官方提醒勿分解／改造。
- Bootloader 解鎖／刷機／改 SELinux 可能：
  - 使原廠保固失效；
  - 影響 OTA 更新能力（部分機型 OTA 需原廠 boot/系統狀態）；
  - 影響 SafetyNet／Play Integrity／企業 MDM（較新版 Android 更敏感；701KC Android 5.1.1 無此機制，但仍有保固／合法性問題）；
  - 降低轉售價值與後續維修可行性。
- 日本市場的 SIM 解鎖（網路解鎖）與 bootloader 解鎖不同，商業 SIM 解鎖頁不涉及本報告的技術風險。

## 4. 簽章／SecureBoot／Verified Boot

- 701KC 本地 EDL `info` 顯示 **SecureBoot = OFF**；但：
  - SecureBoot OFF 不等於 bootloader 已解鎖，也不等於可刷入非簽章 boot/recovery；
  - 本地 `stage3/main_analysis/` 存在 `boot_cert0.der`、`recovery_cert0.der`、`boot_sigblock.bin`、`recovery_sigblock.bin`（其他分析線抽取）；Android build 為 `user`／`release-keys`；
  - `aboot` 是否仍驗證 boot/recovery 簽章、是否拒絕 `fastboot oem unlock`／`flashing unlock`，需由 `aboot` 分析線確認；本報告不宣稱已驗證。
  - 701KC 無 OEM unlocking 選項（已知條件），可能是 UI 未提供或 bootloader 不支援解鎖命令。
- 901KC（SDM429、Android 9/10）的 SecureBoot／verified boot／OEM unlocking 狀態未調查；不能以 701KC 的 SecureBoot OFF 推定 901KC。

## 5. 防滾降（anti-rollback）與版本風險

- 701KC 已知版本線索：
  - 本地 `102.0.2900`（2018-07-12 建置；SoftBank 2018-08-21 公告）
  - kernel repo 表列 `103.0.3010`（2019-05-23）
  - 二手商品頁提及 `104.0.3017`（2021-02-16 更新；未逐頁確認）
- 無公開 anti-rollback／fuse 資訊；隨意降級 `sbl1`／`aboot`／`tz`／`rpm`／`boot` 可能觸發簽章或防滾降檢查而變磚。
- 在未確認 anti-rollback 與原廠完整映像前，**不可降級刷寫**。
- 701KC 本地 GPT primary/backup CRC 不一致（第一階段 dmesg 已確認）；任何寫入 GPT 的操作都可能改變分區佈局或開機結果。

## 6. DIAG／Factory flag 修改

- `kc_diag_shell`：
  - 讀 Factory Mode flag（`0x20C1`）、備份 JSON、寫 `0x04`（`0x20C0`）、要求重啟才取得完整 root shell（`0x2081`）；
  - 可能使系統以 `androidboot.mode=kcpermissive` 開機（SELinux permissive，JTech E4610 討論旁證）；
  - 風險：降低系統防護、影響 OTA／企業政策／認證、flag 寫錯或未還原導致無法正常開機；
  - 工具雖提供 `--restore`，但未在 701KC 驗證；`mode.md` 需改 `persist.vendor.qfunc.mode`／`sys.usb.config`，依 `init.kc.usb.rc`，不同韌體可能無效或造成 USB 模式異常。
- 建議：無 701KC 專屬 flag 讀寫／還原驗證與完整備份前，不應嘗試；本階段禁止且未執行。

## 7. 跨型號刷機風險

- 不可互刷清單：
  - 902KC TWRP／boot.img／Magisk patched boot → 701KC／901KC
  - BX2 `chkcode_unlock.img`／`FASTBOOT` 檔 → 901KC／701KC（`FASTBOOT` 檔內容同為 `DEVKEYDL`，但解鎖流程與 `chkcode` 映像為 BX2 專屬）
  - E4810 `magic-aboot.mbn`／chkcode 流程 → 701KC
  - A202KC／A203KC／KY-42C 的 MediaTek boot.img／DA／scatter → 701KC（平台不同）
  - 901KC ISP pinout → 701KC（不同 SoC／eMMC／電路板）
  - 702KC／703KC／KYF31／KYF34／KYF39 的任何假設或未驗證映像 → 701KC
- 即使同為 MSM8909 + Android 5.1.1，bootloader 簽章、分區大小、GPT、modem/persist 內容、型號字串不同；刷錯可能導致不開機、IMEI 遺失、無法註冊網路。
- 901KC 與 701KC 的 Android／SoC／形態皆不同；任何 901KC 檔案都不能給 701KC，反之亦然。

## 8. 風險總結

| 風險類別 | 701KC | 901KC |
|---|---|---|
| 解鎖清資料 | 若未來解鎖：是 | 若未來解鎖：是 |
| 變磚 | 刷錯 boot/recovery/aboot/chkcode、EDL 寫入/GPT、DIAG flag | 套用 BX2/902KC 檔案、未知 fastboot/EDL 操作、ISP 焊接 |
| 保固／認證 | 官方手冊警告改造不保固／可能違反技術基準 | 同上（SoftBank 法人向；無公開改造資料） |
| 簽章／SecureBoot | SecureBoot OFF（本地），但 boot/recovery 有 cert/sigblock；aboot 政策未確認 | 未調查 |
| 防滾降 | 無公開資料；禁止降級 | 無公開資料 |
| DIAG／Factory flag | 未驗證；非唯讀；高風險 | 無公開支援資料 |
| 跨型號刷機 | 禁止 | 禁止 |

> 以上為風險分析；本階段未執行任何裝置操作。
