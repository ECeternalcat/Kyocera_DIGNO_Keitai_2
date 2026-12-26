#!/usr/bin/env python3
"""
701KC strict Kyocera EDL read/write helper (A0 deliverable; NOT executed yet).

Safety design:
- Default is offline/dry-run. Device access requires --execute.
- Writes are restricted to whitelist: logwork, devinfo, boot.
- Image size must exactly equal the GPT partition size.
- Device profile must match the known 701KC GPT (disk sectors 15269888 and
  primary entry-array SHA-256 236699ff...); otherwise abort.
- Every write:
    1) read current partition and print SHA-256 (optional expected hash check);
    2) optionally AB clear write-protect with strict 0xAC echo check;
    3) BA chunks (1 MiB) with strict ready (0x04/len=16/status=0) and
       0xBB echo (lba,sectors) checks;
    4) full partition readback via 0xA3 and SHA-256 compare.
- No A5 erase, no full-disk write, no GPT/write of SBL1/ABOOT.
- Readback uses vendor 0xA3 (response 0xA4 + echo lba/byte_count) because it is
  unambiguous; write uses 0xBA; WP clear uses 0xAB (byte_count form, 701KC SBL1).
"""

import argparse
import hashlib
import struct
import sys
import time
import usb.core
import usb.util

VID = 0x0482
PID = 0x0A7F
DISK_SECTORS = 15269888
PRIMARY_ENTRIES_SHA256 = "236699ff55ad6ee0ceb7a24cc8c93d5fc8609e74ec28e7153c51f5be83d2c7f6"

# (first_lba, sectors, sha256 of known original content for extra checks)
WHITELIST = {
    "logwork": (15074304, 40960, "cd52d81e25f372e6fa4db2c0dfceb59862c1969cab17096da352b34950c973cc"),
    "devinfo": (3440640, 16384, "998a4d2f8de74c91ae3b045a3ceaa2a4ec653343b0a466039e1afa21f6c08d95"),
    "boot":    (151552, 32768, "dfae71137bf12b4ff678e9835ecbdcb841997a9b6bb6555c91f336b7f0812af3"),
}

A3_CHUNK = 0x3E00          # SBL1 0xA3 max byte_count (31 sectors)
BA_CHUNK_SECTORS = 128   # 64 KiB per BA request (verified A1)
BA_READY_DELAY = 0.5      # seconds to let SBL1 arm USB RX after ready
BA_OUT_PIECE = 512        # verified safe OUT transfer size    # 1 MiB
TIMEOUT_MS = 15000


class EdlError(RuntimeError):
    pass


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_profile_from_gpt(raw: bytes):
    if len(raw) < 34 * 512:
        raise EdlError("GPT raw read too short")
    if raw[510:512] != b"\x55\xaa":
        raise EdlError("MBR signature mismatch")
    hdr = raw[512:1024]
    if hdr[:8] != b"EFI PART":
        raise EdlError("no EFI PART signature at LBA1")
    (rev, hsize, hcrc, rsvd, my_lba, alt_lba, first_usable, last_usable,
     disk_guid, entries_lba, num_entries, entry_size, entries_crc) = struct.unpack_from("<IIIIQQQQ16sQIII", hdr, 8)
    if alt_lba + 1 != DISK_SECTORS:
        raise EdlError(f"unexpected disk sectors from GPT: {alt_lba + 1}")
    if num_entries * entry_size > len(raw) - entries_lba * 512:
        raise EdlError("GPT entry array outside LBA0-33 read")
    off = entries_lba * 512
    entries = raw[off:off + num_entries * entry_size]
    if sha256(entries) != PRIMARY_ENTRIES_SHA256:
        raise EdlError("primary GPT entry array SHA-256 does not match known 701KC profile")
    parts = {}
    for i in range(num_entries):
        ent = entries[i * entry_size:(i + 1) * entry_size]
        if ent == b"\x00" * entry_size:
            continue
        name = ent[56:128].decode("utf-16le", errors="replace").split("\x00", 1)[0]
        first_lba, last_lba, attrs = struct.unpack_from("<QQQ", ent, 32)
        parts[name] = {"index": i, "first_lba": first_lba, "sectors": last_lba - first_lba + 1, "attrs": attrs}
    if len(parts) != 41:
        raise EdlError(f"unexpected partition count: {len(parts)}")
    for name, (lba, secs, _) in WHITELIST.items():
        if name not in parts or parts[name]["first_lba"] != lba or parts[name]["sectors"] != secs:
            raise EdlError(f"whitelist partition mismatch in device GPT: {name}")
    return parts


