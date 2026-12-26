# 701KC 原廠 eMMC 完整備份可行性分析（第一階段・唯讀）

- 調查對象：Kyocera NP701KC，ADB serial `920208309388`
- 現況：Android 5.1.1 / user build / SELinux Enforcing / ADB shell `uid=2000(shell)`
- 本文件僅分析可行性；**第一階段未執行任何可能改變裝置狀態的操作**（無 Root、Unlock、Flash、Erase、Wipe、重啟、模式切換、setprop）
- 證據等級定義同 `701KC_hardware_report.md`

## 0. 直接回答（摘要）

| 問題 | 回答 | 證據等級 |
|---|---|---|
| 目前能否在不解鎖 Bootloader 下取得完整 eMMC 備份？ | **以目前正常開機的 ADB shell 狀態：不可行／受限**（SELinux 阻擋所有區塊裝置讀取）。理論上「不解鎖」的候選路徑是 Qualcomm/Kyocera EDL 或硬體層讀取，但 **701KC 尚無任何已驗證可用的 EDL／下載模式操作紀錄**，因此目前不能認定可行。 | 目前 shell 不可行：已確認；EDL 對 701KC 可行性：未確認 |
| 需要什麼權限或硬體模式？ | (1) Android 內 `uid=0` 且 SELinux 允許讀取 block device（或 permissive／自訂 kernel／自訂 recovery）；(2) 解鎖 Bootloader + fastboot 引導自訂 recovery（解鎖本身會改狀態／可能清資料）；(3) 能進入 Qualcomm 9008（Sahara/Firehose，需匹配的 signed programmer）或 Kyocera EDL（0482:0a7f，SD 觸發 + 專用 vendor 命令）並支援唯讀 LBA 傳輸；(4) 硬體 eMMC 讀取器／測試點（需拆機）。 | 已知權限需求：已確認／協定分析；701KC 模式可用性：未確認 |
| User Area 備份限制 | 大小 7,818,182,656 bytes（7.28 GiB），含 GPT + 41 分區；目前 shell 不可讀。若有 Root，`dd` 可讀但系統仍掛載 rw，可能得到不一致快照；若有可用 EDL/離線讀取，可取得完整 raw image，但須保留 primary/backup GPT（兩者 CRC 不一致）。 | 已確認（目前不可讀、容量、GPT 不一致）；其他為分析 |
| boot0 / boot1 備份限制 | 核心未暴露 `mmcblk0boot0/boot1`，`device/block` 僅有 `mmcblk0`；`kyocera-edl` 靜態檢視也未支援 boot0/boot1。大小與內容未確認。需能切換 eMMC boot partition 的 EDL/自訂核心或離線讀取器。 | 已確認（未暴露、工具未支援）；大小／內容未確認 |
| RPMB 備份限制 | `mmcblk0rpmb` 為 512 KiB，但 shell 被拒讀；RPMB 是獨立認證區域，不在線性 User Area LBA 內，讀寫需 RPMB key/MAC（key 通常由 TEE/eFuse 管理）。即使有 Root 或一般 raw dump 也不含 RPMB；本機工具未支援。 | 已確認（節點／大小／被拒、工具未支援）；協定限制：高度可能 |
| 有沒有針對 701KC 的已驗證工具或方法？ | **沒有找到**任何 701KC 專屬、有實際成功操作紀錄的 Root／Unlock／EDL／完整備份方法。`902KC` 解鎖指南與 `coara-chocomaru/kyocera-edl`、`kc_diag_shell` 均非 701KC 驗證。 | 未確認（公開文獻搜尋結果：無） |
| 第二階段先調查什麼？ | 先做靜態分析與風險確認，再（需明確批准）以**不改資料**的方式測試 SD 觸發是否能讓 701KC 進入可讀取模式；優先確認 USB VID/PID、SecureBoot 狀態、GPT 是否可由唯讀 vendor 命令讀出，再談 full dump。詳見第 10 節。 | 建議 |

## 1. 完整「原廠 eMMC 備份」的範圍

本案最終目標是「在任何 Bootloader 解鎖、Root 或系統修改之前，取得可驗證、可供恢復使用的原廠 eMMC 備份」。因此最低要求應包含：

