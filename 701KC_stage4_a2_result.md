# Stage 4 A2 Result — `devinfo` is_unlocked Write (701KC)

- 日期：2026-12-26（TST）
- 狀態：**A2 PASS（已確認，實機寫入 + 全區讀回）**
- 證據日誌：`stage4/logs/a2_run2.log`（成功）；`stage4/logs/a2_run.log`（第一次失敗嘗試）
- 未使用 `--clear-wp`；只寫入 `devinfo`。

## 1. 寫入內容

- 分區：`devinfo`（p16）
  - LBA `3440640`、sectors `16384`（8 MiB）
- 原始 SHA-256：`998a4d2f8de74c91ae3b045a3ceaa2a4ec653343b0a466039e1afa21f6c08d95`
- 候選映像：`stage4/devinfo/candidate/701KC_devinfo_unlocked_candidate.img`
- 候選 SHA-256：`e81c1ca32c63806a2ce50f5320924ddf8875b0b3cb59fb7b2ebdabfe3022370e`
- 與原始差異：僅 offset `0x10` 由 `00` 變 `01`（`is_unlocked=1`）；`+0x14=0`、`+0x1c=1`、magic、其他 bytes 不變。

## 2. 執行結果

| 項目 | 結果 | 證據等級 |
|---|---|---|
| 寫入前讀回 | SHA-256 = `998a…`（原始） | 已確認 |
| 寫入方式 | 128 × 64 KiB BA chunks；512-byte OUT pieces；ready 後延遲 0.5 秒；不用 AB clear-wp | 已確認 |
| 第一 chunk 讀回 | 與候選第一段完全一致 | 已確認 |
| 全區寫後讀回 | 8,388,608 bytes，SHA-256 = `e81c…`（候選） | 已確認 |
| 其他分區 | 未寫入 | 已確認（操作範圍僅 `devinfo`） |

## 3. 開發過程中的失敗與修正

- 第一次以 `edl_strict.py write-partition --execute` 寫入時，第一個 BA chunk 等待 `0xBB` 逾時；之後以唯讀 A3 確認 `devinfo` **仍是原始 SHA-256 `998a…`**，未發生部分寫入。
- 以與 A1 成功相同的方式（attach existing command mode、ready 後 0.5 秒、512-byte OUT）後，128 chunks 全部成功。
- 已把 `edl_strict.py` 的 `BA_READY_DELAY` 調整為 0.5 秒，並同步更新 mock 測試（全部 PASS）。

## 4. 待完成驗證

- 取出 microSD 後重開回 Android，確認可正常開機。
- `is_unlocked=1` 的實際作用（ABOOT 跳過簽章／後續 A3 Magisk boot）需在 A3 或開機日誌中進一步確認；`devinfo` 映像本身已以 SHA-256 確認。
- **A3（寫入 Magisk v25.2 patched `boot`）尚未執行，需另行明確批准。**

## 5. A2 後重開驗證（2026-12-26）

- 取出 microSD 後重開，ADB 正常上線：`920208309388`，`NP701KC` / `701KC` / build `102.0.2900`。
- `sys.boot_completed=1`，Android 正常運作。
- A1 後開機時曾看到 `ro.boot.authorized_kernel=true`；A2 後此屬性已不存在（`ro.boot.*` 僅剩 baseband/bootdevice/console/emmc/hardware/serialno 等）。
- 解讀：**高度可能**代表 `devinfo.is_unlocked=1` 已使 ABOOT 走解鎖／跳過簽章驗證路徑；完整實證仍需 A3 寫入 Magisk patched boot 後可正常開機或由 ABOOT 日誌確認（未確認）。