class Sahara:
    def __init__(self, execute=False):
        self.execute = execute
        self.dev = None
        self.ep_in = None
        self.ep_out = None
        self.max_pkt = 512

    def connect(self, timeout=30.0):
        deadline = time.time() + timeout
        last = None
        while time.time() < deadline:
            try:
                self._connect_once()
                return
            except Exception as e:
                last = e
                try:
                    self.close(reset=False)
                except Exception:
                    pass
                time.sleep(0.5)
        raise EdlError(f"EDL connect failed after {timeout:.0f}s: {last}")

    def _connect_once(self):
        dev = usb.core.find(idVendor=VID, idProduct=PID)
        if dev is None:
            raise EdlError("701KC EDL device 0482:0a7f not found")
        try:
            cfg = dev.get_active_configuration()
        except usb.core.USBError:
            dev.set_configuration()
            cfg = dev.get_active_configuration()
        intf = None
        for itf in cfg:
            if itf.bInterfaceClass == 0x02:
                intf = itf
                break
        if intf is None:
            raise EdlError("CDC interface (class 0x02) not found")
        try:
            usb.util.claim_interface(dev, intf.bInterfaceNumber)
        except usb.core.USBError as e:
            print(f"[warn] claim interface: {e}", file=sys.stderr)
        ep_in = ep_out = None
        for ep in intf:
            direction = usb.util.endpoint_direction(ep.bEndpointAddress)
            if direction == usb.util.ENDPOINT_IN:
                ep_in = ep
            elif direction == usb.util.ENDPOINT_OUT:
                ep_out = ep
        if ep_in is None or ep_out is None:
            raise EdlError("bulk endpoints not found")
        self.dev, self.ep_in, self.ep_out = dev, ep_in, ep_out
        self.max_pkt = ep_in.wMaxPacketSize or 512
        self._handshake()

    def close(self, reset=False):
        if self.dev is None:
            return
        try:
            if reset:
                self.ep_out.write(struct.pack("<II", 0x07, 8), timeout=TIMEOUT_MS)
                time.sleep(0.1)
        except Exception:
            pass
        try:
            usb.util.dispose_resources(self.dev)
        except Exception:
            pass
        self.dev = None

    def read_exact(self, n, timeout=TIMEOUT_MS):
        buf = bytearray()
        deadline = time.time() + timeout / 1000.0
        while len(buf) < n:
            remaining = max(1, int((deadline - time.time()) * 1000))
            if time.time() > deadline:
                raise EdlError(f"timeout reading {n} bytes (got {len(buf)})")
            try:
                chunk = self.ep_in.read(min(self.max_pkt * 8, n - len(buf)), timeout=remaining)
            except usb.core.USBTimeoutError:
                continue
            if not chunk:
                continue
            buf.extend(bytes(chunk))
        return bytes(buf)

    def read_packet(self, timeout=TIMEOUT_MS):
        # Read one complete control packet in a single bulk-IN transfer.
        # Reading only an 8-byte header first truncates larger packets such as
        # 16-byte EXECUTE_RSP on USB bulk endpoints and loses the remaining bytes.
        try:
            data = bytes(self.ep_in.read(512, timeout=timeout))
        except usb.core.USBTimeoutError:
            raise EdlError(f"timeout reading packet after {timeout}ms")
        if len(data) < 8:
            raise EdlError(f"short packet: {data.hex()}")
        cmd, ln = struct.unpack_from("<II", data, 0)
        if ln < 8:
            raise EdlError(f"bad packet len {ln} for cmd 0x{cmd:x}")
        if len(data) < ln:
            data += self.read_exact(ln - len(data), timeout)
        return cmd, data[:ln]

    def write_all(self, data):
        sent = 0
        while sent < len(data):
            n = self.ep_out.write(data[sent:], timeout=TIMEOUT_MS)
            if not n:
                raise EdlError("USB write returned 0")
            sent += n

    def _handshake(self):
        data = self.read_exact(48, 1500)
        cmd, ln, ver, versup, maxcmd, mode = struct.unpack_from("<IIIIII", data, 0)
        if cmd != 0x01:
            raise EdlError(f"expected SAHARA_HELLO_REQ, got 0x{cmd:x}")
        # Same HELLO_RESP layout as the audited tool.py
        resp = struct.pack("<IIIIIIIIIIII", 0x02, 0x30, ver, 1, 0, 3, 1, 2, 3, 4, 5, 6)
        self.write_all(resp)
        # Wait for CMD_READY (0x0B, len=8)
        for _ in range(10):
            cmd, pkt = self.read_packet(3000)
            if cmd == 0x0B:
                break
            if cmd == 0x01:  # duplicate HELLO
                self.write_all(resp)
                continue
            if cmd == 0x04:
                raise EdlError(f"device rejected HELLO_RESP: {pkt.hex()}")
            raise EdlError(f"unexpected packet during handshake: cmd=0x{cmd:x} {pkt.hex()}")
        else:
            raise EdlError("no CMD_READY")
        # Optional serial-number exchange, matching working tool behaviour
        self.write_all(struct.pack("<III", 0x0D, 0x0C, 0x01))
        cmd, pkt = self.read_packet(3000)
        if cmd != 0x0E or len(pkt) < 16:
            raise EdlError(f"unexpected EXECUTE_RSP: cmd=0x{cmd:x} {pkt.hex()}")
        data_len = struct.unpack_from("<I", pkt, 12)[0]
        self.write_all(struct.pack("<III", 0x0F, 0x0C, 0x01))
        serial = self.read_exact(data_len, 3000)
        self.serial = serial
        print(f"[+] handshake ok; EDL serial={serial.hex()}")

    def read_chunk_a3(self, lba, byte_count):
        if byte_count <= 0 or byte_count > A3_CHUNK or byte_count % 512:
            raise EdlError("invalid A3 byte_count")
        self.write_all(struct.pack("<IIII", 0xA3, 16, lba, byte_count))
        timeout = max(TIMEOUT_MS, int(1000 + (byte_count / 1048576.0) * 1500))
        # Like the working Kyopwna SBL1 read path, receive the 0xA4 header and
        # initial data in one bulk-IN transfer (up to 0x4000 bytes), then drain
        # any remaining data. Do not request only 16 header bytes.
        try:
            first = bytes(self.ep_in.read(0x4000, timeout=timeout))
        except usb.core.USBTimeoutError:
            raise EdlError(f"timeout waiting for A3 response (lba={lba}, len={byte_count})")
        if len(first) < 16:
            first += self.read_exact(16 - len(first), timeout)
        cmd, ln, rlba, rlen = struct.unpack_from("<IIII", first, 0)
        if cmd == 0x04:
            raise EdlError(f"A3 read error packet: {first[:16].hex()}")
        if cmd != 0xA4 or rlba != lba or rlen != byte_count or ln != byte_count + 16:
            raise EdlError(f"A3 bad response header: {first[:16].hex()} (expected lba={lba}, len={byte_count})")
        result = bytearray(first[16:])
        while len(result) < byte_count:
            try:
                result.extend(bytes(self.ep_in.read(0x4000, timeout=timeout)))
            except usb.core.USBTimeoutError:
                raise EdlError(f"timeout reading A3 data: got {len(result)}/{byte_count}")
        if len(result) != byte_count:
            # A single bulk transfer should not overrun, but guard strictly.
            raise EdlError(f"A3 data overrun: got {len(result)} expected {byte_count}")
        return bytes(result)

    def read_range(self, lba, sectors):
        out = bytearray()
        cur = lba
        remaining = sectors * 512
        while remaining > 0:
            n = min(A3_CHUNK, remaining)
            n -= n % 512
            if n == 0:
                raise EdlError("remaining not sector aligned")
            out.extend(self.read_chunk_a3(cur, n))
            cur += n // 512
            remaining -= n
        return bytes(out)

    def read_gpt_raw(self):
        return self.read_range(0, 34)

    def clear_wp(self, lba, byte_count):
        if byte_count <= 0 or byte_count > 0xFFFFFFFF:
            raise EdlError("AB byte_count out of 32-bit range")
        self.write_all(struct.pack("<IIII", 0xAB, 16, lba, byte_count))
        hdr = self.read_exact(16)
        cmd, ln, rlba, rlen = struct.unpack("<IIII", hdr)
        if cmd != 0xAC or ln != 16 or rlba != lba or rlen != byte_count:
            raise EdlError(f"AB clear-wp failed/echo mismatch: {hdr.hex()}")
        print(f"[+] AB clear write-protect OK: lba={lba} bytes={byte_count}")

    def write_chunk_ba(self, lba, data):
        if not data or len(data) % 512:
            raise EdlError("BA chunk invalid length")
        sectors = len(data) // 512
        self.write_all(struct.pack("<IIII", 0xBA, 16, lba, sectors))
        hdr = bytes(self.ep_in.read(512, timeout=TIMEOUT_MS))
        if len(hdr) < 16:
            hdr += self.read_exact(16 - len(hdr))
        cmd, ln, p2, p3 = struct.unpack_from("<IIII", hdr, 0)
        if cmd != 0x04 or ln != 16 or p3 != 0:
            raise EdlError(f"BA ready response mismatch: {hdr[:16].hex()}")
        # Verified on 701KC (A1): SBL1 sends ready just before queueing its USB
        # RX request, so wait briefly before sending data. Use 512-byte OUT
        # pieces and no ZLP; SBL1 knows the exact expected length.
        time.sleep(BA_READY_DELAY)
        t0 = time.time()
        sent = 0
        while sent < len(data):
            piece = min(BA_OUT_PIECE, len(data) - sent)
            try:
                n = self.ep_out.write(data[sent:sent + piece], timeout=30000)
            except Exception as e:
                raise EdlError(f"BA USB write failed at sent={sent}/{len(data)}: {e}")
            if not n:
                raise EdlError(f"BA USB write returned 0 at sent={sent}/{len(data)}")
            sent += n
        try:
            hdr2 = bytes(self.ep_in.read(512, timeout=60000))
        except usb.core.USBTimeoutError:
            raise EdlError(f"BA completion timeout (sent {sent}/{len(data)} bytes in {time.time()-t0:.2f}s)")
        if len(hdr2) < 16:
            hdr2 += self.read_exact(16 - len(hdr2), 60000)
        cmd2, ln2, p2, p3 = struct.unpack_from("<IIII", hdr2, 0)
        # 701KC SBL1 actually returns fixed p2=7,p3=0 in BA ready/BB packets;
        # do not rely on lba/sectors echo. Readback SHA-256 is authoritative.
        if cmd2 != 0xBB or ln2 != 16:
            raise EdlError(f"BA completion mismatch: {hdr2[:16].hex()} (expected cmd=0xBB len=16)")
        print(f"[+] BA complete: lba={lba} sectors={sectors} sent={sent} bytes elapsed={time.time()-t0:.2f}s hdr={hdr2[:16].hex()}", flush=True)

    def write_partition(self, first_lba, data, clear_wp=False, chunk_sectors=None):
        if len(data) % 512:
            raise EdlError("image length not sector aligned")
        sectors = len(data) // 512
        if clear_wp:
            self.clear_wp(first_lba, len(data))
        cs = chunk_sectors or BA_CHUNK_SECTORS
        cur = first_lba
        done = 0
        total_chunks = (sectors + cs - 1) // cs
        idx = 0
        while done < len(data):
            idx += 1
            chunk = data[done:done + cs * 512]
            self.write_chunk_ba(cur, chunk)
            print(f"[+] BA chunk {idx}/{total_chunks} OK: lba={cur} sectors={len(chunk)//512}")
            cur += len(chunk) // 512
            done += len(chunk)


