# 701KC 第四階段：Kyocera 官方開源碼分析（A0）

- 日期：2026-12-25（TST）
- 來源：`Sources/`（使用者提供，唯讀分析；未修改原始 tar）
- 性質：靜態原始碼／清單分析；未執行編譯、未連接裝置、未寫入。
- 相關文檔：`701KC_stage4_plan.md`、`701KC_stage4_a0_static_findings.md`

## 1. 檔案清單與 SHA-256

| 檔案 | 大小（bytes） | SHA-256 | 內部根目錄 |
|---|---:|---|---|
| `Sources/opensource_701KC_102.0.2900.tar.gz` | 392,374,675 | `d9385f55550d8edda9838ad39f469d902b77b36a1b2b5ffc439ef1ae6e12226e` | `opensource/` |
| `Sources/kernel_701KC_102.0.2900.tar.gz` | 123,094,192 | `32cbcb6e7e1b6f79f604bb40f82988b92568e45418a3458e1bf89c2ff3dade76` | `kernel/` |
| `Sources/chromium_701KC_102.0.2900.tar.gz` | 31,809,954 | `dce3587097da3083e63e7993a369cc84bb9134e0692e4161825da0f9ce637a9a` | `chromium/` |
| `Sources/opensource_701KC_105.0.3100.tar.gz` | 246,340,643 | `1e605382d2895b9ef1ab9c6833971d94d59dafb9af58cda52c1350865987bc82` | **`opensource_702KC_105.0.3100/`**（內部標示 702KC） |
| `Sources/kernel_701KC_105.0.3100.tar.gz` | 122,206,468 | `034f3ae5d8da50b31286d3a99919162ba066eb5be10493dd6cc2b08fc220af9e` | **`kernel_702KC_105.0.3100/kernel/msm-3.10/`**（內部標示 702KC） |
| `Sources/chromium_701KC_105.0.3100.tar.gz` | 31,831,988 | `4dbf995881b3c894fa2da44175f2e9d245936cb503e54dc19c18557b9e24d357` | `chromium/` |

> 注意：105.0.3100 的檔案名稱是 701KC，但 tar 內部目錄命名為 `702KC`；701KC/702KC 為同平台兄弟機，可能共用平台套件，但**不可未經比對就當成 701KC 專屬**。本報告以 **102.0.2900（本機 build）** 為主。

## 2. opensource 套件內容（102.0.2900）

完整檔案清單：`stage4/source_listings/opensource_701KC_102.0.2900.txt`（118,874 行）。

- 根目錄：`opensource/` → `opensource/opensource/`
- 主要內容：
  - `external/`：`brctl`、`chromium_org`、`dnsmasq`、`e2fsprogs`、`ebtables`、`gcc-demangle`、`iproute2`、`ipsec-tools`、`iptables`、`libexif`、`libnl`、`tagsoup` 等 AOSP external 套件。
  - `vendor/qcom/opensource/`：`wlan/prima`（WLAN driver 原始碼與 `firmware_bin/`：`WCNSS_qcom_wlan_nv.bin`、`WCNSS_qcom_cfg.ini`、`WCNSS_cfg.dat`）。
- **未包含**（已由完整 tar 清單確認）：
  - 沒有任何 `bootable/bootloader/lk`、`aboot`、`sbl1`、`tz`、`rpm`、`devinfo`、`mkbootimg`、`bootimg`、`unpackbootimg`、`recovery` 原始碼；
  - 沒有 Kyocera 專屬 bootloader/LK 目錄；
  - 因此官方 opensource 包**不能用來取得或修改 ABOOT/SBL1 原始碼**；先前第三階段以二進位反組譯得到的結論仍是唯一來源。

### 2.1 `HowToBuild` 內容（重要確認）

`opensource/HowToBuild`（tar 內路徑 `opensource/HowToBuild`）：

