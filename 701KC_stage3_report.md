# 701KC 第三階段整合報告：Boot Chain、解鎖狀態與恢復能力

- 對象：Kyocera DIGNO Keitai 2 **NP701KC**（MSM8909／PM8916，Android 5.1.1，build `102.0.2900`）
- 日期：2026-12-25（TST）
- 性質：**唯讀靜態分析與公開文獻查證**；本階段未執行任何 adb 寫入、重開機、EDL 切換、flash／erase／verify 或裝置修改。
- 研究線：
  - **Agent A**：`701KC_stage3_bootchain_a.md`、`stage3/a_analysis/`
  - **Agent B**：`701KC_stage3_edl_b.md`、`stage3/b_analysis/`
  - **Agent C**：`701KC_stage3_history_c.md`、`stage3/c_analysis/`
  - 主線補充證據：`stage3/main_analysis/`（boot/recovery 簽章結構、fstab、recovery ramdisk、ABOOT 字串等）
- 證據等級：**已確認／高度可能／未確認／不可行／受限**；「已確認」指本機映像位元組、原始碼、反組譯或已驗證日誌直接支持。

---

## 0. 執行摘要（先看這裡）

| 問題 | 結論 | 證據等級 |
|---|---|---|
| 701KC 完整 Boot Chain | Qualcomm PBL（ROM，不在 eMMC）→ **SBL1**（p2；備份 sbl1bak）→ 載入 **TZ/QSEE**（p4）、**RPM**（p6）、**ABOOT/LK**（p8）→ ABOOT 載入 **boot**（p10）或 **recovery**（p11）／FOTA（p12）→ Linux 3.10.49 → Android 5.1.1。`bootwork` 日誌直接記錄 `PBL, Start`→`QSEE/APPSBL/RPM Image Loaded`→`QSEE Execution`→`SBL1, End`。 | 已確認（載入順序與映像）/ 高度可能（各段密碼學驗證實際執行） |
| SBL1 / TZ / RPM / ABOOT / BOOT / RECOVERY 的驗證關係 | SBL1 載入並（依 boot_authenticator／ELF hash verify 邏輯）驗證 TZ、RPM、ABOOT；TZ提供QSEE安全服務、RPM提供電源時鐘管理；ABOOT 讀取 `devinfo` 後決定是否跳過驗證，並以 `boot_verifier`＋keystore＋映像末尾簽章結構驗證 `boot`／`recovery`；`boot` 與 `recovery` 共用同一顆 kernel，差別只在 ramdisk。 | 載入與程式碼：已確認；實際 runtime 驗證結果：高度可能／未確認 |
| 哪個分區控制 Bootloader 鎖定狀態 | **`devinfo`（p16）** 儲存 `is_unlocked`、`is_tampered`（ABOOT 反組譯確認 `[devinfo+0x10]`／`[devinfo+0x14]`；本機值均為 0 → locked、untampered）。**`config`（p26，Android 掛載 `/frp`）** 高度可能儲存「是否允許解鎖」的 `is_allow_unlock`（最後 block 最後 byte；全 0 → 不允許）。`aboot` 是執行政策的程式碼；`misc` 只存 boot 指令（目前全 0）。 | `devinfo` 欄位與值：已確認（靜態）；`config` 解鎖許可：高度可能（LK 原始碼字串相符，未 runtime 驗證） |
| EDL B5/B9 能否讀 boot0/boot1 | **不能（就現有命令面與 SBL1 實作）。** B9 只有 32-bit LBA＋sectors，無 partition/LUN/area 參數；SBL1 B9 handler 直接呼叫 User Area MMC 讀取，未呼叫 CMD6/EXT_CSD PARTITION_CONFIG 切換；B5 只回 3 個 word 狀態且實作疑似恆回 0。SBL1 是否存在未公開命令：未確認。boot0/boot1 是否存在／內容：未確認。 | 不可行（現有命令面）；未公開命令：未確認 |
| 不寫入 eMMC 取得 Bootloader 狀態／啟動驗證資訊 | 可從**既有完整映像唯讀解析**：`devinfo` 欄位、`config`／`keystore`、ABOOT 字串、boot/recovery 末尾簽章與憑證、GPT attrs/CRC、SBL1/TZ/RPM/ABOOT 版本字串。EDL B5/B9/A7 是唯讀命令，但進入 EDL 會讓 SBL 寫入 `bootwork` 日誌，嚴格說非零寫入；B5 值不可靠。Android `ro.boot.authorized_kernel=true` 可讀但不足以判定 boot state。fastboot `getvar`/`oem device-info` 是潛在唯讀方法，但 701KC fastboot 入口未確認。實際 GREEN/YELLOW/ORANGE/RED：**未確認**。 | 映像唯讀解析：已確認；EDL 唯讀但有 bootwork 寫入：已確認；fastboot/live state：未確認 |
| 現有 EDL 工具是否具備可靠寫入與驗證能力 | **不具備。** `flash --full` 對 7.8 GiB 映像會先在 AB clear-write-protect 的 32-bit `byte_count` 溢位而失敗（不會寫入，但也代表**目前無法用原工具還原完整映像**）；手動修補後仍有：無 readback、BA 空回應／未知回應可能被判成功、AB/erase 回傳被忽略、分區映像大小未檢查可越界、A7 只是 32-bit 加法非 CRC、無全碟 verify、無 resume/rollback、寫壞 SBL1 可能失去 EDL。**有能力讀取，不等於有能力安全還原。** | 已確認（原始碼靜態稽核）；寫壞 SBL1 失去 EDL：高度可能 |
| 701KC／901KC 解鎖／Root／Recovery 歷史方法 | **701KC：沒有公開已驗證的解鎖／Root／TWRP／Magisk／完整原廠映像。** 901KC：沒有可稽核的公開解鎖／Root 方法；「901KC 教學 OEM unlocking」查無原始出處，最可能是與 **DIGNO BX2（A101KC）** 或 **902KC** 混淆。902KC 的 j4ln 指南僅 902KC/903KC/904KC 系列，不可套用。 | 未確認（無公開成功證據）／不可行（跨型號） |