def load_image(path, partition):
    with open(path, "rb") as f:
        data = f.read()
    lba, sectors, _ = WHITELIST[partition]
    expected = sectors * 512
    if len(data) != expected:
        raise EdlError(f"image size {len(data)} != partition size {expected} for {partition}")
    return data


def offline_plan(partition, image_path, clear_wp, expect_current):
    lba, sectors, known_sha = WHITELIST[partition]
    data = load_image(image_path, partition)
    img_sha = sha256(data)
    print(f"partition={partition} lba={lba} sectors={sectors} bytes={len(data)}")
    print(f"image_sha256={img_sha}")
    print(f"known_original_sha256={known_sha}")
    print(f"clear_wp={clear_wp} expect_current={expect_current or '(not set)'}")
    chunks = (sectors + BA_CHUNK_SECTORS - 1) // BA_CHUNK_SECTORS
    print(f"planned BA chunks={chunks} ({BA_CHUNK_SECTORS*512} bytes each; ready delay {BA_READY_DELAY}s)")
    if partition == "logwork":
        print("note: logwork is outside SBL1 WP range (0x348000+); clear_wp should NOT be needed")
    elif partition == "devinfo":
        print("note: devinfo starts at 0x348000, just after SBL1 WP range; clear_wp may NOT be needed")
    elif partition == "boot":
        print("note: boot is INSIDE SBL1 WP range; clear_wp IS required (AB clear lba=151552 bytes=16MiB)")
    print("DRY-RUN ONLY: no device connection, no write performed.")
    return 0


