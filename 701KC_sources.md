# 701KC 資料來源與證據紀錄（第一階段）

- 調查對象：Kyocera DIGNO Keitai 2 **NP701KC**，ADB serial `920208309388`
- 採集時間：2026-12-24 23:34–23:41 TST
- 本文件記錄所有本機與網路來源、適用機型、作者／日期、是否有實際操作證據，以及取得限制。
- 證據等級定義同 `701KC_hardware_report.md`。

## 1. 本機原始資料

### 1.1 工作區內提供資料

| 檔案 | SHA-256 | 性質 | 說明 |
|---|---|---|---|
| `Tools/kyocera-edl-main.zip` | `fde3b901578a4c5d0eaeb1a1cbbf7f03b1e863304a5a715fec409949b657906a` | 第三方工具原始碼壓縮檔（未執行） | zip 註解為 git commit `32e9e39bb21e8d6c32748b72c71bf268119bf1ff`，與 GitHub `coara-chocomaru/kyocera-edl` 最新 commit 相同；僅做靜態檢視 |
| └ `kyocera-edl-main/tool.py` | `6cd450fad79db72ae056eca49afc2d3147a370166485d2ea92695bc3b5340430` | 工具原始碼 | 靜態確認含 vendor 命令 `B5`（讀 SecureBoot）、`B9`（raw read）、`A7`（checksum）、`A5`（erase）、`AB`（clear WP）、`BA`（write raw）；未執行 |
| └ `kyocera-edl-main/README.md` | `ec2a5db896a0da517bd9fb092f08f52ff285f007a00ad527bb6bed408d7b5487` | 工具說明 | README 無支援機型表 |
| └ `kyocera-edl-main/mode.md` | `bedab6a5b5b523f6c910629fbe78c56d4915d9fd269d3f89559379e3f000acc1` | 模式說明 | 記載 `NOTPUSH`/`CHKCODE`/`FASTBOOT`/`NOTPSEDL`/`CHKCDDEL` 與 VID/PID `0482:0a7f`；無 701KC 驗證 |
| `Docs/Unlocking and Rooting the Kyocera DIGNO Keitai 3 (902KC).md` | （工作區文件） | 902KC 部落格文章本機副本 | 日期 2026-06-05；內容明示 902KC/903KC/904KC 系列，非 701KC；見下方 j4ln 條目 |

> 上述工具僅做解壓縮與靜態閱讀（`unzip -p`、`grep`、文字檢視），**未執行 `tool.py`、未建立 SD 觸發卡、未連接 EDL 模式**。

### 1.2 本機 ADB 唯讀採集

- 目錄：`raw_adb/`
- 索引與重現命令：`raw_adb/commands.tsv`、`raw_adb/exit_codes.tsv`、`raw_adb/README.md`
- 完整性清單：`raw_adb/SHA256SUMS.txt`
- 重要原始檔：
  - `01_getprop_all.txt`、`02_build_prop.txt`、`47_prop_boot.txt`：完整屬性與 build.prop
  - `05_proc_version.txt`、`06_proc_cpuinfo.txt`、`07_proc_meminfo.txt`、`16_soc0.txt`：核心／SoC／CPU／RAM
  - `10_proc_mounts.txt`、`11_proc_partitions.txt`、`32_df.txt`、`49_proc_partitions_2.txt`：掛載與分割
  - `20_mmc0_core.txt`、`21_mmc0_device.txt`、`22_mmc0_device_listing.txt`、`53_partition_map_clean.txt`、`55_extra_props_and_part_ro.txt`：eMMC 與 41 分區
  - `12_id.txt`、`13_getenforce.txt`、`14_selinux_enforce.txt`、`15_getsebool.txt`、`43_selinux_contexts.txt`：身分與 SELinux
  - `25_dev_listing.txt`、`26_dev_block_listing.txt`、`27_dev_block_platform.txt`、`28_by_name.txt`、`29_direct_nodes.txt`、`30_block_read_test.txt`：`/dev` 與 block 讀取拒絕證據
  - `34_dmesg.txt`：開機 cmdline、eMMC 探測、GPT CRC 訊息、AVC 拒絕
  - `54_debugfs_mmc0.txt`、`56_debugfs_mmc0_card.txt`、`57_debugfs_mmc0_read_test.txt`：debugfs/EXT_CSD 為 root-only、shell 不可讀
  - `41_ls_system.txt`、`42_su_search.txt`、`44_recovery_files.txt`、`48_installed_emmc_tools.txt`：檔案與工具存在性
  - `37_packages.txt`、`39_dumpsys_diskstats.txt`、`40_dumpsys_mount.txt`、`45_thermal_battery.txt`、`50_dumpsys_battery.txt`