> **重要更正（第三階段發現）**：第二階段曾依 Kyocera EDL `0xB5` 回應記為「SecureBoot OFF」；B 線反組譯顯示 SBL1 B5 handler（`0x8017482`）回傳的第三個 word 來自入口即設為 0、之後未再寫入的 `r7`（`0x8017246`），**高度可能為硬編碼 0 而非讀取 fuse**。因此第二階段的「SecureBoot OFF」只能視為「B5 回應 0」，**實際 SecureBoot／fuse 狀態為未確認**。`701KC_stage2_backup_report.md` 已追加更正說明。

---

## 1. 701KC 完整 Boot Chain

### 1.1 關係圖

```mermaid
flowchart TD
    PBL["PBL（Qualcomm MSM8909 Boot ROM）\n不在 eMMC 映像內"] -->|"載入 + hash/segment 驗證\nbootwork: PBL, Start → auth_hash_seg_entry → elf_segs_hash_verify_entry → PBL, End"| SBL1
    SBL1["sbl1 (p2) / sbl1bak (p3)\nELF32 ARM；NOTPUSH/CHKCODE SD 觸發\nSahara vendor commands（EDL）"] -->|"QSEE Image Loaded (460,120 B)\nQSEE Execution, Start"| TZ["tz (p4) / tzbak (p5)\nQSEE/TrustZone；RPMB/QFPROM/secure state"]
    SBL1 -->|"RPM Image Loaded (155,332 B)"| RPM["rpm (p6) / rpmbak (p7)\nResource Power Manager"]
    SBL1 -->|"APPSBL Image Loaded (381,040 B)"| ABOOT["aboot (p8) / abootbak (p9)\nLK / ABOOT；boot_verifier、fastboot、FOTA"]
    SBL1 -->|"SEC Image Loaded (2,048 B)\n來源/用途未確認"| SECIMG["SEC image（2,048 B）"]
    SBL1 -->|"boot log / 首次開機 checksum"| BOOTWORK["bootwork (p30)\n@BOOTLOG / FIRST_BOOT_SUM_WAS_SAVED"]
    TZ --> TZRUN["QSEE 執行"]
    ABOOT -->|"讀取 devinfo\nis_unlocked / is_tampered"| DEVINFO["devinfo (p16)\nANDROID-BOOT! + flags"]
    ABOOT -->|"讀取 config (/frp)\n高度可能 is_allow_unlock"| CONFIG["config (p26)\n目前全 0"]
    ABOOT -->|"讀取 misc（boot 指令，目前全 0）"| MISC["misc (p21)"]
    ABOOT -->|"載入 + boot_verifier（簽章/keystore）"| BOOT["boot (p10)\nANDROID! kernel + Android ramdisk"]
    ABOOT -->|"載入 + boot_verifier（簽章/keystore）"| RECOV["recovery (p11)\nANDROID! 同一 kernel + stock recovery ramdisk"]
    ABOOT -->|"FOTA / SDDL 模式"| FOTA["fota (p12) / fotabk (p13)\nfotamng (p33) 狀態"]
    BOOT --> LINUX["Linux 3.10.49 → Android 5.1.1"]
    RECOV --> STOCKREC["Android recovery <3e>\nADB sideload / sdcard update / wipe / logs"]
    LINUX --> SYSTEM["system (p15) ext4 ro"]
    LINUX --> DATA["userdata (p18) ext4 rw"]
    LINUX --> PERSIST["persist (p36) / sysprop (p35) / cache (p17)"]
```

### 1.2 載入順序（Bootwork 日誌直接證據）

`bootwork`（p30）內保存 SBL1 開機日誌，`701KC_stage3_bootchain_a.md` §5 指出實際記錄：

```text
PBL, Start
bootable_media_detect_entry / success
elf_loader_entry
auth_hash_seg_entry → auth_hash_seg_exit
elf_segs_hash_verify_entry
PBL, End
SBL1, Start
...
QSEE Image Loaded, Delta - (460120 Bytes)
SEC Image Loaded, Delta - (2048 Bytes)
RPM Image Loaded, Delta - (155332 Bytes)
APPSBL Image Loaded, Delta - (381040 Bytes)
QSEE Execution, Start
QSEE Execution, Delta - 396
SBL1, End
```

- 以上階段名稱與順序在本機 `bootwork` 映像中直接可見【已確認】。
- 主／備份 bootloader 分區（`sbl1bak`、`tzbak`、`rpmbak`、`abootbak`）存在且為不同簽署版本（多為 2018-04-09，主映像為 2018-07-11/12），但 boot log 未見回退到備份的紀錄；何時使用備份 **未確認**【已確認（內容差異）；回退條件：未確認】。

