import hashlib
import json
import struct
import sys
from pathlib import Path

img_path = Path(sys.argv[1])
gpt_json = Path(sys.argv[2])
out_dir = Path(sys.argv[3])
out_dir.mkdir(parents=True, exist_ok=True)
gpt = json.loads(gpt_json.read_text(encoding='utf-8'))
parts = gpt['primary']['entries']

f = img_path.open('rb')
size = img_path.stat().st_size
rows = []
for e in parts:
    start = e['first_lba'] * 512
    length = e['sectors'] * 512
    f.seek(start)
    h = hashlib.sha256()
    remaining = length
    first = f.read(min(4096, length))
    f.seek(start)
    while remaining > 0:
        chunk = f.read(min(1024 * 1024, remaining))
        if not chunk:
            raise RuntimeError(f"short read in {e['name']}")
        h.update(chunk)
        remaining -= len(chunk)
    magic = ''
    if len(first) >= 4 and first[:4] == b'\x7fELF':
        magic = 'ELF'
    elif len(first) >= 8 and first[:8] == b'ANDROID!':
        magic = 'ANDROID_BOOT'
    elif len(first) >= 0x43A and first[0x438:0x43A] == b'\x53\xef':
        magic = 'EXT4'
    elif len(first) >= 3 and first[:3] in (b'FAT', b'\xeb', b'\xe9'):
        magic = 'FAT/BOOT?'
    if len(first) >= 0x200:
        # vfat boot sector heuristic: 0x55AA at 510 and FAT string or jump
        if first[510:512] == b'\x55\xaa' and (b'FAT' in first[:0x60] or first[0] in (0xEB, 0xE9)):
            magic = 'VFAT'
    if first[:4096] == b'\x00' * len(first):
        # don't call it empty until checked; just mark prefix
        pass
    rows.append({
        'index': e['index'], 'name': e['name'],
        'first_lba': e['first_lba'], 'sectors': e['sectors'],
        'bytes': length, 'attrs': e['attrs_hex'],
        'type_guid': e['type_guid'], 'unique_guid': e['unique_guid'],
        'sha256': h.hexdigest(), 'prefix_magic': magic,
        'first16_hex': first[:16].hex(),
    })
    print(f"{e['index']:2d} {e['name']:<10} {length:>10} {h.hexdigest()} {magic}", flush=True)

(out_dir / 'partition_manifest.json').write_text(json.dumps({'image': str(img_path), 'image_size': size, 'partitions': rows}, indent=2), encoding='utf-8')
with (out_dir / 'partition_sha256.txt').open('w', encoding='utf-8', newline='\n') as out:
    out.write('# index name first_lba sectors bytes attrs sha256 prefix_magic\n')
    for r in rows:
        out.write(f"{r['index']} {r['name']} {r['first_lba']} {r['sectors']} {r['bytes']} {r['attrs']} {r['sha256']} {r['prefix_magic']}\n")
# compare known direct EDL dumps if present
known = {
    'sbl1': ('/root/701KC_backup/test_sbl1.img', '465cc8d819f4d5123fd0ac2c55a1f23e9410fcaae6a40f1cc8732d4dfe18e77d'),
    'rpm': ('/root/701KC_backup/test_rpm.img', 'ba09b255250d1883e9bedf731c06df490d6caafc4d02de38ce4312089f4ed24d'),
    'boot': ('/root/701KC_backup/test_boot_f2.img', 'dfae71137bf12b4ff678e9835ecbdcb841997a9b6bb6555c91f336b7f0812af3'),
}
rows_by_name = {r['name']: r for r in rows}
for name, (p, expected) in known.items():
    ok = rows_by_name[name]['sha256'] == expected
    print(f"COMPARE {name}: manifest={rows_by_name[name]['sha256']} direct={expected} match={ok}", flush=True)
