# `kyocera-edl` 寫入／驗證能力靜態稽核（Agent B，唯讀程式碼，未執行）

- 對象：`stage2/kyocera-edl-main/tool.py`（SHA-256 `6cd450fad79db72ae056eca49afc2d3147a370166485d2ea92695bc3b5340430`）
- 本機修改版：`tool_fast2.py` 僅改 `self.maxsize = 262144`（`stage2/tool_fast2.diff`），未改寫入邏輯。
- 行號皆為 `stage2/kyocera-edl-main/tool.py`。

## 1. 函式逐一稽核

### 1.1 `vendor_cmd_b5_read_secureboot`（1825–1841）

- 請求 `struct.pack("<II", 0xB5, 8)`；讀 12 bytes 回應，回傳 `sb_status == 1`。
- 唯讀；回應長度不足時回傳 `None`，`handle_info` 會把 `None` 當 `OFF` 顯示（2400–2413：`sb_enabled` falsy → `"OFF"`）。
- 靜態反組譯顯示 SBL1 B5 handler（`0x8017482`）第三 word 恆為 0（見 `sbl1_analysis_notes.md` §3）。

### 1.2 `vendor_cmd_b9_read_raw`（1845–1920）

- 主機端有 32-bit LBA 邊界檢查（1852–1860：`lba <= 0xFFFFFFFF`、`sectors <= 0xFFFFFFFF`、`lba + sectors <= 0x100000000`）。
- 請求 `<IIII 0xB9, 16, lba, sectors>`（1864）。
- 讀取迴圈以 `min(maxsize, remaining)` 讀取；連續 10 次空讀才放棄（1843、1881–1892）；收到長度超過 remaining 即報錯（1895–1899）；首包若為 16 bytes 且為 `END_TRANSFER` 視為錯誤（1900–1904）；讀後 `drain_in('post')` 檢查錯誤封包（1912–1919）。
- 唯讀；這是本機兩次完整 dump 成功使用的路徑。SBL 端單次上限 65535 sectors（`0x801bb44`），工具 `--chunk` 限制 1–512 sectors（`_MAX_DUMP_CHUNK_SECTORS=512`，49 行；`parse_dump_chunk` 2307–2318），不會觸發上限。
- 未驗證 SBL 回傳資料的內部 checksum（B9 本身無 checksum）；但 Stage 2 以兩次獨立 dump 比對驗證（除 bootwork 外一致）。

### 1.3 `vendor_cmd_a7_checksum`（1789–1823）

- 請求 `<IIII 0xA7,16,lba,chunk>`；`chunk` 以 8 MiB（1786）分段、對齊 512（1796–1799）；回應格式 `<IIIII` 20 bytes（0xA8, len, lba, bytes, sum）（1806–1812）。
- 僅檢查 `rid == 0xA8`，未比對回應中的 `rsp_lba`/`rsp_bytes` 是否等於請求（1807–1809）；超時由 1805 timeout 控制（3–60 秒）；無重試。
- 演算法（SBL `0x8016458` 反組譯 + 工具 `checksum_file` 2255–2297）為 **32-bit 加法總和**，非 CRC、非 SHA-256；碰撞/等和替換容易。印出的「Local CRC / Device CRC」（2587–2588）是誤稱。
- 唯讀；可用於 partition 內容初步比對，但不能作為安全還原的唯一驗證。

### 1.4 `vendor_cmd_ab_clear_write_protect`（1762–1784）

- 請求 `<IIII 0xAB,16,lba,byte_count>`；`byte_count` 為 32-bit unsigned。
- **缺陷 1**：`raw_write_emmc` 以整碟映像大小呼叫（2216：`file_size=7,818,182,656` > `0xFFFFFFFF`），`struct.pack("<I", byte_count)` 會丟 `struct.error`；`flash --full` 在送出任何寫入前就終止（靜態分析；未實機執行）。同理 `flash -p userdata --clear-wp`（userdata 4,432,330,752 bytes > 4 GiB）也會溢位；`system` 1.61 GB 則在範圍內。
- **缺陷 2**：若回應非 16 bytes、未知 ID 或 0x04 錯誤，回傳 False；但呼叫端 `handle_flash`（2541–2543）與 `raw_write_emmc`（2216）**完全忽略回傳值**，仍繼續寫入。
- **缺陷 3**：不清除 GPT 的 read-only attr（bit 60）；AB 是 SBL vendor 命令，依反組譯（`0x8016880`）推測是對 eMMC write-protect group 做 clear（`0x801bbcc(lba,sectors,r2=1)`），實際語意/涵蓋範圍未在 701KC 測試（未確認）。
- 沒有先讀取 WP 狀態（SBL 有 "Get Write-Protect-Status" 字串但工具未使用）。