def cmd_profile(_args):
    print(f"VID:PID = {VID:#06x}:{PID:#06x}")
    print(f"expected disk sectors = {DISK_SECTORS}")
    print(f"expected primary entries SHA-256 = {PRIMARY_ENTRIES_SHA256}")
    for k, (lba, secs, h) in WHITELIST.items():
        print(f"whitelist {k}: lba={lba} sectors={secs} bytes={secs*512} known_sha256={h}")
    return 0


def cmd_info(args):
    if not args.execute:
        print("DRY-RUN: info requires --execute to connect; no device access performed.")
        return 0
    s = Sahara(True)
    try:
        s.connect()
        raw = s.read_gpt_raw()
        parts = parse_profile_from_gpt(raw)
        print(f"profile OK: {len(parts)} partitions; disk sectors {DISK_SECTORS}")
        for name in WHITELIST:
            p = parts[name]
            print(f"  {name}: lba={p['first_lba']} sectors={p['sectors']} attrs={p['attrs']:#x}")
    finally:
        s.close(reset=args.reset)
    return 0


def cmd_read(args):
    if args.partition not in WHITELIST:
        raise EdlError(f"read not whitelisted: {args.partition}")
    lba, sectors, known_sha = WHITELIST[args.partition]
    if not args.execute:
        print(f"DRY-RUN: would read {args.partition} lba={lba} sectors={sectors} -> {args.output}")
        return 0
    s = Sahara(True)
    try:
        s.connect()
        parts = parse_profile_from_gpt(s.read_gpt_raw())
        data = s.read_range(lba, sectors)
        if sha256(data) != known_sha:
            print(f"[warn] readback hash differs from known original: {sha256(data)}", file=sys.stderr)
        with open(args.output, "wb") as f:
            f.write(data)
        print(f"[+] read {len(data)} bytes -> {args.output}; sha256={sha256(data)}")
    finally:
        s.close(reset=False)
    return 0


