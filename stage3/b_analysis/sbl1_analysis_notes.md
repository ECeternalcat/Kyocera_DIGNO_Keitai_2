# 701KC SBL1 靜態分析備忘（Agent B，唯讀）

- 來源：`backups/701KC_full_emmc_20261225.img`（唯讀抽取）
- 分區：`sbl1` LBA 133120–135167（2048 sectors = 1,048,576 bytes）
- SHA-256：`465cc8d819f4d5123fd0ac2c55a1f23e9410fcaae6a40f1cc8732d4dfe18e77d`
- 檔案：`stage3/b_analysis/sbl1.img`
- ELF：32-bit ARM ET_EXEC，entry `0x8006ca0`；code/data segment file offset `0x3000` → VA `0x8005800`（size `0x35084`）
- 工具：Python 3 + capstone 5.0.7（ARM Thumb-2 模式），僅讀取檔案，未執行任一行動裝置操作。
- 反組譯節錄：`stage3/b_analysis/sbl1_sahara_disasm.txt`
- 字串：`stage3/b_analysis/sbl1_relevant_strings.txt`

> 位址換算：`VA = 0x8005800 + (file_offset - 0x3000)`（僅限 code segment；0x3000–0x38084）。
> 下面所有位址均為 SBL1 ELF 的虛擬位址（未載入實機）。

## 1. 開機模式觸發字串與邏輯（已確認：靜態反組譯）

- `0x8012e18 "/mmc1/NOTPUSH"`，xref `0x8012d5e`；`0x8012e28 "DEVKEYDL"`，`0x8012e4e "/mmc1/CHKCODE"`，`0x8012e58 "/mmc1/CHKCDDEL"`，xref 0x8012d9e / 0x8012dd2 / 0x8012e0a。
- 函式 `0x8012d50` 依序開啟 `/mmc1/NOTPUSH`、`/mmc1/CHKCODE`、`/mmc1/CHKCDDEL`，各讀 8 bytes 與常數 `DEVKEYDL`（或 `CHKCODEDEL`）比對；回傳值 1/2/3（0 = 一般開機）。
  - `0x8012d5e`：`adr r0, "/mmc1/NOTPUSH"` → `bl 0x801ca98`（檔案開啟）→ `bl 0x801cc84`（讀 8 bytes）→ 比對兩個 32-bit word（`DEVKEYDL`），成功時 `movs r0,#2; pop`。
  - 因此 **SD 觸發 EDL 的檢查程式碼在 SBL1 內**。若 sbl1 被寫壞，插入含 NOTPUSH 的 SD 卡也無法由 SBL1 進入 Kyocera EDL（除非 PBL/其他路徑另有救援；本機未確認）。
- `0x802ffc0 "Start write protect clr"`（xref 0x802ff92）、`0x802ffd8 "Enter boot Sahara"`（xref 0x802ffa0、0x802ffec）→ 進入 Sahara 路徑。

## 2. Sahara 命令分派器（已確認：靜態反組譯）

- 函式起點約 `0x8017240`：
  - `0x801726e` 接收封包；`0x8017272 ldrb r0,[r0]`：**只檢查命令 ID 的低 8 位元**。
  - 明確比較：`0x02`(HELLO_RSP)、`0x05`、`0x07`(RESET)、`0x0A`、`0x0C`、`0x0D`(EXECUTE)、`0x0F`、`0x11`、`0xA1`、`0xA3`、`0xA5`(erase)、`0xA7`(checksum)。
  - `0xA9..0xBA` 以 `tbb [pc,r0]` 跳表分派（`0x80172b4 subs r0,#0xa9; cmp r0,#0x12; bhs default; tbb`）。跳表位於 `0x80172be`，實際有實作的命令：
    - `0xA9` → `0x8016824`（set write-protect，回應 0xAA）
    - `0xAB` → `0x8016880`（clear write-protect，回應 0xAC）
    - `0xAD` → `0x80160d4`
    - `0xAF` → `0x8015f78`（回應 0xB0）
    - `0xB1` → `0x8015fe0`（回應 0xB2）
    - `0xB3` → `0x8016c44`
    - `0xB5` → inline `0x8017482`（回應 0xB6）
    - `0xB7` → `0x80174b2`（連線狀態/繼續等待）
    - `0xB9` → `0x80165ec`（raw read）
    - `0xBA` → `0x8016640`（raw write，完成回應 0xBB）
    - 偶數命令 `0xAA/0xAC/0xAE/0xB0/0xB2/0xB4/0xB6/0xB8` 落 default（0x801738e → 0x80174da）。
  - 分派表內**沒有**任何「選擇 boot0/boot1/LUN/partition access」的命令或參數。

