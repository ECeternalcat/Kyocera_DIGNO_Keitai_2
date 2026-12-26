# 701KC 系統與權限調查報告（第一階段・唯讀）

- 調查對象：Kyocera DIGNO Keitai 2 **NP701KC**，ADB serial `920208309388`
- 採集時間：2026-12-24 23:34–23:41 TST／15:34–15:41 UTC
- 所有資料來自 `adb -s 920208309388 shell` 唯讀命令；未嘗試 Root、Unlock、改設定、改檔案權限、重啟或模式切換
- 原始輸出位於 `raw_adb/`；證據等級定義同 `701KC_hardware_report.md`

## 1. 摘要

| 項目 | 結論 | 證據等級 |
|---|---|---|
| Android 版本 | **5.1.1（API 22）**，`user` build、`release-keys` | 已確認 |
| 軟體建置 | `102.0.2900`（fingerprint `KYOCERA/701KC/701KC:5.1.1/102.0.2900/102.0.2900:user/release-keys`） | 已確認 |
| Kernel | Linux **3.10.49**，`#1 SMP PREEMPT Thu Jul 12 03:01:45 JST 2018`，編譯器 gcc 4.8，build host `AMATERAS` | 已確認 |
| 基帶 | `909EAAAANVZM-1.118258.1.118686.2`，RIL `Qualcomm RIL 1.0` | 已確認（字串） |
| Bootloader 版本 | `ro.bootloader=unknown`、`ro.bootmode=unknown`；未能取得版本號 | 已確認（屬性值）；實際版本未確認 |
| ADB shell UID／SELinux | `uid=2000(shell)`、`u:r:shell:s0`、**Enforcing** | 已確認 |
| Root | 標準路徑未找到 `su`；未嘗試取得 Root | 已確認（可見路徑）；整體無 Root 高度可能 |
| 儲存加密 | `ro.crypto.state=unencrypted`；`/data` 以 ext4 rw 掛載 | 已確認 |
| DM-Verity | `/system` 直接以 ext4 ro 掛載在 by-name/system，`/proc/mounts` 無 dm-verity 裝置；無 verity 相關 prop | 已確認（mount/prop）；未啟用為高度可能 |
| 區塊裝置讀取 | `/dev`、`/dev/block`、`/dev/block/bootdevice/by-name/*` 全部被 SELinux 拒絕 | 已確認 |

## 2. Android Build 與系統屬性

### 2.1 Build 基本資料

| 屬性 | 值 |
|---|---|
| `ro.build.id` / `display.id` / `incremental` | `102.0.2900` |
| `ro.build.version.release` | `5.1.1` |
| `ro.build.version.sdk` | `22` |
| `ro.build.version.codename` | `REL` |
| `ro.build.version.security_patch` | 空字串 |
| `ro.build.type` | `user` |
| `ro.build.tags` | `release-keys` |
| `ro.build.flavor` | `msm8909-user` |
| `ro.build.date` | `Thu Jul 12 02:55:31 JST 2018` |
| `ro.build.date.utc` | `1531331731` |
| `ro.build.user` / `ro.build.host` | `build` / `AMATERAS` |
| `ro.build.description` | `701KC-user 5.1.1 102.0.2900 102.0.2900 release-keys` |
| `ro.build.fingerprint` | `KYOCERA/701KC/701KC:5.1.1/102.0.2900/102.0.2900:user/release-keys` |
| `ro.product.model` | `NP701KC` |
| `ro.product.brand` / `manufacturer` | `KYOCERA` / `KYOCERA` |
| `ro.product.name` / `device` / `board` | `701KC` / `701KC` / `701KC` |
| `ro.board.platform` | `msm8909` |
| `ro.product.locale.language` / `region` | `ja` / `JP` |
| `persist.sys.language` / `persist.sys.country` | `en` / `US` |
| `persist.sys.timezone` | `Asia/Taipei` |
| `ro.build.characteristics` | `default` |
| `ro.device.product.category` | `3`（feature phone 類別，Kyocera 自訂） |
| `ro.home.operator.carrierid` | `SOFTBANK` |
| `ro.cdma.home.operator.alpha` | `SoftBank` |
| `ril.radio.kc_area_info` | `OVERSEA` |

【已確認】以上均來自 `raw_adb/01_getprop_all.txt`、`02_build_prop.txt`、`47_prop_boot.txt`。

