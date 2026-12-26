import struct, os, gzip, io, sys
BASE=os.path.dirname(os.path.abspath(__file__))
def page_align(n,page): return (n+page-1)//page*page
def parse(name):
    p=os.path.join(BASE,'parts',name+'.img')
    d=open(p,'rb').read()
    magic=d[:8]
    ks,ka,rs,ra,ss,sa,ta,ps,hv,osv=struct.unpack_from('<10I',d,8)
    name16=d[48:64]; cmdline=d[64:576].split(b'\0')[0].decode(); extra=d[608:1632].split(b'\0')[0].decode()
    koff=ps; roff=ps+page_align(ks,ps); soff=roff+page_align(rs,ps); end=soff+page_align(ss,ps)
    kernel=d[koff:koff+ks]; ramdisk=d[roff:roff+rs]; second=d[soff:soff+ss]
    print(f"=== {name} ===")
    print(f"magic={magic} kernel_size={ks} kernel_addr=0x{ka:x} ramdisk_size={rs} ramdisk_addr=0x{ra:x} second_size={ss} tags=0x{ta:x} page_size={ps} field40=0x{hv:x} os_version=0x{osv:x}")
    print(f"cmdline={cmdline} extra={extra!r}")
    print(f"kernel_off=0x{koff:x} ramdisk_off=0x{roff:x} second_off=0x{soff:x} used_end=0x{end:x} part_size=0x{len(d):x}")
    print("kernel first bytes:", kernel[:8].hex(), "ramdisk first bytes:", ramdisk[:8].hex(), "second first bytes:", second[:8].hex())
    os.makedirs(os.path.join(BASE,'ramdisks',name), exist_ok=True)
    open(os.path.join(BASE,'ramdisks',name,'ramdisk.cpio.gz'),'wb').write(ramdisk)
    open(os.path.join(BASE,'ramdisks',name,'kernel.bin'),'wb').write(kernel)
    # decompress ramdisk
    rd=None
    for wbits in (31,47,15):
        try:
            rd=gzip.decompress(ramdisk); break
        except Exception as e: pass
    if rd is None:
        try:
            import lzma; rd=lzma.decompress(ramdisk)
        except Exception: pass
    if rd:
        open(os.path.join(BASE,'ramdisks',name,'ramdisk.cpio'),'wb').write(rd)
        print("ramdisk decompressed size",len(rd),"magic",rd[:6])
    else:
        print("ramdisk not gzip/lzma; first bytes",ramdisk[:16].hex())
    # kernel gzip test
    if kernel[:2]==b'\x1f\x8b':
        try:
            kd=gzip.decompress(kernel); open(os.path.join(BASE,'ramdisks',name,'kernel_decompressed.bin'),'wb').write(kd)
            print("kernel decompressed size",len(kd))
        except Exception as e: print("kernel gzip fail",e)
    else:
        print("kernel not gzip at start",kernel[:16].hex())
for n in ['boot','recovery','fota','fotabk']:
    parse(n)
