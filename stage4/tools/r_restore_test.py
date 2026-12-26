#!/usr/bin/env python3
"""R: stock boot restore verification for 701KC.

Sends group-aligned AB clear-WP (lba 147456, 24 MiB = 3 WP groups covering
boot over its 3 groups), then BA-writes the exact stock boot image to boot
(lba 151552, 32768 sectors) and verifies first chunk + full 16 MiB readback.
No writes outside boot; no A5 erase; no reset.

Run after fresh EDL handshake has been performed (device in command mode):
    python3 stage4/tools/r_restore_test.py --attach-command
Dry run (no USB):
    python3 stage4/tools/r_restore_test.py --dry-run
"""

import hashlib
import os
import struct
import sys
import time
import traceback

import usb
import usb.util

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import edl_strict as es  # noqa: E402

STOCK_BOOT = os.path.join(HERE, "..", "restore", "701KC_boot_stock.img")
STOCK_BOOT_SHA = "dfae71137bf12b4ff678e9835ecbdcb841997a9b6bb6555c91f336b7f0812af3"
DEVINFO_CAND_SHA = "e81c1ca32c63806a2ce50f5320924ddf8875b0b3cb59fb7b2ebdabfe3022370e"

BOOT_LBA = 151552
BOOT_SECTORS = 32768
BOOT_BYTES = BOOT_SECTORS * 512  # 16 MiB
WP_GROUP_SECTORS = 0x4000        # 8 MiB (SBL1 bootwork log)
AB_CLEAR_LBA = 147456            # 0x24000 (aligned)
AB_CLEAR_SECTORS = 0xC000        # 49152 sectors = 3 groups
AB_CLEAR_BYTES = AB_CLEAR_SECTORS * 512  # 25,165,824

CHUNK_SECTORS = 128  # 64 KiB
READY_DELAY = 0.5
OUT_PIECE = 512


def sha256_bytes(data):
    return hashlib.sha256(data).hexdigest()


def attach_existing():
    d = usb.core.find(idVendor=es.VID, idProduct=es.PID)
    if d is None:
        raise es.EdlError("701KC EDL device not found")
    try:
        cfg = d.get_active_configuration()
    except usb.core.USBError:
        d.set_configuration()
        cfg = d.get_active_configuration()
    intf = None
    for itf in cfg:
        if itf.bInterfaceClass == 0x02:
            intf = itf
            break
    if intf is None:
        raise es.EdlError("CDC interface not found")
    try:
        usb.util.claim_interface(d, intf.bInterfaceNumber)
    except usb.core.USBError as e:
        print(f"[warn] claim interface: {e}", file=sys.stderr, flush=True)
    ep_in = ep_out = None
    for ep in intf:
        dr = usb.util.endpoint_direction(ep.bEndpointAddress)
        if dr == usb.util.ENDPOINT_IN:
            ep_in = ep
        elif dr == usb.util.ENDPOINT_OUT:
            ep_out = ep
    if ep_in is None or ep_out is None:
        raise es.EdlError("bulk endpoints not found")
    s = es.Sahara(True)
    s.dev, s.ep_in, s.ep_out = d, ep_in, ep_out
    s.max_pkt = ep_in.wMaxPacketSize or 512
    return s


def read16(s, timeout_ms):
    try:
        data = bytes(s.ep_in.read(512, timeout=timeout_ms))
    except Exception as e:
        raise es.EdlError(f"read response failed: {e}")
    if len(data) < 16:
        raise es.EdlError(f"short response: {data.hex()}")
    return data[:16]


def ab_clear_wp(s, lba, byte_count):
    s.write_all(struct.pack("<IIII", 0xAB, 16, lba, byte_count))
    resp = read16(s, 15000)
    cmd, ln, p2, p3 = struct.unpack_from("<IIII", resp, 0)
    print(f"[AB] clear-wp req lba={lba} bytes={byte_count} resp={resp.hex()}", flush=True)
    if cmd == 0x04:
        raise es.EdlError(f"AB clear-wp rejected: status=0x{p3:x}")
    if cmd != 0xAC or ln != 16:
        raise es.EdlError(f"AB unexpected response: {resp.hex()}")
    if p2 != lba or p3 != byte_count:
        print(f"[AB][warn] echo differs: lba={p2} bytes={p3} (expected {lba}, {byte_count})", flush=True)
    else:
        print("[AB] echo matches request", flush=True)


def ba_send(s, lba, data, label):
    sectors = len(data) // 512
    s.write_all(struct.pack("<IIII", 0xBA, 16, lba, sectors))
    ready = read16(s, 15000)
    cmd, ln, p2, p3 = struct.unpack("<IIII", ready)
    print(f"[BA] {label} req lba={lba} sectors={sectors} ready={ready.hex()}", flush=True)
    if cmd != 0x04 or ln != 16 or p3 != 0:
        raise es.EdlError(f"BA ready mismatch: {ready.hex()}")
    time.sleep(READY_DELAY)
    sent = 0
    t0 = time.time()
    while sent < len(data):
        piece = data[sent:sent + OUT_PIECE]
        try:
            n = s.ep_out.write(piece, timeout=30000)
        except Exception as e:
            raise es.EdlError(f"BA OUT failed at {sent}/{len(data)}: {e}")
        if not n:
            raise es.EdlError(f"BA OUT returned 0 at {sent}/{len(data)}")
        sent += n
    done = read16(s, 60000)
    c2, l2, q2, q3 = struct.unpack("<IIII", done)
    print(f"[BA] {label} sent={sent} in {time.time()-t0:.2f}s done={done.hex()}", flush=True)
    if c2 != 0xBB or l2 != 16:
        raise es.EdlError(f"BA completion mismatch: {done.hex()}")


