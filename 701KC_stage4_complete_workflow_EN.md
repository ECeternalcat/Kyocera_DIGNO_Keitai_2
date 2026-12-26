# Kyocera DIGNO Keitai 2 (701KC / NP701KC) — Complete EDL, Unlock, Root & Recovery Workflow

- Document date: 2026-12-27 (TST)
- Device: Kyocera DIGNO Keitai 2, model `NP701KC`, product/device `701KC`
- Final status: **Root achieved on stock Android 5.1.1 build `102.0.2900` via EDL-modified `devinfo` (`is_unlocked=1`) and official Magisk v25.2 on-device patched `boot`; root shell permanently authorized.**
- Backup source: `backups/701KC_full_emmc_20261225.img` (one complete User Area dump; copy it to a second physical medium — see §14).

Evidence labels used in this document:

- **[Confirmed]** — reproduced or verified directly on this device/log/file.
- **[Highly likely]** — supported by static analysis and consistent runtime evidence, but not directly proven.
- **[Unconfirmed]** — not verified on 701KC.
- **[Not feasible / Limited]** — known unsupported or constrained by current evidence.

> No official 701KC firmware package is publicly available. The local full User Area raw backup is the only recovery image source. Never touch `sbl1`, `sbl1bak`, `aboot`, `abootbak`, GPT, or `config` with raw writes; EDL recovery depends on the intact SBL1 and SD `NOTPUSH` trigger.

---

## 1. Executive Summary

1. **EDL access [Confirmed]:** A FAT32 microSD containing `NOTPUSH` (content `DEVKEYDL`) enters Kyocera EDL `0482:0a7f` from a cold boot. The device exposes a Kyocera Sahara vendor-command interface, not standard Qualcomm 9008 Firehose.
2. **Full User Area backup [Confirmed]:** Complete 7,818,182,656-byte raw dump obtained via `B9`/`A3` reads and independently verified against a second dump (only `bootwork` boot-log blocks differed).
3. **A1 writable-path test [Confirmed]:** `logwork` (all-zero 20 MiB partition outside SBL1 write-protect range) was pattern-written, fully read back, restored to all-zero, and re-read back with matching SHA-256. No `--clear-wp` was used.
4. **A2 unlock flag [Confirmed]:** Only byte `devinfo+0x10` was changed from `0` to `1` (`is_unlocked=1`). Full 8 MiB readback matched the candidate; Android still booted normally.
5. **Recovery path validation R [Confirmed]:** Group-aligned AB clear-WP + BA rewrite of the **stock** boot image + full 16 MiB readback + reboot to Android all succeeded. This empirically proved the boot-partition restore path.
6. **A3 first trial failed at first screen [Confirmed failure; root cause Confirmed]:** The A0 candidate was packed with Magisk v30.7 `magiskboot`, which stores backups as `.backup/init.xz`; Magisk v25.2 `magiskinit` expects uncompressed `/.backup/init`. ABOOT had already skipped verification and loaded the candidate; the failure happened after ABOOT handoff. Stock boot was restored and Android recovered.
7. **A3 retry succeeded [Confirmed]:** The stock boot image was placed in `/sdcard/Download/`, Magisk Manager v25.2 was installed on device, and the user patched the stock image **on-device** with the official Manager. The resulting image contains the correct uncompressed `.backup/init`. It was padded to 16 MiB, written to `boot`, fully read back, and booted Android successfully.
8. **Root [Confirmed]:** `magiskd` runs as root, `/sbin/su -> magisk`, `su -v` reports `25.2:MAGISKSU`. Magisk Manager v25.2 app main activity hangs on splash, and its "Forever" grant did not persist; a permanent ALLOW row for shell UID 2000 was written to `/data/adb/magisk.db` during one root session. `adb shell su -c id` now returns `uid=0(root) context=u:r:magisk:s0` without a prompt.

---

## 2. Device and Platform Facts

| Item | Value | Evidence |
|---|---|---|
| Model | Kyocera `NP701KC` (DIGNO Keitai 2) | [Confirmed] |
| Android / API | 5.1.1 / API 22 | [Confirmed] |
| Build / fingerprint | `102.0.2900` / `KYOCERA/701KC/701KC:5.1.1/102.0.2900/102.0.2900:user/release-keys` | [Confirmed] |
| Android serial | `920208309388` | [Confirmed] |
| SoC | Qualcomm MSM8909, 4× Cortex-A7 up to 1.0944 GHz | [Confirmed] |
| RAM / kernel | 1 GB / Linux 3.10.49 | [Confirmed] |
| eMMC | `FN62MB`; User Area 7,818,182,656 bytes; 41 GPT partitions | [Confirmed] |
| USB IDs | Android `0482:0a74`; Kyocera EDL `0482:0a7f` | [Confirmed] |
| EDL serial bytes | `7e6ca40c` | [Confirmed] |
| Legacy boot verification | ABOOT `boot_verifier` cert/keystore flow; **no Android AVB** (Android 5.1 predates AVB) | [Confirmed static/runtime logs] |
| Verified boot behavior with `devinfo+0x10=1` | ABOOT logs `is_unlocked=1`, `ORANGE boot state`, `Device is unlocked! Skipping verification...`, `unsigned kernel` | [Confirmed via bootwork log] |

