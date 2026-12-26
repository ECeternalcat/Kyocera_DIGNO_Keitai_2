# 701KC 第四階段研究：CVE-2026-25262 與 Kyopwna 對我們的實際幫助

- 對象：Kyocera NP701KC（MSM8909／PM8916，Android 5.1.1，build `102.0.2900`）
- 日期：2026-12-25（TST）
- 性質：**唯讀靜態分析與公開資料查證**；未執行任何裝置操作、寫入、重開機、EDL 或 flash。
- 相關文檔：`701KC_stage4_plan.md`（路線圖）、`701KC_stage3_report.md`、`701KC_stage3_edl_b.md`。
- 本機參考：`stage4/Kyopwna/`（git clone，僅閱讀）、`stage3/main_analysis/`（701KC sbl1/aboot/devinfo 抽取）。

---

## 0. 結論摘要（直接回答「對我們有什麼幫助」）

| 問題 | 結論 | 證據等級 |
|---|---|---|
| CVE-2026-25262 是什麼？ | Qualcomm **PBL（Boot ROM）** 在 EDL/Sahara 載入 ELF 時的驗證／位址檢查缺陷（crafted ELF memory corruption）；可繞過 Secure Boot 並在 PBL 階段執行任意寫入／載入自訂 Firehose programmer。影響清單包含 **MSM8909**（701KC 的 SoC）。 | 已確認（NVD／Kaspersky／Black Hat 2026） |
| Kyopwna 是什麼？ | 5E7EN 的公開 PoC，針對 **Kyocera E4610**（MSM8909）；透過 SD `NOTPUSH` 進 SBL1 Sahara，刷 E4610 專用 patched `sbl1`/`aboot` 強制進 9008，再用 CVE 繞過 PBL auth、載入 loader，最後 fastboot unlock。README 明言其他 MSM8909 型號需修改 payload。 | 已確認（repo 原始碼與 README） |
| Sharp 805SH 的實戰給了什麼更簡單的方法？ | 用 CVE 進入 PBL 後，只需載入 generic MSM8909 patched Firehose programmer（含 peek/poke）取得 eMMC 讀寫；**不必改 SBL1/aboot**。然後**只改 `devinfo.is_unlocked=1` + 刷 Magisk-patched boot** 即成功 root（Orange state）。 | 已確認（805SH 作者實作紀錄）；對 701KC：高度可能 |
| 對 701KC 路線 A 的幫助 | **高度支持**：701KC ABOOT 反組譯已確認 `devinfo+0x10 = is_unlocked`，且 `is_unlocked != 0` 直接跳過 boot 驗證；805SH 在 MSM8909 上實證同一策略。這大幅提高「EDL 只改 devinfo + Magisk boot」構想的可信度。 | 已確認（701KC 反組譯 + 805SH）；701KC 未實測 |
| 對 701KC 的備援幫助 | 若 Kyocera EDL 對 `devinfo`/`boot` 的寫入被 WP 或驗證阻擋，CVE 可載入 generic MSM8909 Firehose programmer（peek/poke）取得更強 eMMC 寫入／WP 清除能力；但前提是先能進入 **PBL 9008 (`05C6:9008`)**，701KC 目前未確認此入口。 | 備援構想：高度可能；9008 入口：未確認 |
| Kyopwna 現有映像能否直接刷 701KC？ | **不可行。** E4610 的 `sbl1_stock.mbn` 為 `BOOT.BF.3.1.2.C2-00035`／OEM `0087d8b71d61`，701KC 是 `C2-00016`／OEM `96578d527068`；E4610 PID `0482:0AA4`，701KC 是 `0482:0A7F`；`exploit.py` shellcode 內含 E4610 專用 SBL1 auth patch 位址；`aboot_patched.mbn` 為 E4610 專用（大小與內容大幅不同）。 | 已確認（檔案比對與原始碼） |
| 需要移植什麼才能用 Kyopwna 路線？ | (1) 讓 701KC 進入 PBL 9008（目前無已知方法）；(2) 用 generic MSM8909 CVE payload／patched programmer，或把 E4610 patched SBL1/aboot 依 701KC 版本改寫；(3) 確認 701KC PBL 與 MSM8909 通用 PBL 相同／可被 CVE 利用。 | 未確認／工程任務 |
| 會不會取代路線 A？ | **不建議取代；作為備援與佐證。** 路線 A 只需改 `devinfo`/`boot`，不動 SBL1/aboot，EDL 救援入口一直存在；Kyopwna 路線需先動 SBL1/aboot 或另找 9008 入口，風險高很多。 | 分析結論 |