```text
KYOCERA Corporation
1. Code Aurora Forum (CAF) Base 環境：
   September 29, 2015?（頁面寫 October 29, 2015）
   LA.BR.1.2.3-10710-8x09.0   msm8909   LA.BR.1.2.3-10710-8x09.0.xml
2. opensource フォルダを上書き
3. JDK PATH
4. source build/envsetup.sh
   choosecombo release msm8909 user
   make ... BOARD_SECURITYIMAGE_FILE_SYSTEM_TYPE=ext4 \
     BOARD_KERNEL_CMDLINE="console=ttyHSL0,115200,n8 no_console_suspend=1 androidboot.console=ttyHSL0 androidboot.hardware=qcom user_debug=31 msm_rtb.filter=0x3F ehci-hcd.park=3 androidboot.bootdevice=7824900.sdhci lpm_levels.sleep_disabled=1 earlyprintk" \
     BOARD_SYSTEMIMAGE_PARTITION_SIZE=1612709888 \
     BOARD_USERDATAIMAGE_PARTITION_SIZE=4432330752 \
     BOARD_CACHEIMAGE_PARTITION_SIZE=1049100288 \
     BOARD_PERSISTIMAGE_PARTITION_SIZE=16777216 \
     BOARD_SECURITYIMAGE_PARTITION_SIZE=8388608 \
     TARGET_USES_LOGD=false
```

- **已確認**：HowToBuild 的 `BOARD_SYSTEMIMAGE_PARTITION_SIZE`（1,612,709,888）、`USERDATA`（4,432,330,752）、`CACHE`（1,049,100,288）、`PERSIST`（16,777,216）與本機 GPT 分區大小完全吻合（system/userdata/cache/persist）。
- `BOARD_SECURITYIMAGE_PARTITION_SIZE=8388608`（8 MiB）與本機 `devinfo` 分區 8 MiB 相同；是否即 security image / devinfo 的打包來源，尚未確認（僅大小相符）。
- 此 build 指令與 Android 5.1.1／msm8909／LA.BR.1.2.3-10710-8x09.0 對應，確認 102.0.2900 原始碼與本機 build（102.0.2900）為同一版本線。

## 3. kernel 套件內容（102.0.2900）

完整清單：`stage4/source_listings/kernel_701KC_102.0.2900.txt`（49,108 行）。

- 根目錄 `kernel/` → `kernel/kernel/`：Android Linux 3.10 kernel 原始碼（`arch/arm`、`drivers/mmc`、`drivers/staging/android`、`security` 等）。
- Kernel 版本：依 `include/config/kernel.release`/`Makefile` 應為 3.10.49 系列（來源與本機 `uname` 版本字串一致；實際 defconfig 見下）。
- `HowToBuild`：與 opensource 相同 CAF manifest `LA.BR.1.2.3-10710-8x09.0`，使用同一 `make` 指令。
- 104/105 內容未逐檔比對，但 `105` kernel 的 `msm8909-1gb-perf_defconfig` 與 102 版本 **diff 為空**（完全相同）。

### 3.1 疑似實際 device defconfig：`msm8909-1gb-perf_defconfig`

`kernel/kernel/arch/arm/configs/msm8909-1gb-perf_defconfig` 含 Kyocera 專屬設定：

```text
# This software is contributed or developed by KYOCERA Corporation.
# (C) 2016 KYOCERA Corporation
# (C) 2017 KYOCERA Corporation
...
CONFIG_IKCONFIG=y
# CONFIG_IKCONFIG_PROC is not set
...
CONFIG_MODULES=y
CONFIG_MODULE_UNLOAD=y
CONFIG_MODULE_FORCE_UNLOAD=y
CONFIG_BLK_DEV_DM=y
CONFIG_DM_VERITY=y
CONFIG_MMC=y
CONFIG_MMC_BLOCK_MINORS=32
CONFIG_MMC_SDHCI=y
CONFIG_MMC_SDHCI_PLTFM=y
CONFIG_MMC_SDHCI_MSM=y
CONFIG_MMC_BLOCK_DEFERRED_RESUME=y
CONFIG_SECURITY_KCPDSM=y
CONFIG_SECURITY_NETWORK=y
CONFIG_SECURITY_SELINUX=y
CONFIG_SECURITY_PATH=y
CONFIG_SECURITY_SELINUX_KC=y
CONFIG_ANDROID_KCJLOG=y
CONFIG_KYOCERA_MSND=y
```

- **高度可能**此為 701KC 實際使用的 defconfig，理由：
  - 含 Kyocera 專屬 config（`KCPDSM`、`SELINUX_KC`、`KCJLOG`、`KYOCERA_MSND`）；
  - `CONFIG_IKCONFIG_PROC` 未設，與本機 `/proc/config.gz` 不存在一致；
  - `CONFIG_DM_VERITY=y` 但 /system 直接 ext4 mount（與本機 mount 一致）；
  - 1GB RAM 版本（本機 1GB RAM）。