1. **User Area 完整 raw image**：LBA 0 到 LBA 15,269,887，共 7,818,182,656 bytes，包含：
   - primary GPT（含 PMBR、header、entry array）與 backup GPT；
   - 41 個分區的完整內容（含 bootloader 分區 sbl1/aboot/tz/rpm、boot/recovery/splash、modem、system、userdata、persist、modemst、keystore 等）；
   - 分區之間與前後的保留空間（本例前後各 1 MiB）。
2. **eMMC 非 User Area 區域**（若存在且用於開機／安全狀態）：
   - boot0、boot1：本機 Android 未暴露，大小與內容未確認；
   - RPMB：512 KiB，需認證金鑰，通常無法任意讀寫。
3. **可驗證性資料**：整碟 SHA-256、各分區 SHA-256、GPT 解析結果、eMMC CID/CSD/EXT_CSD、partition config、write-protect 狀態、工具與命令紀錄。
4. **可恢復性**：還原流程需能把上述 bytes 寫回同一裝置並通過 bootloader 簽章／SecureBoot／GPT 檢查；GPT primary/backup 不一致、RPMB、裝置唯一金鑰（keystore、modemst、persist 等）都會影響「換機還原」或「部分還原」的可用性。

## 2. 現行狀態下各候選方法評估

| 方法 | 是否能取得完整 User Area | 是否能取得 boot0/boot1 | 是否能取得 RPMB | 是否需解鎖／改狀態 | 對 701KC 的證據／限制 |
|---|---|---|---|---|---|
| `adb shell` 直接 `dd`/`cat` `/dev/block/mmcblk0` | **不可行**（目前） | 不可行（未暴露） | 不可行 | 不需解鎖，但目前無權限 | **已確認**：`/dev/block` 被 SELinux 拒絕，`dd` 全部 `Permission denied`、rc=1（`30_block_read_test.txt`、`34_dmesg.txt`） |
| `adb backup`／備份 App／SD 卡備份 | 否 | 否 | 否 | 不需解鎖 | 只涵蓋部分 App/使用者資料，不是 block-level 映像，也不含系統／bootloader 分區【高度可能（Android 平台功能範圍；未在本機執行 adb backup）】；無 701KC 專用完整備份 App 找到 |
| Android Root（uid 0 + SELinux allow）後 `dd` | 可以（需自行處理一致性） | 一般仍不可（核心未暴露） | 需 RPMB key，通常不可 | 需先取得 root（違反現階段限制） | 目前無 su、無已知 701KC root 方法【已確認（無 su）／未確認（無公開方法）】；`dd` 讀取 mounted rw 分區可能不一致【分析】 |
| 解鎖 Bootloader + fastboot 引導 TWRP/custom recovery | 可以（TWRP 有 root，可讀 block device） | 通常仍不可（需 kernel 支援或另外工具） | 通常不可 | **需要解鎖，會改狀態並可能清資料** | 701KC 無 OEM unlocking 選項（已知條件）；無 701KC TWRP／解鎖步驟【未確認】；902KC 方法不可套用 |
| Qualcomm 9008（Sahara/Firehose） | 若進入 9008 且有匹配 signed programmer，可讀寫 User Area | 取決於 programmer／eMMC 命令支援 | 通常不支援或需 key | 需進入特殊模式（可能需測試點／按鍵／SD 觸發） | 701KC 無公開 9008 操作紀錄、無匹配 programmer；MSM8909 硬體具備 Qualcomm EDL 能力不等於 701KC 可用【未確認；不可行／受限（目前無工具）】 |
| Kyocera EDL（VID `0482:0a7f`，SD 觸發 + custom Sahara vendor commands） | 靜態閱讀 `kyocera-edl` 顯示 `info`/`dump` 經 vendor 命令 B5/B9 讀取 User Area；`verify` 使用 A7 checksum | 工具不支援 | 工具不支援 | 需置入 SD 觸發檔並重開機（改狀態）；非解鎖 Bootloader | 工具存在且本機有 zip，但 README/mode 未列支援機型、無 701KC 測試紀錄；`NOTPUSH`/`CHKCODE` 對 701KC 是否有效未確認【未確認】 |
| Kyocera DIAG / Factory Mode（`kc_diag_shell`） | 需先寫 `kcpermissive` 旗標並重啟，非唯讀 | 未支援 | 未支援 | **會改 Factory flag、重啟、可能改 SELinux 狀態** | 工具 README 明載會寫 `0x04` 並要求重啟；無 701KC 驗證；第一階段禁止【不可行／受限】 |
| 硬體 eMMC 讀取器／拆機飛線（ISP） | 可（離線讀取；一般硬體能力） | 可（直接讀 boot partitions，視 reader 支援；一般硬體能力） | 仍受 RPMB key 限制（多數 reader 只能讀 user/boot） | 需拆機、焊接、可能不可逆 | 無 701KC 拆機 pinout／測試點公開資料找到【未確認；高度可能（一般能力）】；風險高、不在第一階段 |
| 官方 OTA／軟體更新檔 | 否（非完整原廠映像） | 否 | 否 | 會改系統版本 | 能找到 SoftBank 更新公告（版本 102.0.2900）與 2019 年後續版本線索，但無公開完整 factory image 或備份工具【已確認（公告）；未確認（完整映像存在）】 |

