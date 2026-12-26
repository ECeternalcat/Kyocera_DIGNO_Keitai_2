# 701KC 原廠 eMMC User Area 備份

- 裝置：Kyocera NP701KC（Android serial `920208309388`；EDL Sahara serial bytes `7e6ca40c` → `212102270`）
- 備份方式：Kyocera EDL（USB `0482:0a7f`）唯讀 B9 raw LBA 讀取，使用 `coara-chocomaru/kyocera-edl` 的 `tool_fast2.py`
- 讀取時間：2026-12-25 00:04:40 – 00:17:50 TST（第一次）；00:23:42 – 00:36:41 TST（第二次驗證）
- 範圍：eMMC User Area 全部 15,269,888 sectors（LBA 0–15,269,887），**不含 boot0／boot1／RPMB**

## 主備份

| 檔案 | 大小 | SHA-256 |
|---|---:|---|
| `701KC_full_emmc_20261225.img` | 7,818,182,656 bytes（7.28125 GiB） | `e03ae32c90ce073d076da9f2f779b4c535b33327fff35df61657a7ce0228f23d` |

- 已由 Windows 端重新計算 SHA-256，與 WSL 原檔一致。
- 內容：MBR、primary GPT、primary entry array、backup entry array、backup GPT、41 個分區全部內容與 gap。
- primary GPT 與 backup GPT 的 entry-array CRC 不同（`0xA01EC9C2` vs `0xD3517DA2`），原因已確認：`sbl1`↔`sbl1bak`、`tz`↔`tzbak`、`rpm`↔`rpmbak`、`aboot`↔`abootbak` 的 type GUID 成對互換；其餘欄位相同。**請勿任意「修復」GPT 而改變原位元組。**

## 二次獨立讀取驗證

- 第二次完整 dump 檔案（WSL 內 `/root/701KC_backup/701KC_full_emmc_verify.img`）大小相同，SHA-256 為 `8c7a82b4a815e341e20a0f003996ac0148d888ed6f100a0aa4f227a6fc78a4cc`。
- 兩者差異僅在 `bootwork` 分區內 3 個 4 KiB block（開機日誌計數：`@BOOTLOG Index:0155→0156`、`SBL1 Loop:0005→0006`、`SBL1DDR` 新 log block）；其餘 40 個分區與 GPT 全部 byte-identical。
- 排除 `bootwork` 16 MiB 後，兩份映像 SHA-256 完全相同：
  `513020bc14224aa277a01a6e8cd6c642778f8f2657a36c18525adade565aab3d`
- 差異細節：`../stage2/logs/compare_two_dumps.txt`、`../stage2/logs/bootwork_diff_details.txt`、`../stage2/logs/excluding_bootwork_sha256.txt`。

## 獨立小分區交叉驗證（`test/`）

| 檔案 | 分區 | 大小 | SHA-256 | 對應完整映像 |
|---|---|---:|---|---|
| `test/test_sbl1.img` | `sbl1` | 1,048,576 | `465cc8d819f4d5123fd0ac2c55a1f23e9410fcaae6a40f1cc8732d4dfe18e77d` | 一致 |
| `test/test_rpm.img` | `rpm` | 524,288 | `ba09b255250d1883e9bedf731c06df490d6caafc4d02de38ce4312089f4ed24d` | 一致 |
| `test/test_boot_f2.img` | `boot` | 16,777,216 | `dfae71137bf12b4ff678e9835ecbdcb841997a9b6bb6555c91f336b7f0812af3` | 一致 |

## 分區清單與雜湊

- `manifest/partition_sha256.txt`：41 個分區的 index、名稱、first LBA、sectors、bytes、attrs、SHA-256、型別特徵。
- `manifest/partition_manifest.json`：同上之 JSON 格式，含 type GUID 與 unique GUID。

## 重要限制

1. **本映像不是 factory reset 後的空白映像**：包含目前 `system`（build `102.0.2900`）、`userdata`、`cache`、`persist` 等實際內容，內含使用者資料，請妥善保管。
2. **不含 boot0／boot1／RPMB**；boot0／boot1 未由 EDL 工具讀取，RPMB 需認證金鑰。
3. **尚未執行任何還原**；還原需另行評估與批准。`modem` 分區在 primary GPT 有 bit 60（read-only）屬性；`flash --full` 會先清除 write-protect，未經批准不可執行。
4. **GPT primary/backup 不一致**：若寫回，應原樣保留兩份 GPT bytes，不要用會自動修復 GPT 的工具處理備份檔。
5. 跨裝置還原不建議：`modemst1/2`、`persist`、`keystore` 等可能含裝置個別資料或校準值。
6. **現有 `kyocera-edl` 工具不具備安全還原完整映像的能力**（第三階段稽核）：`flash --full` 會先在 AB clear-write-protect 的 32-bit `byte_count` 溢位失敗；即使修補，仍缺 readback、嚴格回應檢查、大小檢查、全碟 verify 與 rollback；寫壞 `sbl1` 可能失去 EDL 入口。詳細見 `../701KC_stage3_report.md` 第 6 節與 `../701KC_stage3_edl_b.md` 第 4 節。

完整過程與證據見 `../701KC_stage2_backup_report.md` 與 `../701KC_partition_map.md` 第 9 節。