### 1.3 採集方法與主機環境

- 主機：Windows 10.0.26100，ADB 1.0.41 / Platform Tools 37.0.3-16887417（`raw_adb/00_host_adb_version.txt`）
- 主機同時連接 3 台 ADB 裝置：`5f87dc220503`（Redmi 9）、`920208309388`（701KC/NP701KC）、`adb-HA1WEWZD-LwMPri...`（ turner）；**所有命令皆用 `adb -s 920208309388`，未操作其他裝置**（`raw_adb/00_host_adb_devices.txt`）
- 失敗／重採紀錄：
  - `51_partition_uevent_all.txt`：第一次以 `seq 1 41` 迴圈列舉失敗（裝置 `seq` 輸出帶 CR，路徑不存在），**未修改，保留供追溯**；
  - `52_partition_full_map.txt`：以 `printf` 嘗試標記時裝置無 `printf`，輸出夾雜 `printf: not found` 但資料可讀，保留原始輸出；
  - `53_partition_map_clean.txt`：改用明確清單與 `echo` 重採，為分區表主要引用來源；
  - `08_proc_cmdline.txt`：shell 讀取 `/proc/cmdline` 被拒；cmdline 內容改由 `34_dmesg.txt` 取得。

## 2. 網路來源

> 說明：下列多位址若直接抓取遭 403／限制，會明確標示；此時僅採用搜尋結果摘要，並在報告中降級為「未確認」或僅作背景。所有來源均區分是否針對 701KC、是否有實際操作證據。

