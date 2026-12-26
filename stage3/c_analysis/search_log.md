# 搜尋與存取紀錄

- 調查日期：2026-12-25（TST）
- 工具：web_search（多輪）、fetch_content（部分成功／部分 403）、本地檔案閱讀（read/bash，唯讀）
- 未執行：adb、reboot、EDL、`tool.py`、任何寫入或裝置操作

## 1. 主要查詢關鍵字

### 701KC

- `701KC root 改造`
- `DIGNO ケータイ2 root化 EDL`
- `701KC bootloader unlock fastboot`
- `KYOCERA 701KC TWRP Magisk`
- `"701KC" XDA OR JTech OR GitHub root`
- `"701KC" TWRP OR Magisk OR root OR unlock`
- `"701KC" 5ch OR 2ch 改造`
- `"701KC" "OEM unlocking" OR "OEMアンロック" OR "OEM解锁"`
- `"701KC" "OEMロック解除" OR "OEM" 開発者`
- `"701KC" FASTBOOT SD OR NOTPUSH OR CHKCODE`
- `"701KC" 9008 OR EDL OR "0482"`
- `"701KC" リカバリ OR ファストブート OR ブートローダー`
- `"701KC" "TWRP" OR "Magisk" OR "SuperSU" OR "KingRoot"`
- `"DIGNO ケータイ2" root化 OR 改造 OR EDL`
- `"701KC" ファームウェア OR 焼き直し`
- `"701KC" "adb" アプリ 入れ方 OR 改造`
- `DIGNO ケータイ2 701KC アプリ インストール ADB`

### 901KC

- `901KC DIGNO BX OEM unlocking`
- `DIGNO BX 901KC root unlock bootloader`
- `901KC fastboot 9008 EDL`
- `901KC 改造 root化`
- `"901KC" "OEM" unlocking OR "OEM解鎖" OR "bootloader"`
- `"DIGNO BX" "OEM unlocking"`
- `"901KC" root OR unlock OR 改造 OR ビルド番号`
- `"901KC" 解鎖 OR 解锁 OR root OR bootloader`
- `"901KC" "OEMアンロック"`
- `"901KC" "OEMロック解除" OR "OEM" 有効`
- `"901KC" "developer options" OR "OEM unlock" OR "bootloader"`
- `"DIGNO BX" "bootloader" OR "fastboot" OR "OEM unlock"`
- `"DIGNO BX" "root" OR "TWRP" OR "Magisk" reddit OR xda`
- `"DIGNO BX" bootloader unlock SD card FASTBOOT`
- `"DIGNO BX" EDL OR diag OR 9008`
- `901KC ISP pinout reset software-injinia`
- `901KC SD FASTBOOT OR NOTPUSH OR CHKCODE`
- `"DIGNO BX2" 型番 京セラ BX2 901KC`
- `"KY21L-ST100" DIGNO BX2`
- `"DIGNO BX2のbootloader unlock" 日付 OR 2025 OR 2026`
- `京瓷 901KC 解锁 root 教程`
- `901kc oem解锁 bootloader`
- `"DIGNO BX" 901KC 解鎖 bootloader`
- `京セラ 901KC root化 方法`
- `reddit 901KC "OEM" unlock`
- `"901KC" reddit bootloader`

### 比較／工具

- `"903KC" OR "904KC" root unlock bootloader`
- `"A202KC" root MTKClient bootloader`
- `"A203KC" bootloader unlock root`
- `"KYF34" OR "KYF39" root OR unlock OR 改造`
- `"KYF31" root OR unlock OR EDL OR 改造`
- `Kyocera E4810 bootloader unlock root guide method fastboot DEVKEYDL`
- `site:jtechforums.org "Kyocera E4810" bootloader unlock root guide`
- `site:jtechforums.org Kyocera DIGNO OR KYF31 OR 701KC OR 901KC`
- `JTech Forums Kyocera E4810 unlock root page 11 KYF31`
- `JTech Forums Kyocera 701KC 702KC EDL`
- `"kcpermissive" Kyocera`
- `"##DIAG#" Kyocera 701KC OR 702KC OR KYF31`
- `Kyocera DIAG mode 701KC OR 702KC OR 703KC`
- `"Factory Mode" Kyocera 701KC OR 702KC OR KYF31`
- `coara_choco FASTBOOT SD 京セラ ブートローダー`
- `kcpermissive Kyocera DIAG factory mode 701KC OR 702KC OR KYF31`
- `kyocera-edl 701KC OR 702KC OR 703KC OR KYF31 動作`
- `京セラ ケータイ EDL 9008 701KC 702KC 703KC`
- `site:github.com 701KC`／`site:github.com 901KC`
- `github "701KC" twrp OR "device tree" OR root OR magisk`
- `github "901KC" root OR twrp OR unlock OR kernel`
- `j4ln 902KC SBL reverse engineering boot modes SAHARA post`
- `"Japanese phone workarounds" 901KC OEM unlocking 701KC`

