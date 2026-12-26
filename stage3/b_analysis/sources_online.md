# 網路公開資料查證紀錄（Agent B，第三階段）

> 查證日期：2026-12-25（本機系統時間）。所有來源均區分「是否 701KC 專屬」與「是否有實際操作證據」。
> 本階段僅唯讀查證，未對裝置執行任何操作。直接抓取遭 403 者標明，僅讀搜尋摘要或本機副本。

| # | URL | 作者／標題 | 日期 | 型號 | 實際操作證據 | 與 701KC 關聯／證據等級 |
|---:|---|---|---|---|---|---|
| W1 | https://github.com/coara-chocomaru/kyocera-edl | `coara-chocomaru`（コアラ）「Kyocera EDL Tool」 | repo 最後更新 2026-12-20（封存） | 文件未列機型；僅 KYOCERA_Android `0482:0a7f` | 無 701KC 公開紀錄；README 只有工具用法 | 本機 `Tools/kyocera-edl-main.zip` 同 commit `32e9e39`；提供 B5/B9/A7/A5/AB/BA 實作；**701KC 相容性由本機 Stage 2 唯讀驗證（已確認）**，但原 repo 未宣稱支援 701KC |
| W2 | https://github.com/coara-chocomaru/kyocera-edl/blob/main/mode.md | 同上「mode.md」 | 同上 | 未列機型 | 說明 FAT32 SD 放 `NOTPUSH` 進 Kyocera EDL（`0482:0a7f`）；`FASTBOOT` 需裝置支援；`NOTPSEDL`「対応してれば 9008」；`CHKCODE` 輔助 | 本機 701KC 已用 `NOTPUSH` 成功進入 EDL（已確認）；`FASTBOOT`/`NOTPSEDL` 對 701KC **未確認** |
| W3 | https://github.com/coara-chocomaru/kc_diag_shell | `coara-chocomaru`「Kyocera DIAG Shell」 | 封存 2026-12-20 | 未列機型；DIAG USB `05C6:9091` / `0482:0A8D` | 有工具；會讀寫 Factory Mode flag（0x20C0/0x20C1）、寫 `kcpermissive=0x04` | 非 EDL、會修改狀態；與 701KC 無公開驗證（未確認），第三階段禁止使用 |
| W4 | https://github.com/coara-chocomaru?tab=repositories | `coara-chocomaru` 專案列表 | 2026-12-25 取得 | 非機型專屬 | 無 | 其他公開 repo：`procinfo`(Java)、`mtk-fileoperation-tool`、`mtk-kyocera-dnand`、`mtk-preloader-mode`、`meta-dump`、`js202-twrp`、`CoaraUnpack`、`mononki2`、`ct2-br` 等；未見 701KC EDL 專屬工具（已確認：帳號頁面） |
| W5 | https://j4ln.com/blog/unlocking-and-rooting-the-kyocera-digno-keitai-3-902kc/ ；本機副本 `Docs/Unlocking and Rooting the Kyocera DIGNO Keitai 3 (902KC).md` | James j4ln「Unlocking and Rooting the Kyocera DIGNO Keitai 3 (902KC)」 | 2026-06-05 | **902KC/903KC/904KC** | **有（902KC）**：SD `FASTBOOT` 內含 `DEVKEYDL` 進 fastboot、`fastboot oem unlock-go`、TWRP、Magisk（截圖/Repo 可稽核） | 非 701KC。文末稱 SBL 有「OEM SAHARA debug protocol（full read/write eMMC）」，且稱「highly likely」其他 Kyocera Qualcomm 裝置也有；作者說另有 SBL1 反組譯專文，但本次搜尋未找到已發布專文。**701KC 未確認**；直接抓取 403，使用本機副本與搜尋摘要 |
| W6 | https://github.com/j4ln?tab=repositories | j4ln GitHub repos | 2026-12-25 取得 | 902KC | 有 TWRP/device tree repo（見 W5） | 未見 sbl1/OEM SAHARA 詳細文件或 701KC 專案（未確認） |
| W7 | https://jtechforums.org/t/can-you-unlock-and-root-kyocera-e4810/4227?page=11 （另 page=7、page=9） | JTech Forums「Can you unlock and root Kyocera E4810?」 | 未取得 | **E4810/E4830**（Kyocera 其他型號） | 討論 `DEVKEYDL`/`NOTPUSH`/`CHKCODE`、`kcpermissive`/Factory flag 4 | 非 701KC；直接抓取 403，僅搜尋摘要；旁證 SD 觸發概念存在於其他 Kyocera 型號，**701KC 未確認** |
| W8 | https://www.reddit.com/r/dumbphones/comments/1dc3h0s | Reddit「Rooting Kyocera 701KC or Sharp 601SH?」 | 未取得 | 701KC、Sharp 601SH | 無成功步驟；聲稱 bootloader 可解鎖但無證據 | 直接抓取 403；**未確認** |
| W9 | https://www.reddit.com/r/dumbphones/comments/13n2m3i | Reddit「Japanese phone workarounds...」 | 未取得 | 多款日本功能型 Android（摘要提及 701KC） | 無成功操作；稱 701KC OEM unlocking 灰顯、recovery 非 bootloader | 僅搜尋摘要；**未確認** |
| W10 | https://www.kyocera.co.jp/prdct/telecom/consumer/s/lineup/digno-keitai2/spec.html | 京セラ官方「DIGNO ケータイ2 スペック」 | 未標 | 701KC/702KC | 無（官方規格） | 背景；Android 5.1.1、8GB ROM 與本機一致（已確認官方頁存在；內容未逐項抓取） |
| W11 | https://www.softbank.jp/mobile/info/personal/software/20180821-01/ | ソフトバンク官方更新公告 | 2018-08-21 | 701KC（DIGNO ケータイ2） | 無 | 明載更新後 build **102.0.2900**，與本機一致（已確認官方公告） |
| W12 | https://github.com/saga0324/android_kernel_kyocera_afp | saga0324「android_kernel_kyocera_afp」 | 未標 | 含 **701KC**、702KC、703KC、KYF31、KYF39 等 | 無（kernel source 整理表） | 701KC：Android 5.1.1、Linux 3.10.49、build 103.0.3010、MSM8909 CAF；與本機 kernel 3.10.49 一致（背景，已確認 README 中繼資料） |
| W13 | https://www.kyocera.co.jp/prdct/telecom/consumer/lineup/kyf31-kyf34/spec/ | 京セラ官方 KYF31（GRATINA 4G）規格 | 未標 | KYF31（與 701KC 不同型號） | 無 | 僅確認 KYF31 為不同型號；未找到 KYF31 已驗證 EDL/root 方法（未確認） |
| W14 | https://github.com/qualcomm/qdl ；https://github.com/qualcomm/qdlrs ；https://github.com/openpst/sahara ；https://github.com/bkerler/edl/blob/master/edlclient/Library/sahara.py ；https://sources.debian.org/src/qdl/2.9-3/src/sahara.c | Qualcomm/開源社群 Sahara/EDL 工具 | 各版本 | 通用 Qualcomm（非 Kyocera） | 通用工具原始碼 | 標準 Sahara：HELLO_REQ=1/HELLO_RSP=2/READ_DATA=3/END_TRANSFER=4/DONE=5-6/RESET=7-8/CMD_READY=0xB/SWITCH_MODE=0xC/EXECUTE=0xD-0xE/EXECUTE_DATA=0xF；client cmd `SERIAL_NUM_READ=0x01` 回應 4-byte LE uint32。**不含 Kyocera vendor B5/B9/A5/A7/AB/BA**（背景，已確認原始碼/文件） |
| W15 | https://www.temblast.com/edl.htm | temblaster「EDL Utility」 | 未標 | 通用 Qualcomm | 無 Kyocera 證據 | 通用 Firehose/Sahara 背景；未列 boot0/boot1 讀取支援（背景） |
| W16 | https://phonedb.net/index.php?c=kyocera_digno_2_lte_701kc__702kc&id=12693&m=Device | PhoneDB「Kyocera Digno 2 LTE 701KC/702KC」 | 未標 | 701KC/702KC | 無（規格資料庫） | 摘要稱 eMMC 4.5，與本機 dmesg `unrecognised EXT_CSD revision 8` 有張力；直接抓取失敗 → **未確認** |
| W17 | https://forum.kaisaba.net/t/topic/1791 | kaisaba forum「チャレンジパッド3で遊びたいなー」 | 2026-07-10 | 京セラ チャレンジパッド3（MTK，非 701KC） | 有 MTK BROM 操作紀錄 | 非 701KC、非 Qualcomm EDL；僅作其他 Kyocera 裝置 boot mode 討論背景，不適用（背景/不採用） |

