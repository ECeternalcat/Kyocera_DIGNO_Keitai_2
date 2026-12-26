#!/usr/bin/env python3
"""Recovery + A1 re-run for logwork only.

After the previous BA attempt timed out, this script:
1. Waits for a fresh 701KC Kyocera EDL connection (up to 900s).
2. Reads GPT profile and the full logwork partition READ-ONLY, printing hashes.
3. If logwork is not the original all-zero hash, restores it to the original
   all-zero image using 64 KiB BA chunks, verifying the first chunk immediately
   and the full partition by readback at the end.
4. If logwork was still original all-zero, runs the approved A1 reversible test:
   write deterministic pattern in 64 KiB BA chunks -> full readback verify ->
   restore original zeros -> full readback verify.
No --clear-wp, no partition other than logwork.
"""

import os
import sys
import time
import traceback

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import edl_strict as es  # noqa: E402

CHUNK_SECTORS = 128  # 64 KiB per BA request


def read_verify_range(s, lba, expected, label):
    got = s.read_range(lba, len(expected) // 512)
    if got != expected:
        got_sha = es.sha256(got)
        exp_sha = es.sha256(expected)
        raise es.EdlError(f"readback mismatch for {label}: got {got_sha}, expected {exp_sha}")
    print(f"[VERIFY] {label}: {len(expected)} bytes OK sha256={es.sha256(got)}", flush=True)


def write_chunks(s, lba, data, label):
    total = len(data)
    cs_bytes = CHUNK_SECTORS * 512
    nchunks = (total + cs_bytes - 1) // cs_bytes
    cur = lba
    done = 0
    idx = 0
    while done < total:
        idx += 1
        chunk = data[done:done + cs_bytes]
        print(f"[WRITE] {label} chunk {idx}/{nchunks} lba={cur} bytes={len(chunk)}", flush=True)
        s.write_chunk_ba(cur, chunk)
        if idx == 1:
            got = s.read_range(cur, len(chunk) // 512)
            if got != chunk:
                raise es.EdlError(f"first-chunk readback mismatch for {label}")
            print(f"[VERIFY] {label} first chunk readback OK", flush=True)
        cur += len(chunk) // 512
        done += len(chunk)


def main():
    print("[A1R] waiting for fresh 701KC EDL 0482:0a7f (up to 900s)...", flush=True)
    s = None
    deadline = time.time() + 900
    last = None
    while time.time() < deadline:
        cand = None
        try:
            cand = es.Sahara(True)
            cand.connect(timeout=4.0)
            s = cand
            print("[A1R] connected + handshake OK", flush=True)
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
        print(f"[A1R] FAILED: no EDL handshake within 900s ({last})", flush=True)
        return 2

    try:
        lba, sectors, zero_sha = es.WHITELIST["logwork"]
        raw = s.read_gpt_raw()
        parts = es.parse_profile_from_gpt(raw)
        print(f"[INFO] profile OK: {len(parts)} partitions; disk sectors {es.DISK_SECTORS}", flush=True)

        print("[A1R] reading current logwork (read-only)...", flush=True)
        cur = s.read_range(lba, sectors)
        cur_sha = es.sha256(cur)
        print(f"[A1R] current logwork sha256={cur_sha} (original zeros={zero_sha})", flush=True)
        pattern = es.make_test_pattern(len(cur))
        pat_sha = es.sha256(pattern)
        print(f"[A1R] pattern sha256={pat_sha}", flush=True)

        if cur_sha != zero_sha:
            # Previous attempt left logwork dirty (possibly only first chunk).
            # First 64 KiB hash helps identify partial write.
            first = cur[:CHUNK_SECTORS * 512]
            print(f"[A1R] WARNING: logwork is NOT original; first-64KiB sha256={es.sha256(first)}", flush=True)
            print("[A1R] restoring original all-zero logwork with 64 KiB chunks...", flush=True)
            zeros = bytes(len(cur))
            write_chunks(s, lba, zeros, "restore-zeros")
            back = s.read_range(lba, sectors)
            back_sha = es.sha256(back)
            print(f"[A1R] restore readback sha256={back_sha}", flush=True)
            if back_sha != zero_sha:
                raise es.EdlError("restore readback hash != original zeros; logwork NOT restored")
            print("[A1R] RECOVERY PASS: logwork restored to original all-zero hash", flush=True)
            print("[A1R] device left in EDL (no reset); remove microSD then power-cycle", flush=True)
            return 0

        print("[A1R] logwork is still original all-zero; running approved A1 test...", flush=True)
        # 1) write pattern in 64 KiB chunks, first-chunk readback inside writer
        write_chunks(s, lba, pattern, "pattern")
        back = s.read_range(lba, sectors)
        back_sha = es.sha256(back)
        print(f"[A1R] pattern full readback sha256={back_sha}", flush=True)
        if back_sha != pat_sha:
            raise es.EdlError("pattern full readback hash mismatch; STOP (logwork not restored yet)")
        print("[A1R] pattern write + full readback PASS; restoring original zeros", flush=True)
        # 2) restore original zeros in 64 KiB chunks
        write_chunks(s, lba, cur, "restore-original")
        back2 = s.read_range(lba, sectors)
        back2_sha = es.sha256(back2)
        print(f"[A1R] final readback sha256={back2_sha}", flush=True)
        if back2_sha != zero_sha:
            raise es.EdlError("final restore readback hash mismatch; DO NOT REBOOT")
        print("[A1R] A1 PASS: logwork restored to original all-zero hash", flush=True)
        print("[A1R] device left in EDL (no reset); remove microSD then power-cycle", flush=True)
        return 0
    except Exception as e:
        print(f"[A1R] FAILED: {e}", flush=True)
        traceback.print_exc()
        return 1
    finally:
        try:
            s.close(reset=False)
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(main())