### 1.3 各 bootloader 映像版本與簽章（摘要）

| 分區 | QC version | Variant | OEM version | 備註 |
|---|---|---|---|---|
| `sbl1` | `BOOT.BF.3.1.2.C2-00016` | `DAASANAZA` | `96578d527068` | ELF32 ARM；entry `0x8006ca0`；含 `boot_authenticator.c`／ELF hash verify 字串、Sahara vendor commands、SD NOTPUSH 觸發 |
| `sbl1bak` | 同上 | 同上 | `110b066b0d60` | 較舊簽署（2018-04-09） |
| `tz` | `TZ.BF.2.5.C6-00010` | `MAZAANAAA` | `96578d527068` | QSEE；含 `tzbsp_is_retail_unlock_enable`、`tzbsp_query_rpmb`、QFPROM/fuse 字串 |
| `tzbak` | 同上 | 同上 | `110b066b0d60` | 較舊簽署 |
| `rpm` | `RPM.BF.2.1.1.C2-00005` | `AAAAANAAR` | `96578d527068` | RPM 電源/時鐘韌體 |
| `rpmbak` | 同上 | 同上 | `110b066b0d60` | 較舊簽署 |
| `aboot` / `abootbak` | strings 未見 QC_IMAGE_VERSION_STRING | — | — | LK；主 2018-07-11、備份 2018-04-09 |

- 8 個 bootloader 映像均內嵌 Qualcomm MBN hash/certificate 段；憑證鏈為 **測試憑證**：
  `CN=Generated Test Root CA`（OU 含 `General Use Test Key (for testing only)`、`DEBUG`）→ `CN=Generated Test Attestation CA` → `CN=SecTools Test User`，有效期約 2018–2038【已確認（憑證內容）】。
- 測試憑證是否代表 SecureBoot 可被繞過／是否已被 fuse 接受：**未確認**；不可據此宣稱可刷非簽章映像。

---

## 2. SBL1／TZ／RPM／ABOOT／BOOT／RECOVERY 的載入與驗證關係

### 2.1 各階段角色

| 映像 | 由誰載入 | 主要角色 | 對其他映像的載入／驗證 |
|---|---|---|---|
| **PBL**（Boot ROM） | 硬體復位 | 選開機媒體、初始化最小硬體 | 載入並驗證 **SBL1**；不在 eMMC 映像內，僅由 bootwork 日誌＋平台通則確認【日誌已確認；ROM 實作未在本機確認】 |
| **SBL1** (`sbl1`) | PBL | 初始化 DDR、電源；載入 TZ/RPM/ABOOT；SD 觸發 EDL；Kyocera boot log／checksum | 含 `boot_authenticator.c`、`boot_elf_loader.c`、`elf_segs_hash_verify_entry` 字串；依序載入 TZ、SEC（2 KiB，來源未確認）、RPM、ABOOT，之後執行 QSEE【載入已確認；密碼學驗證實際執行／通過：高度可能】 |
| **TZ/QSEE** (`tz`) | SBL1 | 安全世界執行環境；QFPROM/fuse、RPMB、secure state、retail unlock 查詢 | 不載入 RPM/ABOOT；提供安全服務；含 `tzbsp_is_retail_unlock_enable`、`tzbsp_pil_unlock_area`、`PTBLcounter: tzbsp_query_rpmb failed`【已確認（字串）】 |
| **RPM** (`rpm`) | SBL1 | 電源、時鐘、資源管理 | 不載入其他 boot image；未見 lock/verify 字串【已確認】 |
| **ABOOT/LK** (`aboot`) | SBL1 | 初始化 fastboot/顯示/充電；讀 `devinfo`／`config`／`misc`；載入、驗證並啟動 `boot`／`recovery`／FOTA | 讀 `devinfo`（locked/tampered）；boot_verifier 驗證 boot/recovery/fota_ua；驗證失敗時 boot→reboot recovery、recovery→assert；`is_unlocked != 0` 時印 `Device is unlocked! Skipping verification...`【程式碼字串與反組譯已確認；runtime 結果高度可能／未確認】 |
| **BOOT** (`boot`) | ABOOT | 正常 Android 開機 kernel（6,866,624 B）＋ ramdisk（686,344 B） | 被 ABOOT 驗證；開機後啟動 Android init、掛載 system/userdata/cache/persist/sysprop/modem |
| **RECOVERY** (`recovery`) | ABOOT | 同一顆 kernel＋ stock recovery ramdisk（1,139,547 B） | 被 ABOOT 驗證；進入 Android recovery `<3e>`，支援 ADB sideload、sdcard update、wipe data/cache、view logs【已確認（ramdisk/binary）】 |

### 2.2 BOOT／RECOVERY 的簽章結構（本機直接證據）

- `boot` 與 `recovery` 都是 Android boot image（`ANDROID!`，page size 2048），kernel 位元完全相同。
- 在 boot image 的 kernel＋ramdisk＋appended QCDT（devicetree table）之後，各有一個 **4 KiB 簽章結構**：
  - `boot`：offset `0xD81800`；`recovery`：offset `0xDF0000`
  - 結構為 ASN.1：X.509 憑證（主體 `C=US, ST=California, L=Mountain View, O=Android, OU=Android, CN=Android, emailAddress=android@android.com`，有效期 2014-11-06–2042-03-24）＋ `sha256WithRSAEncryption` ＋ 目標名稱（`/boot` 或 `/recovery`）＋ 4-byte offset（與實際 image 使用長度一致）＋ 256-byte RSA 簽章。
  - 此憑證與目前 AOSP `testkey.x509.pem` **不是同一張**（serial／有效期不同），但 DN 相同，屬 test/development 風格的簽章憑證；私鑰是否公開未知。
