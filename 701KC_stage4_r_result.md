# Stage 4 R Result — Stock Boot Restore Verification (701KC)

- 日期：2026-12-26（TST）
- 狀態：**R PASS（實機 AB clear-WP + boot 寫入 + 全區讀回 + 重開 Android 成功）**
- 目的：A3 前實證 WP 範圍內 boot 寫入與原廠 boot 還原路徑；不改變 boot 內容（寫回與原內容相同的 stock boot）。
- 日誌：`stage4/logs/r_finish.log`（完成）、`stage4/logs/r_run.log`（首次嘗試，於第一 chunk ready delay 0.5 秒時逾時；之後證實需 1.0 秒）

## 1. 執行結果

| 項目 | 結果 | 證據等級 |
|---|---|---|
| 寫入前 devinfo | SHA-256 `e81c1ca32c63806a2ce50f5320924ddf8875b0b3cb59fb7b2ebdabfe3022370e`（A2 候選；`+0x10=1`） | 已確認 |
| 寫入前 boot | SHA-256 `dfae71137bf12b4ff678e9835ecbdcb841997a9b6bb6555c91f336b7f0812af3`（原廠） | 已確認 |
| AB clear-WP | 請求 `lba=147456, bytes=25165824`（24 MiB = 3 個 8 MiB WP groups）；回應 `AC 00 00 00 10 00 00 00 00 40 02 00 00 00 80 01`，echo 與請求一致 | 已確認 |
| boot 寫入 | 256 × 64 KiB BA chunks（`lba=151552, sectors=32768`）；ready 後延遲 1.0 秒；512-byte OUT pieces | 已確認 |
| boot 寫後全區讀回 | SHA-256 `dfae71137bf12b4ff678e9835ecbdcb841997a9b6bb6555c91f336b7f0812af3`，與原廠一致 | 已確認 |
| 重開 Android | `920208309388` 正常上線；`NP701KC` / `701KC` / build `102.0.2900`；`sys.boot_completed=1` | 已確認 |

## 2. 關鍵發現

1. **WP 對齊漏洞已由實機路徑避開**：`boot` 未對齊 8 MiB WP group；使用 group 對齊範圍 `lba=147456, bytes=25165824` 後，AB clear-WP 成功且 boot 可完整寫入。
2. **AB clear-WP 的實際回應 echo 正常**：與 BA 的 `0xBB` 不同，AB 的 `0xAC` 確實回填 lba/byte_count。
3. **BA ready 時序**：在 AB clear-WP 後的第一個 BA chunk，ready 後延遲 0.5 秒仍曾逾時；改為 **1.0 秒**後成功，後續 255 chunks 全部正常。A3 應使用 1.0 秒延遲。
4. **boot 分區還原路徑已實證可行**：SBL1/GPT/aboot 未動；AB + BA + readback + 重開 Android 全數成功。
5. **殘餘風險**：R 驗證的是「原廠 boot 寫回」；Magisk v25.2 candidate 尚未實機測試，仍可能因 ABOOT 其他 gate、Magisk/SELinux 相容性而無法開機；若失敗，已證實可用相同 EDL 路徑寫回 stock boot。

## 3. 下一步

- A3（寫入 Magisk v25.2 candidate boot）仍需明確批准後執行。
- A3 使用相同對齊 AB 範圍與 1.0 秒 BA ready 延遲；寫入後全區讀回必須等於 candidate SHA-256 `0f964ca776db38acf45172b88ae75c4ff4de038e542144fafa4802d89fe565b1`。
- 若 A3 後無法開機或驗證失敗：用 SD `NOTPUSH` 進 EDL，重做 R 流程寫回 `stage4/restore/701KC_boot_stock.img`。
