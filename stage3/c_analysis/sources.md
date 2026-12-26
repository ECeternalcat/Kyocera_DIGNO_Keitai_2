# 來源證據表（Agent C）

- 調查日期：2026-12-25（TST）
- 對應主報告：`../../701KC_stage3_history_c.md` 第 5 節；結構化版本：`sources.json`
- 證據種類：官方／自述／截圖／程式碼／論壇／商業頁／摘要／本地
- 判定用語：已確認／高度可能／未確認／不可行（受限）；「不可套用」指對 701KC／901KC 無效或危險

| ID | 原始 URL | 標題／作者／日期 | 適用型號 | 證據種類 | 實際操作證據 | 可重現性 | 風險／限制 | 判定 |
|---|---|---|---|---|---|---|---|---|
| C01 | https://j4ln.com/blog/unlocking-and-rooting-the-kyocera-digno-keitai-3-902kc/ ；本機副本 `Docs/Unlocking and Rooting the Kyocera DIGNO Keitai 3 (902KC).md` | Unlocking and Rooting the Kyocera DIGNO Keitai 3 (902KC)／j4ln／2026-06-05 | 902KC（文列 902KC/903KC/904KC；實測 902KC） | 自述＋截圖＋程式碼 | 有：SD `FASTBOOT`（`DEVKEYDL`）→ `fastboot oem unlock-go` → erase/format userdata/cache → `fastboot boot recovery.img` → dump boot.img → Magisk patch → `fastboot flash boot` | 高（902KC） | 解鎖清資料；刷錯 boot/recovery 變磚；SBL OEM SAHARA 段落為推測；非 701KC/901KC | 902KC 已確認；701KC/901KC 不可套用 |
| C02 | https://github.com/j4ln/Action-TWRP-Builder-Kyocera_902KC ；https://github.com/j4ln/android_device_kyocera_902KC | TWRP build repo／j4ln／未標日期 | 902KC | 程式碼＋CI | 有建置與 Releases；C01 使用 | 可稽核（902KC） | 僅 902KC | 902KC 已確認；其他未確認 |
| C03 | https://note.com/kailua26_dev/n/n23253785bb33 | DIGNO BX2のbootloader unlock／kailua／2026-11-29（搜尋顯示） | **DIGNO BX2（A101KC）** | 自述＋截圖＋下載連結 | 有（BX2）：OEM unlocking 啟用後 `fastboot flashing unlock` 仍 `FAILED (remote: 'Flashing Unlock is not allowed')`；SD `FASTBOOT`（`KY21L-ST100/FASTBOOT`）→ `fastboot flash chkcode chkcode_unlock.img` → `fastboot flashing unlock` → 刷回 `chkcode.img` | 僅 BX2 | 寫 chkcode、清資料、變磚；**非 901KC/701KC** | BX2 已確認；901KC/701KC 不可套用 |
| C04 | https://github.com/coara-chocomaru/kyocera-edl ；本機 `stage2/kyocera-edl-main/` | kyocera-edl／coara-chocomaru／commits 2026-10-21～2026-12-20；2026-12-20 封存 | 未列機型；本地 701KC 唯讀成功 | 程式碼＋本地日誌 | 本地 701KC `info`／`dump --full` 成功；公開無 701KC 報告 | 工具可重現；701KC 需 SD 觸發／EDL 驅動 | 含 flash/erase/--clear-wp；無 boot0/boot1/RPMB；無機型表 | 工具存在已確認；701KC 唯讀本地已確認；其他未確認 |
| C05 | https://github.com/coara-chocomaru/kc_diag_shell ；`mode.md` | kc_diag_shell／coara-chocomaru／2026-12-20 封存 | 未列機型；Snapdragon 限定 | 程式碼／README | 無 701KC 等報告；會寫 Factory flag 0x04、需重啟 | 未確認 | 非唯讀；改 flag／改 SELinux／重啟；可能影響 OTA／認證 | 未確認；不建議直接嘗試 |
| C06 | https://github.com/5E7EN/Kyocera-Diag-Interface | Kyocera-Diag-Interface／5E7EN／未取得日期 | E4610、E4810、C7642（Android 5.1.1） | 程式碼＋README | 有（測過 E4610/E4810/C7642；C7642 用 `##DIAG#`＋MSL） | 可重現（需 diag 驅動） | 鎖定 bootloader 下寫 /system 會變磚；未測 701KC 等 | E4610/E4810 已確認；701KC/702KC/703KC/KYF31 未確認 |
| C07 | https://jtechforums.org/t/kyocera-e4810-bootloader-unlock-and-root-guide/6167 | Kyocera E4810: bootloader unlock and root guide／JTech Forums／未取得日期 | E4810/E4810NC | 論壇教學＋回報（摘要） | 有（E4810）：signed `magic-aboot.mbn` → `fastboot oem unlock` → erase chkcode → Magisk patch boot_a/boot_b | E4810 可重現 | 清資料、bootloop／brick；非 701KC/901KC；抓取 403 | E4810 已確認；701KC/901KC 不可套用 |
| C08 | https://jtechforums.org/t/can-you-unlock-and-root-kyocera-e4810/4227?page=9 ；`?page=11` | Can you unlock and root Kyocera E4810?／JTech Forums／未取得日期 | E4810/E4610；頁 11 提及 KYF31 | 論壇（摘要） | 頁 9 討論 DEVKEYDL/NOTPUSH/CHKCODE、kcpermissive/flag 4；頁 11 僅稱想 root KYF31、日版缺 CD-ROM/System Update mode；無方法 | 未確認 | 抓取 403；不可推定 701KC/KYF31 | 未確認 |
| C09 | https://www.reddit.com/r/dumbphones/comments/1dc3h0s | Rooting Kyocera 701KC or Sharp 601SH?／Reddit r/dumbphones／未取得日期 | 701KC、Sharp 601SH | 論壇（摘要） | 無成功；有人稱 bootloader 可解鎖但無步驟，後澄清可能指 601SH；另一人稱 `adb reboot bootloader` 只重開機 | 未確認 | 佚名；抓取 403 | 未確認 |
| C10 | https://www.reddit.com/r/dumbphones/comments/13n2m3i | Japanese phone workarounds (or, the irony of using more tech for less)／Reddit／未取得日期 | 多款日本功能型 Android（含 701KC） | 論壇（摘要） | 無成功；摘要稱 701KC OEM unlocking 灰顯、可進 recovery 非 bootloader | 未確認 | 抓取 403 | 未確認 |
| C11 | https://www.reddit.com/r/flipphones/comments/1waonsd ；https://www.reddit.com/r/dumbphones/comments/1waolzs | Kyocera 901KC or 701KC and why?／Reddit／未取得日期 | 901KC vs 701KC | 論壇（摘要） | 僅美國頻段相容性；無 root／解鎖 | 未確認 | 與 root 無關 | 未確認（型號比較） |
| C12 | https://www.reddit.com/r/dumbphones/comments/184f2jm | Keitai Digno A203KC: Bootloader unlocked! Let's unleash the power of this phone :)／Reddit／未取得日期 | A203KC | 論壇（摘要） | 有（A203KC）：`*` 鍵開機 → bootloader → `fastboot oem unlock`；Magisk root（部分版本 vbmeta/boot） | A203KC 可重現（風險高） | MediaTek 平台；與 701KC/901KC 無關 | A203KC 已確認；701KC/901KC 不可套用 |
| C13 | https://www.reddit.com/r/dumbphones/comments/1ltbmhx ；https://www.reddit.com/r/dumbphones/comments/1lt9u6x | Rooting/GPS tools on A202KC/902KC/A203KC/903KC；The A202KC/902KC/A203KC/903KC Master Guide (Update)／Reddit／未取得日期 | A202KC、902KC、A203KC、903KC | 論壇整理（摘要） | 提及 MTK root／GPS tools；902KC 當時無 root；未含 701KC | 未確認／部分 | 僅摘要；不可推定 | 未確認 |
| C14 | https://lagomor.ph/indieweb/20231205/1530-note/ | Unlocking the Bootloader on the Kyocera 902KC／Lagomorph／2023-12-05 | 902KC | 部落格／研究 | 稱 902KC 當時無法解鎖/root；開發者設定可開 OEM unlocking，但 bootloader 完全無法進入；Kyocera 官方稱基本手機不提供 bootloader | 未確認（已被 C01 推翻） | 歷史參考；OEM 開關存在≠可解鎖 | 歷史參考（902KC 舊狀態） |
| C15 | https://lagomor.ph/2023/10/digital-minimalism-kyocera-902kc/ | Digital Minimalism: Kyocera 902KC／Lagomorph／2023-10（後段提及 2026 更新） | 902KC、A202KC/A203KC | 部落格 | 稱 A202KC/A203KC 可用 MTKClient root、902KC 不能 | 未確認 | 非 701KC | 未確認（背景） |
| C16 | https://github.com/saga0324/android_kernel_kyocera_afp | android_kernel_kyocera_afp／saga0324／未標日期 | 701KC、702KC、703KC、902KC、903KC、904KC、KYF31/KYF34/KYF37/KYF39、501KC/502KC 等 | 程式碼／README | 無 root／解鎖；列表列 701KC Android 5.1.1、Linux 3.10.49、SW 103.0.3010、CAF branch、`701KC_defconfig`；902KC 8.1/3.18.71/`90234KC_defconfig` | 原始碼可下載編譯 | 僅 kernel source；非解鎖/Root 證據 | README 已確認；非方法 |
| C17 | https://myu10.hatenadiary.jp/entry/20190202/1549117771 | ガラホ携帯「DIGNO ケータイ2(701KC)」に SbmApnGetter をインストールする／MYU／2019-02-02 | 701KC | 部落格操作紀錄 | 有：開發者選項→USB 除錯→`adb install SbmApnGetter.apk` 成功 | 可重現（需 APK/USB） | 非 root；無 OEM unlocking 說明 | 已確認（ADB 安裝）；非 root |
| C18 | https://lavender.5ch.io/test/read.cgi/keitai/1456195670 等 | 5ch 行動電話板多串／佚名／未取得日期 | 501KC、701KC、KYF31 等 | 論壇（摘要） | 無 root 成功；僅願望、ADB 應用／野良アプリ討論 | 未確認 | 摘要；無技術步驟 | 未確認 |
| C19 | https://www.software-injinia.com/2025/02/digno-kyocera-901kc-isp-pin-out-reset.html | Digno kyocera 901kc ISP Pin out／Software Injinia／2025-02 | 901KC | 部落格（硬體 ISP） | 標題與 ISP pinout；內文未取得具體步驟／成功截圖 | 未確認 | 需拆機焊接；非軟體 root/unlock | 未確認 |
| C20 | https://www.youtube.com/watch?v=nBHmAKfH0so | DIGNO KYOCERA 901KC ISP PINOUT／YouTube／未取得日期 | 901KC | 影片（標題） | 未取得內容 | 未確認 | 硬體維修導向 | 未確認 |
| C21 | https://chimeratool.com.cn/ja/models/kyocera | ChimeraTool 対応モデル／ChimeraTool／未取得日期 | 多款 Kyocera（含 901KC） | 商業工具支援表 | 901KC 僅 `Get Info`；無 Bootloader Unlock／Factory Reset／FRP／Update Firmware | 不適用 | 商業工具；非成功證據；未見 701KC | 901KC 無解鎖支援（側面證據） |
| C22 | https://unlocklocks.com/blog/unlock-kyocera-digno-bx-901kc/ ；https://unlocklocks.com/blog/unlock-kyocera-digno-keitai-2-701kc-702kc/ | SIM unlock 商業頁／UnlockLocks／未取得日期 | 901KC、701KC/702KC | 商業頁 | 只做 SIM／網路解鎖 | 不適用 | 與 bootloader/OEM unlocking 無關 | 排除（SIM 解鎖） |
| C23 | https://source.android.com/docs/core/architecture/bootloader/locking_unlocking | Lock and unlock the bootloader／Android AOSP／未取得日期 | 通用 Android | 官方 | OEM unlocking 開關只是前提；解鎖需裝置 bootloader 支援 | 通用背景 | 不保證任何 Kyocera 型號 | 官方背景已確認 |
| C24 | https://github.com/shomykohai/kyocera-ky-42c-unlock | kyocera-ky-42c-unlock／shomykohai／未標日期（README 測試 112.0.0153） | KY-42C（DIGNO ケータイ4） | 程式碼／exploit | 有（KY-42C）：Preloader `CMD_SEND_IMAGE`/`CMD_BOOT_IMAGE` → EL3 code exec → unlock/patch/dump/write | KY-42C 可重現 | MediaTek MT6761；與 701KC 無關；高風險 | KY-42C 已確認；701KC 不可套用 |
| C25 | https://twrp.me/Devices/Kyocera/ | TWRP Kyocera 裝置清單／TWRP／未取得日期 | Kyocera 裝置 | 官方清單 | 無 701KC/901KC/902KC 官方 TWRP | 不適用 | 無 701KC TWRP；j4ln 為非官方 | 已確認（無 701KC 官方 TWRP） |
| C26 | https://jtechforums.org/t/how-to-modify-the-rom-of-kyocera-phones/259 ；https://forums.jtechforums.org/t/kyocera-phones-master-thread/128 | JTech Kyocera 社群串／JTech Forums／未取得日期 | 多款 Kyocera（主要美版 E 系列） | 論壇（摘要） | 未取得 701KC/901KC 具體成功步驟 | 未確認 | 摘要；不可推定 | 未確認 |
| C27 | https://www.softbank.jp/mobile/info/personal/software/20201202-01/ ；https://www.kyocera.co.jp/prdct/telecom/office/phone/lineup/digno-bx/android10.html | DIGNO BX Android 10 更新公告／SoftBank・Kyocera／2020-12-02 | 901KC | 官方 | 無 root；證實 901KC、Android 9→10；建置 `3.001RI` 為搜尋摘要 | 不適用 | 非 root／解鎖證據 | 已確認（機型／版本） |
| C28 | https://s-max.jp/archives/1782840.html | ソフトバンク、法人向けスマホ「DIGNO BX」を発表！／S-MAX／未取得日期（2019-11） | 901KC | 媒體 | 2019-11-15 發售、Snapdragon 429、Android Enterprise Recommended | 不適用 | 型號背景 | 已確認（型號背景） |
| C29 | https://files.project2by2.jp/misc/KY21L-ST100/ （見 C03）；Telegram/Play 相容性資料 | KY21L-ST100 檔案目錄／未知作者／未取得日期 | 與 BX2（A101KC）/DIGNO SX2 關聯（第三方） | 檔案下載／第三方資料 | `FASTBOOT`、`chkcode_unlock.img`、`chkcode.img` | 未確認 | 不可用於 901KC/701KC；勿以代號混淆 | 未確認（BX2 專屬） |
| C30 | 本地：`701KC_stage2_backup_report.md`、`stage2/logs/tool_info_try1.txt`、`stage2/logs/full_dump.log`、`stage3/main_analysis/` | 701KC 第二階段 EDL 報告／本機／2026-12-25 | 701KC | 本地操作日誌＋映像 | 有：`NOTPUSH` → `0482:0a7f`、Sahara HELLO mode 2、SecureBoot OFF、41 分區、full dump 7,818,182,656 bytes；`main_analysis` 有 aboot/sbl1/boot_cert/recovery_cert/sigblock | 本地可重現（唯讀） | 唯讀；boot0/boot1/RPMB 不支援；bootwork 每次變；含本機敏感資料 | 已確認（本地 EDL 唯讀）；解鎖/Root 未確認 |
| C31 | https://kyoex.com/... ；https://www.y2kphones.com/... ；https://item.rakuten.co.jp/... 等 | 商品／SIM 解鎖狀態頁／多家賣家／未取得日期 | 701KC、702KC、901KC | 商品頁 | 僅 SIM解鎖済み／SIMロック解除；無 bootloader/root | 不適用 | 與 bootloader 解鎖無關 | 排除 |
| C32 | 4pda Kyocera 串、cryptoworld「root Kyocera」等 | 通用 root 討論／未知作者／未取得日期 | 多款 Kyocera（未標） | 論壇／低品質頁 | 無 701KC/901KC 專屬成功證據 | 未確認 | 來源品質低；不採用 | 排除／未確認 |
| C33 | C01 文章末段 | `highly likely Kyocera ships this functionality across their other Qualcomm devices`／j4ln／2026-06-05 | 推測 Kyocera 其他 Qualcomm 裝置 | 自述推測 | 無 701KC 實測；作者稱另文說明 SBL 反編譯與 OEM SAHARA debug 協定 | 未確認 | 推測語句；不可當 701KC 證據 | 未確認（推測） |
| C34 | https://www.reddit.com/r/flipphones/comments/1lrodew | Original developer for some special things here…／Reddit／2025-07（C01 轉述） | 902KC | 論壇（C01 轉述） | 無公開步驟；C01 稱 allegedly sharing their success | 未確認 | 傳聞；已被 C01 取代 | 未確認（傳聞） |