- ABOOT 內有對應 `boot_verifier` 字串（`Authenticating boot image (%d): start`、`/boot`、`/recovery`、`boot_verifier: Device is in GREEN/YELLOW/ORANGE/RED boot state.`、`boot_verifier: Keystore verification failed!`、`Device verification failed. Rebooting into recovery.`、`Recovery image verification failed. Asserting..`、`Device is tampered. Asserting..`）。
- 解讀：
  1. **已確認**：boot/recovery 映像帶有針對 `/boot`、`/recovery` 的簽章區塊；ABOOT 有二階段驗證與 boot state 邏輯。
  2. **高度可能**：ABOOT 在 `target_use_signed_kernel() && !is_unlocked` 時會驗證此簽章；若驗證失敗，boot 會重開到 recovery，recovery 驗證失敗會 assert。
  3. **未確認**：本機目前實際 boot state（GREEN/YELLOW/ORANGE/RED）、keystore 驗證結果、fuse 是否強制、未簽章映像是否會被接受。
- `keystore` 分區（p25，512 KiB）全 0，ABOOT 有 `No keystore partition found`／`Cannot read user keystore` 等字串；`boot_verifier` 的 keystore 驗證可能因此落在 YELLOW 或走內建測試憑證路徑——實際行為 **未確認**。
- `recovery` 內含 `res/keys`（OTA whole-file 簽章驗證用）與 `verity_key`，但 `fstab.qcom` 的 system 並未以 dm-verity 掛載（第一階段 mount 表已確認直接 ext4 ro）。

### 2.3 TZ／RPM 的驗證與限制

- TZ 與 RPM 都是 SBL1 載入的獨立 ELF，各有 MBN hash/cert 段（測試憑證鏈）；SBL1 有 boot authenticator／ELF segment hash verify 邏輯，故 **高度可能** 載入前驗證；但本階段未逐指令動態確認驗證結果【已確認（憑證/字串）；驗證執行高度可能】。
- TZ 含 `tzbsp_query_rpmb`、`PTBLcounter: tzbsp_query_rpmb failed`、`tzbsp_is_retail_unlock_enable`、QFPROM fuse 字串，顯示 TZ 與 RPMB 防滾降/計數、硬體 fuse、零售解鎖授權有關；實際值與是否為解鎖 gate **未確認**。
- RPMB 未包含在我們已有的 User Area 備份中（獨立認證區域）；若未來還原，RPMB 內 TZ 使用的 PTBL counter/安全狀態無法從備份還原【已確認（未備份）；影響程度未確認】。

---

## 3. 哪個分區實際控制 Bootloader 鎖定狀態？

### 3.1 `devinfo`（p16）— 儲存 `is_unlocked`／`is_tampered`

- **已確認（本機內容）**：p16 `devinfo` 前 4 KiB 有結構：
  - offset `0x00`：`ANDROID-BOOT!`（13 bytes）
  - offset `0x0d`–`0x0f`：0
  - offset `0x10`–`0x13`：`00 00 00 00`
  - offset `0x14`–`0x17`：`00 00 00 00`
  - offset `0x18`–`0x1b`：`00 00 00 00`
  - offset `0x1c`–`0x1f`：`01 00 00 00`
  - 其餘全 0。
- **已確認（ABOOT 反組譯，Agent A）**：
  - `0x8f61beb4` 印 `use_signed_kernel=%d, is_unlocked=%d, is_tampered=%d.` 時，`is_unlocked = [devinfo+0x10]`、`is_tampered = [devinfo+0x14]`。
  - `0x8f61b6f0` 讀 `[devinfo+0x10]`；非 0 走 `Device is unlocked! Skipping verification...`；為 0 走驗證流程。
  - `0x8f61c830`–`0x8f61c84c` 在 magic 不符時初始化 `[+0x10]=0`、`[+0x14]=0`、`[+0x18]=0`、`[+0x1c]=1`。
  - `reset-device-info`／`root-detect` 會修改 `[devinfo+0x14]`（`is_tampered`）並寫回 `devinfo`。
  - ABOOT 另有 `Failed to write protect dev info` 字串，嘗試在啟動後對 `devinfo` 設置 write-protect。
- **本機狀態**：`is_unlocked=0`、`is_tampered=0` → 靜態判定 **locked、untampered**【已確認（靜態）；未以 fastboot 實測】。
- `0x1c=1` 依 ABOOT 預設初始化值推測為 charger_screen_enabled 或其他非解鎖欄位；欄位語意 **高度可能但未完全確認**。

### 3.2 `config`（p26，Android 掛載 `/frp`）— 高度可能控制「是否允許解鎖」

- **已確認（內容）**：`config`（512 KiB）全為 `0x00`。
- **已確認（Android fstab）**：`boot` 的 `fstab.qcom` 有：
  ```text
  /dev/block/bootdevice/by-name/config  /frp  emmc  defaults  defaults
  ```