## 3. User Area 備份可行性

### 3.1 目前狀態：不可行／受限（已確認）

- `mmcblk0` 容量 7,818,182,656 bytes、41 分區，均已在 `701KC_partition_map.md` 確認。
- 但 `raw_adb/30_block_read_test.txt` 顯示對 `/dev/block/mmcblk0`、`mmcblk0p1`、`mmcblk0p15`、`mmcblk0p18`、`mmcblk0rpmb`、`by-name/system` 的 `dd` 全部出現：
  ```text
  dd: /dev/block/mmcblk0: Permission denied
  rc=1
  ```
- `dmesg` 對應 AVC 拒絕：
  ```text
  avc: denied { search } for ... comm="dd" name="block" dev="tmpfs" ino=6618 scontext=u:r:shell:s0 tcontext=u:object_r:block_device:s0 tclass=dir permissive=0
  ```
- 因此目前無法用 ADB 取得任何分區或整碟 raw bytes【已確認】。

### 3.2 若取得 Root（非目前狀態）

- 有了 `uid=0` 且 SELinux 允許，理論上可 `dd if=/dev/block/mmcblk0 of=...` 讀取完整 User Area【分析】。
- 限制與風險：
  - `/system` 為 ro，但 `/data`、`/cache`、`/persist`、`/pstore` 為 rw 且有多個 daemon 在寫入；直接對整碟 `dd` 可能得到非一致性快照（ext4 journal 狀態跨分區時間差），不適合作為「可驗證原廠備份」【分析】。
  - Root 本身通常需要 Exploit 或修改系統，違反「在 Root／系統修改之前先備份」的前提，且第一階段禁止【不可行／受限】。
  - 即使 Root，boot0/boot1 仍未暴露、RPMB 仍需 RPMB key【已確認（節點）／分析】。
- 若未來在自訂 recovery（如 TWRP）中操作，可讓檔案系統不掛載再讀取，較能取得一致性映像；但前提是 Bootloader 已解鎖且可引導自訂 recovery，對 701KC 沒有已知方法【未確認】。

### 3.3 若可用 EDL 唯讀模式（最有可能的「不解鎖」路線，但對 701KC 未驗證）

- `kyocera-edl` 的靜態程式碼顯示它透過 Kyocera 擴充 Sahara 命令操作：
  - `0xB5` 讀 SecureBoot 狀態；
  - `0xB9` 由 LBA/sector 讀取 raw data；
  - `0xA7` 計算裝置端區塊 checksum；
  - `0xA5` erase、`0xAB` clear write-protect、`0xBA` write raw（**寫入／破壞性命令，第一階段嚴禁執行**）。
- 若 701KC 能進入相同的 Kyocera EDL 模式，且其 SBL 回應上述 vendor 命令，則 `dump --full` 可從 LBA 0 讀到 15,269,887，取得 7.28 GiB 的 User Area raw image；`read_gpt()` 從 LBA0–33 解析 primary GPT 並取得 total sectors【分析；對 701KC 未確認】。
- 但必須強調：
  1. 該 repo 無支援機型清單、Issues 0／PR 0、無 701KC 操作紀錄；
  2. `15269888` 這個預設總扇區數不是 701KC 專屬（同為 MSM8909/8GB 的 902KC、KYF31 等也可能同容量）；
  3. 工具是 2026-12-20 封存的專案，僅有原始碼，無簽章發佈；
  4. 觸發所需的 SD 檔案與重開機屬「可能改變裝置狀態」操作，第一階段不執行；
  5. 工具無 boot0/boot1/RPMB 支援。
