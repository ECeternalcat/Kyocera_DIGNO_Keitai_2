# Stage 4 A3 Root Success — 701KC (Official Magisk v25.2 On-Device Patch)

- 日期：2026-12-27（TST）
- 狀態：**Root 成功（已確認，實機）**
- 裝置：Kyocera DIGNO Keitai 2 / NP701KC，Android 5.1.1 / build 102.0.2900

## 1. 最終寫入的 boot

- 來源：官方 Magisk Manager v25.2 在裝置上手動 patch 原廠 `701KC_boot_stock.img`
- 裝置產物：`/sdcard/Download/magisk_patched-25200_58zov.img`
  - 14,392,616 bytes，SHA-256 `3e75943df683a9df2f7c5821c4cfe7b5e6f50242d4727b83992f3b30c7a7c918`
- 補齊至 16 MiB 的寫入映像：
  - `stage4/magisk/device_patched/701KC_boot_magisk25_2_ondevice_16MiB.img`
  - SHA-256 `8ff44734e721cd0d424c3890c80d4f86713ed6b7666657c5d10ee713f52fe6ad`
- 關鍵驗證：
  - `init` = Magisk v25.2 `magiskinit`（SHA-256 `3aea7b18…d8e8`）
  - `.backup/init` = 240,008 bytes **未壓縮**，與原廠 init 相同（SHA-256 `ad842b68…f3d5`）
  - `.backup/verity_key` = 524 bytes **未壓縮**，與原廠相同
  - 無 `.backup/init.xz` / `.backup/verity_key.xz`
  - `.backup/.rmlist` / `.backup/.magisk` 正確
  - `overlay.d/sbin/magisk32.xz` 解壓後等於 v25.2 magisk32
  - kernel 解壓 SHA-256 `da379c4b…db4b`、extra `304f49d8…1790` 均與原廠相同
- 寫入流程：
  - 對齊 AB clear-WP：`lba=147456, bytes=25165824`（3 × 8 MiB WP groups），`0xAC` echo 正確
  - BA 寫入 256 × 64 KiB chunks（ready 延遲 1.0 秒），第一 chunk warmup retry 後全部成功
  - 全區 16 MiB 讀回 SHA-256 = `8ff44734…fe6ad`
  - `devinfo` 維持 A2 候選 `e81c1ca3…022370e`（`is_unlocked=1`）

## 2. 開機與 Root 結果

- 重開 Android 成功：ADB `920208309388`、`NP701KC` / build `102.0.2900`、`sys.boot_completed=1`
- Magisk daemon 運行中：
  - `ps` 顯示 `magiskd` 以 root 運行
  - `/sbin/su -> magisk` 存在
  - `su -v` 回 `25.2:MAGISKSU`
- Magisk Manager v25.2 App 主畫面卡在 splash（面具 logo），但 `SuRequestActivity` 可正常顯示並授權。
- 因 App 的「Forever」授權沒有持久化寫入 `policies` 表，已透過一次 root session 直接寫入：
  - SQLite：`INSERT OR REPLACE INTO policies (uid,policy,until,logging,notification) VALUES (2000,2,0,1,1);`
  - 驗證：`SELECT *` 顯示 `uid=2000|policy=2|until=0|logging=1|notification=1`
  - 後續 `adb shell su -c id` 直接回 `uid=0(root) gid=0(root) context=u:r:magisk:s0`，無需再次點擊授權。
- Root 已寫入 `/data/adb/magisk.db`，屬永久 policy，重開機應可保留（未再重開確認）。

## 3. 上次 A3 失敗原因（已修正）

- 上次 candidate 是用 Magisk v30.7 `magiskboot` 打包，備份写成 `.backup/init.xz`；
- Magisk v25.2 `magiskinit` 只找 `/.backup/init`（未壓縮），找不到後 fallback 到不存在的 `/system/bin/init`，造成卡第一屏；
- `bootwork` 證實 ABOOT 已走 `is_unlocked=1` → `Orange` → `Device is unlocked! Skipping verification...` → `unsigned kernel` → `APPSBL, End`，不是 AVB/ABOOT 驗證問題。

## 4. 目前狀態

- 裝置正常 Android 開機，root shell 已永久授權。
- 相關 log：`stage4/logs/a3v2_info.log`、`a3v2_ab.log`、`a3v2_ba.log`、`root_dump.txt`、`grant_out.txt`。
- Magisk Manager App 主畫面卡 splash 尚未修復；root daemon/su 本身正常。