---

## 1. CVE-2026-25262 技術重點

### 1.1 漏洞與影響

- 官方描述：Qualcomm PBL（Primary Bootloader / Boot ROM）處理 crafted ELF 時的記憶體損壞／驗證繞過（NVD：CVE-2026-25262，CVSS 6.3；2026-09-22 公布）。
- 影響晶片清單（公開資料）：MDM9x07、MDM9x45、MDM9x55、MDM9x65、**MSM8909**、MSM8916、MSM8952、SDX50。
- 攻擊面：Qualcomm EDL 模式的 **Sahara** 協定（`05C6:9008`），不是 Kyocera SBL1 vendor Sahara（`0482:0a7f`）。
- 來源：
  - NVD：<https://nvd.nist.gov/vuln/detail/cve-2026-25262>
  - Kaspersky：<https://www.kaspersky.com/blog/qualcomm-cve-2026-25262/55811/>
  - Black Hat Asia 2026（Kozlov & Anufrienko）

### 1.2 Sharp 805SH 的實際利用（2026-11-07，MSM8909）

來源：<https://blog.shuumaku.net/posts/cve-2026-25262-sharp-805sh/>

- 805SH 為 MSM8909、bootloader locked、secure boot fuse on。
- PBL 的 ELF 位址驗證器在 `0x00104d1c`，其 caller 對「驗證失敗但 target address 非 0」的條件寫成 `&&`（應為 `||`），導致 oversized certificate segment（`> 0xEFFE`，該 PoC 用 `0x10000`）可在認證前任意寫入 PBL 記憶體。
- 利用方式：
  - 向 Sahara 送出 crafted ELF，把 PBL IMEM `0x08003500–0x08013500` 的 auth function pointer table 填成 `0x00100b40`（`mov r0, #1; bx lr`），使所有 hash/cert 驗證回傳成功；
  - 載入 generic signed MSM8909 Firehose programmer（含 peek/poke）；
  - 修補 programmer bss zeroing 後，程式回報 `ACK MemoryName="eMMC" TargetName="8909"`，取得 eMMC 讀寫；
  - 之後**只把 `devinfo` 的 `is_unlocked`（`+0x10`）改成 1**，再刷 Magisk-patched boot，即成功 root（Orange state）。
- 作者釋出 generic patched programmer：
  - `https://github.com/shuumaku/programmers/blob/main/qualcomm/msm8909.CVE-2026-25262.zbss_mmuon.mbn`
  - 使用 `bkerler/edl`：`python3 edl.py <cmd> --loader ./msm8909.CVE-2026-25262.zbss_mmuon.mbn`
  - 前提：裝置可進入 **EDL 9008**（文中舉例 `adb reboot edl`；對 805SH 可行）。
- 其他參考：`mxpro1996/re-Colletion`（MSM8916/MSM8939 驗證）、`Zenofex/SoC-BootROMs`（PBL dump）。

### 1.3 與 701KC 的關係

| 項目 | 701KC | 805SH / E4610 | 對 701KC 的意義 |
|---|---|---|---|
| SoC | MSM8909（soc_id 245、rev 2.0） | MSM8909 | 同 SoC，PBL 很可能相同；但 PBL 是 ROM，未 dump 確認 |
| 目前已知 EDL 入口 | **Kyocera SBL1 Sahara**：`NOTPUSH` → `0482:0a7f` | E4610 同為 `NOTPUSH` → SBL1 Sahara（`0482:0aa4`）；805SH 可用 `adb reboot edl` 進 9008 | 701KC 尚未確認 PBL `05C6:9008` 入口；這是路線 B 的最大前置 |
| devinfo 佈局 | magic `ANDROID-BOOT!`；`is_unlocked` 在 `+0x10`（ABOOT 反組譯確認）；目前值 0 | 805SH 的 `is_unlocked` 也在 `+0x10`；實測改 1 可 root | **高度支持路線 A** |
| ABOOT 跳過驗證分支 | `[devinfo+0x10] != 0` → `Device is unlocked! Skipping verification...` | 805SH 反組譯同一邏輯 | 高度可能 701KC 只改 devinfo 即可跳過 boot 驗證 |
| SecureBoot/fuse | B5 不可靠；實際 fuse 未知 | 805SH secure boot fused on 仍可用 devinfo+Magisk root | 即使 701KC fuse on，路線 A 仍可能可行 |
| boot 驗證簽章 | boot/recovery 末尾有 `/boot`、`/recovery` 簽章；keystore 空 | 805SH 亦需跳過驗證後刷 Magisk boot | 需要正確處理 boot image 結構（QCDT/簽章） |