- **已確認（ABOOT 字串）**：ABOOT 含 `frp-unlock`、`Secret key is invalid, please update the bootloader with secret key`、`Neither '%s' nor '%s' partition found`、`Reading MMC failed`，以及連續的 `config`／`frp` 字串（與 Qualcomm LK `read_allow_oem_unlock()` 的 `frp_ptns = {"config","frp"}` 相符）。
- **高度可能（依 Qualcomm LK 原始碼模式）**：
  - `read_allow_oem_unlock()` 讀取 `frp_ptns[0]`（`config`）或 `frp_ptns[1]`（`frp`）最後一個 block 的最後一個 byte，LSB 為 `is_allow_unlock`。
  - 701KC 沒有 `frp` 分區，故使用 `config`；`config` 全 0 → `is_allow_unlock=0`。
  - 因此 ABOOT 的 `fastboot oem unlock`／`oem unlock-go` 會回應 `oem unlock is not allowed`，除非有人能透過其他方式（例如 `frp-unlock` 提供 secret key）寫入該 flag——這需要寫入 eMMC，且 secret key 未知。
- **未確認**：尚未從 701KC ABOOT 逐指令反組譯確認 `read_allow_oem_unlock` 的完整流程（只確認字串與 LK 原始碼模式相符），也未進入 fastboot 實測。

### 3.3 其他分區的判定

| 分區 | 實際角色 | 是否為 lock state 來源 | 證據等級 |
|---|---|---|---|
| `aboot` | 執行驗證、fastboot、解鎖政策 | 否（政策程式碼，不是狀態） | 已確認 |
| `misc` | bootloader control block（recovery/ffbm 指令）；全 0 | 否；僅 boot 模式指令 | 已確認 |
| `keystore` | boot_verifier user/OEM keystore；全 0 | 否；影響驗證狀態，不儲存 `is_unlocked` | 已確認 |
| `sec`、`oem`、`ssd`、`DDR`、`chkcode`、`logwork` | 目前全 0；多數無直接讀取程式碼證據 | 否 | 已確認（內容） |
| `bootselect` | GPT 不存在；ABOOT 有 legacy 檢查字串 | 否（不存在） | 已確認 |
| `tz` | QFPROM/fuse、retail unlock 查詢、RPMB | 可能控制「是否允許解鎖」的硬體授權，不是 `is_unlocked` 值 | 已確認（字串）；實際 gate 未確認 |

**直接回答**：
- **目前鎖定值（`is_unlocked`、`is_tampered`）＝ `devinfo`（p16）**。
- **是否允許解鎖（`is_allow_unlock`）＝ 高度可能在 `config`（p26／`/frp`）**。
- **實際解鎖判斷與寫入流程＝ `aboot`（p8）**；`misc`（p21）只在 `oem unlock-go` 流程中被寫入 `recovery\n--wipe_data` 指令，不是鎖定旗標。

---

## 4. EDL 的 B5／B9 能否讀取 boot0／boot1？

### 4.1 結論

**就目前確認的 Kyocera EDL 命令面與 SBL1 實作：B5／B9 不能讀取 boot0／boot1（不可行）。**

### 4.2 證據

1. **命令參數面**（`stage3/b_analysis/sbl1_analysis_notes.md`、`sbl1_sahara_disasm.txt`）：
   - B5 request 僅 `(0xB5, 8)`，無位址；回應 `(0xB6, 0xC, status)`。
   - B9 request 為 `(0xB9, 16, lba32, sectors32)`；無 partition／LUN／boot area 參數。
   - 沒有「切換至 boot0／boot1」的 vendor 命令。
2. **SBL1 實作面**：
   - B9 handler `0x80165ec` 讀 `lba`、`sectors`，直接呼叫 `0x801bb44` → `0x8032668`（SDCC User Area 讀取）；未呼叫 CMD6／PARTITION_CONFIG。
   - SBL1 驅動層雖有 `mmc_set_partition`（`0x8032a88`；寫 EXT_CSD[179] PARTITION_CONFIG，CMD6 SWITCH 參數 `0x03B30000`），但只被 SDCC 驅動層（`0x8032ade`／`0x80330ea`）引用，**未被 Sahara 分派器或 B9/BA handler 呼叫**。
   - SBL1 字串中無 `boot0`、`boot1`、`ext_csd`、`EXT_CSD`、`partition_config`。
   - B9 的 sectors 上限為 `< 0x10000`（最大 65535 sectors）；整體位址空間是 User Area LBA 0–15,269,887。
3. **eMMC 架構面**：
   - boot0／boot1 是獨立硬體分區，不在 User Area LBA 空間；需 CMD6 SWITCH EXT_CSD[179] 才能切換。
   - 本機 Linux 未建立 `mmcblk0boot0`／`mmcblk0boot1`，EXT_CSD 被 SELinux 拒絕讀取，故 boot0／boot1 是否存在、大小、內容均 **未確認**。
4. **未公開命令**：靜態分析只能說「可見的 Sahara 分派器（0x02..0xBA）沒有此命令」；SBL1 是否有未公開路徑 **未確認**，不應猜測命令探測。

### 4.3 B5 的特別注意

