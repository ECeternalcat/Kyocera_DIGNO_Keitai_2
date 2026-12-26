# Stage 4 A3 Pre-check — Recovery Verification & Vulnerability Review (701KC)

- 日期：2026-12-26（TST）
- 狀態：**尚未執行 A3；本文件為離線/唯讀確認與風險審查**
- 前提：701KC 無官方韌體；唯一救援來源為本機完整 User Area 備份 `backups/701KC_full_emmc_20261225.img`。

## 1. 備份完整性（已確認）

- 完整備份大小：7,818,182,656 bytes（15,269,888 sectors）
- 完整備份 SHA-256：`e03ae32c90ce073d076da9f2f779b4c535b33327fff35df61657a7ce0228f23d`
  - 與 `701KC_full_emmc_20261225.img.sha256` 一致（已重新計算確認）。
- 從備份抽出的關鍵分區 SHA-256 均與 manifest 一致：
  - `sbl1`（LBA 133120, 2048 sectors）：`465cc8d8…e18e77d`
  - `aboot`（LBA 143360, 4096 sectors）：`4711d822…e853b4`
  - `boot`（LBA 151552, 32768 sectors, 16 MiB）：`dfae7113…812af3`
  - `devinfo`（LBA 3440640, 16384 sectors, 8 MiB）：`998a4d2f…f6c08d95`
- 已建立還原用檔案：
  - `stage4/restore/701KC_boot_stock.img`（SHA-256 `dfae7113…812af3`）
  - `stage4/restore/701KC_devinfo_stock.img`（SHA-256 `998a4d2f…f6c08d95`）
  - 對應 `.sha256` 檔已寫入。

> 注意：完整備份目前只有一份（位於 D: 磁碟）。由於沒有官方韌體，建議再複製一份到另一顆實體磁碟並保存；若 D: 磁碟損壞，救援來源會消失。

## 2. 發現的關鍵漏洞：`boot` 未對齊 WP group（已確認，靜態分析）

- SBL1 `bootwork` 日誌：`WPG_SIZE is 0x4000 sectors`（8 MiB）。
- `boot`（p9）位址：LBA `151552` = `0x25000`，sectors `32768`；末 LBA `184319` = `0x2cfff`。
- 因此 `boot` 落在 3 個 WP groups：
  - `0x24000`–`0x27fff`（包含 `abootbak` 與 boot 前段）
  - `0x28000`–`0x2bfff`（boot 中段）
  - `0x2c000`–`0x2ffff`（boot 後段 + `recovery` 前段）
- 若直接以 `boot` 精確範圍（lba `0x25000`, byte_count 16 MiB）送 AB clear-WP，SBL1 的 MMC WP 迴圈會以 `lba + n*group_size`（`0x25000`, `0x29000`）送出未對齊位址，**可能漏掉第三個 group `0x2c000`**。後果：BA 寫入 boot 後段時被 WP 拒絕，導致 boot 只寫一半而無法開機。
- **修正後的安全範圍**：使用 group 對齊覆蓋：
  - `lba = 147456`（`0x24000`）
  - `byte_count = 25,165,824`（`0xC000` sectors = 24 MiB = 3 groups）
  - 涵蓋 groups `0x24000`、`0x28000`、`0x2c000`。
- 副作用：會暫時解除 `abootbak`（p8）與 `recovery`（p10）前段的 WP；但**不寫入這兩個分區**，只寫 `boot`；SBL1 下次開機會重新套用 WP（每次開機日誌都有 `Start write protect set`）。

## 3. ABOOT `is_unlocked=1` 行為（靜態已確認；runtime 高度可能）

- ABOOT 反組譯 `0x8f61b6f0`：
  - `ldr r0, [devinfo+0x10]`
  - `cmp r0, #0`
  - 非 0 → `0x8f61b744` 分支，印出 `Device is unlocked! Skipping verification...`
  - 因此 `is_unlocked=1` 會跳過 boot image 簽章驗證。
- 本機 A2 後（devinfo `+0x10=1`）重開 Android 成功；且 A1 後曾存在的 `ro.boot.authorized_kernel=true` 消失，符合 ABOOT 走不同路徑的預期（runtime 完整證據仍需 A3 刷入未簽章 boot 後驗證）。

## 4. 恢復路徑（高度可能／待 R 測試實證）

理論恢復流程（不需 Android 可開機）：

1. 插入含 `NOTPUSH` 的 microSD，開機。
2. SBL1 在載入 ABOOT/boot 前先讀 `/mmc1/NOTPUSH` → 進入 Kyocera EDL `0482:0a7f`；**SBL1、GPT、aboot 完全未被 A3 修改**，故即使 boot 內容損壞或無法開機，仍可進入 EDL。
3. EDL 連線後：驗證 GPT profile → AB clear-WP（group 對齊範圍 `0x24000`、24 MiB）→ BA 寫入 `701KC_boot_stock.img`（16 MiB）→ 全區讀回 SHA-256 = `dfae…`。
4. 取出 microSD，重開回 Android。

