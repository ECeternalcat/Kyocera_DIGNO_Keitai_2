# 本地引用檔案與不修改聲明

- 調查日期：2026-12-25
- 本階段新增檔案：
  - `701KC_stage3_history_c.md`（主報告，位於工作目錄根）
  - `stage3/c_analysis/README.md`
  - `stage3/c_analysis/sources.md`
  - `stage3/c_analysis/sources.json`
  - `stage3/c_analysis/701kc_findings.md`
  - `stage3/c_analysis/901kc_findings.md`
  - `stage3/c_analysis/model_comparison.md`
  - `stage3/c_analysis/tools_diag_edl.md`
  - `stage3/c_analysis/risk_assessment.md`
  - `stage3/c_analysis/search_log.md`
  - `stage3/c_analysis/local_refs.md`（本檔）

## 未修改之既有檔案（唯讀引用）

| 檔案 | 用途 | 本階段是否修改 |
|---|---|---|
| `701KC_sources.md` | 第一階段來源表；S1–S14 與第二階段新增來源 | 否 |
| `701KC_system_report.md` | 第一階段系統／屬性／SELinux／權限 | 否 |
| `701KC_stage2_backup_report.md` | 第二階段 Kyocera EDL 唯讀連線、`info`、full dump、退出 EDL | 否 |
| `701KC_backup_feasibility.md` | 第一階段備份可行性分析 | 否 |
| `701KC_hardware_report.md` | 硬體報告（未修改） | 否 |
| `701KC_partition_map.md` | 分區表（未修改） | 否 |
| `Docs/Unlocking and Rooting the Kyocera DIGNO Keitai 3 (902KC).md` | j4ln 902KC 文章本機副本（2026-06-05） | 否 |
| `raw_adb/*` | 第一階段 ADB 唯讀採集 | 否 |
| `stage2/kyocera-edl-main/*` | coara 工具原始碼與 `tool_fast*.py` | 否（僅靜態閱讀） |
| `stage2/logs/*` | 第二階段 EDL 日誌／GPT 分析／dump 比對 | 否 |
| `backups/701KC_full_emmc_20261225.img` 與 `backups/manifest/*` | 第二階段完整備份與 manifest | 否 |
| `Tools/kyocera-edl-main.zip` | 工具原始 ZIP | 否 |
| `stage3/main_analysis/*` | 其他分析線抽取的映像、cert、sigblock、strings | 否（僅列檔名／存在性；未修改） |

## 本階段未執行

- 未執行 `adb`（任何子命令）
- 未執行 `reboot`／`fastboot`／EDL 連線
- 未執行 `tool.py`、`tool_fast*.py` 或任何寫入／erase／flash
- 未建立 SD 觸發卡
- 未修改裝置設定、屬性或權限
- 未修改既有報告或備份

## 本地證據引用說明

- **701KC EDL 已確認（唯讀）**：引用 `701KC_stage2_backup_report.md` 與 `stage2/logs/tool_info_try1.txt`、`stage2/logs/full_dump.log`、`stage2/logs/full_dump_verify.log`；本階段未重新連線驗證。
- **701KC 簽章檔案存在性**：`stage3/main_analysis/boot_cert0.der`、`recovery_cert0.der`、`boot_sigblock.bin`、`recovery_sigblock.bin`、`aboot.img`、`sbl1.img`；本報告僅記錄檔案存在，未宣稱已完成密碼學分析。
- **701KC `chkcode` 分區全 0x00**：見 `701KC_stage2_backup_report.md` 第 192 行附近（分區內容彙整）。
- **GPT primary/backup CRC 不一致**：見 `raw_adb/34_dmesg.txt`、`701KC_partition_map.md`、`701KC_stage2_backup_report.md`；本報告引用既有結論。
