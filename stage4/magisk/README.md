# stage4/magisk — 701KC Magisk boot candidate（A0，離線）

本目錄只包含離線分析與候選映像，**尚未寫入裝置**。

## 候選映像

| 檔案 | Android 相容性 | 狀態 |
|---|---|---|
| `candidate/701KC_boot_magisk25_2_candidate.img` | **Android 5.0+（含 5.1.1）** | **目前候選**；結構驗證通過，未實機測試 |
| `v30_7_android6plus_DO_NOT_USE.img` | 僅 Android 6.0+ | **不可用於 701KC**（Magisk v30.7 官方最低 Android 6.0；Magisk v26 起移除 Lollipop） |

- `candidate/701KC_boot_magisk25_2_candidate.img`
  - 大小：16,777,216 bytes（等於 `boot` 分區）
  - SHA-256：`0f964ca776db38acf45172b88ae75c4ff4de038e542144fafa4802d89fe565b1`
  - 來源 stock boot：`backups/test/test_boot_f2.img` / `stage3/main_analysis/boot.img`，SHA-256 `dfae71137bf12b4ff678e9835ecbdcb841997a9b6bb6555c91f336b7f0812af3`

## 製作方式

1. 下載官方 Magisk v25.2 APK（`Magisk-v25.2.apk`，SHA-256 `0bdc32918b6ea502dca769b1c7089200da51ea1def170824c2812925b426d509`）。
2. 抽取：
   - `assets/boot_patch.sh`、`assets/util_functions.sh`
   - `lib/armeabi-v7a/libmagisk32.so` → `magisk32`
   - `lib/armeabi-v7a/libmagiskinit.so` → `magiskinit`
   - `lib/x86_64/libmagiskboot.so`（v30.7 的 x86_64 magiskboot，因 v25.2 magiskboot 在 WSL 執行 unpack 會 hang）
3. WSL 中執行：
   - 以假 `getprop` 回傳 `ro.build.version.sdk=22`、`ro.product.cpu.abi=armeabi-v7a`
   - `boot_patch.sh boot.img`（`KEEPVERITY=false`、`KEEPFORCEENCRYPT=false`、`PATCHVBMETAFLAG=false`、`RECOVERYMODE=false`）
   - 日誌：`boot_patch_701kc_v25_2.log`

## 候選驗證（離線）

- Header：`ANDROID!`、page size 2048、kernel 6,866,624 bytes、ramdisk 900,029 bytes、extra（QCDT）6,604,800 bytes。
- Kernel 解壓後與 stock 完全相同（解壓 SHA-256 `da379c4b…`；壓縮後不同是因為重新 gzip 壓縮）。
- `extra`（QCDT）與 stock 完全相同（SHA-256 `304f49d8…`）。
- Ramdisk 內：
  - `init` = Magisk v25.2 `magiskinit`（SHA-256 `3aea7b18…`）
  - `overlay.d/sbin/magisk32.xz` 解壓後 = Magisk v25.2 `magisk32`（SHA-256 `6836f082…`）
  - `.backup/.magisk` 存在；`magiskboot cpio ... test` 回傳 1（Magisk patched，符合預期）
- Ramdisk gzip 可正常解壓；`magiskboot unpack` 對候選顯示 `AVB1_SIGNED` 並印出 `invalid gzip header` 訊息，但解出的 kernel/ramdisk/extra 均通過上述 SHA-256 比對；`AVB1_SIGNED` 的原簽章區塊在 repack 後不再是原本的有效簽章（**依賴 `devinfo.is_unlocked=1` 讓 ABOOT 跳過驗證**）。此點需實機確認。
- 因 `boot_patch.sh` 的 `dtb extra test/patch` 顯示三次 `Failed to patch`（QCDT 非一般 fdt fstab，無 fstab 可 patch），但非致命；extra 內容不變。

## 重要限制與 A3 前確認

1. **尚未在 701KC 實機測試**；Magisk v25.2 是官方最後支援 Android 5.1.1 的版本，但 701KC 的 SELinux/Kyocera LSM（`SELINUX_KC`、`KCPDSM`）可能影響 Magisk；若失敗可用 EDL 還原 stock boot。
2. 候選 boot 的簽章區塊已變更/非原簽章；只有 ABOOT 因 `devinfo.is_unlocked=1` 而跳過驗證時才可能開機。
3. 必須先完成 A1（logwork 寫入測試）與 A2（devinfo is_unlocked=1 並確認仍能開機），才進 A3。
4. 實機寫入由 `stage4/tools/edl_strict.py write-partition --partition boot --image stage4/magisk/candidate/701KC_boot_magisk25_2_candidate.img --execute --confirm-partition boot --clear-wp --expect-current-sha256 dfae71137bf12b4ff678e9835ecbdcb841997a9b6bb6555c91f336b7f0812af3` 執行（**尚未執行**；boot 在 SBL1 WP 範圍內，需 `--clear-wp`）。
5. 另保留 `Magisk-v30.7.apk`／`Magisk-v25.2.apk` 原始檔與 SHA-256 供稽核；未安裝任何 APK 到裝置。
