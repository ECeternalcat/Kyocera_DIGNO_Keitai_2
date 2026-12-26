import binascii
import json
import struct
import sys
import uuid
from pathlib import Path

path = Path(sys.argv[1])
SECTOR = 512
f = path.open('rb')
size = path.stat().st_size
sectors = size // SECTOR
print(f"file={path} size={size} sectors={sectors}")

def read_at(off, n):
    f.seek(off)
    return f.read(n)

def guid_le(b):
    return str(uuid.UUID(bytes_le=b)).upper()

def crc32_efi(data):
    return binascii.crc32(data) & 0xffffffff

def parse_header(sec, label):
    data = read_at(sec * SECTOR, SECTOR)
    d = {}
    d['lba'] = sec
    d['signature'] = data[0:8].decode('latin1')
    if d['signature'] != 'EFI PART':
        d['error'] = 'bad signature'
        return d, data
    (rev, hsize, hcrc, rsvd, my_lba, alt_lba, first_usable, last_usable,
     disk_guid, entries_lba, num_entries, entry_size, entries_crc) = struct.unpack_from('<IIIIQQQQ16sQIII', data, 8)
    d.update({
        'revision': rev, 'header_size': hsize, 'header_crc32': hcrc,
        'my_lba': my_lba, 'alternate_lba': alt_lba,
        'first_usable_lba': first_usable, 'last_usable_lba': last_usable,
        'disk_guid': guid_le(disk_guid),
        'partition_entry_lba': entries_lba,
        'num_partition_entries': num_entries,
        'sizeof_partition_entry': entry_size,
        'partition_entry_array_crc32': entries_crc,
    })
    hdr = bytearray(data[:hsize])
    hdr[16:20] = b'\x00\x00\x00\x00'
    d['header_crc32_calculated'] = crc32_efi(bytes(hdr))
    d['header_crc32_ok'] = d['header_crc32_calculated'] == hcrc
    entries = read_at(entries_lba * SECTOR, num_entries * entry_size)
    d['entries_bytes_read'] = len(entries)
    calc_crc = crc32_efi(entries)
    d['entries_crc32_calculated'] = calc_crc
    d['entries_crc32_ok'] = calc_crc == entries_crc
    d['entries_sha256'] = binascii.hexlify(__import__('hashlib').sha256(entries).digest()).decode()
    d['entries'] = []
    for i in range(num_entries):
        ent = entries[i*entry_size:(i+1)*entry_size]
        if len(ent) < 128:
            break
        if ent == b'\x00' * entry_size:
            continue
        type_guid = guid_le(ent[0:16])
        uniq_guid = guid_le(ent[16:32])
        first_lba, last_lba, attrs = struct.unpack_from('<QQQ', ent, 32)
        name = ent[56:128].decode('utf-16le', errors='replace').split('\x00', 1)[0]
        d['entries'].append({
            'index': i, 'name': name,
            'type_guid': type_guid, 'unique_guid': uniq_guid,
            'first_lba': first_lba, 'last_lba': last_lba,
            'sectors': last_lba - first_lba + 1,
            'attrs': attrs, 'attrs_hex': f'0x{attrs:016x}',
        })
    return d, (data, entries)

# MBR
mbr = read_at(0, SECTOR)
print('MBR signature:', mbr[510:512].hex(), 'type0:', hex(mbr[446+4]), 'start_lba:', struct.unpack_from('<I', mbr, 446+8)[0], 'sectors:', struct.unpack_from('<I', mbr, 446+12)[0])

primary, p_raw = parse_header(1, 'primary')
backup, b_raw = parse_header(sectors - 1, 'backup')

for label, h in [('PRIMARY', primary), ('BACKUP', backup)]:
    print(f"\n=== {label} GPT HEADER ===")
    for k, v in h.items():
        if k != 'entries':
            print(f"{k}: {v}")
    print(f"entries count: {len(h.get('entries', []))}")

print("\n=== HEADER FIELD DIFFS ===")
for k in primary:
    if k == 'entries': continue
    if backup.get(k) != primary.get(k):
        print(f"{k}: primary={primary.get(k)} backup={backup.get(k)}")

p_entries = {e['index']: e for e in primary.get('entries', [])}
b_entries = {e['index']: e for e in backup.get('entries', [])}
print("\n=== ENTRY ARRAY DIFFS (by index) ===")
all_idx = sorted(set(p_entries) | set(b_entries))
ndiff = 0
for i in all_idx:
    pe = p_entries.get(i)
    be = b_entries.get(i)
    if pe != be:
        ndiff += 1
        print(f"index {i}:")
        print(f"  primary: {pe}")
        print(f"  backup : {be}")
print(f"differing entry indices: {ndiff}")

print("\n=== PRIMARY PARTITIONS ===")
for e in primary.get('entries', []):
    print(f"{e['index']:3d} {e['name']:<12} {e['first_lba']:>10} {e['last_lba']:>10} {e['sectors']:>9} attrs={e['attrs_hex']} type={e['type_guid']} uniq={e['unique_guid']}")

out = {'file': str(path), 'size': size, 'sectors': sectors, 'mbr': {'sig': mbr[510:512].hex(), 'type': mbr[446+4], 'start_lba': struct.unpack_from('<I', mbr, 446+8)[0], 'sectors': struct.unpack_from('<I', mbr, 446+12)[0]}, 'primary': primary, 'backup': backup, 'differing_indices': [i for i in all_idx if p_entries.get(i) != b_entries.get(i)]}
Path(sys.argv[2]).write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding='utf-8')
