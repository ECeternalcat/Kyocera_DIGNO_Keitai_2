#!/usr/bin/env python3
"""A2: write devinfo candidate (+0x10=1) using verified A1 BA sequencing.

Requires device already in Sahara command mode (or run after fresh handshake via
edl_strict if needed). Writes devinfo only; no --clear-wp; verifies first chunk
immediately and full readback SHA-256 at end.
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

CAND_PATH = os.path.join(HERE, "..", "devinfo", "candidate", "701KC_devinfo_unlocked_candidate.img")
ORIG_SHA = "998a4d2f8de74c91ae3b045a3ceaa2a4ec653343b0a466039e1afa21f6c08d95"
CAND_SHA = "e81c1ca32c63806a2ce50f5320924ddf8875b0b3cb59fb7b2ebdabfe3022370e"
CHUNK_SECTORS = 128        # 64 KiB
READY_DELAY = 0.5
OUT_PIECE = 512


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
    return done


def main():
    print("[A2] attaching to existing EDL command mode...", flush=True)
    s = attach_existing()
    try:
        cand = open(CAND_PATH, "rb").read()
        if hashlib.sha256(cand).hexdigest() != CAND_SHA:
            raise es.EdlError("candidate file hash mismatch")
        lba, sectors, _ = es.WHITELIST["devinfo"]
        if len(cand) != sectors * 512:
            raise es.EdlError("candidate size mismatch")

        raw = s.read_gpt_raw()
        parts = es.parse_profile_from_gpt(raw)
        print(f"[INFO] profile OK: {len(parts)} partitions", flush=True)

        cur = s.read_range(lba, sectors)
        cur_sha = hashlib.sha256(cur).hexdigest()
        print(f"[A2] current devinfo sha256={cur_sha}", flush=True)
        if cur_sha != ORIG_SHA:
            raise es.EdlError("current devinfo is not original; refusing to write")

        # safe no-data BA probe (does not write)
        ba_send(s, lba, b"", "probe-sectors0")

        cs_bytes = CHUNK_SECTORS * 512
        total = len(cand)
        nchunks = (total + cs_bytes - 1) // cs_bytes
        cur_lba = lba
        done_off = 0
        idx = 0
        while done_off < total:
            idx += 1
            chunk = cand[done_off:done_off + cs_bytes]
            ba_send(s, cur_lba, chunk, f"devinfo {idx}/{nchunks}")
            if idx == 1:
                got = s.read_range(lba, len(chunk) // 512)
                if got != chunk:
                    raise es.EdlError(
                        f"first chunk readback mismatch: got {hashlib.sha256(got).hexdigest()}"
                    )
                print(f"[VERIFY] first chunk readback OK sha={hashlib.sha256(got).hexdigest()}", flush=True)
            cur_lba += len(chunk) // 512
            done_off += len(chunk)

        back = s.read_range(lba, sectors)
        back_sha = hashlib.sha256(back).hexdigest()
        print(f"[A2] devinfo readback sha256={back_sha}", flush=True)
        if back_sha != CAND_SHA:
            raise es.EdlError(f"final devinfo readback mismatch: {back_sha} != {CAND_SHA}")
        print("[A2] PASS: devinfo written and verified (+0x10=1)", flush=True)
        print("[A2] device left in EDL command mode (no reset); remove microSD then power-cycle", flush=True)
        return 0
    except Exception as e:
        print(f"[A2] FAILED: {e}", flush=True)
        traceback.print_exc()
        return 1
    finally:
        try:
            s.close(reset=False)
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(main())