| # | 原始網址 | 標題／作者／日期 | 適用機型 | 實際操作證據 | 用途與限制 |
|---:|---|---|---|---|---|
| S1 | https://www.kyocera.co.jp/prdct/telecom/consumer/s/lineup/digno-keitai2/spec.html | 「スペック｜DIGNO® ケータイ2」／京セラ（官方）／未標日期 | DIGNO ケータイ2（含 701KC/702KC 系列） | 無（官方規格） | 官方規格；搜尋摘要列出 Android 5.1.1、四核 1.1 GHz、RAM 1 GB、ROM 8 GB。本機規格以本機採集為準；此頁僅作外部對照【已確認（官方頁存在）；規格內容部分由搜尋摘要，未逐項直接讀取表格】 |
| S2 | https://www.softbank.jp/mobile/info/personal/software/20180821-01/ | 「DIGNO® ケータイ2をご利用中のお客さまへ（2018年8月21日）」／ソフトバンク株式会社（官方）／2018-08-21 | DIGNO ケータイ2（701KC，SoftBank） | 無（官方更新公告） | 明載更新後建置編號 **102.0.2900**，與本機 build 一致；無完整備份或 EDL 資訊【已確認（官方公告）】 |
| S3 | https://github.com/saga0324/android_kernel_kyocera_afp | `android_kernel_kyocera_afp`／GitHub 使用者 `saga0324`／未標日期（README 表格） | 多款 Kyocera Android Feature Phone，含 **701KC**、702KC、703KC、KYF31、KYF39 等 | 無（核心原始碼整理表） | README 列 701KC：Android 5.1.1、Linux 3.10.49、軟體版本 103.0.3010、CAF `LA.BR.1.2.3-10710-8x09.0`、`701KC_defconfig`；只是資料整理，不是 root/EDL/備份工具【已確認（README 中繼資料）】 |
| S4 | https://j4ln.com/blog/unlocking-and-rooting-the-kyocera-digno-keitai-3-902kc/ ；本機副本：`Docs/Unlocking and Rooting the Kyocera DIGNO Keitai 3 (902KC).md` | 「Unlocking and Rooting the Kyocera DIGNO Keitai 3 (902KC)」／j4ln（部落格與 TWRP repo 作者）／2026-06-05 | **902KC、903KC、904KC**（文章聚焦 902KC） | **有（902KC）**：敘述 SD `FASTBOOT` 觸發、`fastboot oem unlock-go`、TWRP、Magisk；附截圖與 TWRP repo/GitHub Actions 可稽核 | 證明 902KC 有公開操作紀錄；**明確不可套用到 701KC**。文末稱 SBL 有 OEM SAHARA debug 協定可完整讀寫 eMMC，但原文是「likely Kyocera ships this functionality across their other Qualcomm devices」的推測，對 701KC 未確認。直接抓取部落格回 403，採用本機副本全文【902KC：已確認（作者自述＋公開 repo）；701KC：未確認】 |
| S5 | https://github.com/coara-chocomaru/kyocera-edl ；https://github.com/coara-chocomaru/kyocera-edl/blob/main/mode.md ；https://github.com/coara-chocomaru/kyocera-edl/blob/main/README.md ；https://github.com/coara-chocomaru/kyocera-edl/commits/main | `kyocera-edl`／GitHub 使用者 `コアラ (coara-chocomaru)`／commits 2026-10-21 至 2026-12-20；**2026-12-20 封存** | **未列機型**；文件只說 Kyocera EDL（VID `0x0482`、PID `0x0a7f`）、支援時可進 fastboot/9008 | 無 701KC 操作紀錄；Issues 0、PR 0；頁面僅見工具原始碼（未查 releases） | 提供 Kyocera EDL 觸發檔名與 vendor 命令實作；本地 zip 與最新 commit `32e9e39` 相符。工具含 `flash`/`erase` 寫入功能，且無 boot0/boot1/RPMB 支援；對 701KC 相容性**未確認**。GitHub API 遭 rate limit，改用 HTML/raw 頁面【工具存在：已確認；701KC：未確認】 |
| S6 | https://github.com/coara-chocomaru/kc_diag_shell ；https://github.com/coara-chocomaru/kc_diag_shell/blob/main/mode.md | `kc_diag_shell`／同作者 `coara-chocomaru`／archived（profile 顯示 2026-12-20 更新） | 未列機型；Kyocera Qualcomm Android 裝置 | 無 701KC 操作證據 | README 明載啟動時會讀 Factory Mode flag、寫入 `kcpermissive`（`0x04`），且需重啟才能完整 root shell；`mode.md` 需改 `sys.usb.config` 或 `persist.vendor.qfunc.mode`。屬**修改狀態**工具，第一階段禁止；對 701KC 未確認【工具存在：已確認；701KC：未確認】 |
| S7 | https://www.reddit.com/r/dumbphones/comments/1dc3h0s | 「Rooting Kyocera 701KC or Sharp 601SH?」／Reddit r/dumbphones 討論串（作者未取得）／未取得日期 | 701KC、Sharp 601SH | 無成功操作證據；使用者回報 `adb reboot bootloader` 只是重開機；有人聲稱 bootloader 可解鎖但無步驟 | 直接抓取 403，僅取得搜尋摘要；屬佚名討論，不能作為方法依據【未確認】 |
| S8 | https://www.reddit.com/r/dumbphones/comments/13n2m3i | 「Japanese phone workarounds (or, the irony of using more tech for less)」／Reddit r/dumbphones（作者未取得） | 多款日本功能型 Android（討論含 701KC 等） | 無成功操作證據；摘要稱 701KC OEM unlocking 灰顯、可進 recovery 但非 bootloader | 直接抓取 403，僅搜尋摘要；與使用者已知條件一致但非技術證據【未確認】 |
| S9 | https://jtechforums.org/t/can-you-unlock-and-root-kyocera-e4810/4227?page=11 （另有 page=9） | 「Can you unlock and root Kyocera E4810?」／JTech Forums（作者未取得） | **Kyocera E4810／E4830**（不同型號；page 9 提及 E4610/E4810） | 無 701KC 證據；摘要稱討論 `DEVKEYDL`/`NOTPUSH`/`CHKCODE` 與 `kcpermissive`/Factory flag 4 | 直接抓取 403；僅作「Kyocera SD 觸發檔在其他型號被討論」的旁證，不可推定 701KC【未確認】 |
| S10 | https://phonedb.net/index.php?c=kyocera_digno_2_lte_701kc__702kc&id=12693&m=Device | PhoneDB「Kyocera Digno 2 LTE 701KC / 702KC」／PhoneDB（次要資料庫） | 701KC / 702KC | 無（規格資料庫） | 搜尋摘要稱 eMMC 4.5；與本機 `dmesg: unrecognised EXT_CSD revision 8` 不完全一致，直接抓取失敗，故只列為次要、未確認資料【未確認】 |
| S11 | https://raw.githubusercontent.com/torvalds/linux/v3.10/block/partitions/efi.c | Linux v3.10 `block/partitions/efi.c`／Linux kernel 原始碼 | 通用 Linux（非機型專屬） | 無（原始碼） | 確認 `compare_gpts()` 訊息語意：primary 與 alternate GPT header 的 `partition_entry_array_crc32` 不符時印出 `0x%x != 0x%x`；用於解讀本機 dmesg【已確認（原始碼）】 |
| S12 | https://github.com/coara-chocomaru?tab=repositories | GitHub 使用者 `coara-chocomaru` 專案列表 | 非機型專屬 | 無 | 顯示 `kyocera-edl`、`kc_diag_shell` 均為 Public archive（2026-12-20 更新）；無 701KC 專屬專案【已確認（帳號頁面）】 |
| S13 | https://github.com/bkerler/edl ；https://github.com/qualcomm/qdlrs | `bkerler/edl`、`qualcomm/qdlrs`／GitHub | Qualcomm 裝置通用工具（非 701KC 專屬） | 無 701KC 證據 | 僅作 Qualcomm Sahara/Firehose EDL 的一般背景：需進入 EDL 且通常需匹配的 programmer；未逐頁抓取，不作為 701KC 結論【背景／未確認】 |
| S14 | https://www.kyocera.co.jp/prdct/telecom/consumer/s/lineup/kyf31-kyf34/spec/ ；https://www.kyocera.co.jp/prdct/telecom/consumer/lineup/903kc/spec.html | Kyocera 官方規格頁（KYF31 / 903KC） | KYF31（GRATINA 4G）、903KC | 無 | 只用於確認 KYF31、902KC/903KC 等為不同型號且同為 8GB 級裝置，避免把容量當成 701KC 專屬特徵；不是 root/備份證據【背景】 |

