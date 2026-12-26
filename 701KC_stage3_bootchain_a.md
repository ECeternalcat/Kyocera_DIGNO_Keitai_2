# 701KC 第三階段研究線 A：41 個 GPT 分區功能分析與完整 Boot Chain

- 對象：Kyocera NP701KC（`701KC`，MSM8909 平台／PM8916，Android 5.1.1，build `102.0.2900`）
- 分析日期：2026-12-25（TST）
- 分析方式：**唯讀靜態分析**。僅讀取 `backups/701KC_full_emmc_20261225.img`（7,818,182,656 bytes，SHA-256 `e03ae32c…`）與既有唯讀資料；**未執行**任何 adb、EDL、flash、erase、reboot、裝置寫入或備份映像修改。所有抽取物、strings、ELF/header 解析、反組譯與 ramdisk 解包均放在 `stage3/a_analysis/`。
- 證據等級：**已確認／高度可能／未確認／不可行／受限**（定義同既有報告；「已確認」指直接由本機映像位元組、ELF/header、檔案內容或既有已驗證日誌取得）。

---

## 0. 執行摘要（5–10 條關鍵結論）

1. **41 個分區全部完成內容盤點**（`stage3/a_analysis/parts/`、`stage3/a_analysis/logs/partition_manifest_copy.txt`）。其中 11 個分區為全 0x00：`DDR`、`misc`、`fsg`、`fsc`、`ssd`、`keystore`、`config`、`oem`、`sec`、`chkcode`、`logwork`；`devinfo` 只有前 4 KiB 有 `ANDROID-BOOT!` 結構，其餘為 0。
2. **Bootloader 映像皆為 ARM ELF32，且主／備份不是位元複本**：`sbl1`／`sbl1bak`、`tz`／`tzbak`、`rpm`／`rpmbak`、`aboot`／`abootbak` 的 ELF header／entry／program headers 成對相同或相近，但各自有獨立 SHA-256、不同簽署時間與 OEM version 字串（主映像多為 2018-07-11/12，備份為 2018-04-09）。【已確認】
3. **8 個 bootloader 映像都內嵌 Qualcomm MBN hash／certificate 段**（ELF 第二個 PT_NULL 段，檔案 offset `0x1000` 起；憑證 DER 約在 `0x11a8`–`0x1b16`）。憑證鏈為 `SecTools Test User` → `Generated Test Attestation CA` → `Generated Test Root CA`，Root 的 OU 為 `General Use Test Key (for testing only)`，`DEBUG` 屬性、2018–2038 有效期。這是**測試憑證鏈**，不是一般生產 OEM 憑證；實際 fuse／secure boot 狀態另見第 6 節。【已確認（憑證內容）；測試憑證是否代表可繞過驗證：未確認】
4. **PBL 驗證 SBL1，SBL1 載入並驗證 TZ／RPM／ABOOT；SBL1 開機日誌直接記錄載入順序**：`PBL, Start` → `bootable_media_detect` → `elf_loader_entry` → `auth_hash_seg_entry` → `elf_segs_hash_verify_entry` → `PBL, End` → `SBL1, Start`；之後依序 `QSEE Image Loaded, Delta - (460120 Bytes)` → `SEC Image Loaded, Delta - (2048 Bytes)` → `RPM Image Loaded, Delta - (155332 Bytes)` → `APPSBL Image Loaded, Delta - (381040 Bytes)` → `QSEE Execution, Start` → `SBL1, End`（`bootwork` offset `0x1deca1`–`0x1deec5`）。【已確認（日誌）；各 stage 的密碼學驗證成功與否：高度可能／未逐指令確認】
5. **Bootloader 鎖定狀態的主要儲存分區是 `devinfo`，不是 `misc`／`sec`／`config`**：`aboot` 內有 `devinfo` 讀寫函式與 `ANDROID-BOOT!` 結構；靜態二進位明確以 `devinfo+0x10` 為 `is_unlocked`、`devinfo+0x14` 為 `is_tampered`，並在 `is_unlocked != 0` 時印出 `Device is unlocked! Skipping verification...`。本機 `devinfo` 內容為 magic `ANDROID-BOOT!`、`is_unlocked=0`、`is_tampered=0`、`0x18=0`、`0x1c=1`，即**靜態判定為 locked／untampered**。【已確認】
6. **`bootselect` 在 701KC GPT 中不存在**（41 個分區無此名稱）；`aboot` 仍保留 `bootselect` 簽章／版本檢查字串，但會走「找不到分區」路徑。`misc` 全零，代表目前無 `boot-recovery`／`ffbm` 等 bootloader 指令；`config` 被 Android `fstab.qcom` 掛載為 `/frp`（FRP 資料區），目前全零；`keystore` 全零（`aboot` 的 `boot_verifier` 有 user keystore 讀取邏輯，但無資料）；`sec`／`oem` 全零且無直接 lock state 證據。【已確認（GPT、內容、fstab、二進位字串）；是否另有 QFPROM fuse／TZ 控制解鎖權限：未確認】
7. **ABOOT 對 `boot`／`recovery`／`fota_ua` 有明確驗證邏輯**：字串 `Authenticating boot image (%d): start`、`Authenticating fota_ua image`、`Device verification failed. Rebooting into recovery.`、`Recovery image verification failed. Asserting..`、`boot_verifier: ...`、`use_signed_kernel=%d, is_unlocked=%d, is_tampered=%d.`、`Device is tampered. Asserting..`；目前 Android prop `ro.boot.authorized_kernel=true` 與「已授權核心」一致。EDL `info` 回報 `SecureBoot: OFF`，但第三階段 B 線反組譯顯示 SBL1 的 B5 handler 回傳值可能恆為 0（`701KC_stage3_edl_b.md` §2–3），因此**不能據此確認硬體驗證已關閉**；ABOOT 軟體驗證程式碼存在與 fuse 實際狀態是兩件事，需 runtime 才能確認。【二進位字串已確認；B5 解讀已修正；實際 runtime 驗證結果：未確認】
8. **`boot`／`recovery` 共用同一顆 Linux 3.10.49 kernel**（6,866,624 bytes，SHA-256 相同；壓縮核心在 offset `0x3ff7`，解壓後 `Linux version 3.10.49 (build@AMATERAS) (gcc version 4.8 (GCC) ) #1 SMP PREEMPT Thu Jul 12 03:01:45 JST 2018`）。差異在 ramdisk：`boot` 686,344 bytes（Android init，57 個 cpio entry）、`recovery` 1,139,547 bytes（stock recovery `<3e>`，54 個 entry）。`fota`／`fotabk` 使用相同 kernel（`fotabk` 短 8 bytes，非完全相同）與約 2.31 MB 的 FOTA/SDDL ramdisk。【已確認】
9. **Stock recovery 為 Android 5.1 預設 `<3e>` 風格**：讀 `/cache/recovery/command`、`/misc`、`--update_package`／`--wipe_data`／`--wipe_cache`，內建 `res/keys`（RSA/EC）做 whole-file signature 驗證，支援 ADB/sdcard apply update、wipe data/factory reset、wipe cache、view logs；`/system/recovery-from-boot.p`（166,083 bytes）存在，boot `init.rc` 定義 `service flash_recovery /system/bin/install-recovery.sh`（script 本體受 SELinux 限制，存在性未完全確認）。【已確認（binary/ramdisk/檔案）；install-recovery.sh 是否存在：受限／未確認】
10. **FOTA 與 Kyocera 自訂機制**：`fota`／`fotabk` 是 16 MiB Android boot image，ramdisk 內有 `fota_ua` 與 `sddl` service（由 `ro.boot.fota_ua_mode` 觸發）；`fotamng` 有 `FOTA_MNG_MAGICID`／`FOTA_MNG_MGCTAIL`，ABOOT 有 `du_get_fota_mng`／`du_set_fota_mng` 與 `androidboot.fota_ua_mode` 邏輯。`reserve2` 有 `KC_SUM_LIST_DATA`／`SUM_RESULT_FIN` 與一批 `OK` 記錄，`bootwork` 有 `FIRST_BOOT_SUM_WAS_SAVED`；SBL1 有 `boot_checksum_start_calc`、`FIRST_BOOT_SUM_WAS_SAVED`、`/mmc1/NOTPUSH`、`/mmc1/CHKCODE`、`/mmc1/SDDLFLAG`、`DNAND` 等字串，構成 Kyocera 首次開機 checksum／SDDL 觸發鏈的一部分（此即第二階段 `NOTPUSH` 觸發 EDL 的機制來源）。【已確認（字串/內容）；完整演算法與寫入行為：未確認】

---

## 1. 41 個分區逐一功能分析

> 分區索引／LBA／大小／SHA-256 來自 `stage2/gpt_analysis.json`、`backups/manifest/partition_sha256.txt`；內容證據來自 `stage3/a_analysis/parts/`（小型分區抽取）與對主映像的唯讀讀取。所有「全零」均已用實際位元組掃描確認。

