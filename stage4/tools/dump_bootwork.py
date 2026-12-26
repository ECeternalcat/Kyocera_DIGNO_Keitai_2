#!/usr/bin/env python3
"""Read-only dump of 701KC bootwork partition (LBA 15115264, 32768 sectors).

Run after fresh EDL handshake (e.g. edl_strict.py info --execute) with device
in Sahara command mode. No writes, no reset.
"""

import hashlib
import os
import sys

import usb
import usb.util

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import edl_strict as es  # noqa: E402

BOOTWORK_LBA = 15115264
BOOTWORK_SECTORS = 32768
OUT = os.path.join(HERE, "..", "logs", "bootwork_after_a3.img")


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


def main():
    print("[DUMP] attaching to existing EDL command mode...", flush=True)
    s = attach_existing()
    try:
        raw = s.read_gpt_raw()
        parts = es.parse_profile_from_gpt(raw)
        print(f"[DUMP] profile OK: {len(parts)} partitions", flush=True)
        data = s.read_range(BOOTWORK_LBA, BOOTWORK_SECTORS)
        h = hashlib.sha256(data).hexdigest()
        with open(OUT, "wb") as f:
            f.write(data)
        print(f"[DUMP] wrote {len(data)} bytes -> {OUT} sha256={h}", flush=True)
        return 0
    except Exception as e:
        print(f"[DUMP] FAILED: {e}", flush=True)
        return 1
    finally:
        try:
            s.close(reset=False)
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(main())