---

## 3. Partition and Address Reference

All LBA/sector values are 512-byte sectors.

| Partition | Index | First LBA | Sectors | Size | Notes |
|---|---:|---:|---:|---:|---|
| `sbl1` | 1 | 133120 | 2048 | 1 MiB | SD `NOTPUSH` trigger and Sahara vendor commands; never modify |
| `aboot` | 7 | 143360 | 4096 | 2 MiB | ABOOT/LK; boot verification and boot selection; never modify |
| `abootbak` | 8 | 147456 | 4096 | 2 MiB | Backup ABOOT; shares WP group 0x24000 with boot |
| `boot` | 9 | 151552 | 32768 | 16 MiB | Target of A3; spans three 8 MiB WP groups |
| `recovery` | 10 | 184320 | 32768 | 16 MiB | First part shares WP group 0x2c000 with boot |
| `system` | 14 | 290816 | 3149824 | ~1.5 GiB | EXT4; untouched |
| `devinfo` | 15 | 3440640 | 16384 | 8 MiB | Bootloader state; `+0x10=is_unlocked`, `+0x14=is_tampered` |
| `config` | 25 | 15031296 | 1024 | 512 KiB | All-zero; FRP/config; untouched |
| `logwork` | 28 | 15074304 | 40960 | 20 MiB | A1 target; all-zero; outside WP range |
| `bootwork` | 29 | 15115264 | 32768 | 16 MiB | SBL1/ABOOT boot logs; read-only analysis source |

### Important WP group alignment hazard

- SBL1 boot log reports `WPG_SIZE is 0x4000 sectors` (8 MiB) and `LastWpgSec is 0x344000`.
- SBL1 re-applies write protection on every boot for LBA `0x000000`–`0x347fff` (p1–p15) **[Highly likely; consistent with A1/A2/R]**. `devinfo` `0x348000` and `logwork` are outside this range; `boot` `0x25000` is inside.
- `boot` starts at LBA `0x25000`, **not WP-group aligned**, and spans groups:
  - `0x24000`–`0x27fff` (contains `abootbak` and first part of boot)
  - `0x28000`–`0x2bfff` (middle of boot)
  - `0x2c000`–`0x2ffff` (last part of boot and first part of recovery)
- **Correct AB clear-WP range (verified in R and A3 retry):**
  - `lba = 147456` (`0x24000`)
  - `byte_count = 25,165,824` (`0xC000` sectors = 24 MiB = 3 groups)
  - Response: `0xAC, len=16, p2=lba, p3=byte_count` (echo matches request).
- This temporarily removes WP from the three groups (including `abootbak` / part of `recovery`), but **only `boot` is ever written**; SBL1 restores WP on next boot.
- **Never** send a raw `AB` with only boot's exact LBA/length: the SBL1 WP loop may step by unaligned `lba + n*0x4000` and miss group `0x2c000`, causing partial boot writes.

---

## 4. Backup and Restore Assets

### Full backup

| Item | Value |
|---|---|
| File | `backups/701KC_full_emmc_20261225.img` |
| Size | 7,818,182,656 bytes |
| SHA-256 | `e03ae32c90ce073d076da9f2f779b4c535b33327fff35df61657a7ce0228f23d` |
| Second dump verification | Excluding `bootwork` log blocks, both dumps SHA-256 identical: `513020bc14224aa277a01a6e8cd6c642778f8f2657a36c18525adade565aab3d` |
| Scope | User Area only; **does not include boot0/boot1/RPMB** |
| Manifest | `backups/manifest/partition_sha256.txt`, `partition_manifest.json` |

### Key partition hashes

| Partition | SHA-256 |
|---|---|
| `sbl1` | `465cc8d819f4d5123fd0ac2c55a1f23e9410fcaae6a40f1cc8732d4dfe18e77d` |
| `aboot` | `4711d822c0f17ec60492869790431d47b3d81e0c26fd4f22968214aaa2e853b4` |
| `boot` stock | `dfae71137bf12b4ff678e9835ecbdcb841997a9b6bb6555c91f336b7f0812af3` |
| `devinfo` stock | `998a4d2f8de74c91ae3b045a3ceaa2a4ec653343b0a466039e1afa21f6c08d95` |
| `logwork` all-zero | `cd52d81e25f372e6fa4db2c0dfceb59862c1969cab17096da352b34950c973cc` |