| # | 分區 | 大小 | 實際內容證據（offset／字串／結構） | 功能判定 | 證據等級 |
|---:|---|---:|---|---|---|
| 0 | `modem` | 64 MiB | FAT16（`MSDOS5.0`、`NO NAME`，512-byte sectors）；`/IMAGE/` 內有 `CMNLIB.*`、`KEYMASTE.*`、`MODEM.B00–B24/MDT`、`WCNSS.*`、`WIDEVINE.*`、`MBA.MBN`，以及 `MODEM_PR/MCFG/CONFIGS/MCFG_SW/GENERIC/{APAC,CHINA,EU,KOREA,NA,RUSSIA,SA,SEA,COMMON}` 電信商 MCFG；已掛載 `/firmware` vfat ro；GPT attr bit60=1。 | 基頻／modem 韌體與電信設定分區（Android `/firmware`） | 已確認（FAT 結構、檔案、掛載）；attr bit60 寫入保護行為高度可能 |
| 1 | `sbl1` | 1 MiB | ELF32 ARM（entry `0x8006ca0`，9 個 program header）；`0x33894` `QC_IMAGE_VERSION_STRING=BOOT.BF.3.1.2.C2-00016`、`IMAGE_VARIANT_STRING=DAASANAZA`、`OEM_IMAGE_VERSION_STRING=96578d527068`、UUID `…20180712_0255`；cert chain 於 `0x1248`/`0x16ef`/`0x1af6`；有 `boot_authenticator.c`、`elf_segs_hash_verify_entry`、`bootwork`、`/mmc1/NOTPUSH`、`/mmc1/CHKCODE`、`/mmc1/SDDLFLAG`、`dnand`、`chkcode`、`0:RPM`/`0:TZ`、QSEE/APPSBL/RPM Image Loaded。 | Secondary Bootloader（PBL 之後、載入 TZ/RPM/ABOOT） | 已確認（ELF/字串/開機日誌） |
| 2 | `sbl1bak` | 1 MiB | ELF32 ARM，entry/PHDR 佈局同 `sbl1`；QC version 相同，但 `OEM_IMAGE_VERSION_STRING=110b066b0d60`、UUID 為 `…20180409_1639`、憑證 notBefore 2018-04-09；SHA-256 不同。 | SBL1 備份（較舊簽署版本） | 已確認（ELF/字串/憑證） |
| 3 | `tz` | 1 MiB | ELF32 ARM（entry `0x87e80000`，10 個 PHDR）；`QC_IMAGE_VERSION_STRING=TZ.BF.2.5.C6-00010`、`IMAGE_VARIANT_STRING=MAZAANAAA`、`OEM_IMAGE_VERSION_STRING=96578d527068`；`QSEE version major=%d, minor=%d`、`tzbsp_pil_unlock_area`、`tzbsp_is_retail_unlock_enable`、`tzbsp_ssd_protect_keystore_ns`、`0:APPSBL`、`0:FOTA`、`0:MISC`、`tzbsp_query_rpmb failed`；X.509/PKI、QFPROM fuse、secure state 字串。 | TrustZone／QSEE 韌體 | 已確認（ELF/字串） |
| 4 | `tzbak` | 1 MiB | ELF32 ARM，entry/PHDR 佈局同 `tz`；QC version 相同、OEM version `110b066b0d60`、憑證 2018-04-09；SHA-256 不同。 | TZ 備份（較舊簽署版本） | 已確認 |
| 5 | `rpm` | 512 KiB | ELF32 ARM（entry `0x9`，4 個 PHDR；MBN-style ELF）；`QC_IMAGE_VERSION_STRING=RPM.BF.2.1.1.C2-00005`、`IMAGE_VARIANT_STRING=AAAAANAAR`、`OEM_IMAGE_VERSION_STRING=96578d527068`；bootwork 日誌 `RPM Image Loaded, Delta - (155332 Bytes)`；`rpm_init`、`rpm_requests`。 | RPM（Resource Power Manager）韌體 | 已確認（ELF/字串/開機日誌） |
| 6 | `rpmbak` | 512 KiB | ELF32 ARM，entry/PHDR 同 `rpm`；QC version 相同、OEM version `110b066b0d60`、憑證 2018-04-09；SHA-256 不同。 | RPM 備份 | 已確認 |
| 7 | `aboot` | 2 MiB | ELF32 ARM（entry `0x8f600000`，4 個 PHDR，LK）；cert chain `0x11a8`/`0x164f`/`0x1a56`；`app/aboot/aboot.c`、`app/aboot/recovery.c`、`APPSBL, Start/End`、`boot_verifier`、`devinfo`、`bootselect`、`ADB/uboot?` no；有 `androidboot.authorized_kernel=true`、`Device is unlocked! Skipping verification...`、`oem unlock` 系列字串、`frp-unlock`、`reset-device-info`、`root-detect`、`splash`、`FOTA_MNG`。 | ABOOT／LK bootloader（載入 boot/recovery/fota、驗證、fastboot、顯示與充電） | 已確認（ELF/字串/反組譯） |
| 8 | `abootbak` | 2 MiB | ELF32 ARM，entry/PHDR 同 `aboot`；憑證 notBefore 2018-04-09、指紋與 aboot 不同；SHA-256 不同。 | ABOOT 備份（較舊簽署版本） | 已確認 |
| 9 | `boot` | 16 MiB | `ANDROID!` boot image；kernel 6,866,624 bytes（`0x800` 起）、ramdisk 686,344 bytes（`0x68d000` 起，gzip）、page_size 2048、second_size 0；kernel 為 zImage（gzip payload 在 `0x3ff7`），解壓後 Linux `3.10.49`；ramdisk 有 Android `init.rc`、`fstab.qcom`、Kyocera `init.kc.*`。 | Android 正常開機 kernel + ramdisk | 已確認 |
| 10 | `recovery` | 16 MiB | `ANDROID!`；kernel 與 `boot` 完全相同（SHA-256 相同）、ramdisk 1,139,547 bytes（gzip，1,916,160 bytes 解壓）；ramdisk 含 `/sbin/recovery`、`etc/recovery.fstab`、`res/keys`、`init.rc`（recovery service）。 | Stock recovery（Android `<3e>`） | 已確認 |
| 11 | `fota` | 16 MiB | `ANDROID!`；kernel 與 `boot` 相同、ramdisk 2,314,884 bytes（4,516,864 bytes 解壓）、ramdisk addr `0x82000000`、tags `0x81e00000`；ramdisk 有 `fota_ua`／`sddl` service、`etc/fota.fstab`、Kyocera 更新動畫圖檔。 | FOTA 更新／SDDL 模式用 boot image | 已確認 |
| 12 | `fotabk` | 16 MiB | `ANDROID!`；kernel 6,866,616 bytes（比 fota 少 8 bytes，內容不完全相同）、ramdisk 2,314,881 bytes（與 fota 幾乎相同，僅 `libc.so` 列表大小差 16 bytes）。 | FOTA 備份映像 | 已確認（差異）；備份用途高度可能 |
| 13 | `splash` | 4 MiB | 開頭 `SPLASH!!`（offset 0），欄位 `0x1e0=480`、`0x356=854`、`0x200=512`；17 個非零 4 KiB block（header 0x0 + 0x8c000–0x9b000 圖像資料）。ABOOT 有 `SPLASH!!`/`splash`/`Cannot read splash image` 等字串。 | 開機 logo／splash 圖像 | 已確認（header/ABOOT 字串）；影像編碼與 480/854 欄位語意高度可能／未完全確認 |
| 14 | `system` | 1.5 GiB | ext4（magic `0xEF53`，4096 block），掛載 `/system` ro；`/system/recovery-from-boot.p` 166,083 bytes（raw_adb/41、43、44）；`/system/bin/applypatch` 49,500 bytes；build `102.0.2900`。 | Android 系統分割區（含 recovery patch） | 已確認 |
| 15 | `devinfo` | 8 MiB | 前 4 KiB：offset 0 `ANDROID-BOOT!`（13 bytes）、offset `0x10`=0、`0x14`=0、`0x18`=0、`0x1c`=1；其餘全 0。ABOOT 有 `devinfo` 讀寫函式；`0x10`=is_unlocked、`0x14`=is_tampered（見第 5 節）。 | Bootloader 裝置狀態（解鎖／tamper）儲存 | 已確認（內容與 ABOOT 二進位）；`0x1c` 欄位語意高度可能 |
| 16 | `cache` | 1000.5 MiB | ext4（magic `0xEF53`），掛載 `/cache` rw；大部分為 0，少量非零 block；`init.rc`/`init.kc.common.rc` 建 `/cache/recovery`、`/cache/fota`、`/cache/delta`；recovery binary 使用 `/cache/recovery/*`。 | Android cache／recovery 日誌與 FOTA 暫存 | 已確認（fs/mount/binary 引用） |
| 17 | `userdata` | 4.1 GiB | ext4，掛載 `/data` rw；`ro.crypto.state=unencrypted`（stage2 Android 檢查）；有使用者資料。 | Android 使用者資料 | 已確認 |
| 18 | `reserve1` | 419 MiB | 439,353,344 bytes；僅 offset 0 的 4 KiB 有 `BufferCount: 00000000 / 00131071 \n`，其餘全 0。 | 保留區；用途未確認 | 已確認（內容）；用途未確認 |
| 19 | `DDR` | 512 KiB | 全 0x00（524,288 bytes）。SBL1 有二進位 DDR 初始化／訓練字串（`sbl1_ddr_init`、`DDRCS0.BIN` 等），但未在 SBL1 找到直接以 `DDR` 分區名讀取的證據。 | 可能為 DDR 訓練／參數保留區 | 已確認（空）；功能未確認 |
| 20 | `misc` | 1 MiB | 全 0x00。ABOOT 有 `misc`、`boot-recovery`、`Recovery command`、`ffbm-`、`Invalid string in misc partition`；recovery binary 有 `/misc`。 | Android bootloader control block（recovery/boot 指令） | 已確認（全零、程式碼引用）；目前無指令 |
| 21 | `fsg` | 2 MiB | 全 0x00（2,097,152 bytes）。 | Modem FSG（golden 檔案系統）常見分區；目前空 | 已確認（空）；功能高度可能（名稱／平台慣例） |
| 22 | `fsc` | 512 KiB | 全 0x00。 | Modem FSC／校正備份常見分區；目前空 | 已確認（空）；功能未確認／高度可能（名稱） |
| 23 | `ssd` | 512 KiB | 全 0x00。ABOOT 字串 `Error: ssd partition not found`、`ssd_image_is_encrypted call failed`、`ERROR: Invalid secure image`。 | ABOOT secure/SSD image 相關；目前空 | 已確認（空、ABOOT 字串）；確切角色未確認 |
| 24 | `keystore` | 512 KiB | 全 0x00。ABOOT `boot_verifier: No keystore partition found` / `Cannot read user keystore` / `KEYSTORE` / `KEYSTORE_INNER`。 | Boot verifier user/OEM keystore 儲存；目前空 | 已確認（空、ABOOT 字串）；實際密鑰不在 User Area 此分區 |
| 25 | `config` | 512 KiB | 全 0x00。boot `fstab.qcom`：`/dev/block/bootdevice/by-name/config /frp emmc defaults defaults`。ABOOT 含 `config`/`frp`/`frp-unlock` 字串；依 Qualcomm LK `read_allow_oem_unlock`，`is_allow_unlock` 存在 `config`（或 `frp`）最後一個 block 的最後 byte LSB；701KC 無 `frp` 分區且 `config` 全 0 → 解鎖許可未開啟。 | FRP 資料區；並作為 OEM unlock 許可旗標（`is_allow_unlock`）儲存 | 已確認（fstab/全零/字串）；`is_allow_unlock` 對應與值為 0：高度可能 |
| 26 | `oem` | 512 KiB | 全 0x00；SBL1/ABOOT strings 無直接 `oem` 分區讀取證據（僅通用 oem unlock 字串）。 | 未確認（可能 OEM 資料保留） | 已確認（空）；功能未確認 |
| 27 | `log` | 20 MiB | 開頭 `v3.0.0`；內含 `SYSTEM SERVER CRASH`、`2026-10-19 ...`、`102.0.2900 user,test-keys`、modem 版本 `MPSS.JO.1.0.c5.8-00023-M8909EAAAANVZM-1.118258.1.118686.2`、`msm8909`；3,078 個非零 4 KiB block、31.05% 0xFF；dmesg `KCJLOG: found log partition, partno=28`。 | Kyocera crash／系統 log 分區 | 已確認（header/內容/dmesg）；格式細節高度可能 |
| 28 | `logwork` | 20 MiB | 全 0x00。 | 可能為 log 工作區 | 已確認（空）；功能未確認 |
| 29 | `bootwork` | 16 MiB | offset 0 `FIRST_BOOT_SUM_WAS_SAVED`；offset `0x100000` `@BOOTLOG`；多份 SBL1 日誌（`Index:0000`…`Index:0999`、`PBL, Start`、`SBL1, Start`、`QSEE/APPSBL/RPM Image Loaded`、`eMMC is Write-Protected!!`）；stage2 驗證兩次 dump 僅此分區 3 個 4 KiB block 變動。 | SBL1 boot log／首次開機 checksum 標記工作區 | 已確認（內容/變動）；完整壽命與 ring 結構未確認 |
| 30 | `sec` | 512 KiB | 全 0x00；ABOOT/SBL1 無以 `sec` 分區名直接讀取的字串（TZ 的 `SEC` 字串為安全硬體/fuse 通用字串）。 | 未確認（可能安全資料預留） | 已確認（空）；功能未確認 |
| 31 | `chkcode` | 1 MiB | 全 0x00。SBL1 有 `/mmc1/CHKCODE`、`chkcode`、`KEYDLDELSD_CHECKCODE is CHKCODEDEL`、`SD_CHECKCODE is NOTPUSH` 字串。 | 可能為 SD／CHKCODE 檢查或 SDDL 觸發判定用；目前空 | 已確認（空、SBL1 字串）；分區本身用途未確認 |
| 32 | `fotamng` | 1 MiB | offset 0 `FOTA_MNG_MAGICID`、offset `0x70` `FOTA_MNG_MGCTAIL`、64 個非零 4 KiB block（其餘 0xFF/0）；ABOOT `du_get_fota_mng`／`du_set_fota_mng`／`du_check_fota_mng_magicid`、`boot_into_fota_ua_mode`。 | FOTA manager 狀態／更新模式控制 | 已確認（magic、ABOOT 字串）；欄位語意高度可能 |
| 33 | `dnand` | 8 MiB | offset 0 `DNAND\0` 後接 0xFF；offset `0x3000` `DNAND`；`0x6a46` `USB THERMISTOR TEMPERATURE LOG`；1,767 個非零 4 KiB block；dmesg `DNANDDRV: found dnand partition, partno=34`；SBL1 有 `dnand`、`DNAND`、`Transition to the SDDL mode by DNAND flasgs.`。 | Kyocera DNAND 驅動資料／log 或 SDDL 狀態區 | 已確認（header/dmesg/SBL1 字串）；用途細節未確認 |
| 34 | `sysprop` | 8 MiB | ext4（magic `0xEF53`），掛載 `/pstore`；boot `init.rc` 掛 `pstore pstore /sys/fs/pstore`；內容有 `/pstore` SELinux 字串。 | 系統屬性／pstore 持久區 | 已確認（fs/mount）；用途高度可能 |
| 35 | `persist` | 16 MiB | ext4，掛載 `/persist` rw；init 建 `/persist/uim`、`/persist/nfcfelica` 等；有 142 個非零 4 KiB block。 | persist 校準／感測器／NFC 等裝置持久資料 | 已確認（fs/mount/內容） |
| 36 | `modemst1` | 2 MiB | offset `0x28` 有 `IMGEFS1`；2 MiB 中 224 個非零 4 KiB block；資料為 EFS/NV 二進位。 | Modem NV/EFS 主資料 | 已確認（IMGEFS1 header/非零）；modem NV 功能高度可能 |
| 37 | `modemst2` | 2 MiB | offset `0x28` 有 `IMGEFS2`；224 個非零 4 KiB block；與 modemst1 成對。 | Modem NV/EFS 備份資料 | 已確認（IMGEFS2 header/非零）；功能高度可能 |
| 38 | `bfss1` | 4 MiB | 4 MiB 中僅 16 個非零 4 KiB block；開頭為 `55 55 55 55…` 等高熵二進位，無可辨識檔頭／字串。 | 未確認（可能 baseband file system store 或安全資料） | 已確認（非零）；功能未確認 |
| 39 | `bfss2` | 8 MiB | 8 MiB 中僅 3 個非零 4 KiB block（offset `0x100000`、`0x200000`、`0x300000`），其餘全 0；無可辨識字串。 | 未確認（可能 bfss1 備份） | 已確認（內容）；功能未確認 |
| 40 | `reserve2` | 8 MiB | offset 0 `KC_SUM_LIST_DATA`；offset `0x30000` 起多筆 8-byte 記錄（4-byte 值 + `OK`）；offset `0x40000` `SUM_RESULT_FIN`；`reserve2` 共 3 個非零 4 KiB block。SBL1 有 `boot_checksum_start_calc`、`FIRST_BOOT_SUM_WAS_SAVED`、`firstSUM saved.`。 | Kyocera 分區/首次開機 checksum 列表與結果 | 已確認（magic/記錄）；用途高度可能；演算法未確認 |