- 結論：**EDL 是第二階段最值得先驗證的候選路徑，但目前對 701KC 屬未確認，不能視為可行方案**。

### 3.4 關於 GPT CRC 不一致（重要）

- `dmesg` 已確認：
  ```text
  GPT:partition_entry_array_crc32 values don't match: 0xa01ec9c2 != 0xd3517da2
  GPT: Use GNU Parted to correct GPT errors.
  ```
- 依 Linux 3.10 `compare_gpts()`，這是 primary 與 backup GPT header 的 entry-array CRC 不一致，代表兩份分區表 entry array 內容不同【高度可能（原始碼依據）】。
- 核心仍以 primary GPT 列舉 41 個分區。若未來取得 full raw image：
  - 必須原樣保存 LBA 0–2047 與末端 2048 sectors；不可在備份階段執行 `parted`/`gdisk` 修復；
  - 應離線比對 primary/backup 兩份 GPT，記錄差異；
  - 還原時若只寫分區內容而忽略 GPT，或工具自動重寫 GPT，可能改變原廠分割區佈局或觸發開機問題【分析】。
- 對 `kyocera-edl` 的影響：`read_gpt()` 只讀 primary header/entries 並檢查 primary 自身 CRC；因核心已證明 primary 通過驗證，靜態判斷 `read_gpt()` 應該能解析 primary，不會因 primary/backup 不一致而直接失敗；但此為未執行推論【高度可能（靜態分析）／未確認（實際執行）】。

## 4. boot0 / boot1 備份限制

- **已確認**：
  - `/proc/partitions` 無 `mmcblk0boot0`/`mmcblk0boot1`；
  - `/sys/class/block` 無相關項目；
  - `/sys/block/mmcblk0/device/block/` 只有 `mmcblk0`；
  - `kyocera-edl` 原始碼未出現 boot0/boot1/EXT_CSD/partition config 切換命令，只對 User Area 做 LBA 存取；
  - debugfs `ext_csd` 為 root-only，shell 無法讀取，因此 boot partition 大小與 `PARTITION_CONFIG` 未知。
- **限制**：
  - 在目前 Android 核心下無裝置節點可讀，權限提升也未必足夠（driver 未建立 block device）；
  - 需要能送 eMMC CMD6/EXT_CSD 切換 boot partition 的工具（例如自訂核心、部分 EDL programmer、離線 eMMC reader），而 701KC 尚無驗證工具；
  - 無法確認 701KC 的 boot0/boot1 是否實際存放有效開機資料（部分 Qualcomm 設計主要使用 GPT 的 `sbl1`/`aboot`，boot0/boot1 可能未使用或僅為備援）【未確認】。
- **結論**：以目前可及的方法，boot0/boot1 **不可備份（不可行／受限）**；需第二階段先確認是否存在／是否被使用，或改採硬體讀取器【未確認】。

## 5. RPMB 備份限制

- **已確認**：
  - `mmcblk0rpmb` 節點存在，`size=1024` sectors（512 KiB），dev `179:32`；
  - `raw_rpmb_size_mult=0x4`，`dmesg` 顯示 `mmcblk0rpmb: mmc0:0001 FN62MB partition 3 512 KiB`；
  - `/dev/block/mmcblk0rpmb` 的 `dd` 被 SELinux 拒絕（`Permission denied`）；
  - `kyocera-edl` 工具只讀寫 User Area LBA，無 RPMB 命令。
- **限制（高度可能／協定性質）**：
  - RPMB 是 eMMC 內的獨立區域，有 write counter 與 HMAC 認證；存取需 RPMB key（由裝置 TEE／eFuse 管理，Android 端不持有）；
  - 它不是 User Area 線性 LBA 的一部分，所以一般 `dd if=/dev/block/mmcblk0` 或 EDL raw LBA dump **不會包含 RPMB**；
  - 即使有硬體 reader，沒有 RPMB key 通常只能讀取 counter／無法讀出或寫回完整 authenticated data；
  - 備份 RPMB 對「同機還原」是否必要未確認；若 RPMB 內容與裝置唯一金鑰／防滾動計數綁定，換機還原也未必可用【未確認】。