### Restore images extracted and verified

- `stage4/restore/701KC_boot_stock.img` — 16,777,216 bytes; SHA-256 `dfae7113…812af3`
- `stage4/restore/701KC_devinfo_stock.img` — 8,388,608 bytes; SHA-256 `998a4d2f…f6c08d95`
- Both extracted from the full backup and hash-verified.

> **Critical:** only one copy of the full backup currently exists (on D:). Because there is no official firmware, copy `backups/701KC_full_emmc_20261225.img` and `.sha256` to a second physical disk.

---

## 5. EDL Access and Protocol Lessons

### Entry

1. FAT32 microSD with file `NOTPUSH` (content `DEVKEYDL`; original md5 `85b8e90c72c9f9761d055e44995fd598`; source `stage2/kyocera-edl-main/NOTPUSH`).
2. Power off, insert card, power on → USB `0482:0a7f`.
3. On host: `usbipd-win` attach BUSID to WSL Debian; `lsusb` shows `0482:0a7f`.
4. First script/handshake after cold boot; device stays in Sahara command mode until reset/power-cycle.

### Confirmed vendor protocol quirks (important for any future tooling)

1. **Sahara handshake:** HELLO_REQ 48 bytes; HELLO_RSP 48 bytes; CMD_READY 8 bytes; serial exchange via EXECUTE_REQ(0x0D)/EXECUTE_RSP(0x0E)/EXECUTE_DATA(0x0F). `read_packet()` must read a full packet (up to 512 bytes) in one bulk-IN transfer; reading only an 8-byte header truncates 16-byte `EXECUTE_RSP`.
2. **A3 read (0xA3):** request `<IIII (0xA3,16,lba,byte_count)>`; response `0xA4, len=byte_count+16, lba, byte_count` + data. Read header+data in one bulk transfer up to `0x4000`; max chunk `0x3E00` (31 sectors). Reading only 16 bytes first loses data.
3. **AB clear-WP (0xAB):** request `<IIII (0xAB,16,lba,byte_count)>`; response `0xAC, len=16, lba, byte_count`; byte_count not sectors.
4. **BA write (0xBA):**
   - Request `<IIII (0xBA,16,lba,sectors)>`.
   - Ready response: `0x04, len=16, p2=7, p3=0`.
   - **Wait ~1.0 s after ready before sending data** so SBL1 arms its USB RX request. Sending immediately causes dropped data / timeout.
   - Send payload in **512-byte OUT pieces**, **no ZLP**, 64 KiB BA chunks (`sectors=128`), 256 chunks for 16 MiB.
   - Completion: `0xBB, len=16, p2=7, p3=0`. **There is no reliable lba/sectors echo** (unlike AB); readback SHA-256 is authoritative.
   - Observed quirk: the first BA chunk immediately after an AB clear-WP often times out. Reliable recovery sequence used in scripts: send 512 zero bytes to abort pending RX → device returns `0x04 status=0x0A` (`Invalid reception length`) → close/reconnect → retry first chunk works. Subsequent chunks succeed. `restore_ba.py` and `a3_ba_v2.py` automate this retry.
5. **Never use original `kyocera-edl` `tool.py flash --full`/`erase`:** AB 32-bit byte_count overflow, fake BA success, no readback, no partition size enforcement.

---

## 6. A1 — `logwork` Reversible Write Test

- Goal: prove EDL BA write/readback on a removable non-critical partition without `--clear-wp`.
- Target: `logwork` LBA 15074304, sectors 40960 (20 MiB), all-zero.
- Actions:
  - Verified GPT profile (41 partitions, disk sectors 15,269,888).
  - Read full `logwork` SHA-256 = `cd52d81e…50c973cc`.
  - Wrote deterministic pattern SHA-256 `51f7c8da0c2b4d3da9e29d1213c6a62004691e9659301bdeb267ea96321277ac` in 320 × 64 KiB BA chunks.
  - Full readback matched pattern.
  - Restored all-zero in 320 × 64 KiB chunks; full readback matched original all-zero SHA-256.
- Result: **A1 PASS**; no `--clear-wp`; only `logwork` touched.
- Logs: `stage4/logs/a1_probe.log`; report `701KC_stage4_a1_result.md`.

---

## 7. A2 — `devinfo` Unlock Flag

- Target: `devinfo` LBA 3440640, sectors 16384 (8 MiB).
- Stock `devinfo` structure:
  - offset 0x00: `ANDROID-BOOT!` magic
  - `+0x10`: `is_unlocked = 0`
  - `+0x14`: `is_tampered = 0`
  - `+0x1c`: `1`