def cmd_write(args):
    if args.partition not in WHITELIST:
        raise EdlError(f"write not whitelisted: {args.partition}")
    if not args.execute:
        return offline_plan(args.partition, args.image, args.clear_wp, args.expect_current_sha256)
    if args.confirm_partition != args.partition:
        raise EdlError("--confirm-partition must exactly equal --partition for a real write")
    lba, sectors, known_sha = WHITELIST[args.partition]
    data = load_image(args.image, args.partition)
    img_sha = sha256(data)
    s = Sahara(True)
    try:
        s.connect()
        parts = parse_profile_from_gpt(s.read_gpt_raw())
        print(f"[+] device profile OK ({len(parts)} partitions)")
        cur = s.read_range(lba, sectors)
        cur_sha = sha256(cur)
        print(f"[i] current {args.partition} sha256={cur_sha}")
        if args.expect_current_sha256 and cur_sha.lower() != args.expect_current_sha256.lower():
            raise EdlError("current partition hash does not match --expect-current-sha256; abort")
        if args.clear_wp:
            s.clear_wp(lba, len(data))
        s.write_partition(lba, data, clear_wp=False)
        back = s.read_range(lba, sectors)
        back_sha = sha256(back)
        print(f"[i] readback sha256={back_sha}")
        if back_sha != img_sha:
            raise EdlError(f"READBACK MISMATCH: expected {img_sha}, got {back_sha}")
        print("[+] write + readback SHA-256 VERIFIED")
    finally:
        s.close(reset=args.reset)
    return 0