---

## 2. Kyopwna（5E7EN/Kyopwna）細節分析

- 來源：<https://github.com/5E7EN/Kyopwna>（clone 至 `stage4/Kyopwna/`，僅閱讀）
- 適用：Kyocera E4610（MSM8909）「and others」；README 明言 **其他 MSM8909 裝置需修改 payload**。
- 內容：
  - `images/sbl1_stock.mbn`（270,280 B，`BOOT.BF.3.1.2.C2-00035`，OEM `0087d8b71d61`）
  - `images/sbl1_patched.mbn`（同大小；與 stock **只差 1 byte**：offset `0x2e0ae` `0x74 → 0x54`）
  - `images/aboot_stock.mbn`（448,444 B）與 `aboot_patched.mbn`（447,468 B；大小、內容大幅不同，E4610 專用）
  - `images/KyopwnaLoader.mbn`（281,360 B；EL3 peek/poke loader）
  - `images/boot_patched-magisk30_7.img`（E4610 Magisk boot）
  - `scripts/backup.py`：以 SBL1 Sahara（VID `0482`、PID `0AA4`）備份 `sbl1`/`aboot`/`boot`；命令 `0xA3` LBA read、`0xBA` write、`0xAB` WP clear；嚴格檢查 `0xA4` echo。
  - `scripts/flasher.py`：以相同 SBL1 Sahara 協定寫入 patched `aboot`/`sbl1`；VID/PID 硬編碼 `0482:0AA4`；有 `0xBA` 準備回應檢查、失敗重試，但**沒有寫後 readback**。
  - `scripts/exploit.py`：向 `05C6:9008` PBL Sahara 送出 crafted ELF；PBL 位址（`0x08003500`、`0x0805C000`、`0x00100B40`）與 805SH 相同（MSM8909 PBL 通用）；但 shellcode 內含 **E4610 專用的 SBL1 auth patch 位址**（如 `0x08030e48`、`0x08030d10` 等），不能直接用於 701KC。
  - `scripts/firehose-deauther.py`：用 CVE 從 9008 繞過認證並重新枚舉 USB，載入自訂 loader；含 `--disable-wp`（CMD6+CMD29 清除 eMMC boot 分割區 WP）與 `--disable-wp-sharp`（CMD56 特例）。可用於 701KC 的 WP 清除參考。
- E4610 流程（README）：
  1. SD `NOTPUSH` → SBL1 Sahara A004。
  2. flasher 刷 patched `aboot`、`sbl1`（強制進入 9008）。
  3. 取出 SD 卡重開 → EDL 9008。
  4. 執行 `exploit.py`/`firehose-deauther.py` 繞過 PBL auth，載入 loader。
  5. fastboot `oem unlock` → 還原 stock sbl1/aboot → 刷 Magisk boot → 重開。
- 對 701KC 的直接可用性：**不可直接使用**：
  1. PID 不同（E4610 `0x0AA4` vs 701KC `0x0A7F`）；
  2. `sbl1_stock` 版本／OEM version 不同（C2-00035 vs C2-00016；OEM 0087d8b71d61 vs 96578d527068）；
  3. `aboot_patched.mbn` 是 E4610 專用；
  4. `exploit.py` shellcode 內含 E4610 SBL1 auth patch 位址；
  5. 701KC 目前沒有已確認的 9008 入口（Kyopwna 是靠刷 E4610 patched sbl1/aboot 強制 9008）。

---

## 3. 對 701KC 的實際幫助（分類）