> 備註：`ro.build.version.security_patch` 為空，表示此 Android 5.1.1 建置未提供標準 Android 安全修補等級欄位【已確認】。屬性中的 `persist.sys.language=en`、`persist.sys.country=US`、`timezone=Asia/Taipei` 與產品預設 `ja-JP` 不同，可能是使用者／系統設定，非韌體預設值【高度可能】。

### 2.2 Kyocera／電信自訂屬性（節錄）

- `ro.home.operator.carrierid=SOFTBANK`、`ro.cdma.home.operator.alpha=SoftBank`、`ro.device.product.category=3`、`ro.lockscreen.disable.default=true`：Kyocera/SoftBank 定製屬性【已確認（屬性存在）】。
- `ro.location.network_number=eJwVwcENwCAMA8A3w0QiNYmVLxiWQt296p03778kot31zD0IWQJlWR3mDpqyRLFOSO8HDwILHA`（base64 狀字串）：用途未確認【未確認】。
- `ril.*`、`persist.radio.*`、`telephony.lteOnCdmaDevice=0`：Qualcomm RIL / SoftBank LTE 設定【已確認】。
- 未在 `/system/build.prop` 發現 `ro.oem_unlock_supported`、`ro.boot.verifiedbootstate`、`ro.boot.flash.locked`、`sys.oem_unlock_allowed` 等 OEM unlock 或 verified boot 屬性；`getprop` 查詢均為空【已確認】。

## 3. Kernel 與開機參數

| 項目 | 值 | 證據等級 |
|---|---|---|
| `/proc/version` | `Linux version 3.10.49 (build@AMATERAS) (gcc version 4.8 (GCC) ) #1 SMP PREEMPT Thu Jul 12 03:01:45 JST 2018` | 已確認 |
| `ro.boot.hardware` | `qcom` | 已確認 |
| `ro.boot.bootdevice` | `7824900.sdhci` | 已確認 |
| `ro.boot.console` | `ttyHSL0` | 已確認 |
| `ro.boot.emmc` | `true` | 已確認 |
| `ro.boot.authorized_kernel` | `true` | 已確認（值）；語意未確認 |
| `ro.boot.baseband` | `msm` | 已確認 |
| `ro.boot.serialno` | `920208309388` | 已確認 |
| `ro.baseband` | `msm` | 已確認 |
| 核心命令列（cmdline） | `sched_enable_hmp=1 console=ttyHSL0,115200,n8 no_console_suspend=1 androidboot.console=ttyHSL0 androidboot.hardware=qcom user_debug=31 msm_rtb.filter=0x3F ehci-hcd.park=3 androidboot.bootdevice=7824900.sdhci lpm_levels.sleep_disabled=1 earlyprintk androidboot.emmc=true androidboot.serialno=920208309388 androidboot.authorized_kernel=true androidboot.baseband=msm mdss_mdp3.panel=1:dsi:0:qcom,mdss_dsi_kc_jdi_fwvga_video:1:none led_stat=1 lowtempmode=0 maxcpus=4` | 已確認（來源：`dmesg`） |

> 注意：`adb shell cat /proc/cmdline` 被 SELinux 拒絕（`Permission denied`）【已確認】；但 `dmesg` 可由 shell 讀取，且其第一段包含完整 `Kernel command line:`【已確認】。cmdline 未出現 `androidboot.veritymode`、`androidboot.vbmeta.*`、`androidboot.flash.locked` 等參數【已確認（未出現）】。

## 4. 基帶與 Bootloader

| 項目 | 值 | 證據等級 | 依據 |
|---|---|---|---|
| Baseband version | `909EAAAANVZM-1.118258.1.118686.2` | 已確認（本機屬性） | `getprop gsm.version.baseband` |
| RIL implementation | `Qualcomm RIL 1.0` | 已確認 | `gsm.version.ril-impl` |
| `ro.baseband` / `ro.boot.baseband` | `msm` / `msm` | 已確認 | `getprop` |
| Bootloader 版本 | `ro.bootloader=unknown`、`ro.bootmode=unknown` | 已確認（值為 unknown）；版本號未確認 | `getprop` |
| Bootloader 鎖定狀態 | 無標準 prop 可讀；使用者已知「沒有 901KC 所述的 OEM unlocking 選項」 | 未確認（本機無直接狀態介面）；使用者陳述列為已知條件 | `getprop` 查詢為空；未進入 fastboot 驗證（禁止重啟） |
| Secure Boot / 簽章 | `ro.boot.authorized_kernel=true`；無其他可讀狀態 | 已確認（prop）；實際 Secure Boot 是否開啟未確認 | `getprop`、`dmesg` |
| FOTA／更新機制 | 系統含 `jp.kyocera.sysupdater`、分區 `fota`/`fotabk`/`fotamng`、`/system/recovery-from-boot.p` | 已確認（存在）；實際更新流程未執行 | `pm list packages`、分區表、`44_recovery_files.txt` |