### 2.1 明確排除或不採用的說法

- **「902KC 的 SD 觸發／fastboot unlock 可用在 701KC」**：不採用。S4 只涵蓋 902KC/903KC/904KC；701KC 是不同世代、不同 Android（5.1.1 vs 8.1）與核心（3.10.49 vs 3.18.71）【已確認差異（外部 README＋本機）】。
- **「Kyocera 全系列都有 OEM SAHARA debug 協定」**：S4 文末僅為推測語句（「highly likely」），沒有 701KC 實測；列為未確認。
- **「coara-chocomaru/kyocera-edl 支援 701KC」**：不採用。S5 文件未列機型、無測試紀錄；其預設總扇區 `15269888` 亦與其他 8GB Kyocera 裝置可能相同，不能當作型號證據。
- **「PhoneDB 說 eMMC 4.5」**：不直接採用。與本機 EXT_CSD revision 8 訊息存在張力；eMMC 世代列為未確認。
- **「FN62MB 是 Samsung」**：`manfid=0x15` 為本機確認；Samsung 對應依 JEDEC 廠商碼，未取得 Samsung 官方料號文件，列為高度可能。
- **「Reddit 有人說 bootloader 可解鎖」**：佚名、無步驟、無成功證據；列為未確認。
- **「901KC 有 OEM unlocking 選項所以可用同一方法」**：不採用。901KC 是 DIGNO BX，與 701KC 不同；且選項存在不等於可解鎖或可 root，網路僅找到 SIM unlock 商業頁。
- **「KYF31 的 EDL/root 方法可套用」**：未找到 KYF31 已驗證方法；且型號不同，不採用。

## 3. 來源與結論對照（快速索引）