目前尚未實測的部分：
- AB clear-WP 在 701KC（AB 0xAB → 0xAC）尚未實機執行。
- 在 WP 清除後 BA 寫入 `boot` 尚未實機執行。
- A1/A2 已實證 BA 寫入（logwork、devinfo）與讀回，但 devinfo 在 WP 範圍外，不需 AB。

## 5. 其他可能漏洞／風險

| 風險 | 影響 | 緩解／判斷 |
|---|---|---|
| AB clear-WP 回應或對齊不如預期 | 可能清不到完整 boot WP group，BA 中途失敗 | 使用 group 對齊 24 MiB 範圍；嚴格檢查 `0xAC`；先做 stock boot 還原測試 R |
| 寫入中途 USB 斷線／斷電／程式崩潰 | `boot` 可能只寫一半，無法開機 | SBL1/GPT 未動；用 SD `NOTPUSH` 進 EDL，重新 clear-WP + 寫回 stock boot；完整備份在 |
| ABOOT 在解鎖狀態仍拒絕 Magisk boot 或進入 recovery/tampered | 無法開機或啟動 recovery | 還原 stock boot；若 `is_tampered` 被改，另以 EDL 還原 devinfo stock；仍可進 EDL |
| Magisk v25.2 候選本身不相容 701KC | 開機失敗、boot loop | 僅寫 boot 前段可還原；A3 前備份 stock boot；先做 R 驗證還原路徑 |
| WP 清除後短暫涵蓋 abootbak/recovery | 理論上若同時寫入會影響其他分區 | 操作只對 boot 發出 BA；不執行 erase、不寫其他分區；SBL1 下次開機重設 WP |
| microSD 卡遺失／損壞 | 失去已確認的 EDL 觸發方式 | 保留 `stage2/kyocera-edl-main/NOTPUSH`（內容 `DEVKEYDL\n`），可重新製作 FAT32 卡；不要依賴單一卡 |
| 只有一份完整備份 | 磁碟故障就沒有官方韌體可救援 | 建議立即複製完整備份到第二顆磁碟並重新驗證 SHA-256 |
| A3 需要 `--clear-wp` | 改動 WP 狀態屬較高風險操作 | 先做 R：只 clear-WP + 寫回**相同內容** stock boot，驗證 AB/BA/還原路徑後再做 A3 |

## 6. 建議：先執行「R：stock boot 還原驗證」再決定 A3

R 步驟（需另行批准；不改變功能，只是把相同 stock boot 寫回去）：

1. 進入 EDL（SD `NOTPUSH`）。
2. 唯讀確認 GPT、devinfo 為 A2 候選、boot 目前為 `dfae…`。
3. 發送 AB clear-WP：`lba=147456, byte_count=25165824`（group 對齊，涵蓋 boot 的 3 個 groups）。
4. 以 BA 寫入 `stage4/restore/701KC_boot_stock.img`（16 MiB，與現有 boot 位元相同），寫入後全區讀回 `dfae…`。
5. 取出 microSD 重開 Android，確認仍正常開機（`sys.boot_completed=1`）。
6. 若 R 成功：已實證 AB clear-WP、boot WP 寫入、備份還原、可開機；再單獨批准 A3 寫入 Magisk candidate。
7. 若 R 失敗：立即停止 A3，留在 EDL 或重進 EDL 再評估；SBL1/GPT/aboot 均未修改。

> 在 R 尚未成功前，不建議直接進行 A3。

## 7. 第三方獨立審查結果（2026-12-26）

- 審查模型：`Openai/gpt-6.2-sol`（透過 worker subagent，只讀）
- 裁決：**`APPROVE R`；目前不批准 A3；需先完成 R 與後續檢查，才另行審批 A3。**
- 審查確認：
  - `boot` 未對齊 WP group 的漏洞成立；安全範圍為 `lba=147456, byte_count=25,165,824`（3 groups，24 MiB）。
  - 現有 `edl_strict.py write-partition --clear-wp` 會用分區 LBA/長度，**不可直接用於 R/A3**；必須明確使用對齊 AB 範圍。已建立專用 `stage4/tools/r_restore_test.py`，只做 AB 對齊清除 + BA 寫入 boot；A3 尚待 R 後另建/另批。
  - 完整備份與 stock boot/devinfo 檔案 hash 已核對；User Area 備份不含 boot0/boot1/RPMB，不能宣稱所有硬體故障皆可還原。
  - ABOOT unlocked 分支靜態證據支持跳過 boot 驗證，但 is_tampered、keystore、TZ/QFPROM、recovery fallback 等 gate 仍非全部實證；R 只驗證 boot 分區回復路徑，不保證 Magisk boot 一定可開機。
- 待完成條件：
  - 建議把完整備份複製到第二個實體媒體並重算 hash（目前單份備份仍是殘餘風險）。
  - R 成功（AB clear-WP、stock boot BA 寫入、全區讀回 `dfae…`、重開 Android 成功）後，才可另行批准 A3。