## 判讀摘要

1. **没有任何公開來源提供 701KC 的 Kyocera vendor command 規格（B5/B9/A5/A7/AB/BA）或 boot0/boot1 存取方法**；這些命令的格式來自本地 `tool.py` 與本機 SBL1 反組譯（已確認靜態）。
2. **902KC 的 j4ln 文章是唯一提到「OEM SAHARA debug protocol 可完整讀寫 eMMC」的公開說法**，但：只針對 902KC/903KC/904KC、作者稱 sbl1 專文尚未找到、對其他 Kyocera（含 701KC）僅為「highly likely」推測。**701KC 專屬性：未確認**。
3. `coara-chocomaru` 除了 `kyocera-edl` 外，另有 `kc_diag_shell`（DIAG、會改 flag）及多個 MTK/其他工具；無 701KC 專屬 EDL repo。
4. 701KC、902KC、KYF31 是不同型號群：701KC 為 MSM8909 / Android 5.1.1 / kernel 3.10.49（本機已確認）；902KC 為 902KC/903KC/904KC 世代（W5）；KYF31 為 GRATINA 4G 不同型號（W13）。不可互相套用 fastboot/unlock/TWRP/EDL 參數。
5. 通用 Qualcomm Sahara 文件只定義標準命令；Kyocera 擴充命令與 boot0/boot1 無公開文件 → 「SBL 是否另有未公開命令」標記**未確認**。