- **結論**：RPMB **不可行／受限**；目前無方法可透過 ADB 或本地 `kyocera-edl` 取得可驗證的 RPMB 備份。

## 6. 與 701KC 精確型號相關的公開研究／工具（現況）

詳見 `701KC_sources.md`；摘要如下：

| 來源／工具 | 適用型號 | 是否為 701KC 驗證 | 對備份的意義 | 證據等級 |
|---|---|---|---|---|
| `coara-chocomaru/kyocera-edl`（本地 `Tools/kyocera-edl-main.zip`，commit `32e9e39…`，2026-12-20 封存） | README/mode 未列機型；使用 Kyocera EDL VID `0482:0a7f`、SD 觸發檔 `NOTPUSH`/`CHKCODE`/`FASTBOOT`/`NOTPSEDL`/`CHKCDDEL` | **否**（無 701KC 紀錄） | 唯一具備「使用者空間外、以 vendor 命令讀 User Area raw LBA」能力之公開工具；但未驗證 701KC，且含 flash/erase 寫入功能 | 工具存在：已確認；701KC 相容性：未確認 |
| `j4ln` 的 902KC 解鎖／Root 指南（2026-06-05；本機 `Docs/` 有副本） | 902KC（內文提 902KC/903KC/904KC 系列） | **否** | 使用 FAT32 SD 卡 `FASTBOOT` 檔（內容 `DEVKEYDL`）進 fastboot，`fastboot oem unlock-go`、TWRP、Magisk；文末猜測 SBL 有 OEM SAHARA debug 協定可完整讀寫 eMMC，但這是對其他 Kyocera Qualcomm 機種的推測 | 902KC 有操作證據：已確認（作者自述＋截圖）；701KC 不適用：已確認（型號不同） |
| `coara-chocomaru/kc_diag_shell` | 未列機型；Kyocera Snapdragon DIAG | 否 | 需要寫入 `kcpermissive` Factory flag（0x04）並重啟，不是唯讀；不能作為「先備份」方法 | 工具存在：已確認；701KC 未確認；第一階段禁止 |
| Reddit r/dumbphones 701KC 討論 | 701KC / 601SH 等 | 無實際成功方法 | 使用者回報 `adb reboot bootloader` 只是重新開機；OEM unlocking 灰顯；有人聲稱 bootloader 可解鎖但無步驟 | 未確認（討論區佚名說法） |
| 901KC（DIGNO BX） | 901KC | 否 | 使用者已知有 OEM unlocking 選項；網路結果多為 SIM unlock，未找到已驗證 bootloader unlock/root 流程 | 未確認 |
| KYF31（GRATINA 4G） | KYF31 | 否 | 同為 MSM8909/Android 5.1.1/1GB/8GB，但無已驗證 EDL/root 方法；不可把 701KC 或 902KC 結果互推 | 未確認 |
| saga0324/android_kernel_kyocera_afp README | 包含 701KC（Linux 3.10.49、Android 5.1.1、103.0.3010、`701KC_defconfig`） | 僅型號/核心資訊 | 只是核心原始碼整理表，不是備份工具，也無解鎖/EDL 操作 | 已確認（外部中繼資料） |

- **已確認**：未找到任何 701KC 專用的 TWRP、Magisk 模組、EDL loader、Firehose programmer、factory firmware 或成功全碟備份紀錄。
- **未確認**：第三方提及「Kyocera 特殊 eMMC/Bootloader 解鎖方法」是否涵蓋 701KC。902KC 指南文末提到 SBL 的 OEM SAHARA debug 協定可完整讀寫 eMMC，但明言是「likely Kyocera ships this functionality across their other Qualcomm devices」的推測，且未提供 701KC 步驟。

## 7. Kyocera 專用下載協定／EDL／Sahara／Firehose 調查

### 7.1 標準 Qualcomm 9008 EDL

- MSM8909 硬體平台具備 Qualcomm Sahara/Firehose EDL 機制；一般需透過 USB VID:PID `05c6:9008` 進入，並由主機端載入與裝置簽章相符的 Firehose programmer 才能讀寫 eMMC【高度可能（平台通則）】。
- 對 701KC：
  - 未找到 701KC 專屬 programmer、loader 或實際進入 9008 的公開紀錄；
  - 未測試任何按鍵組合、測試點或 USB 短路（會改變裝置狀態／需拆機）；
  - 即使進入 9008，若 secure boot 啟用，可能需要簽章映像；目前 SecureBoot 狀態未確認【未確認】。