- **未確認**：無法從裝置讀取 `/proc/config.gz` 驗證；也可能使用其他相近 defconfig（如 `msm8909-1gb_defconfig`/`msm8909_defconfig` 無 Kyocera config）。列為高度可能。

### 3.2 重大發現：kernel 故意隱藏 boot0/boot1

`kernel/kernel/drivers/mmc/host/sdhci-msm.c` 在 host 初始化時固定設定：

```c
msm_host->mmc->caps2 |= (MMC_CAP2_BOOTPART_NOACC |
                         MMC_CAP2_DETECT_ON_ERR);
```

`kernel/kernel/include/linux/mmc/host.h`：

```c
#define MMC_CAP2_BOOTPART_NOACC (1 << 0) /* Boot partition no access */
static inline int mmc_boot_partition_access(struct mmc_host *host)
{
    return !(host->caps2 & MMC_CAP2_BOOTPART_NOACC);
}
```

`kernel/kernel/drivers/mmc/core/mmc.c`：

```c
card->ext_csd.rev = ext_csd[EXT_CSD_REV];
if (card->ext_csd.rev > 7) {
    pr_err("%s: unrecognised EXT_CSD revision %d\n", ...);
}
...
if (ext_csd[EXT_CSD_BOOT_MULT] && mmc_boot_partition_access(card->host)) {
    for (idx = 0; idx < MMC_NUM_BOOT_PARTITION; idx++) {
        part_size = ext_csd[EXT_CSD_BOOT_MULT] << 17;
        mmc_part_add(card, part_size, EXT_CSD_PART_CONFIG_ACC_BOOT0 + idx,
                     "boot%d", idx, true, MMC_BLK_DATA_AREA_BOOT);
    }
}
```

- **已確認**：此 kernel 的 `sdhci-msm` 驅動固定設定 `MMC_CAP2_BOOTPART_NOACC`，使 `mmc_boot_partition_access()` 永遠回傳 false，於是 `mmc.c` 不會建立 `boot0`/`boot1` 的 block device。
- 這完美解釋第一階段觀察：`/sys/class/block` 沒有 `mmcblk0boot0`/`mmcblk0boot1`，`device/block` 只有 `mmcblk0`；**不是 eMMC 沒有 boot partitions，而是 Linux host driver 主動拒絕存取**。
- 同一 `mmc.c` 對 `EXT_CSD rev > 7` 只印錯誤（本機 `unrecognised EXT_CSD revision 8`）但繼續執行；boot partition 是否 enabled 由 `ext_csd[EXT_CSD_BOOT_MULT]` 與 host cap 決定。
- **推論（高度可能）**：701KC 的 eMMC 很可能存在 boot0/boot1（Samsung eMMC 常有多個 boot partition），但目前 kernel 不暴露；**即使取得 root，現行 kernel 仍不會出現 `/dev/block/mmcblk0boot0/1`**。
- **後續可能路徑（尚未執行）**：
  1. 建立修改版 kernel（移除 `MMC_CAP2_BOOTPART_NOACC`）並打包 boot image → 開機後 Linux 會建立 boot0/boot1 block device；但需解鎖/可刷 boot（路線 A 之後），且需編譯 kernel、重做 boot image（含 QCDT/signature 處理）。
  2. 自訂 kernel module 直接透過 MMC ioctl/CMD6 存取 boot partition（需 root，符號導出/核心版本需驗證）。
  3. EDL/其他硬體方式（目前 EDL vendor commands 無 boot partition select；未確認）。
- 詳細 kernel 檔案：`stage4/kernel_analysis/`（defconfig、mmc.c、sdhci-msm.c 節錄）、`stage4/source_listings/kernel_701KC_102.0.2900.txt`。

### 3.3 Kyocera 專屬 kernel 檔案（原始碼中確認）

由 tar 清單確認存在：