## 2. 直接抓取結果

### 成功（可讀全文或主文）

| URL | 結果 |
|---|---|
| `https://note.com/kailua26_dev/n/n23253785bb33` | 成功；DIGNO BX2 unlock 全文 |
| `https://lagomor.ph/indieweb/20231205/1530-note/` | 成功 |
| `https://lagomor.ph/2023/10/digital-minimalism-kyocera-902kc/` | 成功 |
| `https://note.com/y_haduki/n/ncaf8fe163567` | 成功（DIGNO BX 購買心得，無 root 內容） |
| `https://raw.githubusercontent.com/coara-chocomaru/kyocera-edl/main/mode.md` | 成功 |
| `https://raw.githubusercontent.com/coara-chocomaru/kc_diag_shell/main/README.md` | 成功 |
| `https://raw.githubusercontent.com/coara-chocomaru/kc_diag_shell/main/mode.md` | 成功 |
| `https://raw.githubusercontent.com/saga0324/android_kernel_kyocera_afp/master/README.md` | 成功 |
| `https://github.com/5E7EN/Kyocera-Diag-Interface` | 成功（README） |
| `https://github.com/j4ln/Action-TWRP-Builder-Kyocera_902KC` | 成功（README） |
| `https://github.com/shomykohai/kyocera-ky-42c-unlock` | 成功（README） |
| `https://github.com/coara-chocomaru?tab=repositories` | 成功（專案列表） |
| `https://chimeratool.com.cn/ja/models/kyocera` | 成功（型號功能表） |
| `https://tamacoin.net/archives/2687` | 成功（SIM 解鎖／機型背景） |
| `https://myu10.hatenadiary.jp/entry/20190202/1549117771` | 成功（701KC ADB install） |
| `https://www.software-injinia.com/2025/02/digno-kyocera-901kc-isp-pin-out-reset.html` | 取得頁面但主文未載入（僅熱門文章列表） |
| `https://api.github.com/search/repositories?q=701KC+OR+901KC+OR+kyocera+edl` | 成功但結果多為無關 `edl` 專案；未發現 701KC/901KC 專屬 repo |

### 403／受限

| URL／網域 | 結果 | 處理 |
|---|---|---|
| `reddit.com`、`old.reddit.com`、`api.reddit.com`、`redlib.catsarch.com` | 403／429 | 僅用搜尋摘要，標「未確認」 |
| `jtechforums.org`、`forums.jtechforums.org` | 403 | 僅用搜尋摘要，標「未確認」 |
| `twrp.me/Devices/Kyocera/` | JS 動態頁，僅外框 | 以搜尋摘要＋其他來源交叉確認「無 701KC 官方 TWRP」 |
| `support.google.com/android/thread/481711165/...` | 僅取得外框，無討論內容 | 不使用其內容作結論 |
| `api.pullpush.io` | 403 | 放棄 Reddit 全文抓取 |
| `rl.bloat.cat` 等 Reddit 鏡像 | fetch failed | 放棄 |

## 3. 搜尋引擎摘要使用原則

- 凡直接抓取失敗者（Reddit、JTech、Post、商品頁部分），僅採用摘要中可辨識的語意，並在主報告與來源表標「摘要／未確認」。
- 摘要中用語（如「OEM unlocking 灰顯」「adb reboot bootloader 只重開機」「KYF31 想 root」「E4810 signed magic aboot」）均未當成 701KC/901KC 的成功證據。
- 搜尋引擎對日期／型號的誤配（例如把 902KC 指南說成 2025 年、把 901KC 與 902KC 混在同一摘要）已人工校正，僅採用可交叉確認的日期（j4ln 用本機副本 `2026 Jun 05`；kailua note 以搜尋顯示 `2026-11-29`，標「搜尋顯示」）。

## 4. 本機唯讀檢查（非裝置操作）

- `ls`／`wc`／`grep`／`head`／`sed` 閱讀：`701KC_sources.md`、`701KC_system_report.md`、`701KC_stage2_backup_report.md`、`701KC_backup_feasibility.md`、`Docs/Unlocking and Rooting the Kyocera DIGNO Keitai 3 (902KC).md`、`stage2/kyocera-edl-main/README.md`、`mode.md`、`tool.py`（靜態 grep）、`stage3/main_analysis/` 檔案列表
- 未修改任何既有檔案；未執行 `tool.py`、`adb`、`reboot`、EDL 或任何寫入。