### 7.2 Kyocera EDL（`0482:0a7f`）與 SD 觸發

- `coara-chocomaru/kyocera-edl` 的 `mode.md` 記載【已確認（原始碼文件）】：
  - FAT32 SD 卡放置 `NOTPUSH` → 進入 Kyocera EDL 模式（VID `0x0482` / PID `0x0a7f`）；
  - 若失敗，加入 `CHKCODE`；
  - `FASTBOOT` → 「裝置若支援」進入 Fastboot；
  - `NOTPSEDL` → 「若支援」進入 9008 EDL；
  - `CHKCDDEL` → EDL 執行時找不到 EFI 時讀取。
- 本地 zip 內觸發檔實際位元組【已確認（靜態檢視）】：
  - `NOTPUSH`、`CHKCODE`、`FASTBOOT`、`NOTPSEDL`：`DEVKEYDL\n`
  - `CHKCDDEL`：`KEYDLDEL\n`
- **未確認**：701KC 的 SBL 是否辨識這些檔名／內容。701KC 是 2017–2018 年 Android 5.1.1 機種，而 902KC（Android 8.1）已公開使用 `FASTBOOT` + `DEVKEYDL` SD 觸發；兩者 SBL 不同，不能直接推定。
- **風險**：放置觸發檔並重開機本身就是特殊模式切換；若檔案被 SBL 解讀為其他意圖，可能造成非預期行為。第一階段禁止執行。

### 7.3 Kyocera DIAG / Factory Mode

- `coara-chocomaru/kc_diag_shell` 使用 Kyocera DIAG 連線（`05C6:9091` 或 `0482:0A8D`），文件明載啟動時會讀取 Factory Mode flag、寫入 `kcpermissive`（`0x04`），且需要重啟才能使 shell 完整生效【已確認（工具 README）】。
- 此流程會**修改裝置狀態與 SELinux 執行模式**，不屬於唯讀調查，也不符合「在修改前先備份」的順序；且工具未列 701KC 支援【未確認】。
- 第一階段禁止嘗試 `setprop sys.usb.config ...`、`persist.vendor.qfunc.mode`、DIAG 工具等任何模式切換。

## 8. 風險與限制摘要

1. **目前無權限**：ADB shell 對 `/dev`、`/dev/block`、`/data`、`/cache` 等均被 SELinux 拒絕；連 `/dev/block` 目錄都無法列舉【已確認】。
2. **無 Root／無 su**：user build、`ro.secure=1`、`ro.debuggable=0`；`adb root` 未測試且高度可能不可用【已確認（build 設定）／高度可能（adb root）】。
3. **EDL 未驗證**：唯一公開的 Kyocera vendor EDL 工具未列 701KC，無實際成功紀錄；且工具含寫入／抹除命令，誤用可致變磚【未確認】。
4. **GPT 不一致**：primary/backup GPT entry-array CRC 不同，任何全碟備份／還原都需保留原始 GPT bytes，不可任意修復【已確認（訊息）】。
5. **boot0/boot1 不可見**：目前核心不暴露，工具不支援，尺寸未知【已確認（未暴露）】。
6. **RPMB 不可讀**：需認證金鑰，一般 raw dump 不含；無法以現有工具備份【已確認（被拒）／高度可能（協定）】。
7. **資料一致性**：即使未來有 Root，`/data` 等 rw 分割區在系統運行中讀取可能不一致；最佳方式是 EDL/離線或未掛載檔系統的自訂 recovery【分析】。
8. **主機端工具副作用**：`kyocera-edl` 在 Windows 會自動以 UAC 啟動 MountGuard、修改 `USBSTOR` 登錄值並離線 USB 磁碟；若第二階段要執行，應在 Linux 主機或先完整稽核並避免修改主機設定（本階段未執行）。
9. **保固／法律**：拆機或改寫 bootloader 可能破壞防水與保固；本階段均未進行。

## 9. 第一階段停止點

以下操作均**未執行**，且依限制必須先停止並取得使用者明確批准：