## 關鍵來源摘錄／備註

### C01（902KC，j4ln，2026-06-05）

- 文章開頭：902KC/903KC/904KC 長期被認為不可解鎖/root；作者 2023 年底購入 902KC，2026 年 3–5 月成功。
- 前置：microSD（FAT32）建立 `FASTBOOT` 檔，內容 `DEVKEYDL`；裝置設定 `Settings > More settings > Developer options > OEM unlocking` 啟用。
- 解鎖命令：
  ```
  fastboot oem unlock-go
  fastboot erase userdata
  fastboot erase cache
  fastboot format userdata
  fastboot format cache
  ```
- 進 fastboot 後 `DEVICE STATE` 顯示 `unlocked`。
- Root：`fastboot boot recovery.img`（j4ln 建置的 902KC TWRP）→ `adb shell dd if=/dev/block/bootdevice/by-name/boot of=/sdcard/boot.img` → `adb pull` → Magisk 修補 → `fastboot flash boot magisk_patched_*.img`。
- 文末稱 SBL 有 SD 觸發的多種 boot mode，含 OEM SAHARA debug 協定可完整讀寫 eMMC；但原文是「likely Kyocera ships this functionality across their other Qualcomm devices」的推測，另一篇 SBL 文章尚未發布。
- 本機副本與線上文章一致（第一階段已確認）。

