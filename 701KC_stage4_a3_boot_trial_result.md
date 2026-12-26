# Stage 4 A3 Boot Trial & Recovery Result (701KC)

- 日期：2026-12-26（TST）
- 狀態：A3 Magisk boot 寫入成功，但**首次開機卡在第一屏**；已用 R 流程完整還原原廠 boot，Android 恢復正常。
- 裝置目前：Android 5.1.1 / build 102.0.2900 正常開機；`devinfo` 仍為 A2 is_unlocked=1 候選（`e81c…`）。

## 1. A3 寫入結果

- 目標：`boot`（LBA 151552, 32768 sectors, 16 MiB）
- 候選：`stage4/magisk/candidate/701KC_boot_magisk25_2_candidate.img`
- SHA-256：`0f964ca776db38acf45172b88ae75c4ff4de038e542144fafa4802d89fe565b1`
- AB clear-WP：`lba=147456, bytes=25165824`（24 MiB，3 WP groups），回應 `0xAC` 且 echo 正確
- 寫入：256 × 64 KiB chunks；第一 chunk 讀回、全區 16 MiB 讀回 SHA-256 均與 candidate 一致
- 過程發現：AB clear-WP 後第一個 BA chunk 容易 timeout；使用 512-byte 零資料觸發 `0x04 status=0x0A` 使裝置回 command mode，重新 attach 後 1.0 秒 ready 延遲可正常寫入（此流程已寫入 `restore_ba.py` 的自動 retry）。

## 2. 首次開機失敗

- 現象：重開後卡在第一屏，未出現 ADB。
- 判定：**不是 AVB**。Android 5.1.1 沒有 Android Verified Boot；701KC 使用 ABOOT 內的傳統 Qualcomm/Kyocera `boot_verifier` 簽章驗證，不是 AVB footer。
- 未確認原因（需進一步分析）：
  1. Magisk v25.2 候選 boot 與 701KC kernel/ramdisk/init/SELinux 不相容；
  2. 候選 boot 是用 Magisk v30.7 的 `magiskboot` 重新打包（v25.2 x86_64 magiskboot 在 WSL 卡住），打包格式可能不相容；
  3. ABOOT unlocked 分支以外的 gate（tampered／keystore／TZ 等）或 boot 載入失敗；
  4. 需透過唯讀分析 `bootwork` 開機日誌或重新製作 candidate 驗證。

## 3. 還原結果（成功）

- 以 SD NOTPUSH 進 EDL → 唯讀確認 `boot` 為 candidate `0f96…`、`devinfo` 為 `e81c…`
- 對齊 AB clear-WP → 分離 session 寫回 `stage4/restore/701KC_boot_stock.img`
- 全區 16 MiB 讀回 SHA-256：`dfae71137bf12b4ff678e9835ecbdcb841997a9b6bb6555c91f336b7f0812af3`（原廠）
- 取出 microSD 重開：ADB `920208309388` online、`NP701KC` / build `102.0.2900`、`sys.boot_completed=1`
- 日誌：`stage4/logs/restore_ab.log`、`stage4/logs/restore_ba.log`

## 4. 目前結論

- 原廠 boot 備份與還原路徑已實證有效。
- `is_unlocked=1` 可寫入且不影響原廠 boot 開機，但 A3 candidate 未能開機，原因尚未確認。
- 後續若再嘗試 root，應先重新檢驗候選 boot 的打包格式與 Android 5.1.1/Magisk 相容性，或讀取 bootwork 日誌分析 ABOOT 階段，勿直接重複寫入同一 candidate。

## 5. A3 卡第一屏的根本原因（已確認，原始碼層級）

- Magisk v25.2 `magiskinit` 的 `backup_init()` 只找 `/.backup/init.real` 或 `/.backup/init`，直接 `rename()` 回 `/init`；找不到就 fallback 到 `/system/bin/init`（Android 5.1 legacy rootfs 沒有這個路徑）。
- Magisk v25.2 `magisk_cpio::backup()` 寫入**未壓縮**的 `.backup/init`。
- 先前 candidate 是用 **Magisk v30.7 的 `magiskboot`** 打包，v30.7 改成寫 `.backup/init.xz`；因此 v25.2 `magiskinit` 找不到 `/.backup/init`，在 kernel/init 階段失敗，卡第一屏。
- `bootwork` 證實 ABOOT 已走 `is_unlocked=1` → `ORANGE` → `Skipping verification` → `unsigned kernel` → 載入 candidate 大小 `14,374,912` → `APPSBL, End`，因此不是 ABOOT/AVB 驗證問題。

## 6. 官方 Magisk Manager v25.2 在裝置上重新打包（已完成）

- 已把 `701KC_boot_stock.img` 與 `Magisk-v25.2.apk` 推到 `/sdcard/Download/`（hash 已核對）。
- 使用者以官方管理器 v25.2 在裝置上手動修補 stock boot：
  - 產物：`/sdcard/Download/magisk_patched-25200_58zov.img`（14,392,616 bytes，SHA-256 `3e75943d…c918`）
  - 已 pull 至 `stage4/magisk/device_patched/magisk_patched-25200_58zov.img`
- 補齊到 16 MiB 分區大小的寫入映像：
  - `stage4/magisk/device_patched/701KC_boot_magisk25_2_ondevice_16MiB.img`
  - size 16,777,216 bytes
  - SHA-256 `8ff44734e721cd0d424c3890c80d4f86713ed6b7666657c5d10ee713f52fe6ad`
- 離線驗證結果：
  - `init` = Magisk v25.2 `magiskinit`（SHA-256 `3aea7b18…d8e8`）
  - `.backup/init` = 240,008 bytes 未壓縮，SHA-256 `ad842b68…f3d5`（與 stock init 完全一致）
  - `.backup/verity_key` = 524 bytes 未壓縮（與 stock verity_key 一致）
  - 無 `.backup/init.xz` / `.backup/verity_key.xz`
  - `overlay.d/sbin/magisk32.xz` 解壓後與 v25.2 magisk32 一致
  - `.backup/.rmlist` 與 `.backup/.magisk` 內容正確
  - unpack 後 kernel SHA-256 `da379c4b…db4b`、extra SHA-256 `304f49d8…1790`，均與 stock 相同
  - boot image header：kernel 6,866,624、ramdisk 916,543、extra 6,604,800、page 2048
- 此為官方管理器產生的 v25.2 相容 patched boot；**尚未寫入裝置**，A3 重試需另行明確批准。