- 任何重開機、關機、拔插電池、SD 卡觸發開機、進入 recovery/fastboot/EDL/9008/DIAG 模式；
- `adb root`、`adb remount`、`setprop`、`setenforce 0`、`svc`、`settings put`、安裝 App；
- 執行 `Tools/kyocera-edl-main.zip` 內任何工具（包括 `info`），或 `kc_diag_shell`；
- 對任何 block device 或分區做寫入、抹除、格式化、清除 write-protect；
- 製作 SD 觸發卡或拆機；
- 安裝／執行來源不明工具。

## 10. 第二階段建議調查順序（尚未執行）

> 原則：先靜態與風險分析，後續任何需重啟／特殊模式的操作都必須先取得使用者審核與明確授權；本階段不執行。

1. **整理並鎖定現有基準**
   - 保存本階段所有 raw 輸出與 SHA-256（`raw_adb/SHA256SUMS.txt`）。
   - 建立「基準清單」：41 分區名稱、start、size、dev、ro、掛載、GPT CRC 訊息、CID/CSD。
   - 確認第二階段測試前裝置狀態未變（再次唯讀採集並比對）。

2. **靜態稽核候選工具與觸發機制**
   - 完整稽核 `kyocera-edl` 原始碼（特別是 `read_gpt`、`vendor_cmd_b5/b9/a7` 及所有寫入命令），確認 `info` 與 `dump` 路徑只送出唯讀命令。
   - 確認工具與主機端相依（pyusb/libusb）；避免 Windows MountGuard 對主機 USBSTOR 的修改（優先在 Linux 主機測試，或靜態確認 `--no-guard` 行為）。
   - 查閱 FCC 內部照片、服務手冊、公開 SBL/aboot 分析或 701KC/702KC/703KC 共通韌體資料，評估 SD 觸發在 701KC 存在的可能性；**不把 902KC 結果直接套用**。
   - 確認 Kyocera EDL 觸發檔（`NOTPUSH`/`CHKCODE`）與 `FASTBOOT` 觸發的行為差異，以及哪一個可在不寫入裝置的前提下只用於觀察 USB 模式。

3. **風險最小化的模式觀察（需事先批准）**
   - 先只觀察 USB 拓撲（Linux `lsusb -v` / Windows 裝置管理員）在插入已備妥 SD 觸發卡並開機後，是否出現：
     - Kyocera EDL `0482:0a7f`；
     - Qualcomm 9008 `05c6:9008`；
     - Kyocera DIAG `05c6:9091` / `0482:0a8d`；
     - fastboot 或其他模式。
   - 此步驟只觀察，不送寫入命令；但因為涉及重開機與特殊模式，仍屬需批准操作。
   - 若只進入一般 Android 或無法進入特殊模式，即停止，不重複嘗試可能造成風險的組合。

4. **若確認可進入 Kyocera EDL：先做唯讀中繼資料採集**
   - 只在已稽核的 Linux 環境執行只讀命令（例如 `info`，其送出的 `B5`/`B9` 為讀取；但仍需先確認不會觸發寫入保護清除或其他 vendor 命令）。
   - 驗證：SecureBoot 狀態、GPT 的 total sectors 是否為 `15269888`、GPT 分區名稱/大小/start 是否與本機 sysfs 完全一致。
   - 額外讀取並保存 LBA 0–33 與磁碟末端 sectors（primary/backup GPT），離線分析 `0xa01ec9c2` vs `0xd3517da2` 差異；**不修復 GPT**。
   - 嘗試讀取 `EXT_CSD`／boot partition size（若工具或文件提供安全唯讀方式；目前工具無此命令，不可自創未知 vendor 命令）。

5. **小範圍唯讀驗證後，才考慮完整 User Area dump**
   - 先讀取數個小分區（例如 sbl1、boot、persist 的備份區）並與常識/大小驗證，確認資料不是全 0 或錯位。
   - 確認輸出媒體容量 ≥ 7.3 GiB、檔案系統可存大檔、主機不會自動掛載／修改裝置。
   - 執行完整 LBA 0–15,269,887 dump（唯讀），寫入後立即計算 SHA-256；再抽樣重讀比對（或使用裝置端 A7 checksum 命令做唯讀驗證）。
   - 保留原始 dump，不在 dump 檔上做任何修復。