- Candidate: `stage4/devinfo/candidate/701KC_devinfo_unlocked_candidate.img`
  - Only byte offset `+0x10` changed from `0` to `1`; all other bytes identical.
  - SHA-256 `e81c1ca32c63806a2ce50f5320924ddf8875b0b3cb59fb7b2ebdabfe3022370e`.
- Write: 128 × 64 KiB BA chunks; first-chunk readback + full 8 MiB readback verified candidate SHA-256; no `--clear-wp`.
- Reboot: Android stock boot (at that time) booted normally; `devinfo` remains `e81c…`.
- ABOOT static evidence: `0x8f61b6f0` loads `[devinfo+0x10]`; nonzero branch prints `Device is unlocked! Skipping verification...` and uses `unsigned kernel`.
- Runtime evidence: after A2, `ro.boot.authorized_kernel=true` disappeared compared with locked stock boot; later bootwork log after A3 attempt confirmed `is_unlocked=1, is_tampered=0`, `ORANGE boot state`, `Skipping verification...`.
- Result: **A2 PASS**; report `701KC_stage4_a2_result.md`.

---

## 8. R — Stock Boot Restore Verification

- Purpose: validate AB clear-WP and BA write inside the WP-protected `boot` partition **before** writing an unsigned/modified boot, and validate restore-to-Android.
- State before R: `devinfo` candidate `e81c…`; `boot` stock `dfae…`.
- Actions:
  - Group-aligned AB clear-WP: `lba=147456, bytes=25165824`; response `0xAC` with matching echo.
  - BA wrote `stage4/restore/701KC_boot_stock.img` (same stock bytes) in 256 × 64 KiB chunks.
  - First-chunk readback + full 16 MiB readback SHA-256 = `dfae7113…812af3`.
  - First BA chunk retry quirk was encountered and solved (1.0 s delay; abort/reconnect/retry).
  - Reboot Android succeeded (ADB `920208309388`, build `102.0.2900`, `sys.boot_completed=1`).
- Result: **R PASS**; report `701KC_stage4_r_result.md`; logs `stage4/logs/r_finish.log`.

---

## 9. A3 Attempt 1 — Failure and Root Cause

### Failure

- A0 candidate `stage4/magisk/candidate/701KC_boot_magisk25_2_candidate.img`
  - SHA-256 `0f964ca776db38acf45172b88ae75c4ff4de038e542144fafa4802d89fe565b1`.
- Written successfully to `boot`, full readback matched candidate; reboot stuck at first screen; no ADB.
- Recovery: restored stock boot with proven R path; Android booted normally.

### Root cause [Confirmed from source and logs]

1. A0 candidate was patched using **Magisk v25.2 scripts/init** but **Magisk v30.7 x86_64 `magiskboot`** (because v25.2 x86_64 magiskboot hung under WSL).
2. Magisk v25.2 `magisk_cpio::backup()` writes **uncompressed** backup entries such as `.backup/init`.
3. Magisk v30.7 `magiskboot` changed backup format to xz-compressed `.backup/init.xz`.
4. Magisk v25.2 `magiskinit` source (`native/jni/init/getinfo.cpp`, `init.cpp`):
   - `backup_init()` returns `/.backup/init.real` if present, otherwise `/.backup/init`.
   - `restore_ramdisk_init()`/`RootFSInit::prepare()` directly `rename()`/restore that path to `/init` with **no xz decompression**.
   - If missing, fallback is `xsymlink("/system/bin/init", "/init")`; Android 5.1 legacy rootfs has no `/system/bin/init` at that stage → boot fails.
5. `bootwork` after failed A3 proved ABOOT was healthy:
   - `use_signed_kernel=1, is_unlocked=1, is_tampered=0`
   - `boot_verifier: Device is in ORANGE boot state`
   - `Device is unlocked! Skipping verification...`
   - `unsigned kernel`
   - `Loading boot image (14374912): start/done` (candidate size)
   - DTB Total entry 137, cmdline correct, `Updating device tree: start/done`, `APPSBL, End`
   - No verification failure / tamper / recovery fallback.
6. Therefore the first-screen hang was after ABOOT handoff, caused by Magisk v25.2 init/backup format mismatch — not AVB, not ABOOT verification, not partition corruption.

---

## 10. A3 Retry — Official On-Device Magisk Manager v25.2 Patch

### Preparation

- Pushed to device `/sdcard/Download/` via ADB (path conversion disabled with `MSYS_NO_PATHCONV=1`):
  - `701KC_boot_stock.img` — 16,777,216 bytes; SHA-256 `dfae7113…812af3`
  - `Magisk-v25.2.apk` — 11,278,270 bytes; SHA-256 `0bdc32918b6ea502dca769b1c7089200da51ea1def170824c2812925b426d509`
