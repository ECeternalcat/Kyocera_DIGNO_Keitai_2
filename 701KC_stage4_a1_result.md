# Stage 4 A1 Result — `logwork` Reversible Write Test (701KC)

- 日期：2026-12-26（TST）
- 裝置：Kyocera DIGNO Keitai 2 / NP701KC，Android 5.1.1 / build 102.0.2900
- 狀態：**A1 PASS（已確認，實機）**
- 證據日誌：`stage4/logs/a1_probe.log`（完整探針、pattern、readback、restore 過程）
- 未執行 `--clear-wp`；未碰 `logwork` 以外任何分區。

## 1. 結果摘要

| 項目 | 內容 | 證據等級 |
|---|---|---|
| EDL 入口 | microSD `NOTPUSH` → `0482:0a7f`，Sahara HELLO / CMD_READY / serial `7e6ca40c` | 已確認 |
| Profile | 41 分區、disk sectors `15,269,888`，與備份一致 | 已確認 |
| `logwork`（p29） | LBA `15074304`、sectors `40960`（20 MiB） | 已確認 |
| 原始內容 | 全 0，SHA-256 `cd52d81e25f372e6fa4db2c0dfceb59862c1969cab17096da352b34950c973cc` | 已確認 |
| A1 pattern | SHA-256 `51f7c8da0c2b4d3da9e29d1213c6a62004691e9659301bdeb267ea96321277ac` | 已確認 |
| Pattern 寫入 | 320 × 64 KiB BA chunks，實際寫入成功 | 已確認 |
| Pattern 全區讀回 | SHA-256 與 pattern 完全一致 | 已確認 |
| 還原全 0 | 320 × 64 KiB BA chunks，無 `--clear-wp` | 已確認 |
| 最終全區讀回 | SHA-256 回到原始全 0 `cd52d81e…50c973cc` | 已確認 |
| WP 範圍推論 | `logwork`（LBA 15,074,304）在 SBL1 WP 範圍外，可直接 BA 寫入 | 已確認（實機） |

## 2. 本次實測修正的協定細節（重要）

1. **A3 讀取**：一次 bulk-IN 需讀取完整 `0xA4` header + data（最多 `0x4000`），不可先只讀 8/16 bytes header，否則會截斷封包。
2. **Sahara 控制封包**：`read_packet()` 必須一次讀取完整封包（最多 512 bytes）；只讀 8 bytes 會截斷 16-byte `EXECUTE_RSP`。
3. **BA 寫入 ready/完成**：
   - Ready：`0x04, len=16, p2=7, p3=0`（此 SBL1 固定值）。
   - 完成：`0xBB, len=16, p2=7, p3=0`。
   - **不 echo lba/sectors**：原本要求 `0xBB` 回填 lba/sectors 的 strict 檢查不成立；SBL1 共用封包 buffer 被 ready 覆蓋，實測固定回 `07 00 00 00 00 00 00 00`。正確性改以全區 A3 readback SHA-256 保證。
4. **BA 資料時序**：SBL1 送出 ready 後才排入 USB RX request；若主機立刻送資料，usbipd/vhci 會接受但 SBL 收不到，導致逾時或 `0x04` status `0x0A`（Invalid reception length）。**必須在 ready 後延遲約 0.2 秒再送資料**。
5. **BA 資料傳送方式**：以 512-byte OUT pieces 傳送、每個 BA request 64 KiB、**不送 ZLP**；實測 512 bytes、64 KiB、20 MiB 全數成功。
6. 初期失敗嘗試（未加延遲）經數次重開後以 A3 讀回確認 `logwork` 仍為原始全 0；後續成功完成全部寫入與還原。

## 3. 工具更新

- `stage4/tools/edl_strict.py` 已更新：
  - `BA_CHUNK_SECTORS = 128`（64 KiB）
  - `BA_READY_DELAY = 0.2`
  - `BA_OUT_PIECE = 512`、移除 ZLP
  - `0xBB` 檢查只需 `cmd=0xBB, len=16`（不再要求 lba/sectors echo）
  - A3 讀取改為一次讀取 `0x4000` bytes
- `stage4/tools/test_edl_strict_mock.py` 已同步更新並全部 PASS（mock 延遲設 0 以加速）。

## 4. 目前裝置狀態與下一步

- A1 完成後裝置留在 **Kyocera EDL command mode**，未送出 reset。
- 下一步：使用者取出 microSD，將裝置完全斷電重開，確認可正常回到 Android，並以唯讀 ADB 確認 build / 分區 / 狀態不變。
- **A2（修改 `devinfo +0x10=1`）尚未執行，需另行明確批准。**
- **A3（寫入 Magisk v25.2 patched `boot`）尚未執行，需另行明確批准。**
