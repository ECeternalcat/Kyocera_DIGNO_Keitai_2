import sys
import time
import usb
import usb.backend.libusb1
from pathlib import Path

duration = float(sys.argv[1]) if len(sys.argv) > 1 else 60.0
interval = float(sys.argv[2]) if len(sys.argv) > 2 else 0.25
dll = str((Path(__file__).resolve().parent / "kyocera-edl-main" / "libusb-1.0.dll").resolve())
backend = usb.backend.libusb1.get_backend(find_library=lambda x: dll)

def snapshot():
    out = []
    try:
        devs = list(usb.core.find(find_all=True, backend=backend))
    except Exception as e:
        return [f"ERROR {e!r}"]
    for d in devs:
        try:
            sn = d.serial_number
        except Exception:
            sn = "-"
        if not isinstance(sn, str):
            sn = "-"
        out.append(f"{d.idVendor:04x}:{d.idProduct:04x}@{d.bus}:{d.address} sn={sn} cls={d.bDeviceClass}")
    return sorted(out)

start = time.time()
last = None
while time.time() - start < duration:
    snap = snapshot()
    if snap != last:
        print(f"=== t={time.time()-start:.2f}s ===", flush=True)
        for line in snap:
            print(line, flush=True)
        last = snap
    time.sleep(interval)
print("=== monitor done ===", flush=True)
