# stage4/tools — 701KC strict EDL helper

`edl_strict.py` 是第四階段 A0 成果：取代原始 `tool.py flash/erase` 的高風險寫入路徑，僅用於路線 A 的白名單分區操作。

- **預設 dry-run**：不加 `--execute` 不會連接 USB 或裝置。
- 寫入需同時加 `--execute` 與 `--confirm-partition <name>`（必須等於 `--partition`）。
- 白名單：`logwork`（p29）、`devinfo`（p16）、`boot`（p10）。
- 禁止全碟寫入、禁止 GPT/SBL1/ABOOT/config 寫入；不使用 A5 erase。
- 影像大小必須精確等於分區大小：
  - `logwork`：20,971,520 bytes
  - `devinfo`：8,388,608 bytes
  - `boot`：16,777,216 bytes
- 每次寫入：讀目前分區 SHA-256 →（可選 `--clear-wp`，嚴格 `0xAC` echo）→ BA 1 MiB chunks（嚴格 ready `0x04` status=0 與完成 `0xBB` lba/sectors echo）→ 0xA3 全分區讀回 SHA-256 比對。
- `test-logwork`：限定 `logwork` 的 A1 可逆測試（原 hash 必須為全 0 的 `cd52d81e…` → 寫 pattern → 讀回 → 還原全 0 → 讀回）。
- 需要 Python 3 + pyusb；WSL 建議先 `usbipd` attach（參考 `stage2`）。Windows 需 libusb 相容驅動。

## 已執行的離線檢查（未連接裝置）

```text
python -m py_compile stage4/tools/edl_strict.py          # OK
python stage4/tools/edl_strict.py profile                # 印出 701KC profile/白名單
python stage4/tools/edl_strict.py write-partition --partition logwork --image stage3/a_analysis/parts/logwork.img   # DRY-RUN
python stage4/tools/edl_strict.py write-partition --partition devinfo --image stage3/main_analysis/devinfo.img   # DRY-RUN
python stage4/tools/edl_strict.py write-partition --partition boot --image stage3/main_analysis/boot.img --clear-wp # DRY-RUN
python stage4/tools/edl_strict.py test-logwork            # DRY-RUN；pattern SHA-256 51f7c8da…
```


## Mock USB 測試（已通過）

`test_edl_strict_mock.py` 以記憶體模擬 701KC SBL1 的 Sahara/vendor 協定（不連接 USB）：

```bash
python -u stage4/tools/test_edl_strict_mock.py
```

結果（`mock_test_output.txt`）：
- 握手 + serial `7e6ca40c` OK
- A3 讀 GPT + profile 41 分區驗證 OK
- 0xAB clear-WP + 0xBA 64 KiB 寫入 + A3 readback OK
- 還原 zero slice OK
- 錯誤 BA echo 被拒絕 OK
- 損壞 readback 造成 hash mismatch 被偵測 OK
- 完整 `test-logwork`（20 MiB pattern → readback → 還原全 0 → readback）OK

## A1 預定指令（尚未執行，需使用者批准）

將裝置以 SD `NOTPUSH` 進入 Kyocera EDL（`0482:0a7f`）並在 WSL attach 後：

```bash
python3 stage4/tools/edl_strict.py test-logwork --execute --confirm-partition logwork
```

- 預期不使用 `--clear-wp`（依 SBL1 WP 範圍分析，logwork 在 WP 區之外）。
- 若 BA 被拒或 readback 不一致，立即停止；不擅自清 WP、不改其他分區。
- 完成後可加 `--reset` 或手動拔 SD/重開回 Android。