6. **boot0/boot1 與 RPMB 的獨立調查**
   - 在 EDL 工具或公開文件中尋找安全的 boot partition 讀取方式；若無，評估硬體 eMMC reader/測試點研究，但不先拆機。
   - RPMB：除非取得裝置 RPMB key（通常不可），否則列為不可備份；記錄其限制即可。

7. **完成備份後才討論解鎖／Root**
   - 只有在備份完成、雜湊驗證通過、GPT 差異記錄完成後，才進入「是否解鎖 Bootloader／root」的決策；且需再次取得使用者批准。
   - 解鎖前確認是否會清資料、是否已持有可還原的完整 User Area 映像，以及 SecureBoot/anti-rollback 風險。

## 11. 最終回答（對應交付摘要）

1. **目前是否有可能在不解鎖的情況下取得完整 eMMC 備份？**
   - **目前狀態（正常開機、僅 ADB shell）：不可能。** SELinux 已確認阻擋 `/dev`、`/dev/block` 與所有 block device 讀取。
   - **不解鎖的理論候選：** Kyocera EDL（`0482:0a7f`）或 Qualcomm 9008，但 701KC 均無已驗證操作紀錄／programmer；因此現階段結論是「**不可行／受限，未確認的 EDL 路徑待第二階段驗證**」。
   - 即使 EDL 可用，通常也只能備份 **User Area**，不含 boot0/boot1 與 RPMB。

2. **需要什麼權限或硬體模式？**
   - **Android 內：** UID 0（root）且 SELinux 允許讀取 `block_device`；或 permissive／自訂 kernel／自訂 recovery。目前無 root，且 user build 高度可能不支援 `adb root`（未實際執行）。
   - **Bootloader/recovery：** 解鎖 bootloader + fastboot 引導自訂 recovery（會改狀態，且 701KC 無已知解鎖法）。
   - **Qualcomm EDL：** 進入 9008（Sahara/Firehose）並有匹配且簽章被接受的 programmer；或 Kyocera 專用 EDL（`0482:0a7f`）配合相容 SBL vendor 命令（唯讀 B5/B9/A7）。
   - **硬體：** eMMC 測試點／離線讀取器（拆機、焊接；風險最高）。
   - **RPMB：** 需 RPMB key 或 TEE 支援，非一般權限可解。

3. **User Area、boot0、boot1、RPMB 各自的備份限制？**
   - **User Area：** 7,818,182,656 bytes，含 GPT + 41 分區；目前 shell 不可讀；若 EDL/root 可用可讀 raw，但需保存 primary/backup GPT（CRC 不一致）並驗證一致性。**目前不可行（除未驗證 EDL）。**
   - **boot0 / boot1：** 核心未暴露（`/sys/class/block`、`/proc/partitions`、`device/block` 均無節點；`/dev` 無法列舉）；目前工具不支援；大小與內容未確認。**目前不可行。**
   - **RPMB：** 512 KiB，節點存在但被拒讀；獨立認證區域、需 key，不在 User Area raw dump 內；工具不支援。**不可行／受限。**

4. **有沒有針對 701KC 的已驗證工具或方法？**
   - **沒有。** 未找到任何 701KC 專屬、有實際成功紀錄的 Root／Unlock／EDL／全碟備份工具或步驟【未確認】。
   - `902KC` 指南（j4ln）僅適用 902KC；`901KC`（DIGNO BX）只有 OEM unlocking 選項線索，無已驗證 root；`KYF31` 無已驗證方法；`coara-chocomaru/kyocera-edl` 與 `kc_diag_shell` 未列 701KC 且無 701KC 測試證據。不可把其他型號結果直接推定為 701KC 能力。

5. **第二階段應該先調查什麼？**
   - 先做靜態稽核與風險評估（工具原始碼、觸發檔、FCC/服務資料），不先動裝置。
   - 經使用者批准後，優先以風險最小的方式確認 701KC 是否能進入 Kyocera EDL（`0482:0a7f`）或 Qualcomm 9008，並只觀察 USB 模式。
   - 若進入 EDL，先只執行已稽核的唯讀資訊命令，核對 SecureBoot、總扇區數與 41 分區表是否和本機 sysfs 一致，並保存 primary/backup GPT 做離線比對（不修復）。
   - 通過小範圍唯讀測試後，才執行完整 User Area raw dump 與 SHA-256 驗證；boot0/boot1/RPMB 另案評估，最後才討論解鎖或 Root。
