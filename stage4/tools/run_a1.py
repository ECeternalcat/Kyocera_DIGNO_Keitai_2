#!/usr/bin/env python3
"""A1 runner (approved by user): wait for fresh Kyocera EDL, read-only info/profile check,
then run logwork-only reversible write/readback test. No --clear-wp; no other partition."""

import os
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import edl_strict as es  # noqa: E402


def main():
    print("[A1] waiting for 701KC EDL 0482:0a7f (up to 900s)...", flush=True)
    s = None
    deadline = time.time() + 900
    last = None
    while time.time() < deadline:
        try:
            cand = es.Sahara(True)
            cand.connect(timeout=4.0)
            s = cand
            print("[A1] connected + handshake OK", flush=True)
            break
        except Exception as e:
            last = e
            try:
                cand.close(reset=False)
            except Exception:
                pass
            time.sleep(0.4)
    if s is None:
        print(f"[A1] FAILED: no EDL handshake within 900s ({last})", flush=True)
        return 2
    try:
        # 1) read-only info + strict profile check
        raw = s.read_gpt_raw()
        parts = es.parse_profile_from_gpt(raw)
        print(f"[INFO] profile OK: {len(parts)} partitions; disk sectors {es.DISK_SECTORS}", flush=True)
        for name in es.WHITELIST:
            p = parts[name]
            print(f"[INFO] {name}: lba={p['first_lba']} sectors={p['sectors']} attrs={p['attrs']:#x}", flush=True)

        # 2) A1: logwork only (p29), no clear_wp
        lba, sectors, known = es.WHITELIST["logwork"]
        orig = s.read_range(lba, sectors)
        orig_sha = es.sha256(orig)
        print(f"[A1] original logwork sha256={orig_sha}", flush=True)
        if orig_sha != known:
            raise es.EdlError("original logwork hash != known all-zero hash; abort before write")
        pattern = es.make_test_pattern(len(orig))
        pat_sha = es.sha256(pattern)
        print(f"[A1] pattern sha256={pat_sha}; writing {len(pattern)} bytes (no clear_wp)", flush=True)
        s.write_partition(lba, pattern, clear_wp=False)
        back = s.read_range(lba, sectors)
        back_sha = es.sha256(back)
        print(f"[A1] pattern readback sha256={back_sha}", flush=True)
        if back_sha != pat_sha:
            raise es.EdlError("pattern readback mismatch; STOPPING (logwork not restored yet!)")
        print("[A1] pattern write + readback PASS; restoring original", flush=True)
        s.write_partition(lba, orig, clear_wp=False)
        back2 = s.read_range(lba, sectors)
        back2_sha = es.sha256(back2)
        print(f"[A1] restore readback sha256={back2_sha}", flush=True)
        if back2_sha != orig_sha:
            raise es.EdlError("restore readback mismatch; DO NOT REBOOT")
        print("[A1] PASS: logwork restored to original all-zero hash", flush=True)
        print("[A1] device left in EDL (no reset); remove microSD then power-cycle", flush=True)
        return 0
    except Exception as e:
        print(f"[A1] FAILED: {e}", flush=True)
        traceback.print_exc()
        return 1
    finally:
        try:
            s.close(reset=False)
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(main())