- User installed Magisk Manager v25.2 on device and used **Install → Select and Patch a File** with `701KC_boot_stock.img`.
- Device output: `/sdcard/Download/magisk_patched-25200_58zov.img`
  - 14,392,616 bytes
  - SHA-256 `3e75943df683a9df2f7c5821c4cfe7b5e6f50242d4727b83992f3b30c7a7c918`
- Pulled to `stage4/magisk/device_patched/magisk_patched-25200_58zov.img`.
- Built 16 MiB partition-sized image by placing the full Magisk output at offset 0 and zero-padding to 16,777,216 bytes:
  - `stage4/magisk/device_patched/701KC_boot_magisk25_2_ondevice_16MiB.img`
  - SHA-256 `8ff44734e721cd0d424c3890c80d4f86713ed6b7666657c5d10ee713f52fe6ad`

### Offline verification of new patched image [Confirmed]

- Boot header: `ANDROID!`, page 2048, kernel_size 6,866,624, ramdisk_size 916,543, dt/extra 6,604,800.
- `init` = Magisk v25.2 `magiskinit`, SHA-256 `3aea7b18828ff25c9efddf40167f85ccb2458521013f45fb7186df047158d8e8` (matches v25.2 APK file).
- `.backup/init` = 240,008 bytes **uncompressed**, SHA-256 `ad842b68dd20e05a5053f64810b92d5229d2a3c23c5b30060465a5572f0af3d5` (matches stock init).
- `.backup/verity_key` = 524 bytes **uncompressed**, matches stock verity_key.
- **No** `.backup/init.xz` or `.backup/verity_key.xz`.
- `.backup/.rmlist` = `overlay.d\0overlay.d/sbin\0overlay.d/sbin/magisk32.xz\0`.
- `.backup/.magisk` contains `KEEPVERITY=false`, `KEEPFORCEENCRYPT=false`, `PATCHVBMETAFLAG=false`, `RECOVERYMODE=false` and SHA1.
- `overlay.d/sbin/magisk32.xz` decompresses to v25.2 `magisk32` (154,452 bytes).
- `magiskboot unpack`: kernel decompressed SHA-256 `da379c4b505273fdc85cda536a31e35a25fa65d3d7676b6e8cb8cd1b7affdb4b`, extra SHA-256 `304f49d8788084fe491937e8f6385a29f2db0b0662d741987a2dbeb0836e1790`, both identical to stock.

### Write and validation

- Wait: user approved A3 retry; device entered EDL.
- Read-only `edl_strict.py info --execute`: handshake OK, serial `7e6ca40c`, GPT profile OK (41 partitions, 15,269,888 sectors).
- `a3_ab_only.py`:
  - Verified `devinfo` = `e81c…`; current `boot` = stock `dfae…`.
  - AB clear-WP: `lba=147456, bytes=25165824`; response `0xAC` with matching echo.
- `a3_ba_v2.py` (new USB session; automatic first-chunk warmup retry):
  - First chunk attempt 1 timed out as expected; 512 zero-byte abort + reconnect + attempt 2 succeeded.
  - First chunk readback okay.
  - 256 × 64 KiB BA chunks completed; full 16 MiB readback SHA-256 = `8ff44734…fe6ad` (matches target).
  - `devinfo` unchanged `e81c…`.
- User removed microSD and rebooted: Android booted successfully; ADB online, build `102.0.2900`, `sys.boot_completed=1`.
- Logs: `stage4/logs/a3v2_info.log`, `a3v2_ab.log`, `a3v2_ba.log`.

---

## 11. Root Authorization Workaround

### Observed state

- `magiskd` running as root; `/sbin/su -> ./magisk`; `su -v` → `25.2:MAGISKSU`.
- Magisk Manager v25.2 app main activity (`com.topjohnwu.magisk/.ui.MainActivity`) hangs on splash (mask logo); logcat shows resource retrieval warnings:
  - `W/PackageManager: Failure retrieving resources for com.topjohnwu.magisk: Resource ID #0x0`
  - SELinux denials for busybox personality module requests (not fatal to root daemon).
- `SuRequestActivity` itself displays correctly and can grant each individual request.
- User confirmed clicking `GRANT` with "Forever" only grants for that invocation; subsequent `su` requests prompt again.
- Inspection of `/data/adb/magisk.db` showed `policies` table empty after grants; the Manager app failed to persist the "Forever" policy on this device/UI state.

### Permanent shell authorization performed