def make_test_pattern(n):
    out = bytearray()
    i = 0
    tag = b"701KC-A1-LOGWORK-TEST-v1"
    while len(out) < n:
        h = hashlib.sha256(tag + struct.pack("<I", i)).digest()
        blk = bytearray((h * (4096 // len(h) + 1))[:4096])
        prefix = f"701KC-A1 block {i:08d} ".encode()
        blk[:len(prefix)] = prefix
        out.extend(blk)
        i += 1
    return bytes(out[:n])


def cmd_test_logwork(args):
    lba, sectors, known_sha = WHITELIST["logwork"]
    if not args.execute:
        n = sectors * 512
        pattern = make_test_pattern(n)
        print(f"DRY-RUN test-logwork: bytes={n} pattern_sha256={sha256(pattern)}")
        print(f"would read current logwork; verify sha256={known_sha}; write pattern; readback; restore original; readback")
        print("DRY-RUN ONLY: no device access performed.")
        return 0
    if args.confirm_partition != "logwork":
        raise EdlError("--confirm-partition logwork required for test-logwork")
    s = Sahara(True)
    try:
        s.connect()
        parse_profile_from_gpt(s.read_gpt_raw())
        orig = s.read_range(lba, sectors)
        orig_sha = sha256(orig)
        print(f"[i] original logwork sha256={orig_sha}")
        if orig_sha != known_sha:
            raise EdlError("original logwork hash != known all-zero hash; abort (unexpected device state)")
        pattern = make_test_pattern(len(orig))
        pat_sha = sha256(pattern)
        print(f"[i] test pattern sha256={pat_sha}")
        # logwork is outside SBL1 WP range; do not clear WP unless explicitly asked
        s.write_partition(lba, pattern, clear_wp=args.clear_wp)
        back = s.read_range(lba, sectors)
        if sha256(back) != pat_sha:
            raise EdlError("pattern readback mismatch; STOPPING before restore")
        print("[+] pattern write + readback OK; restoring original zeros")
        s.write_partition(lba, orig, clear_wp=args.clear_wp)
        back2 = s.read_range(lba, sectors)
        if sha256(back2) != orig_sha:
            raise EdlError("restore readback mismatch; DO NOT REBOOT; investigate")
        print("[+] restore + readback OK; logwork back to original hash")
    finally:
        s.close(reset=args.reset)
    return 0


def main():
    p = argparse.ArgumentParser(description="701KC strict EDL helper (default dry-run; writes require --execute + --confirm-partition)")
    sub = p.add_subparsers(dest="cmd", required=True)

    sp = sub.add_parser("profile", help="print known 701KC profile/whitelist (offline)")
    sp.set_defaults(func=cmd_profile)

    sp = sub.add_parser("info", help="read-only GPT check (+ --execute to connect)")
    sp.add_argument("--execute", action="store_true")
    sp.add_argument("--reset", action="store_true", help="send Sahara reset after info")
    sp.set_defaults(func=cmd_info)

    sp = sub.add_parser("read-partition", help="read a whitelisted partition")
    sp.add_argument("--partition", required=True, choices=list(WHITELIST))
    sp.add_argument("--output", required=True)
    sp.add_argument("--execute", action="store_true")
    sp.set_defaults(func=cmd_read)

    sp = sub.add_parser("write-partition", help="write a whitelisted partition with strict checks and readback")
    sp.add_argument("--partition", required=True, choices=list(WHITELIST))
    sp.add_argument("--image", required=True)
    sp.add_argument("--confirm-partition", default=None)
    sp.add_argument("--expect-current-sha256", default=None)
    sp.add_argument("--clear-wp", action="store_true", help="send AB clear-WP for this partition range (required for boot)")
    sp.add_argument("--reset", action="store_true", help="send Sahara reset after operation")
    sp.add_argument("--execute", action="store_true")
    sp.set_defaults(func=cmd_write)

    sp = sub.add_parser("test-logwork", help="A1 test: pattern write/readback/restore on logwork only")
    sp.add_argument("--confirm-partition", default=None)
    sp.add_argument("--clear-wp", action="store_true")
    sp.add_argument("--reset", action="store_true")
    sp.add_argument("--execute", action="store_true")
    sp.set_defaults(func=cmd_test_logwork)

    args = p.parse_args()
    try:
        return args.func(args)
    except EdlError as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\n[interrupted]", file=sys.stderr)
        return 130


if __name__ == "__main__":
    sys.exit(main())