### 1.1 空白分區彙整（已確認全 0x00）

`DDR`、`misc`、`fsg`、`fsc`、`ssd`、`keystore`、`config`、`oem`、`sec`、`chkcode`、`logwork`（共 11 個；其中 `DDR`/`fsc`/`ssd`/`keystore`/`config`/`oem`/`sec` 為 512 KiB，`misc`/`chkcode` 為 1 MiB，`fsg` 為 2 MiB，`logwork` 為 20 MiB）。`devinfo` 僅前 4 KiB 有結構，其餘亦為 0；`reserve1` 僅 offset 0 有 `BufferCount…` 文字；`reserve2` 僅 3 個 4 KiB block 有資料。

---

## 2. Bootloader 映像靜態分析（SBL1／TZ／RPM／ABOOT／備份）

### 2.1 ELF header 與 program headers（`readelf -h -l`，輸出見 `stage3/a_analysis/logs/elf_headers.txt`）

| 映像 | 類型 | Entry | PT_LOAD 數 | 重要 PHDR / 檔案 offset | 備註 |
|---|---|---:|---:|---|---|
| `sbl1` | ELF32 ARM EABI5, EXEC | `0x8006ca0` | 9 | LOAD `0x3000` vaddr `0x8005800` filesz `0x35084`；LOAD `0x3e084` vaddr `0x220000`；PT_NULL `0x1000` filesz `0x1a48`（hash/cert 段） | 無 section header；主/備份 header 相同 |
| `sbl1bak` | 同上 | `0x8006ca0` | 9 | 同上 | 主/備份內容不同（憑證/版本） |
| `tz` | ELF32 ARM EABI5, EXEC | `0x87e80000` | 10 | LOAD `0x10000` vaddr `0x87e80000` filesz `0x467c8`；PT_NULL `0x1000` filesz `0x1a68` | QSEE |
| `tzbak` | 同上 | `0x87e80000` | 10 | 同上 | 備份 |
| `rpm` | ELF32 ARM EABI5, EXEC | `0x9` | 4 | LOAD `0x3000` vaddr `0x0` phys `0x200000` filesz `0x1e41c`；PT_NULL `0x1000` filesz `0x19a8` | entry 值為 0x9（ELF  header 原值；MBN 風格映像） |
| `rpmbak` | 同上 | `0x9` | 4 | 同上 | 備份 |
| `aboot` | ELF32 ARM EABI5, EXEC | `0x8f600000` | 4 | LOAD `0x8000` vaddr `0x8f600000` filesz `0x5b5e0` memsz `0x814fc` RWE；ARM_EXIDX `0x60cd4`；PT_NULL `0x1000` filesz `0x19a8` | LK |
| `abootbak` | 同上 | `0x8f600000` | 4 | 同上 | 備份 |

### 2.2 版本／變體／OEM 字串與簽署

| 映像 | QC_IMAGE_VERSION_STRING | IMAGE_VARIANT_STRING | OEM_IMAGE_VERSION_STRING | 憑證 notBefore（test chain） |
|---|---|---|---|---|
| `sbl1` | `BOOT.BF.3.1.2.C2-00016` | `DAASANAZA` | `96578d527068`（UUID `…20180712_0255`） | 2018-07-11 17:55:48 UTC |
| `sbl1bak` | 同上 | 同上 | `110b066b0d60`（UUID `…20180409_1639`） | 2018-04-09 07:39:19 UTC |
| `tz` | `TZ.BF.2.5.C6-00010` | `MAZAANAAA` | `96578d527068` | 2018-07-11 17:55:55 UTC |
| `tzbak` | 同上 | 同上 | `110b066b0d60` | 2018-04-09 07:39:33 UTC |
| `rpm` | `RPM.BF.2.1.1.C2-00005` | `AAAAANAAR` | `96578d527068` | 2018-07-11 17:55:33 UTC |
| `rpmbak` | 同上 | 同上 | `110b066b0d60` | 2018-04-09 07:39:02 UTC |
| `aboot` | （strings 未找到 QC_IMAGE_VERSION_STRING） | — | — | 2018-07-11 17:59:35 UTC |
| `abootbak` | （同上） | — | — | 2018-04-09 07:43:39 UTC |