### 1.5 `vendor_cmd_a5_erase_region`（1922–1950）

- 請求 `<IIII 0xA5,16,lba,sectors>`；回應迴圈最多等 60 秒（1933–1937）。
- **缺陷 1**：未檢查 `lba`/`sectors` 的 32-bit 範圍（只檢查 `end_lba < lba`，1924–1927 用 Python 大整數，無法偵測 32-bit 溢位）。
- **缺陷 2**：`hdr = self._cdc.read(16)` 後未檢查 `len(hdr) == 16` 就 `struct.unpack`（1938–1939）；超時回空 bytes 會直接 `struct.error` 中斷整個流程。
- **缺陷 3**：`0x04` + status 0 時 `continue` 會再次讀取，可能把後續資料當封包；成功後沒有 drain/post 清理。
- **缺陷 4**：`handle_flash --erase` 忽略 `erase_partition()` 回傳值（2544–2546），即使失敗仍繼續寫入；且先 erase 再寫入，若寫入失敗該分區已被清空。
- 無 erase 後驗證。

### 1.6 `vendor_cmd_ba_write_raw`（1954–2002）

- 請求 `<IIII 0xBA,16,lba,sectors>`；要求資料長度為 512 倍數（1955–1957）；`sectors = len(data)//512`（1958）。
- **缺陷 1**：無 32-bit lba/sectors 範圍檢查、無 `lba + sectors` 上界檢查（與 B9 不同）。
- **缺陷 2**：第一段回應讀 16 bytes（1967–1978）；若 `len(resp) != 16` 直接跳過（沒有 else 報錯），仍繼續送資料。只拒絕 `cmd_id == 0x04 && p3 != 0`；若為 0x04 且 p3==0 或任何其他 ID，都當成 OK。
- **缺陷 3**：送資料迴圈（1980–1988）以 1 MiB（1952）為單位呼叫 `EP_OUT.write`；若 short write 只把 `actual` 累加續送，若 0 或被阻塞可能無限期卡住；除 0 長度 ZLP 外無 timeout；USB 例外未捕捉（直接往上拋）。
- **缺陷 4**：送完後讀 16 bytes（1990–2002）：`len(resp) != 16` 時**沒有報錯，函式仍回傳 True**；若 `cmd_id != 0x04`（即使不是 0xBB）也記錄「0xBB 準備OK」並回報成功。SBL 完成封包應為 `0xBB, len=16, lba, sectors`（`0x80166ba`）。
- **缺陷 5**：沒有任何逐 chunk readback、寫後比對、重試或 resume；只回傳布林。

### 1.7 `raw_write_emmc`（2203–2252）

- 讀檔大小、檢查 512 倍數（2208–2213）；`chunk_sectors` 預設 2048（1 MiB，2203、2219），與 SBL BA 每次接收上限 1 MiB（`0x8016680`）相符。
- **缺陷 1**：2216 呼叫 AB clear WP 但忽略回傳值，且整碟大小必觸發 32-bit `struct.error`（見 1.4）。
- **缺陷 2**：**未檢查輸入映像大小是否等於裝置總 sectors**（15,269,888）；比裝置小的映像會只寫前面部分，之後仍回傳 `True` 並印「eMMC全体のリストア完了！」（2246–2249）。比裝置大則可能超出裝置範圍（SBL 是否拒絕未確認）。
- **缺陷 3**：從 LBA 0 依序寫，先寫 MBR/GPT（LBA 0–2047），再往後；**無斷點/續傳/回滾**。中斷後重跑一律從 LBA 0 開始；沒有記錄最後成功 LBA（只有錯誤訊息中的 current LBA，2233）。
- **缺陷 4**：Linux 模式下不做 `self._cdc.connected` 檢查、不 sleep（2238–2244 只在 Windows 分支）；USB 中途斷線只能在例外時中止。
- **缺陷 5**：無寫後驗證；無映像 SHA-256 檢查；無備份/rollback；無電源/USB 穩定前置檢查。

### 1.8 `handle_flash`（2510–2552）