- SBL1 B5 handler `0x8017482` 檢查狀態與長度後，將 entry 時設為 0 的 `r7` 寫入回應第三個 word（`strd r1, r7, [r0,#4]`，其中 `r1=0xC`）；整個分派迴圈未見更新 `r7`。因此 B5 高度可能恆回 0，**不是可靠的 SecureBoot 狀態查詢**。第二階段記錄的「SecureBoot OFF」應降級為「B5 回應 0，實際狀態未確認」。

---

## 5. 是否存在不寫入 eMMC 取得 Bootloader 狀態與啟動驗證資訊的方式？

### 5.1 可行（唯讀）方式

| 方法 | 可取得資訊 | 限制／證據等級 |
|---|---|---|
| **解析既有完整 User Area 映像**（不需接觸裝置） | `devinfo`（`is_unlocked=0`/`is_tampered=0`）、`config`（全 0）、`keystore`（全 0）、GPT attrs/CRC、ABOOT 字串、boot/recovery 簽章結構與憑證、SBL1/TZ/RPM/ABOOT 版本、TZ retail unlock/RPMB 字串、stock recovery 功能 | **已確認（靜態）**；不能取得 live boot state（GREEN/YELLOW/ORANGE/RED）或 fuse 電位 |
| **EDL B5/B9/A7 唯讀命令** | B9 可讀 GPT 與任一 User Area 分區（我們已用它備份）；A7 可算 32-bit 加法 checksum | B5 值不可靠（見上）；A7 非密碼學 checksum；**進入 EDL 會讓 SBL 寫入 `bootwork` 日誌（3 個 4 KiB block 於兩次 dump 間變動）**，嚴格說不是零 eMMC 寫入【已確認】 |
| **Android 端唯讀屬性/日誌** | `ro.boot.authorized_kernel=true`、`ro.bootloader=unknown`、`ro.bootmode=unknown`、`ro.secure=1`、`dmesg` cmdline、`ro.crypto.state=unencrypted`、SELinux Enforcing | 無法直接得到 boot state／unlock 狀態；無 `ro.boot.verifiedbootstate`【已確認】 |
| **fastboot `getvar` / `oem device-info`**（若 701KC 能進 fastboot） | ABOOT 字串顯示 `oem device-info` 會回 `Device tampered: true/false`、`Device unlocked: true/false`；`getvar` 可能提供相關資訊 | **未確認**：701KC 無公開 fastboot 成功紀錄（`adb reboot bootloader` 只重開機；SD `FASTBOOT` 觸發未在本機測試）；且 fastboot 命令本身不改 eMMC，但仍需重開機【未確認】 |
| **唯讀 vendor A7 checksum** | 檢查分區內容是否與本地映像一致（弱校驗） | 只能做 32-bit 加法，不可取代 SHA-256；未在 701KC 實際執行【已確認（實作）】 |

### 5.2 嚴格意義的「不寫入 eMMC」

- 只要裝置開機（Android 或 EDL），系統／SBL 都會寫入少量資料（Android 寫 data/cache/log；EDL 開機寫 `bootwork` 日誌）。因此**不可能在裝置運行時完全零寫入**。
- 若定義為「不執行任何寫入命令、不刷機、只做唯讀讀取」：**可以**用 EDL B5/B9/A7 讀取 User Area（我們已做），或用既有備份離線解析；但 B5 不可靠、boot0/boot1/RPMB/EXT_CSD 讀不到、live boot state 仍未知。
- **最能確認目前解鎖狀態的唯讀介面是 fastboot `oem device-info`／`getvar`**，但 701KC 能否進入 fastboot 未確認，本階段禁止測試。

---

## 6. 現有 EDL 工具是否具備可靠寫入與驗證能力？

### 6.1 結論

**沒有。** 讀取路徑（B9）已在第二階段以兩次完整 dump 驗證可重現；但寫入／驗證路徑存在多項缺陷，**不具備安全還原 701KC 完整 eMMC 的能力**。此外，對 7.8 GiB 完整映像，原工具 `flash --full` **在送出任何寫入前就會因 32-bit 參數溢位而失敗**。

### 6.2 關鍵缺陷（靜態稽核，`tool.py` 與 `stage3/b_analysis/tool_audit.md`）