- **憑證鏈**（`stage3/a_analysis/certs/`、`logs/cert_chain_summary.txt`）：8 個映像都嵌入三層 X.509：leaf `CN=SecTools Test User`（含 `SW_ID`、`HW_ID`、`OEM_ID`、`SW_SIZE`、`MODEL_ID`、`SHA256`、`DEBUG` 等 OU）、中層 `CN=Generated Test Attestation CA`、Root `CN=Generated Test Root CA`（OU 含 `CDMA Technologies` 與 `General Use Test Key (for testing only)`，序號 01）。SBL1/TZ/RPM/ABOOT 的 SW_ID 分別為 `…0000`、`…0007`、`…000A`、`…0009`【已確認】。
- 主映像與備份映像**不是同一份簽章的複製**：憑證指紋、時間戳、OEM version 與整體 SHA-256 均不同；但 QC image version 字串相同【已確認】。
- `aboot` 欄位缺少 `QC_IMAGE_VERSION_STRING` / `OEM_IMAGE_VERSION_STRING`；有 `APPSBL, Start`／`APPSBL, End`、`app/aboot/aboot.c`、`app/aboot/recovery.c`、`Android Bootloader - UART_DM Initialized!!!`、`LK: kc_smem_init`、Kyocera panel `qcom,mdss_dsi_kc_jdi_fwvga_video`【已確認】。

### 2.3 重要 strings 與 offset

**SBL1（`stage3/a_analysis/logs/strings_sbl1.txt`）**

| offset | 字串 | 意義 |
|---:|---|---|
| `0x10618` | `/mmc1/NOTPUSH` | SD 卡 NOTPUSH 觸發檔（第二階段 EDL 觸發來源） |
| `0x10648` | `/mmc1/CHKCODE` | SD 卡 CHKCODE 觸發檔 |
| `0x22830` | `/mmc1/SDDLFLAG` | SDDL 觸發檔 |
| `0x22aa8` | `Transition to the SDDL mode by DNAND flasgs.` | DNAND flag 觸發 SDDL 模式 |
| `0x19110` | `dnand` | DNAND 分區引用 |
| `0x221c0` | `chkcode` | CHKCODE 分區/機制引用 |
| `0x16200` / `0x1624c` | `bootwork` | SBL1 開機日誌分區 |
| `0x1960c` / `0x19620` | `FOTA_MNG_MAGICID` / `FOTA_MNG_MGCTAIL` | FOTA manager 狀態檢查 |
| `0x2dcc8` / `0x37bdd` / `0x37bf6` / `0x37c11` | `SEC Image Loaded, Delta` / `QSEE Image Loaded` / `APPSBL Image Loaded` / `RPM Image Loaded` | 載入計時（bootwork 日誌實際出現） |
| `0x38b48` / `0x38b70` | `0:RPM` / `0:TZ` | 映像/分割區名稱列表 |
| `0x33995` | `FIRST_BOOT_SUM_WAS_SAVED` | 首次開機 checksum 標記（bootwork offset 0） |
| `0xf988` / `0xf9d4` / `0xfa50` | `boot_checksum_start_calc` / `firstSUM saved.` / `restore checksum start` | Kyocera checksum 機制（對應 `reserve2`） |
| `0x33894`–`0x33908` | QC/OEM version/UUID | 見 2.2 |

**TZ（`strings_tz.txt`）**

| offset | 字串 | 意義 |
|---:|---|---|
| `0x57d07` | `tzbsp_is_retail_unlock_enable` | 零售解鎖（retail unlock）相關查詢函式 |
| `0x570f4` | `tzbsp_pil_unlock_area` | PIL 解鎖/記憶體區域 |
| `0x5722b` / `0x571f2` / `0x57210` | `0:APPSBL` / `0:FOTA` / `0:MISC` | TZ 映像/分區名稱列表 |
| `0x57bf3` | `tzbsp_ssd_protect_keystore_ns` | SSD/keystore 保護 |
| `0x716` | `PTBLcounter: tzbsp_query_rpmb failed` | TZ 與 RPMB 互動（TZ 內有 RPMB 相關邏輯） |
| `0x22e4e` 附近 | `secboot_authenticate falied` 等 | TZ secure boot / fuse 驗證 |

**RPM（`strings_rpm.txt`）**：`0x2145c` QC version、`0x2148a` variant、`0x214a9` OEM version；`rpm_init`、`rpm_requests`、`ClockRPM`。無解鎖/lock 相關字串。

**ABOOT（`strings_aboot.txt`）重要 offset**

| offset | 字串 |
|---:|---|
| `0x4cde4` / `0x4ce08` | `KEYSTORE` / `KEYSTORE_INNER` |
| `0x4ca1c`–`0x4cdb8` | `boot_verifier: verification failure due to target name mismatch`、`Image verification failed.`、`Device is in ORANGE/GREEN/YELLOW/RED boot state.`、`Keystore verification success!` 等 |
| `0x4da48` / `0x4dcd8` | `Secure Config failed` / `scm call is_secure_boot_enable failed` |
| `0x4dd00` | `Failed to write to boot misc: %d` |
| `0x4f418` | `devinfo` |
| `0x4f420` | `Failed to write protect dev info` |
| `0x4f490` | `Device is unlocked! Skipping verification...` |
| `0x4f648` | `bootselect`（及 `Unable to locate /bootselect partition`、`Signature: … mismatched of /bootselect`） |
| `0x4f928` | `use_signed_kernel=%d, is_unlocked=%d, is_tampered=%d.` |
| `0x4fb90` | `ANDROID-BOOT!`（格式字串） |
| `0x4fe20` / `0x4fee8` / `0x4ff94` / `0x50024` | `unlock device to use this command` / `unlock device to erase keystore` / `frp-unlock` / `unlock device to flash keystore` |
| `0x503d4` | `device is locked. Cannot flash images` |
| `0x504ac` / `0x504c8` / `0x504e4` | `oem unlock is not allowed` / `oem unlock is been issued` / `Need wipe userdata. Do 'fastboot oem unlock-go'` |
| `0x50544` | `Device unlocked: %s` |
| `0x50aa8` / `0x50abc` | `reset-device-info` / `root-detect` |
| `0x51b30` | `bootwork` |
| `0x49510` / `0x49d60` | `qcom,mdss_dsi_kc_jdi_fwvga_video` / `LK: kc_smem_init ret error=NULL`（Kyocera 自訂） |

> 未在 ABOOT strings 中找到獨立 `fastboot` 字樣；但上表 fastboot command/應答與 `unlock device…` 字串、以及 `app/aboot/*.c` 編譯路徑字串，足以確認 ABOOT 內含 fastboot 指令處理與解鎖/安全策略字串。【已確認（字串存在）；每條 command 的 handler 位址未逐一反組譯：未確認】

---

## 3. Boot Image 分析（`boot`／`recovery`／`fota`／`fotabk`）

解析程式：`stage3/a_analysis/bootimg_parse.py`；完整輸出：`stage3/a_analysis/logs/bootimg_headers.txt`。四個映像皆為 Android boot image v0 格式（`ANDROID!`）。

| 項目 | `boot` | `recovery` | `fota` | `fotabk` |
|---|---:|---:|---:|---:|
| partition offset（主映像） | `0x4a00000` | `0x5a00000` | `0x6a00000` | `0x7a00000` |
| kernel size | 6,866,624 | 6,866,624 | 6,866,624 | 6,866,616（少 8） |
| kernel addr / tags | `0x80008000` / `0x80000100` | 同 boot | `0x80008000` / `0x81e00000` | 同 fota |
| ramdisk size | 686,344 | 1,139,547 | 2,314,884 | 2,314,881 |
| ramdisk addr | `0x81000000` | `0x81000000` | `0x82000000` | `0x82000000` |
| second size | 0 | 0 | 0 | 0 |
| page size | 2048 | 2048 | 2048 | 2048 |
| header offset 40 | `0x0064c800` | `0x0064c800` | `0x0064c800` | `0x0064c800` |
| cmdline（相同） | `console=ttyHSL0,115200,n8 no_console_suspend=1 androidboot.console=ttyHSL0 androidboot.hardware=qcom user_debug=31 msm_rtb.filter=0x3F ehci-hcd.park=3 androidboot.bootdevice=7824900.sdhci lpm_levels.sleep_disabled=1 earlyprintk` | 同 | 同 | 同 |
| kernel SHA-256 前 24 碼 | `a0f1f24cfd073675cac49d43` | 同 boot | 同 boot | `c01bf114908ca1cfe1206f65`（不同） |

- `header offset 40` 在舊版 Android boot header 為 `unused` 欄位；此處四個映像固定為 `0x0064c800`（`os_version` 為 0），應為 Kyocera/建置工具自訂固定值；**欄位語意未確認**。
- kernel 開頭為 ARM 機器碼，內含 gzip payload（`boot` 在 kernel file offset `0x3ff7`）；用 zlib 解壓得 17,775,956 bytes，內含 `Linux version 3.10.49 (build@AMATERAS) (gcc version 4.8 (GCC) ) #1 SMP PREEMPT Thu Jul 12 03:01:45 JST 2018`。【已確認】
- `boot`／`recovery`／`fota` 的 kernel 位元完全相同；`fotabk` kernel 在 header/位址表有多處 8-byte 差異（非僅尾端截斷），需視為不同建置/簽署版本。【已確認（差異）；原因未確認】
- `boot`/`recovery`/`fota`/`fotabk` 的 used_end 分別為 `0x735000`/`0x7a3800`/`0x8c2800`/`0x8c2800`，均遠小於 16 MiB 分區，剩餘空間為 0。【已確認】