- 先 `read_gpt()`（2520–2524，僅讀 primary GPT 並驗證 entry CRC；不驗 backup GPT）。
- `--full` → `raw_write_emmc`（2526–2528），不支援 `--clear-wp/--erase/--pad`（README 也說明）。
- 分區寫入：`data = input_file.read_bytes()` 一次讀入記憶體（2539）；**未檢查 `len(data)` 是否 ≤ 分區大小**（`write_partition` 2070–2080 只支援不足時補零，不截斷、不拒絕過大）。映像大於分區時會從 `first_lba` 覆寫到後續分區（可能包含 GPT/下一個分區），十分危險。
- `--clear-wp`（2541–2543）、`--erase`（2544–2546）回傳值皆未檢查。
- 成功結論只依 `vendor_cmd_ba_write_raw` 回傳 True（2549–2550），而該函式可能偽陽性成功（1.6 缺陷 2/4）。
- 無 flash 後自動 verify；無 SHA-256；無斷電保護；無 resume。

### 1.9 `handle_verify`（2569–2593）

- 只支援單一 `--partition` + `-i`；**無 `--full` / 全碟 verify**（parser 定義 2725–2732；handle_verify 只讀 partition）。
- `local_crc = checksum_file(local_file)` 對整個 local 檔案計算（不依分區大小裁切/補零，2583）；`remote_crc = partition_checksum(partition)` 對裝置分區完整 sectors 計算（2043–2048）。
- 演算法為 32-bit 加法（1.3），不是 CRC32；無檔案大小比對；碰撞容易。
- 不管 `[OK]` 或 `[NG]`，程式最後都沒有 `sys.exit(1)`（main 2596–2821 無錯誤 exit code），自動化腳本無法只靠 exit code 判斷成敗。

### 1.10 `handle_erase`（2555–2566）

- 只做 `read_gpt()` 與名稱存在檢查，直接呼叫 A5 erase；無範圍/保護檢查、無 WP 清除、無二次確認、無 erase 後驗證；失敗只印錯誤。

## 2. GPT primary/backup type GUID 不一致的影響

- 本機已知（`701KC_stage2_backup_report.md` §7、`stage2/logs/gpt_analysis.txt`）：primary（LBA 1）與 backup（LBA 15269887）的 entry array CRC 不同（`0xA01EC9C2` vs `0xD3517DA2`）；名稱、unique GUID、LBA、sectors、attrs 全同，唯一差異是 `sbl1↔sbl1bak`、`tz↔tzbak`、`rpm↔rpmbak`、`aboot↔abootbak` 四對 type GUID 互換。
- 工具 `read_gpt()`（2084–2138）只讀 primary（LBA 1、entries LBA 2），驗證 primary entry CRC（2112–2114）；不使用 backup 的 type GUID，故分區名稱/LBA 對照不受影響（primary 與 Linux sysfs 一致）。
- `flash --full` 若成功會整段寫回 primary 與 backup（映像大小 7,818,182,656 = 15,269,888 sectors），原樣保留不一致；但 **現行程式在 AB 32-bit 溢位就先失敗**。
- 風險：若日後用 `gdisk`/`parted` 等「修復 GPT」工具，backup type GUID 會被改成與 primary 一致（或反之），破壞原廠 bytes；也可能改變 unique GUID/attrs。還原流程應避免自動修復 GPT，改以 raw bytes 整段比對。
- 工具分區層級 flash 只依 primary LBA 寫入；backup GPT 不會同步更新（若改動分區表/GPT 本身，另當別論）。

## 3. 覆寫 SBL1 的位置與失去 EDL 的風險

- SBL1 位於 User Area LBA 133120–135167（offset `0x4100000`，1 MiB）；SBL1 內含 `/mmc1/NOTPUSH` + `DEVKEYDL` 觸發邏輯（`0x8012d50`）與 Sahara 命令實作。**SD 觸發 EDL 靠的就是 SBL1**。
- 若 `sbl1` 寫入中途失敗/內容錯誤：
  - SD `NOTPUSH` 觸發無法執行 → 無法再以本機已知的唯讀方式進入 Kyocera EDL。
  - 是否有 `sbl1bak` 自動 fallback：SBL1/aboot 字串與 GPT 有 `sbl1bak`/`abootbak`，但未確認 PBL 會自動從 `sbl1bak` 開機（未確認）。
  - 是否可用 `NOTPSEDL`（`mode.md`：対応してれば 9008）或硬體測試點強制 PBL 9008：701KC 未確認，且本階段禁止裝置操作。
  - 因此「覆寫 SBL1 失敗 → 可能永久失去 EDL/變磚，只能靠未確認的 9008/硬體救援」為**高度可能**。