## 3. B5 SecureBoot handler（已確認：靜態反組譯；解讀含限制）

- `0x8017482`：
  - 檢查 SBL1 狀態 `[r6+#0xd] == 0xB`（連線/命令模式）。
  - 檢查請求長度 `r4 == 8` 且封包 `[+4] == 8`（與工具 `struct.pack("<II", 0xB5, 8)` 一致）。
  - 回應：`cmd=0xB6`、`len=0xC`、第三個 word = `r7`。
  - 在分派函式入口 `0x8017246 movs r7,#0`，整個迴圈（`0x8017250..0x80174d8`）內未見對 `r7` 的寫入（僅在 pop 還原）；依 ARM ABI，被呼叫函式不得破壞 r7。
- **結論：此 sbl1 版本的 B5 handler 第三個 word 恆為 0。** 工具會把 0 印成 `SecureBoot OFF`，但這不代表 SBL/aboot 的實際驗證狀態被關閉；只能說 B5 回應為 0（高度可能為硬編碼常數，非讀 fuse/secure boot 狀態）。
- 對照 aboot 內字串：存在 `boot_verifier`、GREEN/YELLOW/ORANGE/RED boot state、`Device is unlocked! Skipping verification...`、`use_signed_kernel=%d, is_unlocked=%d, is_tampered=%d`、`Device verification failed. Rebooting into recovery.` 等（`aboot_bootstate_strings.txt`）。故實際 boot 驗證狀態要看 aboot/Android 屬性，不能只看 B5。

## 4. B9 raw read handler（已確認：靜態反組譯）

- `0x80165ec`：
  - 檢查 `r1`（封包長度）== 0x10，且 `[r4+4] == 0x10`（與工具 `<IIII 0xB9,16,lba,sectors>` 一致）。
  - `ldrd r1,r5,[r4,#8]` → `r1 = lba`、`r5 = sectors`。
  - `ldr r0,[pc,#0x34]`（buffer 指標）→ `mov r2,r5` → `bl 0x801bb44`。
  - `lsls r1,r5,#9`（bytes = sectors*512）→ `bl 0x8016fa0`（送出資料/封包）。
- `0x801bb44`（mmc read wrapper）：
  - 檢查 `cmp r4,#0x10000; bhs error 0x51` → **單次 B9 sectors 必須 < 65536（最大 65535 sectors = 33,553,920 bytes）**，否則回傳錯誤碼 0x51。
  - 呼叫 `0x8032668(handle, lba, buffer, sectors)`（SDCC/MMC 讀取）。
- **參數只有 32-bit LBA + 32-bit sectors，沒有 partition/boot-area/LUN 欄位，也沒有呼叫 CMD6/PARTITION_CONFIG 切換。** 位址空間是 User Area 的 LBA（0..15,269,887）。

## 5. BA raw write handler（已確認：靜態反組譯）

- `0x8016640`：
  - `ldrd r8,r5,[r7,#8]` → `r8 = lba`、`r5 = sectors`。
  - 呼叫 `[handle+0x28]` 取得某上限（`lsr.w sb, r0, #9` 為 sectors 上限；其值未在靜態路徑中直接確認），迴圈以 `bl 0x8016ed4` 接收資料（`mov.w r2,#0x100000`，每次最多 1 MiB）、`bl 0x801bb8c` 寫入（→ `0x803274c`）。
  - 完成後 `0x80166ba movs r0,#0xbb; movs r1,#0x10; strd r0,r1,[r6]`，並回填 `[r7+8]`（lba）、`[r7+0xc]`（sectors）→ **回應 0xBB, len=16, lba, sectors**。