def dry_run():
    print("[R][DRY-RUN] stock boot restore verification plan:")
    print(f"  image={os.path.normpath(STOCK_BOOT)}")
    print(f"  expected size={BOOT_BYTES} sha256={STOCK_BOOT_SHA}")
    print(f"  AB clear-WP: lba={AB_CLEAR_LBA} bytes={AB_CLEAR_BYTES} (sectors={AB_CLEAR_SECTORS}, groups=3)")
    print(f"  BA write: lba={BOOT_LBA} sectors={BOOT_SECTORS} bytes={BOOT_BYTES}")
    print(f"  BA chunks={BOOT_BYTES // (CHUNK_SECTORS*512)} x {CHUNK_SECTORS*512} bytes; ready delay={READY_DELAY}s; OUT piece={OUT_PIECE}")
    print(f"  expected devinfo candidate sha256={DEVINFO_CAND_SHA}")
    if os.path.exists(STOCK_BOOT):
        data = open(STOCK_BOOT, "rb").read()
        h = sha256_bytes(data)
        print(f"  file check: len={len(data)} sha256={h} match={h==STOCK_BOOT_SHA and len(data)==BOOT_BYTES}")
    else:
        print("  file check: MISSING")
    print("DRY-RUN ONLY: no USB, no write performed.")
    return 0


def main():
    if "--dry-run" in sys.argv[1:]:
        return dry_run()
    if "--attach-command" not in sys.argv[1:]:
        print("Use --dry-run or --attach-command (after fresh EDL handshake).", flush=True)
        return 2
    print("[R] attaching to existing EDL command mode...", flush=True)
    s = attach_existing()
    try:
        boot = open(STOCK_BOOT, "rb").read()
        if len(boot) != BOOT_BYTES or sha256_bytes(boot) != STOCK_BOOT_SHA:
            raise es.EdlError("stock boot restore file size/hash mismatch")
        if not (AB_CLEAR_LBA % WP_GROUP_SECTORS == 0 and AB_CLEAR_SECTORS % WP_GROUP_SECTORS == 0):
            raise es.EdlError("AB clear range is not WP-group aligned")
        if not (AB_CLEAR_LBA <= BOOT_LBA and BOOT_LBA + BOOT_SECTORS <= AB_CLEAR_LBA + AB_CLEAR_SECTORS):
            raise es.EdlError("AB clear range does not fully cover boot")

        raw = s.read_gpt_raw()
        parts = es.parse_profile_from_gpt(raw)
        print(f"[INFO] profile OK: {len(parts)} partitions", flush=True)

        lba_d, sectors_d, _ = es.WHITELIST["devinfo"]
        devinfo = s.read_range(lba_d, sectors_d)
        dev_sha = sha256_bytes(devinfo)
        print(f"[R] devinfo sha256={dev_sha}", flush=True)
        if dev_sha != DEVINFO_CAND_SHA:
            raise es.EdlError(f"devinfo is not expected A2 candidate: {dev_sha}")

        cur_boot = s.read_range(BOOT_LBA, BOOT_SECTORS)
        cur_sha = sha256_bytes(cur_boot)
        print(f"[R] current boot sha256={cur_sha}", flush=True)
        if cur_sha != STOCK_BOOT_SHA:
            raise es.EdlError(f"current boot is not stock: {cur_sha}")

        ab_clear_wp(s, AB_CLEAR_LBA, AB_CLEAR_BYTES)
        time.sleep(0.2)

        cs_bytes = CHUNK_SECTORS * 512
        nchunks = (len(boot) + cs_bytes - 1) // cs_bytes
        cur_lba = BOOT_LBA
        done_off = 0
        idx = 0
        while done_off < len(boot):
            idx += 1
            chunk = boot[done_off:done_off + cs_bytes]
            ba_send(s, cur_lba, chunk, f"stock-boot {idx}/{nchunks}")
            if idx == 1:
                got = s.read_range(BOOT_LBA, len(chunk) // 512)
                if got != chunk:
                    raise es.EdlError("first chunk readback mismatch")
                print(f"[VERIFY] first chunk readback OK sha={sha256_bytes(got)}", flush=True)
            cur_lba += len(chunk) // 512
            done_off += len(chunk)

        back = s.read_range(BOOT_LBA, BOOT_SECTORS)
        back_sha = sha256_bytes(back)
        print(f"[R] boot full readback sha256={back_sha}", flush=True)
        if back_sha != STOCK_BOOT_SHA:
            raise es.EdlError(f"boot readback mismatch: {back_sha}")
        print("[R] PASS: stock boot written and verified; boot partition unchanged in content", flush=True)
        print("[R] device left in EDL command mode (no reset); remove microSD then power-cycle", flush=True)
        return 0
    except Exception as e:
        print(f"[R] FAILED: {e}", flush=True)
        traceback.print_exc()
        return 1
    finally:
        try:
            s.close(reset=False)
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(main())