### C03（DIGNO BX2／A101KC，kailua，note，2026-11-29）

- 症狀：一般 `fastboot flashing unlock` 在京セラ端末出現 `FAILED (remote: 'Flashing Unlock is not allowed')`。
- BX2 流程：
  1. SD 卡根目錄放 `FASTBOOT`（`https://files.project2by2.jp/misc/KY21L-ST100/FASTBOOT`）
  2. 插卡重開 → bootloader 畫面
  3. `fastboot flash chkcode chkcode_unlock.img`（`.../KY21L-ST100/chkcode_unlock.img`）
  4. `fastboot flashing unlock` → 選 `UNLOCK THE BOOTLOADER`
  5. 初始化後回到 bootloader；刷回原廠 `chkcode.img`
  6. `fastboot reboot`
- Credits：SD 卡 FASTBOOT 路徑由 `コアラ@(ララ丸)`（`https://x.com/coara_choco`）發現。
- **不是 901KC、不是 701KC**；`KY21L-ST100` 檔案不可挪用。

### C04（kyocera-edl）

- `mode.md`：`NOTPUSH` → 0482:0a7f EDL；`FASTBOOT` → 端末対応時 fastboot；`CHKCODE` 補助；`CHKCDDEL` EFI 找不到時讀；`NOTPSEDL` → 対応時 9008。
- 原始檔內容：`NOTPUSH`=`DEVKEYDL`、`FASTBOOT`=`DEVKEYDL`、`CHKCODE`=`DEVKEYDL`、`NOTPSEDL`=`DEVKEYDL`、`CHKCDDEL`=`KEYDLDEL`。
- tool.py：`0xB5` SecureBoot、`0xB9` raw read、`0xA7` checksum、`0xA5` erase、`0xAB` clear WP、`0xBA` raw write；無 boot0/boot1/RPMB。
- 本地 701KC 第二階段：`NOTPUSH` 成功、SecureBoot OFF、full dump 成功。