- Obtained one root session via the normal SuRequest prompt (ADB tap on `GRANT` coordinates).
- Within that root session used Magisk's built-in SQLite applet:
  ```sql
  INSERT OR REPLACE INTO policies (uid,policy,until,logging,notification)
  VALUES (2000,2,0,1,1);
  ```
  - Magisk v25.2 policy enum: `ALLOW=2`; `until=0` means permanent.
- Verified database row:
  - `uid=2000 | policy=2 | until=0 | logging=1 | notification=1`
- After cache refresh (waiting >3 s), verifications:
  - `adb shell su -c id` → `uid=0(root) gid=0(root) context=u:r:magisk:s0`
  - Repeated `su` calls return root without any prompt.
- Temporary helper files/copies removed from `/sdcard` and `/data/local/tmp`.
- Note: policy is stored in `/data/adb/magisk.db`; expected to persist across reboot, but a post-policy reboot has not been separately tested yet.

---

## 12. Current Device State (2026-12-27)

| Item | State |
|---|---|
| Android | Boots normally; `NP701KC`, build `102.0.2900`, `sys.boot_completed=1` |
| `devinfo` | `e81c1ca32c63806a2ce50f5320924ddf8875b0b3cb59fb7b2ebdabfe3022370e` (`is_unlocked=1`, `is_tampered=0`) |
| `boot` | Official Magisk Manager v25.2 on-device patched image padded to 16 MiB; SHA-256 `8ff44734e721cd0d424c3890c80d4f86713ed6b7666657c5d10ee713f52fe6ad` |
| Root | Working; `magiskd` root, `su` 25.2:MAGISKSU; shell permanently allowed in `policies` |
| Magisk Manager UI | Main activity stuck on splash; SuRequestActivity works; UI issue unresolved |
| microSD | Removed from device after boot; keep `NOTPUSH` card safe |
| Full backup | One complete backup on D:; second physical copy still recommended |

Root report: `701KC_stage4_a3_root_success.md`.

---

## 13. What Failed and Why (Summary Table)

| Attempt | Result | Cause / Fix |
|---|---|---|
| Early EDL handshake failures | Fixed | Read complete Sahara packets; serial exchange works |
| Early BA timeouts | Fixed | Wait after BA ready; 512-byte OUT pieces; 64 KiB chunks |
| A2 first attempt BA timeout | Recovered | Boot unchanged; retry with 1.0 s delay succeeded |
| R first attempt BA timeout | Recovered | AB clear succeeded; retry after disconnect succeeded; proved stock boot restore |
| A3 first candidate stuck first screen | Fixed | v30.7 magiskboot wrote `.backup/init.xz`; v25.2 magiskinit expects uncompressed `.backup/init`; rebuild via official on-device Manager v25.2 |
| Magisk Manager v25.2 main UI stuck | Workaround | Permanent ALLOW row inserted in `magisk.db`; root shell works without app UI |
| Magisk "Forever" grant not persisting | Workaround | Direct SQLite policy insert during one root session |

---

## 14. Recovery Procedure (If Boot Is Broken or Device Must Return to Stock)

### Prerequisites

- FAT32 microSD with `NOTPUSH` (`DEVKEYDL`); keep it available.
- Full backup + `stage4/restore/701KC_boot_stock.img` (SHA-256 `dfae…`).
- Host: usbipd-win + WSL Debian with `python3-usb`; project directory `D:/Projects/Kyocera_DIGNO_Keitai_2`.
- SBL1 is intact; recovery path depends on SBL1 reading `NOTPUSH` before loading ABOOT/boot.

### Restore stock `boot` (proven R path)

1. Power off device; remove microSD if it is not the `NOTPUSH` card; insert `NOTPUSH` card; power on → EDL `0482:0a7f`.
2. On host: verify WSL sees `0482:0a7f` (`lsusb`; usbipd attached).
3. Read-only handshake / profile:
   ```bash
   wsl -u root -e bash -lc 'cd /mnt/d/Projects/Kyocera_DIGNO_Keitai_2 && python3 stage4/tools/edl_strict.py info --execute'
   ```
4. Verify state and clear WP in its own session:
   ```bash
   wsl -u root -e bash -lc 'cd /mnt/d/Projects/Kyocera_DIGNO_Keitai_2 && python3 stage4/tools/restore_ab_only.py'
   ```
   - Expects `devinfo` = `e81c…`; accepts current `boot` hashes: stock `dfae…`, old A3 candidate `0f96…`, final on-device patched `8ff4…`.
   - Sends aligned AB `lba=147456, bytes=25165824`; requires `0xAC` echo matching.
   - **If current boot is some other/partial hash, do not blindly proceed; inspect or adapt the check.**
