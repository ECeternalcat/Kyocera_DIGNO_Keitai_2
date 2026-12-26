# Kyocera DIAG／Factory Mode／`kcpermissive`／`kyocera-edl` 詳細證據

- 調查日期：2026-12-25
- 本階段未執行任何工具；以下為靜態閱讀（本機 `stage2/kyocera-edl-main/`）與網路來源整理。

## 1. `coara-chocomaru/kyocera-edl`

- 專案：`https://github.com/coara-chocomaru/kyocera-edl`（Public archive，2026-12-20 更新）
- 作者：`コアラ (coara-chocomaru)`
- 本機原始碼：`Tools/kyocera-edl-main.zip`（SHA-256 `fde3b901...`；zip 註解 commit `32e9e39bb21e8d6c32748b72c71bf268119bf1ff`，與 GitHub 最新 commit 相符）
- `mode.md`（靜態閱讀）：
  - FAT32 SD 卡根目錄放 `NOTPUSH` → 重開 → Kyocera EDL（VID `0x0482`／PID `0x0a7f`）
  - `FASTBOOT` → 「端末が対応していれば」Fastboot
  - 兩者皆失敗時加 `CHKCODE`
  - `CHKCDDEL`：Kyocera EDL 找不到 EFI 時讀
  - `NOTPSEDL`：對應時可進 9008 EDL
  - 解除：拔 SD 卡長按重開
- 檔案內容（本機解壓）：
  - `NOTPUSH` = `DEVKEYDL`
  - `FASTBOOT` = `DEVKEYDL`
  - `CHKCODE` = `DEVKEYDL`
  - `NOTPSEDL` = `DEVKEYDL`
  - `CHKCDDEL` = `KEYDLDEL`
- `tool.py` 靜態觀察：
  - Sahara HELLO（version 2／mode 2）
  - vendor 命令：`0xB5` 讀 SecureBoot；`0xB9` 讀 raw（LBA/sector）；`0xA7` checksum；`0xA5` erase；`0xAB` clear write-protect；`0xBA` write raw
  - 讀 LBA 0–33 解析 primary GPT、取得 total sectors
  - 無 boot0／boot1／RPMB；無標準 Qualcomm Firehose programmer；不是 9008 Firehose，而是 Kyocera 擴充 Sahara vendor 命令
  - `flash --full` 會寫整顆 eMMC；`--clear-wp` 會嘗試解除寫入保護
- 支援機型：README／mode.md **沒有機型清單**；Issues 0／PR 0（第一階段）；無 701KC／702KC／703KC／KYF31 公開測試紀錄。
- 本地 701KC 第二階段（`701KC_stage2_backup_report.md`）：
  - `NOTPUSH` 觸發成功 → `0482:0a7f`
  - `info`：Sahara HELLO version 2 mode 2、EDL serial `212102270`、SecureBoot OFF、41 分區、`modem` attrs bit 60
  - `dump --full`：兩次成功、7,818,182,656 bytes，僅 `bootwork` 3 個 4KiB block 日誌計數不同
  - 無公開 701KC 對照，故列「本地已確認（唯讀）；公開未確認」

## 2. `coara-chocomaru/kc_diag_shell`

- 專案：`https://github.com/coara-chocomaru/kc_diag_shell`（Public archive，2026-12-20 更新）
- README 重點：
  - 「スナドラ端末限定」（Snapdragon 限定）
  - 啟動時讀 Factory Mode flag（命令 `0x20C1`），備份為 JSON；寫入 `kcpermissive` 值 `0x04`（命令 `0x20C0`）；重讀
  - 寫入後需**重啟**才能取得完整 root shell（`--shell`；shell 命令 `0x2081`；reboot `0x2012`；block device `0x2000`）
  - USB VID/PID：`05C6:9091`、`0482:0A8D`（依機型可改）
  - `--restore` 可從 JSON 備份還原 flag
- `mode.md`：
  - `setprop persist.vendor.qfunc.mode 1` → `05C6:9091`
  - Java 反射 `rw_qfunc_mode=1` → `05C6:9091`（部分 policy 無 root 不可）
  - `setprop sys.usb.config mass_storage,diag,modem,adb` → `0482:0a7a`
  - `setprop sys.usb.config rndis,diag,modem,none,adb` → `0482:0a8d`
  - 實際值依 `vendor/etc/init/init.kc.usb.rc`
- 性質：**非唯讀**；會改 Factory Mode flag、改 SELinux（permissive）、需重啟。
- 對 701KC／702KC／703KC／KYF31：**無公開測試報告**；未列機型。
- 判定：工具存在已確認；對 701KC **未確認**；不建議在無完整備份／還原驗證下嘗試。

## 3. `5E7EN/Kyocera-Diag-Interface`

- 專案：`https://github.com/5E7EN/Kyocera-Diag-Interface`
- README：
  - 測過 **E4610、E4810**；另測過 C7642（Android 5.1.1，共享 diag protocol；需 `##DIAG#` + MSL 切換）
  - 透過 ADB 與 diag mode；diag 二進位在 `/vendor/bin/*_diag`，以 `libdiag.so` 的 `diagpkt_tbl_reg()` 註冊命令
  - Window USB 驅動：`0482 0A9D 00`（`KYOCERA_Android (Interface 0)`），需 WinUSB
  - 警告：鎖定 bootloader 下用 Shell 分頁寫 `/system` 或 verified 分區會**變磚**
- 對 701KC 等：未測試、未列機型；**未確認**。
- 判定：E4610/E4810/C7642 已確認；701KC/702KC/703KC/KYF31 未確認。

## 4. `kcpermissive`／Factory Mode 旁的公開資料

- JTech E4810 討論串頁 9（C08，摘要）：Kyocera E4610 firmware 討論提到 factory flag「4」會使裝置以 `androidboot.mode=kcpermissive` 開機（SELinux permissive）。
- 此僅為 E4610 韌體討論，不能推定 701KC／702KC／703KC／KYF31 相同。
- JTech E4810 討論串頁 9 另提及 `DEVKEYDL`／`NOTPUSH`／`CHKCODE`（摘要），但未提供 701KC 成功案例。
- JTech 頁 11 提及 KYF31：有人想 root KYF31，並稱日本版缺少 CD-ROM／System Update mode；**無方法**。

## 5. 701KC／702KC／703KC／KYF31 成功／失敗報告彙整

| 型號 | `kyocera-edl` 公開成功 | `kyocera-edl` 公開失敗 | `kc_diag_shell` 公開成功 | DIAG／Factory 公開成功 | 解鎖／Root 公開成功 |
|---|---|---|---|---|---|
| 701KC | 無（僅**本地第二階段唯讀成功**） | 無 | 無 | 無 | 無 |
| 702KC | 無 | 無 | 無 | 無 | 無 |
| 703KC | 無 | 無 | 無 | 無 | 無 |
| KYF31 | 無 | 無 | 無 | 無 | 無 |

> 唯一成功紀錄為本地 701KC 的 EDL 唯讀（`701KC_stage2_backup_report.md`）；其餘均為「無公開報告」。

## 6. 小結

- `kyocera-edl`：工具可稽核、701KC 本地唯讀已確認；對其他型號未確認；寫入高風險。
- `kc_diag_shell`：工具存在，但改 flag／改 SELinux／需重啟；無 701KC 等公開測試。
- `Kyocera-Diag-Interface`：測過 E4610/E4810/C7642；無 701KC 等。
- Factory Mode／`kcpermissive`：僅 E4610 的公開討論；不能推定 701KC。