### C05（kc_diag_shell）

- 讀 Factory flag `0x20C1`；寫 `kcpermissive` `0x04`（`0x20C0`）；shell `0x2081`；reboot `0x2012`；block dev `0x2000`。
- 需重啟才完整 root shell；Snapdragon 限定。
- `mode.md`：`persist.vendor.qfunc.mode=1` → `05C6:9091`；`sys.usb.config` 組合 → `0482:0a7a`／`0482:0a8d`。
- 無 701KC/702KC/703KC/KYF31 公開測試；非唯讀。

### C06（Kyocera-Diag-Interface）

- 測 E4610、E4810、C7642（Android 5.1.1；C7642 用 `##DIAG#`＋MSL）；diag 二進位 `/vendor/bin/*_diag`；USB `0482 0A9D 00`。
- 警告：鎖定 bootloader 下寫 `/system` 或 verified 分區會變磚。
- 未測 701KC 等。

### C07（E4810 指南）

- E4810 專屬 signed `magic-aboot.mbn` 降級 → `fastboot oem unlock` → erase `chkcode` → Magisk patch `boot_a`/`boot_b`。
- 清資料；有 bootloop／brick 回報；不適用 701KC/901KC。

### C14（lagomor 902KC 舊紀錄）

- 902KC 可打開 OEM unlocking 開關，但 bootloader 無法進入；Kyocera 回覆基本手機不提供 bootloader。
- 2026 j4ln 指南已推翻 902KC「不可解鎖」的舊結論；但「有 OEM 開關不等於可解鎖」仍是重要區分。

