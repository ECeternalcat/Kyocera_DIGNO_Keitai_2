#!/usr/bin/env python3
"""Probe BA write path safely, restore logwork zeros, then run approved A1 test.

All writes are logwork only, no --clear-wp. BA data is sent in single 512-byte
bulk-OUT transfers without a trailing ZLP, to avoid large usbipd/vhci OUT URBs.
"""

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

BA_CHUNK_SECTORS = 128      # 64 KiB per BA request
OUT_PIECE = 512             # one USB full-speed/high-speed bulk packet
OUT_TIMEOUT_MS = 30000
DONE_TIMEOUT_MS = 60000


def attach_existing():
    """Attach to a Sahara instance already in command mode (no handshake)."""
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
        raise es.EdlError(f"read completion failed: {e}")
    if len(data) < 16:
        raise es.EdlError(f"short completion packet: {data.hex()}")
    return data[:16]


def ba_send(s, lba, data, label=""):
    """Send BA request + raw data, expect ready 0x04 and completion 0xBB."""
    if len(data) % 512:
        raise es.EdlError("BA data not 512 aligned")
    sectors = len(data) // 512
    s.write_all(struct.pack("<IIII", 0xBA, 16, lba, sectors))
    ready = read16(s, 15000)
    cmd, ln, p2, p3 = struct.unpack("<IIII", ready)
    print(f"[BA] {label} req lba={lba} sectors={sectors} ready={ready.hex()}", flush=True)
    if cmd != 0x04 or ln != 16 or p3 != 0:
        raise es.EdlError(f"BA ready mismatch: {ready.hex()}")
    # SBL1 sends ready just before it queues its USB RX request. Sending data
    # immediately lets usbipd/vhci accept and lose it (SBL then sees 0 bytes /
    # invalid reception length). Wait briefly so RX is armed.
    time.sleep(0.2)
    sent = 0
    t0 = time.time()
    while sent < len(data):
        piece = data[sent:sent + OUT_PIECE]
        try:
            n = s.ep_out.write(piece, timeout=OUT_TIMEOUT_MS)
        except Exception as e:
            raise es.EdlError(f"BA OUT failed at {sent}/{len(data)}: {e}")
        if not n:
            raise es.EdlError(f"BA OUT returned 0 at {sent}/{len(data)}")
        sent += n
    print(f"[BA] {label} sent={sent} bytes in {time.time()-t0:.3f}s; waiting 0xBB", flush=True)
    done = read16(s, DONE_TIMEOUT_MS)
    c2, l2, p2, p3 = struct.unpack("<IIII", done)
    print(f"[BA] {label} done={done.hex()}", flush=True)
    # This 701KC SBL1 returns a fixed p2=7,p3=0 in BA/BB packets rather than
    # echoing lba/sectors (the shared packet buffer was overwritten by ready).
    # The authoritative success check is cmd=0xBB, len=16 plus readback.
    if c2 != 0xBB or l2 != 16:
        raise es.EdlError(
            f"BA completion mismatch: got {done.hex()}, expected cmd=0xBB len=16"
        )
    return done


