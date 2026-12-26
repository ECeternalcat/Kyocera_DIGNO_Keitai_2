#!/usr/bin/env python3
"""Restore step 1: verify state and send aligned AB clear-WP in its own session."""

import hashlib
import os
import struct
import sys
import traceback

import usb
import usb.util

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import edl_strict as es  # noqa: E402

STOCK_SHA = "dfae71137bf12b4ff678e9835ecbdcb841997a9b6bb6555c91f336b7f0812af3"
CAND_SHA = "0f964ca776db38acf45172b88ae75c4ff4de038e542144fafa4802d89fe565b1"
FINAL_SHA = "8ff44734e721cd0d424c3890c80d4f86713ed6b7666657c5d10ee713f52fe6ad"
DEVINFO_CAND_SHA = "e81c1ca32c63806a2ce50f5320924ddf8875b0b3cb59fb7b2ebdabfe3022370e"
BOOT_LBA = 151552
BOOT_SECTORS = 32768
AB_CLEAR_LBA = 147456
AB_CLEAR_BYTES = 25165824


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
    intf = next((itf for itf in cfg if itf.bInterfaceClass == 0x02), None)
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


def main():
    print("[RESTORE-AB] attaching to existing EDL command mode...", flush=True)
    s = attach_existing()
    try:
        raw = s.read_gpt_raw()
        parts = es.parse_profile_from_gpt(raw)
        print(f"[RESTORE-AB] profile OK: {len(parts)} partitions", flush=True)
        dl, ds, _ = es.WHITELIST["devinfo"]
        dh = sha(s.read_range(dl, ds))
        print(f"[RESTORE-AB] devinfo sha={dh}", flush=True)
        if dh != DEVINFO_CAND_SHA:
            raise es.EdlError("devinfo is not A2 candidate")
        bh = sha(s.read_range(BOOT_LBA, BOOT_SECTORS))
        print(f"[RESTORE-AB] current boot sha={bh}", flush=True)
        if bh not in (CAND_SHA, FINAL_SHA, STOCK_SHA):
            raise es.EdlError(f"current boot is unexpected hash: {bh}")
        s.write_all(struct.pack("<IIII", 0xAB, 16, AB_CLEAR_LBA, AB_CLEAR_BYTES))
        resp = read16(s, 15000)
        cmd, ln, p2, p3 = struct.unpack_from("<IIII", resp, 0)
        print(f"[AB] req lba={AB_CLEAR_LBA} bytes={AB_CLEAR_BYTES} resp={resp.hex()}", flush=True)
        if cmd == 0x04:
            raise es.EdlError(f"AB rejected: status=0x{p3:x}")
        if cmd != 0xAC or ln != 16:
            raise es.EdlError(f"AB unexpected response: {resp.hex()}")
        if p2 != AB_CLEAR_LBA or p3 != AB_CLEAR_BYTES:
            raise es.EdlError(f"AB echo mismatch: lba={p2} bytes={p3}")
        print("[AB] echo matches request", flush=True)
        print("[RESTORE-AB] PASS: WP cleared for aligned 3-group range; closing session", flush=True)
        return 0
    except Exception as e:
        print(f"[RESTORE-AB] FAILED: {e}", flush=True)
        traceback.print_exc()
        return 1
    finally:
        try:
            s.close(reset=False)
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(main())