> 注意：本機未進入 fastboot，也未讀取 bootloader 分割區，故 bootloader 的實際版本、鎖定狀態與簽章政策均未能驗證。不同型號（902KC/901KC/KYF31）的結果不可互相推定，見 `701KC_sources.md`。

## 5. ADB Shell 身分、SELinux 與實際權限

### 5.1 身分

```text
uid=2000(shell) gid=2000(shell) groups=1004(input),1007(log),1011(adb),1015(sdcard_rw),1028(sdcard_r),3001(net_bt_admin),3002(net_bt),3003(inet),3006(net_bw_stats) context=u:r:shell:s0
```

- UID/GID：`2000(shell)`【已確認】
- 附加群組包含 `log(1007)`、`adb(1011)`、`sdcard_rw(1015)`、`inet(3003)` 等【已確認】
- SELinux context：`u:r:shell:s0`【已確認】
- SELinux 模式：`Enforcing`；`/sys/fs/selinux/enforce = 1`【已確認】
- `getsebool -a` 失敗：`Unable to get boolean names: Success`【已確認】
- SELinux 政策規模（`dmesg`）：858 types、10496 rules、86 classes、0 bools、1 sens、1024 cats【已確認】

### 5.2 安全屬性

| 屬性 | 值 | 意義／限制 | 證據等級 |
|---|---|---|---|
| `ro.secure` | `1` | adbd 不以 root 執行 | 已確認 |
| `ro.debuggable` | `0` | user build，無 debuggable 系統 | 已確認 |
| `ro.adb.secure` | `1` | ADB 需要主機授權金鑰 | 已確認 |
| `ro.allow.mock.location` | `0` | 非 mock 建置 | 已確認 |
| `service.adb.root` | 空 | 未設定 | 已確認 |
| `ro.crypto.state` | `unencrypted` | `/data` 未加密 | 已確認 |
| `ro.build.type` | `user` | 非 eng/userdebug | 已確認 |

> 未執行 `adb root`：在 user build 上此命令會重啟 adbd／改變裝置連線狀態，屬於可能改變狀態的操作，依第一階段限制不執行【不可行／受限（未測試）】。依 `ro.secure=1`、`ro.debuggable=0` 推斷 `adb root` 不可用【高度可能】。

### 5.3 實際可讀取範圍與 SELinux 拒絕

| 路徑／操作 | 結果 | 證據等級 | 依據 |
|---|---|---|---|
| `ls -la /dev` | `opendir failed, Permission denied`；`dmesg` 顯示 `avc: denied { read } ... scontext=u:r:shell:s0 tcontext=u:object_r:device:s0 tclass=dir` | 已確認 | `25_dev_listing.txt`、`34_dmesg.txt` |
| `ls -la /dev/block` | `/dev/block/: Permission denied`；`avc: denied { getattr/search } ... tcontext=u:object_r:block_device:s0 tclass=dir` | 已確認 | `26_dev_block_listing.txt`、`34_dmesg.txt` |
| `/dev/block/platform/...`、`by-name`、`by-num` | `Permission denied` | 已確認 | `27/28_dev_block_platform.txt`、`28_by_name.txt` |
| 直接 `ls` `/dev/block/mmcblk0*`、`by-name/system` | `Permission denied` | 已確認 | `29_direct_nodes.txt` |
| `dd if=/dev/block/mmcblk0 of=/dev/null bs=512 count=1` | `Permission denied`，rc=1 | 已確認 | `30_block_read_test.txt` |
| 對 `mmcblk0p1`、`p15`、`p18`、`mmcblk0rpmb`、`by-name/system` 的 `dd` 唯讀測試 | 全部 `Permission denied`，rc=1 | 已確認 | `30_block_read_test.txt` |
| `/proc/cmdline` | `cat: Permission denied` | 已確認 | `08_proc_cmdline.txt` |
| `/dev` `/data` `/cache` `/sbin` `/system/rfs` | `ls` 或 `lstat` Permission denied | 已確認 | `43_selinux_contexts.txt`、`44_recovery_files.txt`、`41_ls_system.txt` |
| `/system/bin` 內多數系統執行檔 | `ls -la` 對多個檔案 lstat `Permission denied`（仍可由 readdir 看到檔名） | 已確認 | `41_ls_system.txt` |
| `/system/bin/su`、`/system/xbin/su`、`/system/sbin/su`、`/su/bin/su` | `No such file or directory` | 已確認 | `42_su_search.txt` |
| `/sbin/su` | `Permission denied`（無法確認存在與否） | 已確認（無法存取） | `42_su_search.txt` |
| `dmesg` | 可讀，輸出 115 KB 核心日誌 | 已確認 | `34_dmesg.txt` |
| `logcat -d -t 200`（main） | 可讀 | 已確認 | `36_logcat_main_200.txt` |
| `logcat -d -b boot` | `Unable to open log device 'boot'` | 已確認 | `35_logcat_boot.txt` |
| `/sys/kernel/debug/mmc0/...`、`ext_csd` | 存在但 `0400 root:root`；`dd` 讀取 `Permission denied` | 已確認 | `54/56/57_debugfs*` |