| 項目 | 問題 | 後果 |
|---|---|---|
| `flash --full` 的 AB clear write-protect | `raw_write_emmc()` 先呼叫 `vendor_cmd_ab_clear_write_protect(0, file_size)`；`file_size=7,818,182,656 > 0xFFFFFFFF`，`struct.pack("<IIII", 0xAB, 16, 0, file_size)` 直接 `struct.error` | **目前工具無法執行完整 7.8 GiB 映像還原**（在寫入前失敗）；若修補成只用 sectors 或分段，仍需處理 AB 32-bit 上限 |
| AB／erase 回傳值 | `raw_write_emmc()` 忽略 AB 回傳；`handle_flash()` 忽略 `--clear-wp`／`--erase` 的回傳 | WP 清除或抹除失敗時仍可能繼續寫，導致半寫入/錯誤狀態 |
| `vendor_cmd_ba_write_raw` | 首回應非 16 bytes 不失敗；只拒絕 `0x04 && p3!=0`；送完資料後若讀不到 16-byte 回應（timeout/空）仍回 `True`；非 `0xBB` 的未知 16-byte 回應也接受 | **假成功**風險：主機以為寫完，其實寫入失敗或未完成 |
| 無 readback／驗證 | 寫入後不重讀；`verify` 只有單分區，沒有 `--full`；A7 是 32-bit little-endian dword 加法（非 CRC/SHA）；`verify` 失敗仍 exit 0 | 無法在還原後可靠確認內容；碰撞容易；不能自動阻擋錯誤還原 |
| 分區寫入大小 | `handle_flash` 對 `-p` 直接讀入整個檔案，不檢查是否大於分區大小；`write_partition` 只在 `--pad` 時補齊短檔，不小於分區時不截斷 | 若映像大於分區，**可覆寫後續分區**；若映像較小且未 pad，只寫前段，分區尾端保留舊資料 |
| 無 resume/rollback | `raw_write_emmc` 從 LBA 0 線性寫，中斷後無續傳、無回滾；`raw_dump_emmc` 直接寫目標檔（非原子） | 中斷可能留下 GPT／分區不一致狀態 |
| SBL1 風險 | `sbl1` 在 offset `0x4100000`（LBA 133120）；SBL1 內含 `/mmc1/NOTPUSH`→EDL 觸發與 Sahara vendor commands；`sbl1bak` 在下一段 | 若寫入在 SBL1 處失敗／斷電，可能**失去 Kyocera EDL 入口**；`sbl1bak` fallback 與 9008/PBL 救援均 **未確認** |
| GPT primary/backup 不一致 | 4 對主/備份分區 type GUID 互換；若用 parted/gdisk 自動修復會改變原廠 bytes | 還原必須原樣寫回兩份 GPT，不能用自動修復工具 |
| 寫保護 | SBL1 boot log 出現 `eMMC is Write-Protected!!`／`WPG_SIZE`／`LastWpgSec`／`PrimaryGPT`；`modem` attrs bit 60；AB 只處理 32-bit byte_count | 實際 WP 範圍與是否可由 AB 完全清除 **未確認**；不能假設寫入會成功 |

### 6.3 為什麼「有能力讀取，不代表有能力安全還原」

- 讀取（B9）已驗證：兩次完整 dump 除 `bootwork` 開機日誌外逐位元一致，且與獨立小分區 dump 相符。
- 但還原需要：正確定位 LBA、清除/避開 WP、完整送出 7.8 GiB、每段確認裝置回應、完整 readback 比對、開機後驗證 ABOOT/TZ/SBL1 簽章與 GPT、以及失敗時可救援。
- 目前工具在**第一關**（AB 32-bit 溢位）就無法完成 `flash --full`；即使手動修正，後續仍缺 readback、驗證、rollback 與救援路徑。**現階段備份的價值取決於未來是否建立獨立救援路徑（Qualcomm 9008/Firehose programmer、硬體 eMMC reader/測試點）與修補後工具的實測；在那之前，不應嘗試任何還原／寫入。**
- 建議（僅規劃，未執行）：
  1. 修正 AB 32-bit 溢位，所有 lba/sectors/byte_count 做 range 檢查；強制 `--full` 大小 == 裝置總 sectors；分區寫入大小 == 分區大小。
  2. 嚴格檢查 BA（0xBB echo lba/sectors）、AB（0xAC）、A5（0xA6）、A7（0xA8 echo）回應；短讀/超時/未知 ID 立即失敗。
  3. 寫後 readback + 主機 SHA-256；新增全碟/全分區 verify 並回傳非零 exit code；A7 僅作快速預檢。
  4. 先確認救援路徑（9008/Firehose 或硬體讀取）與 `sbl1bak`／`abootbak` fallback；在非關鍵分區或備用機上實測，備份完整映像並保持雙備份。
  5. 還原順序避開先覆寫 SBL1；保留原廠 GPT（含 primary/backup 不一致）不做自動修復。

---

## 7. 701KC／901KC 解鎖、Root、Recovery 歷史方法（Agent C 摘要）

| 型號 | 公開已驗證方法 | 證據等級 | 備註 |
|---|---|---|---|
| **701KC** | **無** Bootloader 解鎖／Root／TWRP／Magisk／factory image；本地仅驗證 Kyocera EDL **唯讀**存取（`NOTPUSH`→`0482:0a7f`） | 未確認（無公開成功證據）／本地唯讀已確認 | 無 701KC 專屬 TWRP、device tree、EDL loader、Firehose programmer、完整原廠映像 |
| **901KC**（DIGNO BX，SDM429，Android 9→10） | **無**已驗證解鎖／Root／Recovery；搜尋到的多為 SIM unlock 商業頁、硬體 ISP pinout、ChimeraTool 僅 `Get Info` | 未確認 | 與 701KC 完全不同平台；不可套用 |
| 「901KC OEM unlocking 教學」 | **查無可稽核公開出處**；最可能是與 **DIGNO BX2（A101KC）** 的 note 文章（OEM unlocking 後 `fastboot flashing unlock` 仍被拒，需 `chkcode_unlock.img`）或 **902KC** j4ln 指南混淆 | 未確認（來源不可追溯） | 不可作為 701KC 或 901KC 證據 |
| **902KC／903KC／904KC** | j4ln 2026-06-05：SD `FASTBOOT`（`DEVKEYDL`）→ `fastboot oem unlock-go` → 清 userdata/cache → TWRP（僅 902KC）→ Magisk patch boot；902KC 有自述＋截圖＋公開 TWRP repo/CI | 902KC 已確認；903/904KC 未確認 | 與 701KC Android 5.1.1 / kernel 3.10.49 / 不同 BSP；不可套用 |
| **KYF31／KYF34／KYF39**（au GRATINA，MSM8909/Android 5.1.1） | 無公開解鎖／Root／EDL／TWRP 方法 | 未確認 | 同世代同平台不等於同韌體/同簽章 |
| **E4810／E4610／C7642**（美國 Dura） | E4810：專屬 signed `magic-aboot.mbn` 降級 → `fastboot oem unlock` → 清 `chkcode` → Magisk；DIAG 工具測過 E4610/E4810/C7642 | E4810/DIAG 已確認（其他型號） | 與 701KC 型號/簽章/分割區不同，不可套用 |
| **A202KC／A203KC／KY-42C**（MediaTek） | MTK BROM/Preloader exploit、fastboot unlock、Magisk；KY-42C 有開源 ELF exploit | 部分已確認（他型號） | 平台為 MediaTek，不可套用 Qualcomm 701KC |