---

## 4. Ramdisk 分析（`stage3/a_analysis/ramdisks/`）

### 4.1 `boot` ramdisk（Android init）

- 解壓後 1,376,512 bytes，cpio 57 entries（列表：`logs/cpio_list_boot.txt`）。
- 重要檔案：`init`、`init.rc`、`init.qcom.rc`、`init.qcom.factory.rc`、`init.kc.common.rc`、`init.kc.model.rc`、`init.kc.usb.rc`、`init.kc.thermal.rc`、`fstab.qcom`、`default.prop`、`sepolicy`、`verity_key`、`sbin/adbd`、`sbin/healthd`。
- `default.prop`：`ro.secure=1`、`ro.debuggable=0`、`ro.adb.secure=1`；此 ramdisk 的 `default.prop` 未列 build fingerprint（build 資訊主要位於 recovery/default.prop 與 system）。
- `fstab.qcom`（KYOCERA 2015 版權）： 
  - `/dev/block/bootdevice/by-name/system` → `/system` ext4 `ro,barrier=1 wait`
  - `userdata` → `/data` ext4 `nosuid,nodev,barrier=1,noauto_da_alloc,discard wait,check,encryptable=/persist/udf`
  - `sysprop` → `/pstore` ext4 `nosuid,nodev,barrier=1,noauto_da_alloc,data=journal wait,check`
  - `cache` → `/cache` ext4 `... wait,check,kfmmskip`
  - `persist` → `/persist` ext4
  - `config` → `/frp` emmc `defaults`
  - zram0 swap `zramsize=536870912`；SD 卡 `/devices/soc.0/7864900.sdhci/mmc_host` → `/storage/sdcard1` vfat `voldmanaged=sdcard1:auto,noemulatedsd`
- `init.rc` 匯入 `init.environ.rc`、`init.usb.rc`、`init.${ro.hardware}.rc`、`init.${ro.zygote}.rc`、`init.trace.rc`、`init.kc.common.rc`、`init.kc.model.rc`；`init.kc.common.rc` 建立 `/cache/delta`、`/cache/fota`、`/persist/uim`、`/persist/nfcfelica` 等。
- **`service flash_recovery /system/bin/install-recovery.sh`**：`class main`、`seclabel u:r:install_recovery:s0`、`oneshot`（`init.rc` 第 606–609 行）。
- 有 `mount pstore pstore /sys/fs/pstore`、`chown system log /sys/fs/pstore/console-ramoops`。
- **`recovery-from-boot.p` 關係**：`/system/recovery-from-boot.p` 為 166,083 bytes（raw_adb/41、43、44；SELinux context `u:object_r:system_file:s0`）；`/system/bin/applypatch` 49,500 bytes。`boot` init.rc 宣告 `flash_recovery` service 指向 `/system/bin/install-recovery.sh`；raw_adb 檢查 `/system/etc/install-recovery.sh` 不存在，但 `/system/bin/install-recovery.sh` 的 `lstat` 被 SELinux 拒絕（raw_adb/41 第 117 行）。因此「正常開機時由 install-recovery.sh/applypatch 以 recovery-from-boot.p 修補/還原 stock recovery」的機制**高度可能**，但 script 本體存在性與實際執行未確認（受限）。【檔案存在已確認；script 存在性受限；機制高度可能】

### 4.2 `recovery` ramdisk（stock recovery）

- 解壓後 1,916,160 bytes，cpio 54 entries（`logs/cpio_list_recovery.txt`）。
- `default.prop`：`ro.secure=1`、`ro.allow.mock.location=0`、`ro.debuggable=0`、`ro.adb.secure=1`；`ro.build.id=102.0.2900`、`ro.build.version.release=5.1.1`、`ro.build.date=Thu Jul 12 02:55:31 JST 2018`、`ro.build.tags=test-keys`、`ro.build.fingerprint=KYOCERA/701KC/701KC:5.1.1/102.0.2900/102.0.2900:user/test-keys`。
- `init.rc`：啟動 `ueventd`、`healthd -r`、`recovery`；`adbd` service 以 `--root_seclabel=u:r:su:s0 --device_banner=recovery` 定義但 `disabled`，只有 `ro.debuggable=1` 才啟用（此 build `ro.debuggable=0`）。
- `etc/recovery.fstab`：`system` ext4、`cache` ext4、`userdata` ext4、`/dev/block/mmcblk1p1` → `/sdcard` vfat、`boot`/`recovery`/`misc` emmc。**注意 recovery.fstab 沒有 `sysprop`/`persist`/`config`/`modem` 條目**。
- `/sbin/recovery` strings（`Android system recovery <3e>`）：
  - 命令/控制：`/cache/recovery/command`、`/cache/recovery/last_log`、`/cache/recovery/last_install`、`/tmp/recovery.log`、`boot-recovery`、`--wipe_data`、`--wipe_cache`、`--update_package`、`--adbd`、`/misc`、`update_package`、`wipe_data`、`wipe_cache`、`/system/etc/remainlist`（保留檔案清單）。
  - UI/能力：`apply update from ADB`、`apply update from sdcard`、`wipe data/factory reset`、`wipe cache partition`、`view recovery logs`、`-- Install %s ...`、`/sideload/package.zip`。
  - 驗證：`/res/keys`（內容為 RSA/EC 公鑰文字格式，開頭 `{64,0xc926ad21,...`）、`verify_file returned`、`signature verification failed`、`whole-file signature verified against RSA/EC key`、`failed to verify whole-file signature`。`res/keys` 有實際金鑰資料，**不是空的**。
  - 無 Kyocera 專屬 recovery 子命令/解密字串被發現（未發現 `fota`、`bootselect`、`devinfo` 專屬 recovery UI）。【已確認（binary strings）】
- 能力結論：stock recovery `Android <3e>` 可做 ADB/sdcard 更新（需通過內嵌 keys 簽章驗證）、wipe data/cache、讀寫 misc boot command、保存 last_log；不支援（或未內建）Kyocera EDL/解鎖/自訂讀寫分區功能（未發現相關字串）。【已確認（字串）；「不支援」以靜態字串為限：高度可能】

### 4.3 `fota`／`fotabk` ramdisk

- 兩者 cpio 各 118 entries，列表幾乎相同（`logs/cpio_list_fota.txt` vs `cpio_list_fotabk.txt`；唯一列表差異：`system/lib/libc.so` 485,189 vs 485,205 bytes）。
- `init.rc`：依 `ro.boot.fota_ua_mode=fota` 啟動 `service fota_ua /sbin/fota_ua`，依 `...=sddl` 啟動 `service sddl /sbin/sddl`；`adbd /sbin/adbd fota_ua` disabled。`init` 建 `/cache/fota`、`/cache/delta`；`etc/fota.fstab`；`res/images/k_i_sy_*` 為 Kyocera 更新畫面（多語系 PNG）。
- 對應 ABOOT/SBL1：ABOOT `boot_linux_from_emmc: find fota partition`／`find fotabk partition`、`boot_into_fota_ua_mode`、`androidboot.fota_ua_mode=sddl/fota`；SBL1 有 `not boot from fota`／`boot from orig fota`／`boot from copy fota`、FOTA_MNG magic。`fota`/`fotabk` 與 `fotamng` 共同構成 FOTA/SDDL 更新流程。【已確認（ramdisk/boot image/字串）；實際更新狀態切換邏輯未 runtime 驗證】

---

## 5. 完整 701KC Boot Chain（關係圖與載入/驗證）

```mermaid
flowchart TD
    PBL["PBL (Boot ROM；不在 eMMC 映像內)\nQualcomm MSM8909 ROM"] -->|"載入 + 驗證 SBL1\nbootwork log: auth_hash_seg_entry →\nelf_segs_hash_verify_entry"| SBL1
    subgraph EMMC["eMMC User Area (GPT 41 分區)"]
      SBL1["sbl1 (p2) / sbl1bak (p3)\nSLB1 ELF + MBN hash/cert (test chain)"]
      TZ["tz (p4) / tzbak (p5)\nQSEE / TrustZone ELF"]
      RPM["rpm (p6) / rpmbak (p7)\nRPM ELF"]
      ABOOT["aboot (p8) / abootbak (p9)\nLK / ABOOT ELF"]
      BOOT["boot (p10)\nANDROID! kernel+ramdisk"]
      RECOV["recovery (p11)\nANDROID! kernel+stock recovery ramdisk"]
      FOTA["fota (p12) / fotabk (p13)\nANDROID! FOTA/SDDL ramdisk"]
      MISC["misc (p21)"]
      DEVINFO["devinfo (p16)\nANDROID-BOOT! is_unlocked/is_tampered"]
      BOOTSELECT["bootselect (GPT 不存在)"]
      KSTORE["keystore (p24) (空)"]
      SYSTEM["system (p15)\nrecovery-from-boot.p / applypatch"]
      SPLASH["splash (p14)"]
      FOTAMNG["fotamng (p32)"]
      BOOTWORK["bootwork (p30) SBL1 log"]
    end
    SBL1 -->|"Image Load + verify (高度可能)\nlog: QSEE Image Loaded"| TZ
    SBL1 -->|"log: SEC Image Loaded (2048 B)\n用途未確認"| SEC["SEC image (2048 B; 來源未確認)"]
    SBL1 -->|"Image Load + verify (高度可能)\nlog: RPM Image Loaded"| RPM
    SBL1 -->|"Image Load + verify (高度可能)\nlog: APPSBL Image Loaded"| ABOOT
    TZ -->|"QSEE Execution (SBL1 log)"| TZ
    ABOOT -->|"讀取 + 驗證 boot image\nuse_signed_kernel / is_unlocked / is_tampered"| BOOT
    ABOOT -->|"讀取 + 驗證 recovery image\nrecovery 分支"| RECOV
    ABOOT -->|"讀取 + 驗證 fota_ua image"| FOTA
    ABOOT -->|"讀取 devinfo\nANDROID-BOOT! magic"| DEVINFO
    ABOOT -->|"讀取 bootselect (找不到分區)"| BOOTSELECT
    ABOOT -->|"讀取 misc (boot-recovery/ffbm)"| MISC
    ABOOT -->|"boot_verifier keystore"| KSTORE
    ABOOT -->|"splash logo (SPLASH!!)"| SPLASH
    ABOOT -->|"fotamng 狀態"| FOTAMNG
    SBL1 -->|"boot log / checksum"| BOOTWORK
    BOOT -->|"Linux 3.10.49 + Android init\nramdisk init.rc"| ANDROID["Android 5.1.1 / system"]
    RECOV -->|"stock recovery <3e>"| RECOVERYUI["recovery UI / ADB / sdcard update"]
    FOTA -->|"fota_ua / sddl service"| FOTAUA["FOTA / SDDL update mode"]
    ANDROID -->|"service flash_recovery\n(install-recovery.sh)"| SYSTEM
    SYSTEM -->|"recovery-from-boot.p\n(高度可能還原 stock recovery)"| RECOV
```