【已確認】結論：目前 ADB shell 雖可讀取 `/proc`、`/sys` 多數中繼資料與 `dmesg`，但**無法列出或讀取任何區塊裝置**。這不是單純檔案權限（`/dev` 目錄 mode 755），而是 SELinux `shell` domain 對 `device`/`block_device` 類型的明確拒絕（`permissive=0`）。

### 5.4 Shell 可用工具

- `/system/bin` 內含 `dd`、`md5`、`grep`、`dmesg`、`logcat`、`getprop`、`getenforce`、`run-as`、`pm`、`dumpsys` 等；`dd`、`md5`、`dmesg`、`nandread` 為指向 `toolbox` 的 symlink【已確認，`48_installed_emmc_tools.txt`】。
- 無 `uname`、`head`、`printf`、`which`、`seq`（部分腳本因此出現 `not found`；`seq` 在迴圈測試中輸出帶 CR 導致路徑錯誤，已改用明確清單重採）【已確認】。
- `sm` 不存在（`/system/bin/sh: sm: not found`）【已確認，`38_storage_volumes.txt`】。
- `/system/bin/emmc_dmy_read`、`/system/bin/emmc_err_monitor` 檔名出現在 readdir 輸出中，但 `ls -la` 對其 lstat `Permission denied`；**未執行**，功能未知【已確認（檔名存在／不可存取）；功能未確認】。
- `nandread` 雖存在，但依現行 SELinux 無法存取區塊裝置；未執行【已確認（存在）；未測試】。

## 6. 掛載、儲存與加密狀態

### 6.1 `/proc/mounts` 關鍵掛載

| 裝置 | 掛載點 | 類型／選項 | 證據等級 |
|---|---|---|---|
| `/dev/block/bootdevice/by-name/system` | `/system` | ext4，`ro,seclabel,relatime,data=ordered` | 已確認 |
| `/dev/block/bootdevice/by-name/userdata` | `/data` | ext4，`rw,seclabel,nosuid,nodev,relatime,discard,noauto_da_alloc,data=ordered` | 已確認 |
| `/dev/block/bootdevice/by-name/sysprop` | `/pstore` | ext4，`rw,...data=journal` | 已確認 |
| `/dev/block/bootdevice/by-name/cache` | `/cache` | ext4，`rw,...discard` | 已確認 |
| `/dev/block/bootdevice/by-name/persist` | `/persist` | ext4，`rw,...discard` | 已確認 |
| `/dev/block/bootdevice/by-name/modem` | `/firmware` | vfat，`ro,...` | 已確認 |
| `/dev/block/vold/179:65`（mmcblk1p1） | `/mnt/media_rw/sdcard1`、`/mnt/secure/asec` | vfat，`rw`（外部 SD） | 已確認 |
| `/dev/fuse` | `/storage/sdcard1`、`/mnt/shell/emulated` 等 | fuse，`rw` | 已確認 |
| `/dev/block/dm-0`、`dm-1` | `/mnt/asec/bin.mt.plus-1`、`/mnt/asec/com.wys.appmarket-2` | ext4，`ro`（ASEc 掛載） | 已確認 |

### 6.2 容量與使用量（`df`）