- `kernel/kernel/include/linux/kc_ts.h`、`kc_led.h`、`kc_board.h`、`kcjlog.h`、`kcpdsm.h`
- `kernel/kernel/drivers/input/touchscreen/kc_ts.c`
- `kernel/kernel/drivers/gpio/kc_board.c`
- `kernel/kernel/drivers/platform/msm/kc_pmic_test.c`
- `kernel/kernel/drivers/sensors/kc_motion_sensor_driver.c`、`kc_sensor_power.c`
- `kernel/kernel/drivers/usb/gadget/f_kc_serial.c`
- `kernel/kernel/drivers/leds/leds-lv5216kc.c`
- `kernel/kernel/drivers/staging/android/kcjlog.c`
- `kernel/kernel/drivers/soc/qcom/kclog_smem.c`
- `kernel/kernel/security/misc/kcpdsm.c`
- `kernel/kernel/drivers/pps/kc.c` / `kc.h`

- 這些是 Kyocera 自訂驅動/LSM，與 bootloader 解鎖不直接相關，但可作為未來編譯 701KC 自訂 kernel（例如移除 `BOOTPART_NOACC`）的基礎。
- 注意：`emmc_dmy_read`、`emmc_err_monitor` 在 kernel 清單中未找到，應該是 Android userspace 的 Kyocera binary，未包含在此 opensource 包（或屬 proprietary）。

## 4. 對第四階段路線的影響

| 項目 | 結果 | 影響 |
|---|---|---|
| LK/aboot/SBL1 原始碼 | **未包含** | 無法用官方源碼重建/修改 bootloader；路線 A（只改 devinfo/boot）仍是首選；路線 B 仍需二進位移植或 CVE |
| 裝置 kernel 原始碼 | **已取得**（102.0.2900 與 105.0.3100，105 內部標 702KC） | 可在解鎖後編譯自訂 kernel；有助 boot0/boot1 曝光與 Magisk/自訂 recovery 開發 |
| 實際 defconfig 線索 | `msm8909-1gb-perf_defconfig`（Kyocera 專屬 config；高度可能） | 自訂 kernel 可由此外推；確認 `CONFIG_MODULES=y`、`CONFIG_MODULE_SIG` 未啟用（`msm8909-1gb-perf_defconfig` 無 MODULE_SIG 設定） |
| boot0/boot1 不可見原因 | **已確認**：`sdhci-msm.c` 固定 `MMC_CAP2_BOOTPART_NOACC`，`mmc.c` 因此不建立 boot0/1 block device | 更正第三階段「核心未暴露原因未知」；未來可透過改 kernel 或 kernel module 存取 boot0/1（仍在解鎖/root 之後） |
| build 分區大小 | HowToBuild 的 system/userdata/cache/persist 大小與本機 GPT 完全一致 | 確認 102.0.2900 源碼對應本機分區布局【已確認】 |
| 105 套件 | 內部名稱 702KC；`msm8909-1gb-perf_defconfig` 與 102 相同 | 可作為兄弟機參考，但以 102 為主 |

## 5. 下一步（A0 剩餘，不寫入）

1. 以 mock USB transport 測試 `stage4/tools/edl_strict.py` 的 A3/BA/AB 封包與回應檢查。
2. 離線製作 701KC Magisk-patched boot candidate；保留 kernel、ramdisk、QCDT、簽章區塊；先做格式驗證。
3. 可選：分析 `msm8909-1gb-perf_defconfig` 與 102 kernel 編譯可重現性（是否能在 WSL 編譯 arm kernel；僅編譯，不寫入裝置），為未來自訂 kernel（移除 `BOOTPART_NOACC`）鋪路。
4. 完成 A0 檢查點後，更新路線圖，並在 A1（logwork 寫入測試）前請求明確批准。

## 6. 分析產物

- `stage4/source_listings/opensource_701KC_102.0.2900.txt`
- `stage4/source_listings/kernel_701KC_102.0.2900.txt`
- `stage4/source_listings/opensource_701KC_105.0.3100.txt`
- `stage4/source_listings/kernel_701KC_105.0.3100.txt`
- `stage4/kernel_analysis/msm8909-1gb-perf_defconfig`
- `stage4/kernel_analysis/msm8909-1gb-perf_defconfig_105.txt`
- `stage4/kernel_analysis/msm8909-1gb_defconfig`
- `stage4/kernel_analysis/msm8909_defconfig`
- `stage4/kernel_analysis/mmc_core_mmc.c`
- `stage4/kernel_analysis/mmc_card_Kconfig.txt`
- `stage4/Kyopwna/`（E4610 研究 clone，未執行）