5. In a new session, write stock boot with automatic warmup retry + full readback:
   ```bash
   wsl -u root -e bash -lc 'cd /mnt/d/Projects/Kyocera_DIGNO_Keitai_2 && python3 stage4/tools/restore_ba.py'
   ```
   - Writes 256 × 64 KiB chunks of `stage4/restore/701KC_boot_stock.img`.
   - First-chunk timeout is handled: 512 zero abort → reconnect → retry.
   - Final readback must equal `dfae7113…812af3`.
6. Remove `NOTPUSH` microSD; power-cycle; verify Android boot and ADB:
   ```bash
   adb -s 920208309388 shell 'getprop ro.product.model; getprop ro.build.display.id; getprop sys.boot_completed'
   ```

### Optional: restore stock `devinfo`

- Only if desired to relock/return bootloader state to stock (`is_unlocked=0`).
- `stage4/restore/701KC_devinfo_stock.img` SHA-256 `998a4d2f…f6c08d95`.
- `devinfo` is outside the SBL1 WP range; A2 proved direct BA write + readback works without clear-WP. Use the same BA timing/warmup rules; do not touch other partitions.
- Restoring stock boot first is sufficient to recover Android; relocking `devinfo` is a separate decision.

### Critical warnings

- Never write GPT, SBL1, ABOOT, `config`, or `chkcode`.
- Never use original `kyocera-edl` `flash --full`, `erase`, or raw AB 7.8 GB clear commands.
- Keep `NOTPUSH` trigger available; without SD trigger, confirmed recovery path is EDL only via this mechanism (PBL 9008/Firehose not confirmed).
- Make a second physical copy of the full backup.

---

## 15. Open Issues and Residual Risks

1. **Magisk Manager v25.2 main UI stuck on splash** — root daemon and SuRequest work; app management UI is unusable. Possible causes: app resource/UI compatibility with Android 5.1/Kyocera; unresolved.
2. **"Forever" grant persistence bug** — worked around by writing `policies` row for UID 2000. Other app UIDs will still prompt; Manager UI unavailable to grant them persistently.
3. **Policy persistence across reboot not separately re-tested** — `/data/adb/magisk.db` row should persist; verify after next reboot if needed.
4. **One full backup copy only** — no official firmware; duplicate to second physical disk and verify SHA-256.
5. **boot0/boot1/RPMB not backed up** — User Area backup cannot restore them; boot0/boot1 hidden by kernel `MMC_CAP2_BOOTPART_NOACC`; RPMB requires key.
6. **PBL 9008 / Firehose not confirmed** — recovery assumes intact SBL1 + SD `NOTPUSH`.
7. **WP group alignment hazard** — any future boot write must use aligned AB range `lba=147456, bytes=25165824`; never exact boot range.
8. **Magisk version 25.2** is the last Lollipop-supporting official release; do not update Manager to newer version (min Android 6.0 for v26+).
9. **Manager v25.2 APK remains in Downloads** and patched/stock images remain in device Download; keep if useful or remove later.

---

## 16. Artifact Index

### Primary reports

- `701KC_stage4_complete_workflow_EN.md` — this document
- `701KC_stage4_a3_root_success.md`
- `701KC_stage4_a3_boot_trial_result.md`
- `701KC_stage4_a3_precheck.md`
- `701KC_stage4_r_result.md`
- `701KC_stage4_a2_result.md`
- `701KC_stage4_a1_result.md`
- `701KC_stage4_plan.md`
- `701KC_stage4_source_analysis.md`
- `701KC_stage4_a0_static_findings.md`
- `701KC_stage4_cve_kyopwna_research.md`
- `701KC_stage3_report.md`, `701KC_stage3_bootchain_a.md`, `701KC_stage3_edl_b.md`, `701KC_stage3_history_c.md`
- `701KC_stage2_backup_report.md`
- `701KC_hardware_report.md`, `701KC_system_report.md`, `701KC_partition_map.md`

### Backup / restore images

- `backups/701KC_full_emmc_20261225.img` (SHA-256 `e03ae32c…8f23d`)
- `stage4/restore/701KC_boot_stock.img` (`dfae7113…812af3`)
- `stage4/restore/701KC_devinfo_stock.img` (`998a4d2f…f6c08d95`)
- `stage4/devinfo/candidate/701KC_devinfo_unlocked_candidate.img` (`e81c1ca3…022370e`)
- `stage4/magisk/candidate/701KC_boot_magisk25_2_candidate.img` (old bad candidate, `0f964ca7…fe565b1` — **do not use**)
- `stage4/magisk/device_patched/magisk_patched-25200_58zov.img` (device output, `3e75943d…c918`)
- `stage4/magisk/device_patched/701KC_boot_magisk25_2_ondevice_16MiB.img` (final flashable, `8ff44734…fe6ad`)

### Key logs