| 結論 | 主要證據 |
|---|---|
| 701KC 硬體、eMMC FN62MB、41 分區、RPMB 512 KiB | 本機 `raw_adb/16,20,21,53,55` |
| Android 5.1.1 / build 102.0.2900 / kernel 3.10.49 | 本機 `raw_adb/01,02,05,47`；S2、S3 |
| SELinux 阻擋 block device 讀取 | 本機 `raw_adb/12,13,25–30,34` |
| GPT primary/backup CRC 不一致 | 本機 `raw_adb/34`；S11 原始碼語意 |
| 902KC 解鎖步驟僅適用 902KC | S4（本機副本） |
| Kyocera EDL 工具存在但未驗證 701KC | S5（本地 zip 靜態檢視）；S12 |
| kc_diag_shell 會改 flag／重啟，非唯讀 | S6 |
| 701KC 無公開已驗證 root/unlock/備份方法 | S7、S8、S9（皆非成功證據）；總體搜尋結果無 701KC 專屬工具 |
| 902KC/903KC/904KC 與 701KC/702KC/703KC 為不同型號群 | S3、S4、S14；本機型號屬性 |

## 4. 第二階段新增來源與驗證紀錄

| 來源／檔案 | 性質／版本 | 用途與證據等級 |
|---|---|---|
| `Tools/kyocera-edl-main.zip`（與 S5 相同 commit `32e9e39`） | 原始工具 ZIP；本機 SHA-256 `fde3b901…` | 第二階段實際以唯讀 `info`、`dump` 使用；原始 `tool.py` 未改，另建 `tool_fast2.py` 僅將讀取緩衝改為 256 KiB（diff 與 SHA-256 見 `stage2/tool_fast2.diff`、`stage2/SHA256SUMS_stage2.txt`）【已確認】 |
| `stage2/monitor_usb.py`、`stage2/usbipd_setup.ps1`、`usbipd attach` 日誌 | 自製監測／連線腳本與日誌 | 記錄 `0482:0a74` → `0482:0a7f` 模式切換與 USB/IP 接管【已確認】 |
| usbipd-win 5.3.0（winget id `dorssel.usbipd-win`；https://github.com/dorssel/usbipd-win） | 微軟套件庫安裝之主機 USB/IP 工具 | 將 `0482:0a7f` 從 Windows 轉接到 WSL Debian；非裝置端工具，無 701KC 專屬證據【已確認（安裝與使用）】 |
| Python PyUSB 1.3.1（Windows）；WSL Debian `python3-usb 1.2.1-2`、`usbutils` | 主機端套件 | libusb 存取 EDL 裝置；Linux 核心 `6.18.58.1-microsoft-standard-WSL2`、`vhci_hcd`【已確認】 |
| `stage2/logs/tool_info_try1.txt` | 本機 EDL `info` 原始日誌 | 確認 Sahara HELLO、EDL serial `212102270`、SecureBoot OFF、41 分區、`modem` attrs bit 60【已確認】 |
| `stage2/logs/full_dump.log`、`full_dump_verify.log` | 本機兩次完整 dump 日誌 | 兩次均無讀取錯誤；大小 7,818,182,656 bytes【已確認】 |
| `stage2/logs/gpt_analysis.txt`、`stage2/gpt_analysis.json` | 本機映像解析結果 | GPT header、type/unique GUID、attrs、primary/backup 差異【已確認】 |
| `stage2/logs/compare_two_dumps.txt`、`bootwork_diff_details.txt`、`excluding_bootwork_sha256.txt` | 本機兩次 dump 比對 | 僅 `bootwork` 3 個 4 KiB block 的開機日誌計數不同；排除後 SHA-256 相同【已確認】 |
| `stage2/logs/verify_against_sysfs.txt` | 本機比對腳本輸出 | 映像 primary GPT 41 分區與第一階段 sysfs 完全一致；backup 僅 8 個 type GUID 不同【已確認】 |
| `stage2/logs/android_return_check.txt` | 本機 ADB 唯讀確認 | 退出 EDL 後確認 Android 5.1.1／build `102.0.2900`／41 分區不變／microSD 已移除【已確認】 |
| `backups/701KC_full_emmc_20261225.img` 與 `backups/manifest/` | 完整 User Area 映像與逐分區 SHA-256 manifest | 主備份 SHA-256 `e03ae32c…`；與第二次 dump 之差異僅 `bootwork` 日誌【已確認】 |

> 第二階段未新增任何可證明「701KC 專屬解鎖／Root／量產工具」的公開來源；本次成功僅證明本機 701KC 的 Kyocera EDL 唯讀存取可行。boot0／boot1／RPMB 仍無可用方法。