### 5.1 載入順序與證據

| 步驟 | 由誰載入誰 | 靜態／日誌證據 | 驗證證據 | 證據等級 |
|---:|---|---|---|---|
| 0 | ROM PBL → SBL1 | `bootwork` 日誌：`PBL, Start` → `bootable_media_detect_entry/success` → `elf_loader_entry` → `auth_hash_seg_entry` → `auth_hash_seg_exit` → `elf_segs_hash_verify_entry` → `PBL, End` → `SBL1, Start`（offset `0x100365`–`0x1004b8`）；SBL1 ELF 有 hash/cert 段（`0x1000` 起）。PBL 本身不在 eMMC（Qualcomm ROM；**未在本機映像確認實作**）。 | PBL 段內的 `auth_hash_seg`／`elf_segs_hash_verify_entry` 日誌顯示 PBL 對 SBL1 hash/ELF segments 做驗證。 | 已確認（日誌與 SBL1 結構）；PBL ROM 細節為平台通則／未確認 |
| 1 | SBL1 → TZ（QSEE） | bootwork 日誌 `Image Load, Start` → `QSEE Image Loaded, Delta - (460120 Bytes)`（offset `0x1deca1`–`0x1decc4`）；SBL1 strings `QSEE Image Loaded`、`0:TZ`；TZ ELF。 | SBL1 內含 `boot_authenticator.c`、`boot_elf_loader.c`、`elf_segs_hash_verify_entry`；TZ 本身有 MBN hash/cert 段與 test chain。逐指令驗證路徑未完全反組譯。 | 載入已確認；驗證高度可能 |
| 2 | SBL1 → SEC image（2048 bytes） | bootwork 日誌 `Image Load, Start` → `SEC Image Loaded, Delta - (2048 Bytes)`（offset `0x1decff`–`0x1ded22`）。 | 同上（SBL1 loader）；此 2048-byte image 來源/用途未確認（可能 TZ/安全相關段）。 | 已確認（日誌）；來源/用途未確認 |
| 3 | SBL1 → RPM | bootwork 日誌 `RPM Image Loaded, Delta - (155332 Bytes)`（offset `0x1deddd`）；SBL1 strings `RPM Image Loaded`、`0:RPM`。 | RPM 有 MBN hash/cert 段與 test chain；SBL1 的 authenticator 程式碼。 | 載入已確認；驗證高度可能 |
| 4 | SBL1 → APPSBL（ABOOT/LK） | bootwork 日誌 `APPSBL Image Loaded, Delta - (381040 Bytes)`（offset `0x1dee3a`）；SBL1 strings `APPSBL Image Loaded`；ABOOT ELF entry `0x8f600000`。 | ABOOT 有 MBN hash/cert 段與 test chain；SBL1 的 authenticator 程式碼。 | 載入已確認；驗證高度可能 |
| 5 | SBL1 → 執行 TZ | bootwork 日誌 `QSEE Execution, Start`（offset `0x1dee77`）→ `QSEE Execution, Delta - 396`；`SBL1, End`（`0x1deec5`）。 | QSEE/TZ 執行順序。 | 已確認（日誌） |
| 6 | ABOOT → `boot`／`recovery`／`fota_ua` | ABOOT strings：`boot_linux_from_emmc: find fota partition`／`find fotabk partition`、`booting recovery.img`、`booting boot.img`、`Authenticating boot image (%d): start`、`/recovery`、`/fota_ua`、`/boot`、`ANDROID!`、`Unified boot method!`。 | ABOOT strings/code：`use_signed_kernel=%d, is_unlocked=%d, is_tampered=%d.`、`boot_verifier: ...`、`Device is unlocked! Skipping verification...`、`Device verification failed. Rebooting into recovery.`、`Recovery image verification failed. Asserting..`、`Device is tampered. Asserting..`；目前 Android `ro.boot.authorized_kernel=true`。 | 載入已確認（字串）；驗證邏輯已確認（strings/disasm），實際 runtime 結果高度可能 |
| 7 | Linux kernel → Android init／recovery | `boot` ramdisk `init.rc` + `fstab.qcom`；`recovery` ramdisk `/sbin/recovery`；kernel `Linux version 3.10.49`。 | Android init 啟動、SELinux enforcing、`ro.secure=1`（既有 raw_adb 確認）。 | 已確認 |

> 平台通則說明：PBL 屬於 MSM8909 內部 Boot ROM，**不在 eMMC 的 41 個 GPT 分區內**，因此本報告無法直接讀取 PBL 二進位；「PBL → SBL1」的 ROM 載入/驗證流程是由 `bootwork` 的 PBL 階段日誌與 Qualcomm 平台通則共同支持（日誌**已確認**；PBL 實作細節**未在本機二進位確認**）。`sbl1bak`/`tzbak`/`rpmbak`/`abootbak` 為備份分區，本次未在 boot 流程日誌中看到切換到備份的紀錄；何時／是否回退使用備份：**未確認**。

---

## 6. 載入與驗證關係、Bootloader 鎖定狀態控制分區（重點問答）

### 6.1 SBL1、TZ、RPM、ABOOT、BOOT、RECOVERY 之間的載入與驗證關係

- **PBL → SBL1**：PBL（ROM）偵測可開機媒體、以 ELF loader 載入 SBL1，並執行 `auth_hash_seg_entry`／`elf_segs_hash_verify_entry`（bootwork 日誌直接記載）。SBL1 映像含 MBN hash 段與 X.509 test chain。**已確認（日誌/結構）**。
- **SBL1 → TZ（QSEE）、RPM、APPSBL（ABOOT）**：bootwork 日誌直接顯示 SBL1 依序載入 QSEE（460,120 B）、SEC（2,048 B）、RPM（155,332 B）、APPSBL（381,040 B），之後執行 QSEE。SBL1 內含 `boot_authenticator.c`、`boot_elf_loader.c` 與 hash verify 字串；TZ/RPM/ABOOT 各自皆含 MBN hash/cert 段。**載入順序已確認；密碼學驗證成功與否則高度可能（未反組譯完整驗證函式）**。
- **TZ 與 RPM**：TZ（QSEE）與 RPM 無直接互相載入的證據；兩者皆由 SBL1 載入。TZ 有 `0:APPSBL`、`0:FOTA`、`0:MISC` 等名稱與 RPMB/QFPROM/secure boot 字串；RPM 為電源/時鐘管理韌體，未發現 lock/verify 字串。**已確認（映像內容）；TZ/RPM 互動細節未確認**。
- **ABOOT → boot / recovery / fota_ua**：ABOOT（LK）有 `boot_linux_from_emmc`、`/boot`、`/recovery`、`/fota_ua`、`Authenticating boot image`、`boot_verifier` 等字串，決定啟動 `boot`、`recovery` 或 `fota`／`fotabk`；`misc` 提供 `boot-recovery` 等指令，`bootselect` 分區不存在。**已確認（ABOOT strings）；實際啟動決策路徑與簽章驗證結果高度可能**。
- **BOOT vs RECOVERY**：同一顆 kernel（位元相同）；差別只在 ramdisk（Android init vs stock recovery）。ABOOT strings 明確區分 `/boot` 與 `/recovery`、`booting boot.img`／`booting recovery.img`，且 recovery 驗證失敗時 `Asserting..`、正常 boot 驗證失敗時 `Rebooting into recovery.`。**已確認**。
- **簽章/驗證證據總表**：
  - SBL1/TZ/RPM/ABOOT：ELF 內含 X.509 `Generated Test Root CA` → `Generated Test Attestation CA` → `SecTools Test User`（含 SW_ID、SW_SIZE、DEBUG）；`boot_authenticator.c`、`elf_segs_hash_verify_entry`、`SEC Image Loaded`。**已確認（憑證/字串）；實際驗證執行與通過：高度可能**。
  - BOOT/RECOVERY/FOTA：ABOOT strings `use_signed_kernel`、`boot_verifier: ...`、`Verify`/`signature`、`KEYSTORE`/`keystore`；`boot`/`recovery` boot image 本身未見 appended AVB footer（Android 5.1 無 AVB），驗證由 ABOOT + keystore/內建金鑰邏輯執行。**已確認（ABOOT 字串）；boot image 是否實際被簽章驗證：高度可能（需 runtime fastboot log 才能確認）**。

### 6.2 哪個分區真正控制 Bootloader 鎖定狀態？

**主要結論：`devinfo`（p16）是靜態二進位證據最強、且本機有實際結構資料的鎖定/tamper 狀態儲存分區；`aboot`（p8）是執行驗證與解鎖決策的程式碼所在；`misc`／`config`／`keystore`／`sec`／`oem`／`bootselect` 不是目前這台 701KC 的 lock state 儲存來源（或無 binary 證據）。**

#### 6.2.1 `devinfo`（已確認）