- 無 per-chunk readback/verify；錯誤時透過 `bl 0x80168dc` 送錯誤封包（工具端以 0x04 錯誤封包解析）。

## 6. AB/A9 write-protect、A5 erase、A7 checksum（已確認：靜態反組譯）

- `0xAB` → `0x8016880`：請求 len=0x10、`r0=[r4+8]=lba`、`r0=[r4+0xc]=byte_count`；非 0 時 `sectors = (byte_count>>9) + (byte_count&0x1ff ? 1 : 0)`，呼叫 `0x801bbcc(lba, sectors, r2=1)`；成功回應 `0xAC, len=0x10, lba, byte_count`。
  - `0xA9` → `0x8016824`：相同但 `r2=0`，回應 `0xAA`。可知 `0x801bbcc` 是 set/clear write-protect 的包裝。
- `0xA5` → `0x8016590`：請求 len=0x10、`ldrd r0,r1,[r4,#8]`（lba, sectors），檢查 `lba <= end`，呼叫 `0x801baf0(lba, sectors)`（內部以 `movw r5,#0x2000` = 8192 sectors 分段呼叫 `0x80321d4`），成功回應 `0xA6, len=0x10`。
- `0xA7` → `0x8016458`：請求 len=0x10、`ldrd r5,r6,[r0,#8]`（lba, byte_count），`sectors = byte_count>>9 (+1 if remainder)`；迴圈每次最多 0x100 sectors 以 `0x801bb44` 讀取，將資料以 32-bit little-endian dword 累加（`add r3, ip`）→ 回應 `0xA8, len=0x14, lba, byte_count, sum32`。
  - **是 32-bit 加法 checksum，不是 CRC。**

## 7. eMMC 分區切換（boot0/boot1）相關（已確認：靜態反組譯）

- SDCC 層存在 `0x8032a88`：
  - 讀取 `[r4+0x78]`（快取 EXT_CSD 設定）、`[r4+0x7c]`（可用 partition bitmask）、`[r4+0x61]`（旗標）。
  - 建構 CMD6 SWITCH 參數：`ldr r1,[pc,#0x20]` 載入 literal `0x03B30000`（literal 位於 `0x8032acc`），`orr r0,r5,r0,lsl#3`、`orr r1,r1,r0,lsl#8`，再呼叫 `0x8032b10`（送出 CMD6：`movs r0,#6` → `0x80311c8`）。
  - 即 **EXT_CSD index 0xB3 (179) = PARTITION_CONFIG 的 write-byte SWITCH**，用來設定 PARTITION_ACCESS（User / boot0 / boot1）。
- `0x8032a88` 的 xref 只有 `0x8032ade`（`0x8032ad0` 函式內）與 `0x80330ea`（`0x80330c0` 函式內），均屬 SDCC/mmc 驅動層；**未被 Sahara 命令分派器或 B9/BA handler 呼叫**。
- SBL1 全字串中沒有 `boot0`、`boot1`、`ext_csd`、`EXT_CSD`、`partition_config` 字串。
- 因此：透過 B5/B9 讀 boot0/boot1 在 SBL1 命令面**不可行**；上面 `0x8032a88` 只是驅動層能力，不代表可由 Sahara 觸發，也不代表有未公開命令；是否存在其他未公開命令/路徑：**未確認**。

## 8. 唯讀路徑造成的最小寫入（已確認：日誌/映像比對）

- 兩次完整 dump（`stage2/logs/compare_two_dumps.txt`）僅 `bootwork` 3 個 4 KiB block 不同，為開機日誌（`@BOOTLOG`、`SBL1`、`SBL1DDR` Index/Loop 計數）。
- 因此進入 EDL 並執行 B5/B9 唯讀命令仍會讓 SBL 寫入 `bootwork` 日誌（少量 block），但 GPT 與其他 40 分區不變（已確認）。