- `aboot`（LBA 143360，2 MiB）損壞可能影響 fastboot/開機驗證；`abootbak` fallback 亦未確認。
- 工具沒有將高風險 bootloader 分區排在最後寫、沒有先備份確認、沒有寫入後 readback、沒有斷電保護；以目前可靠度不應寫入 bootloader 分區或 `--full`。

## 4. 可靠度總結

| 能力 | 現況 | 證據等級 |
|---|---|---|
| 唯讀 B9 全碟 dump | 已在本機成功兩次，除 bootwork 外位元一致 | 已確認（Stage 2 日誌/映像） |
| A7 checksum | 實作為 32-bit 加法總和，非 CRC；僅分區、無 size 檢查、exit code 不看結果 | 已確認（原始碼 + SBL 反組譯） |
| BA 寫入 | 有實作但主機錯誤處理不完整（假成功、無 readback、無 bounds、AB 4GiB 溢位） | 已確認（原始碼；未實機寫入） |
| 分區 flash | 映像過大可覆寫後續分區；未驗證寫入結果 | 已確認（原始碼） |
| 全碟 flash | 尚未寫入就因 AB byte_count 7.8GB 32-bit 溢位丟例外（靜態） | 已確認（原始碼推導；未執行） |
| A5 erase / AB clear WP | 呼叫端忽略失敗、response 解析不嚴謹 | 已確認（原始碼） |
| 全碟 verify | 無此功能；僅分區 A7 | 已確認（原始碼） |
| resume / rollback | 無 | 已確認（原始碼） |
| 失去 EDL 風險 | sbl1 是 NOTPUSH 觸發與 Sahara 所在；毀損可能無法再進 EDL | 高度可能（SBL 反組譯 + 未確認 fallback/9008） |

**結論：有能力讀取（B9/A7）不代表有能力安全還原。** 現有工具不具備可靠寫入＋驗證能力；在補強並實測前，不應對 701KC 執行 `flash`/`erase`/`--full`。

## 5. 需要的前置與補強

1. 修正 32-bit 溢位：AB/clear-WP 改以 ≤4GiB 分段或直接傳 sectors；lba/sectors/byte_count 全面做 32-bit 與裝置總 sectors 上界檢查。
2. 嚴格大小檢查：分區寫入必須 `len(image) == partition_size`（或明示允許 pad 且只補不截）；`--full` 必須 `file_size == total_sectors*512`；寫入前驗證 image SHA-256 與 GPT。
3. 嚴格錯誤處理：所有 vendor 回應必須驗證 ID/len/echo（BA 準備包與 0xBB、AB 0xAC、A5 0xA6、A7 0xA8 lba/bytes）；任何短讀/超時/未知 ID 立即中止；AB/erase 失敗即停。
4. 寫後驗證：每個 chunk 或每個分區寫入後以 B9 讀回 + 主機 SHA-256 比對（或至少 B9 讀回全分區比對）；A7 只當快速預檢；新增全碟/多分區 verify 且失敗回非零 exit code；驗證 GPT primary/backup CRC 與原備份一致。
5. 雙備份與唯讀保護：保留現有 `backups/701KC_full_emmc_20261225.img` + 第二份異地/不同載體備份並核對 SHA-256；保留 sbl1/aboot/tz/rpm 等小分區副本；還原前先重新 dump 目前 GPT/關鍵分區確認裝置狀態。
6. 救援方案先行：若要寫 bootloader 或 full，必須先確認 9008/QDL 或硬體測試點救援路徑（目前對 701KC 未確認），以及 `sbl1bak`/`abootbak` 是否會被 PBL/aboot 使用（未確認）。
7. 連線/電源穩定：電量充足並接電、避免 USB hub、關閉自動休眠、優先用原生 Linux/libibusb（WSL+usbipd 曾出現重枚舉/握手不穩，`stage2/logs/tool_dump_boot_f2.txt` 前段），必要時加 write delay 與 chunk 重試；MountGuard 只管 Windows 自動掛載，不保證寫入安全。
8. Resume/rollback 設計：以固定 chunk 記錄已驗證 LBA 進度、支援從最後成功 chunk 續寫；先寫低風險 Android 分區並驗證，bootloader 分區最後處理；預留 rollback 計畫（但無硬體 A/B 驗證前不可假設可回滾）。
9. GPT 注意：不要用 parted/gdisk 自動修復 backup type GUID；以 raw bytes 寫回並保留原不一致；若只寫單一分區，確認不跨越分區邊界。