- 實際內容（`stage3/a_analysis/parts/devinfo.img`，前 64 bytes）：
  `41 4e 44 52 4f 49 44 2d 42 4f 4f 54 21` = `ANDROID-BOOT!`（13 bytes），接著 offset `0x0d`–`0x0f` 為 0；`0x10`–`0x13` = 0；`0x14`–`0x17` = 0；`0x18`–`0x1b` = 0；`0x1c`–`0x1f` = `01 00 00 00`；其餘全 0。【已確認】
- ABOOT 反組譯證據（`stage3/a_analysis/logs/aboot_full_disasm.txt`、`disasm_aboot_devinfo_bootselect.txt`）：
  - `0x8f61d0c8` 及 `0x8f61c688`：以 `"devinfo"` 取得分區、mmc 讀取、比對 magic `ANDROID-BOOT!`、複製 `0x60` bytes 到全域 `0x8f67a480`；magic 不符時寫入預設值：`[+0x10]=0`、`[+0x14]=0`、`[+0x18]=0`、`[+0x1c]=1`（`0x8f61c830`–`0x8f61c84c`）。
  - `0x8f61beb4`：印出 `use_signed_kernel=%d, is_unlocked=%d, is_tampered=%d.`，其中 `r2=[devinfo+0x10]`、`r3=[devinfo+0x14]`（`0x8f61bec0`–`0x8f61bed4`）→ 明確定義 `+0x10=is_unlocked`、`+0x14=is_tampered`。
  - `0x8f61b6f0` 讀 `[devinfo+0x10]`；非 0 時走 `Device is unlocked! Skipping verification...`（`0x8f61b744` 分支），為 0 時走驗證流程。→ **`is_unlocked != 0` 會跳過 boot image 驗證**。
  - `0x8f61b5f0`：以 `"devinfo"` 呼叫 `0x8f60aa44`，失敗時印 `Failed to write protect dev info`（`0x4f420`）。→ ABOOT 在 `APPSBL, End` 之後嘗試 write-protect `devinfo`（實際函式行為依字串判定；保護機制細節未確認）。
  - 本機內容 `is_unlocked=0`、`is_tampered=0`，與目前未解鎖、未標記 tampered 的狀態一致【已確認（靜態）】；`0x1c=1` 與 ABOOT 預設初始化值一致，為其他預設欄位（可能與 charger screen/display 等有關；**語意未確認**）。
- 解鎖流程字串（ABOOT）：`oem unlock is not allowed`、`oem unlock is been issued`、`Need wipe userdata. Do 'fastboot oem unlock-go'`、`unlock device to use this command`、`device is locked. Cannot flash images`、`unlock device to erase keystore`、`frp-unlock`；另有 `reset-device-info`、`root-detect` 會修改 `is_tampered`（`0x8f61d698` 設 `[devinfo+0x14]=0`、`0x8f61d6ec` 設 `[devinfo+0x14]=1`，`0x8f61d200` 寫回分區）。→ 解鎖/標記 tampered 的最終儲存目標是 `devinfo`。【已確認（字串/反組譯）】

#### 6.2.2 其他分區的判定

| 分區 | 內容／binary 證據 | 是否控制 lock state | 證據等級 |
|---|---|---|---|
| `aboot`/`abootbak` | LK 內含 devinfo 讀寫、boot_verifier、unlock/fastboot 字串與驗證邏輯 | **不是狀態儲存**；是鎖定/驗證/解鎖政策的執行程式碼 | 已確認（字串/反組譯） |
| `misc` | 全 0；ABOOT `boot-recovery`/`ffbm`、recovery `/misc` | 控制 boot 模式/指令，不是 lock state；目前無指令 | 已確認（空、字串） |
| `bootselect` | GPT 無此分區；ABOOT 有 `bootselect` 檢查與簽章/版本不符字串 | 701KC 不存在，不能控制目前 lock state；是否 legacy 回退未確認 | 已確認（GPT/strings）；fallback 行為未確認 |
| `config` | 全 0；`fstab.qcom` 掛 `/frp` emmc；ABOOT 有 `config`/`frp` 字串與 `frp-unlock` 命令、`Neither '%s' nor '%s' partition found` 邏輯 | **控制「是否允許解鎖」（`is_allow_unlock`）**，不是目前 `is_unlocked` 狀態儲存；`config` 全 0 → 高度可能為 not allowed | 已確認（全零/字串/fstab）；`is_allow_unlock=0`：高度可能（需 runtime `fastboot oem unlock` 驗證，未執行） |
| `keystore` | 全 0；ABOOT `boot_verifier` 有 `No keystore partition found`/`Cannot read user keystore`/`KEYSTORE` | Boot verifier 的（user/OEM）keystore，不是 `is_unlocked` 儲存；目前空 | 已確認（空、字串） |
| `sec` | 全 0；ABOOT/SBL1 無 `sec` 分區名讀取證據 | 未發現 lock state 功能 | 已確認（空）；功能未確認 |
| `oem` | 全 0；無直接分區引用 | 未發現 lock state 功能 | 已確認（空）；功能未確認 |
| `tz` | 有 `tzbsp_is_retail_unlock_enable`、`tzbsp_pil_unlock_area`、QFPROM/fuse/secure boot 邏輯 | 可能控制「是否允許解鎖（retail unlock）」的硬體/fuse 授權，而非儲存目前 is_unlocked 值 | 已確認（字串）；實際 gate 行為未確認 |
| `frp`/`config`、`misc` 等 | 見上 | 不建議視為 bootloader lock state | — |

- **EDL `SecureBoot = OFF` 的正確解讀（第三階段修正）**：Kyocera EDL `0xB5` 回應第三個 word 為 0，但 B 線反組譯顯示 SBL1 的 B5 handler（`0x8017482`）直接回傳入口設為 0 的 `r7`，未讀 fuse/SecureBoot 狀態（`701KC_stage3_edl_b.md` §2、`stage3/b_analysis/sbl1_analysis_notes.md` §3）。因此第二階段的「SecureBoot OFF」只能視為「B5 回應 0」，**不能**當成硬體 SecureBoot 關閉或 ABOOT 驗證狀態的證據；實際 fuse/secure boot 狀態 **未確認**。
- **目前 lock 狀態靜態判定**：`devinfo.is_unlocked=0`（locked）、`is_tampered=0`；`ro.boot.authorized_kernel=true`（Android 端）。實際 fastboot `getvar`/`oem device-info` 未執行（禁止裝置操作），故 runtime 回應未驗證。**已確認（靜態）/高度可能（runtime 一致）**。
- **若要變更 lock state 的風險（僅分析，不執行）**：直接改 `devinfo` 需通過 ABOOT 的 write-protect/驗證與可能 TZ/QFPROM 檢查；`devinfo` 於 boot 後段被 write-protect（ABOOT 字串/呼叫）；任意改動可能造成 `Device is tampered. Asserting..` 或無法開機。**不可行／受限（本階段禁止裝置操作；未測試）**。

---

## 7. Kyocera 自訂／平台相關發現

1. **EDL／SDDL 觸發鏈**：SBL1 有 `/mmc1/NOTPUSH`、`/mmc1/CHKCODE`、`/mmc1/SDDLFLAG`、`DEVKEYDL…`、`KEYDLDEL…`、`Transition to the SDDL mode by DNAND flasgs.`。第二階段使用 SD 卡 `NOTPUSH`（內容 `DEVKEYDL\n`）成功讓裝置進入 Kyocera EDL（`0482:0a7f`）；此與 SBL1 的 `/mmc1/NOTPUSH` 程式碼一致。`chkcode` 分區全 0，實際 SDDL 判定可能主要讀 SD 卡 `/mmc1/CHKCODE`/`/mmc1/NOTPUSH` 或 `dnand` flag，而非 `chkcode` 分區；**未完全確認**。
2. **Kyocera checksum/first-boot sum**：SBL1 `boot_checksum_start_calc`、`FIRST_BOOT_SUM_WAS_SAVED`；`bootwork` offset 0 儲存 `FIRST_BOOT_SUM_WAS_SAVED`；`reserve2` offset 0 `KC_SUM_LIST_DATA`，offset `0x30000` 有一批 `value + "OK"` 記錄，offset `0x40000` `SUM_RESULT_FIN`。推測是第一次開機分區 checksum 清單/結果（Kyocera 自訂完整性檢查），但演算法、涵蓋分區與驗證時機**未確認**。
3. **`bootwork` 會跨開機變動**：第二階段兩次完整 dump 唯一差異為 `bootwork` 的 3 個 4 KiB block；本次 strings 也顯示數百個 `Index:0000`–`Index:0999` 的 SBL1 log records，以及 `PBL, Start`、`eMMC is Write-Protected!!`（`Status is 01`、`WPG_SIZE is 0x4000 sectors`、`LastWpgSec is 0x344000`）、`QSEE/APPSBL/RPM Image Loaded`。**`eMMC is Write-Protected!!` 是 SBL1 開機時的 eMMC 寫入保護狀態日誌；保護範圍與機制未確認（possibly WP group）**。
4. **FOTA/SDDL**：`fotamng` + `fota`/`fotabk` + ABOOT `boot_into_fota_ua_mode` + ramdisk `fota_ua`/`sddl` service；SBL1 有 `not boot from fota`/`boot from orig fota`/`boot from copy fota` 與 FOTA_MNG magic 檢查。推測 FOTA 更新失敗可回退 `fotabk`/copy MGT；實際切換條件未確認。
5. **ABOOT Kyocera 自訂字串**：`qcom,mdss_dsi_kc_jdi_fwvga_video`、`LK: kc_smem_init`、`Selected %s: Skip panel configuration`、`Charger screen enabled`、`Display panel`、`SPLASH!!`、`CDSSIKOO`（`ERROR: No misc partition found` 前的常數/標記）等，顯示 Kyocera 在 LK 中加入面板、充電畫面、splash、misc/recovery 命令與 FOTA manager 邏輯。【已確認（字串）】
6. **`devinfo` 之外沒有發現新的 lock 儲存分區**：`misc`/`sec`/`config`/`keystore`/`oem` 全 0 或無 ABOOT/SBL1 直接寫入 lock 的證據；`reserve2`/`bootwork`/`dnand` 雖有 Kyocera checksum/log 資料，但無 `is_unlocked`/`is_tampered` 字串或讀寫路徑證據。【已確認（現有映像/字串）】