- 詳細來源表（URL／作者／日期／型號／實際操作證據／可重現性／風險）：`701KC_stage3_history_c.md` 第 5 節、`stage3/c_analysis/sources.md`、`sources.json`。
- **風險**：解鎖／清資料／變磚／保固／簽章 anti-rollback／跨型號刷機／DIAG factory flag 修改（`kcpermissive`）等，均不應在沒有已驗證救援路徑前嘗試。

> **後續補正（依使用者指正與 Garaho Wiki）**：Garaho Wiki 已收錄 `Rooting the DIGNO 3` 頁面（基於 j4ln 文章），使用者指出該頁驗證並認為 **Keitai 3 系列（902KC/903KC/904KC）** 皆可採用；先前「僅 902KC」的表述應修正為「Keitai 3 系列已由 wiki/j4ln 收錄，902KC 有直接操作證據」。但 Garaho Wiki 的 **DIGNO Keitai 2 頁面目前沒有 root/解鎖指南**，因此 Keitai 3 方法仍不能直接推定為 701KC 能力。另見第四階段新線索：`701KC_stage4_plan.md`（CVE-2026-25262／Kyopwna／Sharp 805SH 與 EDL `devinfo` 解鎖構想）。

---

## 8. 對第三階段的總結論

1. **Boot Chain 已確認**：PBL(ROM) → SBL1 → TZ/RPM/ABOOT → boot/recovery → Linux/Android；載入順序有 `bootwork` 日誌直接證據；boot/recovery 共用同一 kernel，差別只在 ramdisk。
2. **驗證關係已確認到程式碼／憑證層級**：bootloader 映像均帶 MBN hash/cert（測試憑證鏈）；ABOOT 有 boot_verifier＋keystore＋boot/recovery 末尾簽章（target `/boot`、`/recovery`）；實際 runtime 驗證結果與 fuse 狀態未確認。
3. **鎖定狀態**：`devinfo`（p16）儲存 `is_unlocked=0`、`is_tampered=0`（locked/untampered，已確認靜態）；`config`（p26，`/frp`）全 0，高度可能控制 `is_allow_unlock=0`（不允許解鎖）；`aboot` 執行政策；`misc` 僅 boot 指令。
4. **B5/B9 無法讀 boot0/boot1**：B9 只讀 User Area LBA；SBL1 無 boot partition select vendor 命令（CMD6 僅存在驅動層）；B5 回應 0 高度可能為硬編碼，不能當 SecureBoot 狀態。
5. **唯一不寫 eMMC 的資訊來源**：既有完整映像的離線唯讀解析；EDL 唯讀命令會造成 SBL 寫入 `bootwork` 日誌；live boot state 需 fastboot/UART，701KC 未確認。
6. **恢復能力不足**：現有 EDL 工具**不能安全還原**；原工具 `flash --full` 甚至在 AB 32-bit 溢位就失敗。備份檔案完整且可驗證，但在建立可靠救援路徑與修補工具並實測之前，**實際恢復價值有限**；不應嘗試寫入。
7. **701KC／901KC 無公開已驗證解鎖／Root／Recovery 方法**；切勿套用 902KC、BX2（A101KC）、E4810、MTK 機種或 KYF31 流程。

---

## 9. 主要產出檔案

| 路徑 | 內容 |
|---|---|
| `701KC_stage3_report.md` | 本整合報告 |
| `701KC_stage3_bootchain_a.md` | Agent A：41 分區功能、Boot Chain、`devinfo` 反組譯、簽章/憑證分析 |
| `701KC_stage3_edl_b.md` | Agent B：EDL 協定、B5/B9、boot0/boot1、寫入/驗證可靠度稽核 |
| `701KC_stage3_history_c.md` | Agent C：701KC/901KC 解鎖、Root、Recovery 歷史方法與來源 |
| `stage3/a_analysis/` | 分區抽取、ELF/strings/憑證、ramdisk 解包、ABOOT 反組譯、boot image 解析 |
| `stage3/b_analysis/` | SBL1 反組譯節錄、命令表、工具稽核、線上來源 |
| `stage3/c_analysis/` | 來源表（sources.md/json）、型號比較、風險評估、搜尋紀錄 |
| `stage3/main_analysis/` | 主線補充：boot/recovery 簽章結構、憑證、recovery ramdisk/fstab、SBL1/ABOOT strings |
| `backups/` | 第二階段完整 User Area 備份與 manifest（未修改） |