### 3.1 直接幫助

1. **驗證路線 A 的核心策略**：805SH（同 MSM8909）已證明「只改 `devinfo.is_unlocked=1` + Magisk-patched boot」可以 root，且無需改 SBL1/aboot；701KC ABOOT 反組譯也顯示同一 `+0x10` 欄位與跳過驗證分支。這是目前支持路線 A 最強的外部實證。
2. **確認 devinfo 欄位意義**：805SH 的 devinfo dump（unlocked 時 `+0x10 = 01 00 00 00`）與我們對 701KC ABOOT 的反組譯（`+0x10 = is_unlocked`）完全一致；排除「`0x1c=1` 是 is_unlocked」的猜測。
3. **提供 EDL/Sahara 寫入與 WP 清除的參考實作**：
   - Kyopwna 的 `backup.py`/`flasher.py` 對 SBL1 Sahara `0xA3`/`0xBA`/`0xAB` 的回應檢查比 coara 工具的 `BA` 寬鬆檢查更嚴格；
   - `firehose-deauther.py` 的 `--disable-wp`（CMD6+CMD29）可作為未來清除 eMMC boot WP 的參考（若 Kyocera EDL 的 AB 不足）。
4. **提供備援解鎖方案**：若路線 A 在 `devinfo` 或 `boot` 寫入被 WP/驗證擋住，且我們能取得 701KC 的 9008 入口，則可用 805SH 的 generic MSM8909 CVE patched programmer（`msm8909.CVE-2026-25262.zbss_mmuon.mbn`）+ bkerler edl，直接改 devinfo + Magisk boot；此方案已在同 SoC 驗證，不需要移植 E4610 的 patched SBL1/aboot。

### 3.2 間接幫助

- **PBL/Auth 機制理解**：CVE 顯示 MSM8909 PBL 的 auth table 可用 `0x00100b40` gadget 毒化；若未來需要更完整的 eMMC 讀寫或救援，這是比 Kyocera EDL 更底層的能力。
- **Magisk boot 可行性**：Kyopwna 已為 E4610（Kyocera、MSM8909 平台）製作 Magisk 30.7 patched boot；可作為 701KC Magisk boot 修補的參考（但不可直接使用其 boot image）。
- **WP 機制**：Kyopwna/805SH 文件指出 boot 相關分區可能有 eMMC WP，需要 CMD6+CMD29 清除；提醒我們路線 A1/A2 必須先驗證 AB 是否能成功 clear WP 並 readback。

### 3.3 沒有幫助／不能解決的部分

1. **沒有 701KC 的現成 payload**：不能刷 E4610 的 sbl1/aboot/boot/loader。
2. **沒有 701KC 的 9008 入口**：Kyopwna 需經 patched SBL1/aboot 強制 9008；805SH 可用 `adb reboot edl`，但 701KC 未確認。若要走路線 B，得先解這個前置（可能需 deep flash cable、測試點、或移植 patched SBL1/aboot）。
3. **不直接解決 boot0/boot1/RPMB**：即使有 generic Firehose programmer，讀寫目標仍是 User Area/eMMC；boot0/boot1 需要額外分區切換，RPMB 需 key。
4. **不自動修正現有工具**：Kyopwna flasher 仍無寫後 readback；我們的嚴格 EDL 寫入工具仍需自行實作。
5. **對 701KC 的 PBL 漏洞可利用性尚未確認**：805SH 的 MSM8909 PBL dump 顯示漏洞；701KC 同 SoC 高度可能相同，但仍需 PBL dump 或實測確認。

---

## 4. 對路線圖的決策影響

| 路線 | 受 CVE/Kyopwna 影響 | 建議 |
|---|---|---|
| **路線 A：Kyocera EDL 改 devinfo + Magisk boot** | 獲得強力外部佐證（805SH 同 SoC 同策略）；EDL 寫入工具可參考 Kyopwna 的嚴格回應檢查 | **維持第一優先**；先 A0（靜態準備）→ A1（logwork 寫入測試）→ A2（devinfo）→ A3（Magisk boot） |
| **路線 B：CVE-2026-25262 / Kyopwna** | 提供了不經 Kyocera EDL 的替代解鎖/寫入能力；805SH 的 generic programmer 比移植 Kyopwna E4610 payload 更可行 | **作為備援**；只有當 A1/A2 被 WP 或驗證阻擋，且能取得 701KC 的 9008 入口時才啟動；不要把 E4610 映像直接刷入 |
| **路線 C：Android 本地提權** | 可輔助讀取 EXT_CSD/測試 boot0/1，但非解鎖主線 | 低優先 |
| **路線 D：硬體救援/9008** | 路線 B 的前置；也是任何 SBL1/aboot 寫入的安全網 | 在需要動 SBL1/aboot 前必須先確認 |