---

## 8. 未確認／受限／不可行事項

- **PBL 實體**：PBL 位於 MSM8909 Boot ROM，不在 eMMC 映像；其載入/驗證邏輯僅由 `bootwork` 日誌與 Qualcomm 平台通則支持，**未在本機二進位直接確認**（不可行：本次無 ROM dump；受限）。
- **boot0/boot1 與 RPMB**：不在 User Area 映像；本次未取得、無法分析（受限／不可行）。
- **執行期驗證結果**：未執行 fastboot、未讀取 ABOOT log、未重開機；ABOOT boot_verifier 的實際成功/失敗、TZ `tzbsp_is_retail_unlock_enable` 的實際值、fuse 狀態，**未確認**（禁止裝置操作）。
- **`sbl1bak`/`tzbak`/`rpmbak`/`abootbak` 何時被啟用**：映像中存在且可解析，但 bootwork 日誌只看到主映像版本（OEM version `96578d527068`），備份切換條件/是否自動回退**未確認**。
- **`header offset 40 = 0x0064c800`**：四個 boot image 固定值，語意**未確認**（可能 Kyocera 自訂 unused 欄位）。
- **`devinfo` offset `0x1c = 1`**：與 ABOOT 預設初始化一致，但欄位語意未完全確認（可能 charger screen 或 display panel 相關）。
- **`splash` 像素格式／480×854 欄位語意**：header 與 ABOOT splash 程式碼存在已確認，影像實際格式**未確認**。
- **`bfss1`／`bfss2`／`dnand`／`DDR`／`oem`／`sec` 的精確用途**：僅有部分 header/字串/非零資料，無完整讀寫邏輯證據；標記未確認。
- **`keystore` 分區全零**：ABOOT boot_verifier 有 keystore 讀取邏輯，但實際 Android/TEE 金鑰不在 User Area 此分區；實際金鑰存放位置**未確認**（不在本次分析範圍）。
- **`recovery-from-boot.p` 自動修補**：`/system/recovery-from-boot.p` 存在、`flash_recovery` service 定義於 `boot` init.rc 已確認；`/system/bin/install-recovery.sh` 受 SELinux 限制無法確認存在，故自動修補流程**高度可能但未確認**。
- **憑證鏈為 test chain**：8 個 bootloader 映像的憑證皆為 `General Use Test Key (for testing only)` / `DEBUG`；這表示 bootloader 簽章使用測試鏈，但是否能繞過硬體 secure boot 或僅為 Qualcomm 開發憑證模板，**未確認**（需 fuse/PBL 行為證據）。

---

## 9. 產出物與證據檔案（`stage3/a_analysis/`）

| 路徑 | 內容 |
|---|---|
| `stage3/a_analysis/parts/*.img` | 由主映像唯讀抽取之 37 個小型分區（省略 `system`/`cache`/`userdata`/`reserve1`，其餘含 modem/splash/devinfo/dnand/etc.） |
| `stage3/a_analysis/logs/partition_manifest_copy.txt` | 41 分區 SHA-256／大小／type 清單副本 |
| `stage3/a_analysis/logs/partition_content_scan` 來源 | 引用自 `stage2/logs/partition_content_scan.txt`（非本次修改） |
| `stage3/a_analysis/logs/elf_headers.txt` | `readelf -h -l` 對 sbl1/sbl1bak/tz/tzbak/rpm/rpmbak/aboot/abootbak 的完整輸出 |
| `stage3/a_analysis/logs/strings_*.txt` | 8 個 bootloader 映像的 printable strings（含 offset） |
| `stage3/a_analysis/logs/key_strings_offsets.txt` | SBL1/TZ/RPM/ABOOT 關鍵字串與 offset 摘要 |
| `stage3/a_analysis/logs/cert_chain_summary.txt` | 8 個映像的 X.509 憑證鏈 subject/issuer/指紋/有效期摘要 |
| `stage3/a_analysis/certs/*.der` | 由映像 hash/cert 段抽出的 DER 憑證（含 openssl 可解析的 leaf/CA/root） |
| `stage3/a_analysis/logs/bootimg_headers.txt` | boot/recovery/fota/fotabk boot image header 解析 |
| `stage3/a_analysis/logs/cpio_list_{boot,recovery,fota,fotabk}.txt` | ramdisk cpio entry 列表 |
| `stage3/a_analysis/ramdisks/{boot,recovery,fota,fotabk}/root/` | 解包後的 ramdisk 檔案（init.rc、fstab、recovery binary、res/keys 等） |
| `stage3/a_analysis/ramdisks/{boot,recovery,fota,fotabk}/kernel.bin` | 各 boot image 的 kernel（供版本/差異比對） |
| `stage3/a_analysis/logs/aboot_full_disasm.txt` | ABOOT LOAD segment Capstone ARM 反組譯（1.2 MB） |
| `stage3/a_analysis/logs/disasm_aboot_devinfo_bootselect.txt` | ABOOT `devinfo`/`bootselect`/解鎖驗證邏輯反組譯區段（含 vaddr/offset） |
| `stage3/a_analysis/logs/bootimg_headers.txt` | 同 boot image 解析 |
| `stage3/a_analysis/extract_parts.py`、`bootimg_parse.py`、`cpio_extract.py`、`disasm_aboot.py` | 本次唯讀分析腳本（可重現） |

> 既有報告與 `backups/`、`stage2/` 均未修改；`stage3/main_analysis/` 為既有目錄，本次未寫入。所有新產物均在 `stage3/a_analysis/` 與本報告 `701KC_stage3_bootchain_a.md`。

---

## 10. 主要原始證據（可重現片段）

### 10.1 bootwork SBL1 開機日誌（`stage3/a_analysis/parts/bootwork.img`）

```text
0x100365 B - 1567 - PBL, Start
0x1003eb B - 100968 - elf_loader_entry, Start
0x100414 B - 102249 - auth_hash_seg_entry, Start
0x10046b B - 117830 - elf_segs_hash_verify_entry, Start
0x10049e B - 181871 - PBL, End
0x1004b8 B - 195047 - SBL1, Start
...
0x1deca1 B - 257906292 - Image Load, Start
0x1decc4 D - 18452 - QSEE Image Loaded, Delta - (460120 Bytes)
0x1decff B - 257924744 - Image Load, Start
0x1ded22 D - 274 - SEC Image Loaded, Delta - (2048 Bytes)
0x1dedba B - 257930021 - Image Load, Start
0x1deddd D - 11071 - RPM Image Loaded, Delta - (155332 Bytes)
0x1dee17 B - 257941123 - Image Load, Start
0x1dee3a D - 14915 - APPSBL Image Loaded, Delta - (381040 Bytes)
0x1dee77 B - 257956037 - QSEE Execution, Start
0x1dee9e D - 396 - QSEE Execution, Delta
0x1deec5 B - 257956495 - SBL1, End
```

其他 bootwork 片段：`eMMC is Write-Protected!!`、`Status is 01`、`WPG_SIZE is 0x4000 sectors.`、`LastWpgSec is 0x344000`、`not boot from fota`、`boot_checksum_start_calc, Start`、`FIRST_BOOT_SUM_WAS_SAVED`（offset 0）。

### 10.2 `devinfo` 實際位元組（`stage3/a_analysis/parts/devinfo.img` offset 0）

```text
00000000: 414e 4452 4f49 442d 424f 4f54 2100 0000  ANDROID-BOOT!...
00000010: 0000 0000 0000 0000 0000 0000 0100 0000  ................
```
即 `is_unlocked@0x10=0`、`is_tampered@0x14=0`、`is_verity/enabled?@0x18=0`、`@0x1c=1`（與 ABOOT 預設初始化一致）。

### 10.3 ABOOT 關鍵反組譯（vaddr → file offset = `vaddr - 0x8f600000 + 0x8000`）

```text
0x8f61c830: mov r3,#0
0x8f61c834: mov r2,#1
0x8f61c83c: str r3,[r4,#0x10]   ; is_unlocked = 0
0x8f61c840: str r3,[r4,#0x18]
0x8f61c844: str r3,[r4,#0x14]   ; is_tampered = 0
0x8f61c848: str r2,[r4,#0x1c]   ; default = 1
...
0x8f61bec0: ldr r2,[r7,#0x10]   ; is_unlocked
0x8f61bec4: ldr r3,[r7,#0x14]   ; is_tampered
0x8f61becc: movw r0,#0x7928 ; movt r0,#0x8f64  ; "use_signed_kernel=%d, is_unlocked=%d, is_tampered=%d."
0x8f61bed8: bl #0x8f61b6f0
...
0x8f61b6f0: ldr r0,[devinfo,#0x10]
0x8f61b744: ... "Device is unlocked! Skipping verification..." (0x8f647490)
```

### 10.4 boot image `cmdline` 與 header 摘要

```text
boot/recovery/fota/fotabk cmdline:
console=ttyHSL0,115200,n8 no_console_suspend=1 androidboot.console=ttyHSL0
androidboot.hardware=qcom user_debug=31 msm_rtb.filter=0x3F ehci-hcd.park=3
androidboot.bootdevice=7824900.sdhci lpm_levels.sleep_disabled=1 earlyprintk
```
- `boot`：kernel `0x68c6c0` (6,866,624) @ file `0x800`；ramdisk `0xa7908` (686,344) @ `0x68d000`。
- `recovery`：kernel 同上；ramdisk `0x11641b` (1,139,547) @ `0x68d000`。
- `fota`：ramdisk `0x235004` (2,314,884) @ `0x68d000`；`fotabk`：kernel `0x68c6b8` (6,866,616)，ramdisk `0x235001` (2,314,881)。

---

*報告結束。所有結論均以本機備份映像靜態分析與既有第二階段唯讀日誌為依據；未執行任何裝置寫入或既有報告/備份修改。*