def read_verify(s, lba, expected, label):
    got = s.read_range(lba, len(expected) // 512)
    if got != expected:
        raise es.EdlError(
            f"readback mismatch {label}: sha={es.sha256(got)} expected={es.sha256(expected)}"
        )
    print(f"[VERIFY] {label}: {len(expected)} bytes OK sha={es.sha256(got)}", flush=True)


def main():
    if "--attach-command" in sys.argv[1:]:
        print("[P] attaching to existing EDL command mode (no handshake)...", flush=True)
        s = attach_existing()
    else:
        print("[P] waiting for fresh 701KC EDL 0482:0a7f (up to 900s)...", flush=True)
        s = None
        deadline = time.time() + 900
        last = None
        while time.time() < deadline:
            cand = None
            try:
                cand = es.Sahara(True)
                cand.connect(timeout=4.0)
                s = cand
                print("[P] connected + handshake OK", flush=True)
                break
            except Exception as e:
                last = e
                if cand is not None:
                    try:
                        cand.close(reset=False)
                    except Exception:
                        pass
                time.sleep(0.4)
        if s is None:
            print(f"[P] FAILED: no EDL handshake within 900s ({last})", flush=True)
            return 2

    try:
        lba, sectors, zero_sha = es.WHITELIST["logwork"]
        raw = s.read_gpt_raw()
        parts = es.parse_profile_from_gpt(raw)
        print(f"[INFO] profile OK: {len(parts)} partitions; disk sectors {es.DISK_SECTORS}", flush=True)

        cur = s.read_range(lba, sectors)
        cur_sha = es.sha256(cur)
        print(f"[P] current logwork sha256={cur_sha} (zeros={zero_sha})", flush=True)

        # Probe 0: BA request with 0 sectors, no data -> should return BB immediately.
        ba_send(s, lba, b"", "probe-sectors0")

        # Probe 1: 512 bytes zeros to sector 0 (already zero) -> tests single-packet OUT.
        ba_send(s, lba, bytes(512), "probe-1-sector-zeros")
        read_verify(s, lba, bytes(512), "probe-1-sector zeros")

        # Probe 2: 64 KiB zeros via 512-byte OUT writes -> tests BA chunk/data stream.
        ba_send(s, lba, bytes(BA_CHUNK_SECTORS * 512), "probe-64KiB-zeros")
        read_verify(s, lba, bytes(BA_CHUNK_SECTORS * 512), "probe-64KiB zeros")

        print("[P] probes passed", flush=True)
        zeros = bytes(sectors * 512)
        cs_bytes = BA_CHUNK_SECTORS * 512
        total = len(zeros)
        nchunks = (total + cs_bytes - 1) // cs_bytes
        if cur_sha != zero_sha:
            print("[P] logwork was not zeros; restoring entire logwork to zeros first", flush=True)
            cur_lba = lba
            done = 0
            idx = 0
            while done < total:
                idx += 1
                chunk = zeros[done:done + cs_bytes]
                ba_send(s, cur_lba, chunk, f"restore-zeros {idx}/{nchunks}")
                if idx == 1:
                    read_verify(s, lba, chunk, "restore first chunk")
                cur_lba += len(chunk) // 512
                done += len(chunk)
            back = s.read_range(lba, sectors)
            back_sha = es.sha256(back)
            print(f"[P] restore full readback sha256={back_sha}", flush=True)
            if back_sha != zero_sha:
                raise es.EdlError("restore readback hash != zeros")
            print("[P] restore-zeros PASS", flush=True)
        else:
            print("[P] logwork was already all-zero and probes wrote zeros only; proceeding to A1 pattern", flush=True)

        # Approved A1: pattern write in 64 KiB chunks with 512-byte OUT pieces.
        pattern = es.make_test_pattern(len(zeros))
        pat_sha = es.sha256(pattern)
        print(f"[A1] pattern sha256={pat_sha}", flush=True)
        cur_lba = lba
        done = 0
        idx = 0
        while done < len(pattern):
            idx += 1
            chunk = pattern[done:done + cs_bytes]
            ba_send(s, cur_lba, chunk, f"pattern {idx}/{nchunks}")
            if idx == 1:
                read_verify(s, lba, chunk, "pattern first chunk")
            cur_lba += len(chunk) // 512
            done += len(chunk)
        back = s.read_range(lba, sectors)
        back_sha = es.sha256(back)
        print(f"[A1] pattern full readback sha256={back_sha}", flush=True)
        if back_sha != pat_sha:
            raise es.EdlError("pattern full readback mismatch; logwork is dirty, do not reboot")
        print("[A1] pattern write + readback PASS; restoring zeros", flush=True)

        cur_lba = lba
        done = 0
        idx = 0
        while done < total:
            idx += 1
            chunk = zeros[done:done + cs_bytes]
            ba_send(s, cur_lba, chunk, f"restore-final {idx}/{nchunks}")
            if idx == 1:
                read_verify(s, lba, chunk, "final restore first chunk")
            cur_lba += len(chunk) // 512
            done += len(chunk)
        back2 = s.read_range(lba, sectors)
        back2_sha = es.sha256(back2)
        print(f"[A1] final readback sha256={back2_sha}", flush=True)
        if back2_sha != zero_sha:
            raise es.EdlError("final restore readback != zeros; DO NOT REBOOT")
        print("[A1] PASS: logwork restored to original all-zero hash", flush=True)
        print("[P] device left in EDL (no reset); remove microSD then power-cycle", flush=True)
        return 0
    except Exception as e:
        print(f"[P] FAILED: {e}", flush=True)
        traceback.print_exc()
        return 1
    finally:
        try:
            s.close(reset=False)
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(main())