- `stage4/logs/a1_probe.log`
- `stage4/logs/a2_run.log`, `a2_run2.log`
- `stage4/logs/r_run.log`, `r_finish.log`
- `stage4/logs/a3_run.log`, `a3_ba.log`, `a3_ba2.log`
- `stage4/logs/a3_ab.log`, `a3v2_info.log`, `a3v2_ab.log`, `a3v2_ba.log`
- `stage4/logs/bootwork_after_a3.img` (16 MiB read-only dump; SHA-256 `41acb04d…c457ab`)
- `stage4/logs/restore_info.log`, `restore_ab.log`, `restore_ba.log`
- `stage4/logs/root_dump.txt`, `grant_out.txt`, `su_id_try2.txt`
- `stage4/logs/magisk.db` (snapshot analyzed; policy row was added afterward on device)

### Useful scripts (`stage4/tools/`)

- `edl_strict.py` — strict EDL read/write helper; do **not** use its `write-partition --clear-wp` for boot without group-aligned AB (use dedicated scripts below for boot).
- `a3_ab_only.py` — verify state + group-aligned AB clear-WP only.
- `a3_ba_v2.py` — write final official on-device patched boot (with warmup retry, full readback).
- `restore_ab_only.py` — verify state + group-aligned AB clear-WP for restore.
- `restore_ba.py` — write stock boot with warmup retry + full readback.
- `dump_bootwork.py` — read-only dump of bootwork after handshake.
- `r_restore_test.py`, `r_finish.py` — R verification scripts.
- `a1_probe_run.py`, `a2_write.py`, `r_finish.py` — successful A1/A2/R scripts.
- `test_edl_strict_mock.py` — mock USB protocol tests (updated for fixed BA format; all PASS).
- Historical/earlier scripts (`run_a1.py`, `a1_recover.py`, `a1_probe_run.py`, `a3_write_boot.py`, `restore_stock.py` if present) are retained for audit; use the final scripts listed above for current state.

---

## 17. Quick Command Reference (Host, Final State)

```bash
# Verify device current normal Android state
adb -s 920208309388 shell 'getprop ro.product.model; getprop ro.build.display.id; getprop sys.boot_completed'

# Verify root without prompt (after policy fix)
adb -s 920208309388 shell 'su -v; su -c id'

# Aligned AB + stock boot restore (EDL command mode after info handshake)
python3 stage4/tools/edl_strict.py info --execute
python3 stage4/tools/restore_ab_only.py
python3 stage4/tools/restore_ba.py

# On-device patched boot reflash (A3 v2)
python3 stage4/tools/a3_ab_only.py
python3 stage4/tools/a3_ba_v2.py

# Read-only bootwork dump
python3 stage4/tools/edl_strict.py info --execute
python3 stage4/tools/dump_bootwork.py
```

Note for WSL: run from `/mnt/d/Projects/Kyocera_DIGNO_Keitai_2`; Windows ADB path conversion issue: set `MSYS_NO_PATHCONV=1` in Git Bash when using `/sdcard/...` paths.

---

## 18. Evidence Summary Table

| Claim | Status |
|---|---|
| SD `NOTPUSH` triggers Kyocera EDL `0482:0a7f` | [Confirmed] |
| Full User Area backup valid and re-dump verified except bootwork logs | [Confirmed] |
| A1 logwork reversible write/readback/restore | [Confirmed] |
| A2 devinfo `+0x10=1` written/readback verified and stock boot still boots | [Confirmed] |
| ABOOT `is_unlocked=1` skips legacy boot verification | [Confirmed static; bootwork runtime confirms ORANGE/skip/unsigned kernel] |
| Android 5.1.1 has no AVB | [Confirmed] |
| Boot WP spans 3 groups; aligned AB clear required | [Confirmed by R/A3 runtime path; static WP alignment explains hazard] |
| R stock boot restore path works and boots Android | [Confirmed] |
| A3 v1 failure cause = v30.7 magiskboot `.backup/init.xz` vs v25.2 magiskinit expecting `.backup/init` | [Confirmed source + candidate + logs] |
| Official on-device Magisk v25.2 patch contains correct uncompressed `.backup/init` | [Confirmed offline] |
| Final A3 v2 patched boot written and full readback hash matches | [Confirmed] |
| Android boots with final patched boot | [Confirmed] |
| Magisk root daemon and su work | [Confirmed] |
| Shell permanent authorization via magisk.db policy row | [Confirmed] |
| Magisk Manager v25.2 main UI stuck on splash | [Confirmed observation; cause unresolved] |
| Policy persistence across reboot | [Highly likely; not separately re-tested after policy insert] |
| PBL 9008/Firehose recovery available | [Unconfirmed / not relied upon] |

---

*End of document.*