### 建議新增的靜態研究項（仍不寫入）

1. **701KC 9008 入口調查**：分析 701KC SBL1 的 `/mmc1/CHKCODE`、`FORCE_USBDL`、`KEY_USBDL`、`MASOFF_USBDL`、`SDDLFLAG` 等觸發字串與流程；確認是否有不寫 eMMC 的方式進入 PBL 9008（例如特定 CHKCODE 內容、SDDL、deep flash cable/測試點）。
2. **PBL 可比性**：比對 701KC 的 MSM8909 `soc_id=245/rev2.0` 與 805SH 的 MSM8909 PBL dump/版本；若相同，generic patched programmer 可直接用（仍需 9008 入口）。
3. **Magisk boot 修補**：用 701KC stock boot（kernel+ramdisk+6.6MB QCDT+簽章）離線測試 Magisk 30.7 或適合 Android 5.1.1 的版本，確保 repack 後保留 QCDT；參考 Kyopwna 的 Magisk boot 作法（不可直接用其 boot.img）。
4. **stricter EDL writer**：以 Kyopwna 的 `backup.py`/`flasher.py` 回應檢查為參考，實作 `BA`/`AB`/`A5` 嚴格 echo + 寫後 B9 readback SHA-256；僅在 A1 經批准後使用。

---

## 5. 來源清單

| 來源 | URL | 用途／限制 |
|---|---|---|
| NVD CVE-2026-25262 | https://nvd.nist.gov/vuln/detail/cve-2026-25262 | 漏洞描述、受影響晶片；已確認 |
| Kaspersky 說明 | https://www.kaspersky.com/blog/qualcomm-cve-2026-25262/55811/ | CVE 背景；已確認 |
| Sharp 805SH root 紀錄 | https://blog.shuumaku.net/posts/cve-2026-25262-sharp-805sh/ | MSM8909 實作、PBL 位址、generic programmer、devinfo+Magisk root；已確認（805SH） |
| 5E7EN/Kyopwna | https://github.com/5E7EN/Kyopwna | E4610 PoC、scripts、patched images；E4610 已確認、701KC 需移植 |
| shuumaku programmers | https://github.com/shuumaku/programmers/blob/main/qualcomm/msm8909.CVE-2026-25262.zbss_mmuon.mbn | generic MSM8909 CVE patched Firehose programmer；未在 701KC 測試 |
| bkerler/Loaders msm8909 | https://github.com/bkerler/Loaders/blob/main/qualcomm/factory/msm8909/009600e100000001_16c98e7bb2d747f9_fhprg_peek.bin | 原始 generic MSM8909 signed programmer；未在 701KC 測試 |
| re-Colletion | https://github.com/mxpro1996/re-Colletion | 同 CVE 在 MSM8916/8939 的研究；背景 |
| Garaho Wiki Keitai 2 | https://www.garahowiki.com/phones:kyocera_digno:kyocera_digno_keitai_2 | 規格；無 root 指南 |
| Garaho Wiki Rooting Keitai 3 | https://garahowiki.com/phones:kyocera_digno:kyocera_digno_keitai_3:rooting_the_kyocera_digno_keitai_3 | Keitai 3 系列 root 頁面（基於 j4ln）；不涵蓋 Keitai 2 |
| Kyocera 701KC 開源碼頁 | http://android-dev.kyocera.co.jp/source/versionSelect_DIGNO_701KC.html | Open source 套件列表；頁面目前連線失敗，待取得 |
| sonic011gamer/kedl | https://github.com/sonic011gamer/kedl | 另一個 Kyocera hidden EDL 工具；提及 KYF31 同 VID/PID；未測 701KC |
