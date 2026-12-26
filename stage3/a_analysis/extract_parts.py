import json, os, hashlib
BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(BASE))
IMG = os.path.join(ROOT, 'backups', '701KC_full_emmc_20261225.img')
OUT = os.path.join(BASE, 'parts')
gpt = json.load(open(os.path.join(ROOT, 'stage2', 'gpt_analysis.json'), encoding='utf-8'))
entries = gpt['primary']['entries']
SKIP = {'system', 'cache', 'userdata', 'reserve1'}  # too large; inspected in place
with open(IMG, 'rb') as f:
    for e in entries:
        name = e['name']
        if name in SKIP:
            continue
        off = e['first_lba'] * 512
        size = e['sectors'] * 512
        f.seek(off)
        data = f.read(size)
        with open(os.path.join(OUT, name + '.img'), 'wb') as o:
            o.write(data)
        print(f"{name:10s} lba={e['first_lba']:9d} off=0x{off:011x} size={size:9d} sha256={hashlib.sha256(data).hexdigest()[:16]}")