### C17（myu10 701KC）

- 2019-02-02：701KC 開發者選項 → USB 除錯 → `adb install c:\SbmApnGetter.apk` 成功（`pkg: /data/local/tmp/SbmApnGetter.apk`、`Success`）。
- 證明 701KC 的 ADB 安裝可行；無 OEM unlocking、無 root。

### C24（KY-42C）

- README 明載 KY-42C 112.0.0153 測試；MediaTek Preloader `CMD_SEND_IMAGE`/`CMD_BOOT_IMAGE` 可取得 EL3 執行；`unlock`、`patch`、`r`、`w` 指令。
- 與 701KC（Qualcomm MSM8909）平台不同。

## 未採用／排除說法

- 901KC 有 OEM unlocking 教學 → 查無公開原始出處（未確認）。
- BX2 chkcode 可解 901KC/701KC → 型號不符（不可）。
- 902KC 流程可解 701KC → 世代/簽章不符（不可）。
- Kyocera 全系列都有 OEM SAHARA → 僅 C01 推測（未確認）。
- `kyocera-edl`／`kc_diag_shell` 支援 701KC 等 → 無公開機型表或測試（未確認；本地僅 EDL 唯讀成功）。
- 901KC ISP pinout 可 root → 硬體路線，非軟體解鎖（未確認）。
- 商業 SIM 解鎖＝bootloader 解鎖 → 錯誤（排除）。
- A203KC/KY-42C/E4810 可推及 701KC → 平台/市場/簽章不同（不可）。
- KYF31 同平台故可直接套用 → 無成功證據（不可）。