| 掛載點 | 大小 | 已用 | 可用 | 證據等級 |
|---|---|---|---|---|
| `/system` | 1.5 G | 760.9 M | 728.9 M | 已確認 |
| `/data` | 4.0 G | 1.1 G | 2.9 G | 已確認 |
| `/cache` | 969.1 M | 3.8 M | 965.3 M | 已確認 |
| `/pstore` | 3.9 M | 1.2 M | 2.6 M | 已確認 |
| `/persist` | 11.7 M | 188.0 K | 11.6 M | 已確認 |
| `/firmware` | 64.0 M | 48.1 M | 15.9 M | 已確認 |
| `/storage/sdcard1` | 14.9 G | 204.3 M | 14.7 G | 已確認 |

- `/data` 容量 4.0 G 與 `userdata` 分區 4,227 MiB 相符；`/system` 1.5 G 與 1,538 MiB 相符；`/cache` 969 M 與 1,000.5 MiB 相符【已確認（數值一致）】。
- 無 `/vendor` 分區掛載，`/vendor/build.prop` 不存在【已確認】。
- `ro.crypto.state=unencrypted`，且 `dumpsys mount` 顯示 vold 的 `cryptfs getpw` 回傳 `-1`、`clearpw` 回傳 `0`；`/data` 未做全碟加密【已確認（屬性與 vold 紀錄）】。

### 6.3 DM-Verity／Verified Boot

- `/proc/mounts` 顯示 `/system` 直接由 `by-name/system` 以 ext4 掛載，未經過 `dm-verity` 虛擬裝置【已確認】。
- `getprop` 無 `ro.boot.verifiedbootstate`、`ro.boot.veritymode`、`ro.boot.vbmeta.*`；kernel cmdline 無 verity/AVB 參數【已確認（未出現）】。
- 因此 **高度可能** 未啟用 DM-Verity/AVB；但因無法讀取 GPT/分區屬性與 boot image，不能百分之百排除其他完整性檢查機制【未確認（完整機制）】。

## 7. 系統韌體與 OTA 相關檔案

| 項目 | 值 | 證據等級 |
|---|---|---|
| `/system/recovery-from-boot.p` | 存在，大小 166,083 bytes，時間 2018-07-12 02:21 | 已確認 |
| `/system/etc/install-recovery.sh` | 不存在（No such file or directory） | 已確認 |
| `/cache/recovery` | `Permission denied`；未能讀取 last_log | 已確認（不可存取） |
| `/misc` | No such file or directory（未掛載） | 已確認 |
| 升級套件 | `jp.kyocera.sysupdater` 已安裝 | 已確認 |
| 韌體相關分區 | `fota`、`fotabk`、`fotamng`、`recovery`、`boot` 等，詳見 `701KC_partition_map.md` | 已確認（分區存在） |

## 8. 套件與其他觀察

- `pm list packages` 共 139 行；除 Kyocera/Android 系統套件外，存在第三方套件 `bin.mt.plus`（MT Manager）與 `com.wys.appmarket`【已確認，`37_packages.txt`】。此觀察不影響權限結論；本次未啟動或修改任何 App。
- `dumpsys mount` 另顯示目前掛載兩個 ASEc 套件：`bin.mt.plus-1` 與 `com.wys.appmarket-2`【已確認】。
- USB 組態：`/sys/class/android_usb/android0/state = CONFIGURED`、`functions = mtp,ffs`、`enable = 1`、`sys.usb.config = mtp,adb`、`sys.usb.state = mtp,adb`【已確認，`46_usb_config.txt`】。未嘗試切換 USB 模式（例如 diag），該操作會改變裝置狀態。

## 9. 系統與權限結論

1. **已確認**：本機是 Android 5.1.1（API 22）user/release-keys 建置，Linux 3.10.49，建置編號 `102.0.2900`，基帶 `909EAAAANVZM-1.118258.1.118686.2`，bootloader 屬性為 `unknown`。
2. **已確認**：ADB shell 為 UID 2000、SELinux Enforcing、無 root；SELinux 明確阻擋 `/dev` 與 `/dev/block` 的列舉與讀取，故 ADB shell 無法直接備份任何分區。
3. **已確認**：`/data` 未加密，`/system` 以唯讀 ext4 掛載且未見 dm-verity 裝置；`recovery-from-boot.p` 存在，推測系統保留原廠 recovery 修復機制【高度可能】。
4. **不可行／受限**：以目前 ADB shell 權限，無法讀取 `/dev/block/mmcblk0`、分區、RPMB 或 boot0/boot1；需要更高權限或特殊模式，詳見 `701KC_backup_feasibility.md`。
