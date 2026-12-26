#!/usr/bin/env python3
"""A3: write Magisk v25.2 patched boot candidate to 701KC boot partition.

Approved by user 2026-12-26. Uses verified R sequence:
- attach existing EDL command mode
- verify GPT, devinfo == A2 candidate, boot == stock
- group-aligned AB clear-WP: lba=147456, bytes=25165824 (3 groups)
- BA write candidate boot (16 MiB, 64 KiB chunks, ready delay 1.0s, 512B OUT)
- first chunk readback + full 16 MiB readback == candidate SHA-256
No erase; no writes outside boot; no reset.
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

CAND_BOOT = os.path.join(HERE, "..", "magisk", "candidate", "701KC_boot_magisk25_2_candidate.img")
CAND_SHA = "0f964ca776db38acf45172b88ae75c4ff4de038e542144fafa4802d89fe565b1"
STOCK_SHA = "dfae71137bf12b4ff678e9835ecbdcb841997a9b6bb6555c91f336b7f0812af3"
DEVINFO_CAND_SHA = "e81c1ca32c63806a2ce50f5320924ddf8875b0b3cb59fb7b2ebdabfe3022370e"

BOOT_LBA = 151552
BOOT_SECTORS = 32768
BOOT_BYTES = BOOT_SECTORS * 512
AB_CLEAR_LBA = 147456
AB_CLEAR_BYTES = 25165824
CHUNK_SECTORS = 128
READY_DELAY = 1.0
AB_POST_DELAY = 0.5
OUT_PIECE = 512


def sha(data):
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
    done = read16(s, 20000)
    c2, l2, q2, q3 = struct.unpack("<IIII", done)
    print(f"[BA] {label} sent={sent} in {time.time()-t0:.2f}s done={done.hex()}", flush=True)
    if c2 != 0xBB or l2 != 16:
        raise es.EdlError(f"BA completion mismatch: {done.hex()}")


def main():
    print("[A3] attaching to existing EDL command mode...", flush=True)
    s = attach_existing()
    try:
        boot = open(CAND_BOOT, "rb").read()
        if len(boot) != BOOT_BYTES or sha(boot) != CAND_SHA:
            raise es.EdlError("Magisk candidate size/hash mismatch")
        raw = s.read_gpt_raw()
        parts = es.parse_profile_from_gpt(raw)
        print(f"[INFO] profile OK: {len(parts)} partitions", flush=True)

        dl, ds, _ = es.WHITELIST["devinfo"]
        dh = sha(s.read_range(dl, ds))
        print(f"[A3] devinfo sha={dh}", flush=True)
        if dh != DEVINFO_CAND_SHA:
            raise es.EdlError("devinfo is not A2 unlocked candidate")

        cur = s.read_range(BOOT_LBA, BOOT_SECTORS)
        cur_sha = sha(cur)
        print(f"[A3] current boot sha={cur_sha}", flush=True)
        if cur_sha != STOCK_SHA:
            raise es.EdlError("current boot is not stock; refusing A3")

        ab_clear_wp(s, AB_CLEAR_LBA, AB_CLEAR_BYTES)
        time.sleep(AB_POST_DELAY)

        cs_bytes = CHUNK_SECTORS * 512
        nchunks = len(boot) // cs_bytes
        lba = BOOT_LBA
        off = 0
        idx = 0
        while off < len(boot):
            idx += 1
            chunk = boot[off:off + cs_bytes]
            ba_send(s, lba, chunk, f"magisk-boot {idx}/{nchunks}")
            if idx == 1:
                got = s.read_range(BOOT_LBA, CHUNK_SECTORS)
                if got != chunk:
                    raise es.EdlError("first chunk readback mismatch")
                print(f"[VERIFY] first chunk readback OK sha={sha(got)}", flush=True)
            lba += len(chunk) // 512
            off += len(chunk)

        back = s.read_range(BOOT_LBA, BOOT_SECTORS)
        bh = sha(back)
        print(f"[A3] boot full readback sha={bh}", flush=True)
        if bh != CAND_SHA:
            raise es.EdlError(f"boot readback mismatch: {bh} != {CAND_SHA}")
        print("[A3] PASS: Magisk v25.2 candidate written and full 16 MiB readback verified", flush=True)
        print("[A3] device left in EDL command mode; remove microSD then power-cycle", flush=True)
        return 0
    except Exception as e:
        print(f"[A3] FAILED: {e}", flush=True)
        traceback.print_exc()
        return 1
    finally:
        try:
            s.close(reset=False)
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(main())
