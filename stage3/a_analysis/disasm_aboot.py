import capstone, sys
d=open('stage3/a_analysis/parts/aboot.img','rb').read()
off=int(sys.argv[1],0); end=int(sys.argv[2],0); base=0x8f600000
code=d[off:end]; addr=base+(off-0x8000)
md=capstone.Cs(capstone.CS_ARCH_ARM, capstone.CS_MODE_ARM)
for insn in md.disasm(code, addr):
    print(f"{insn.address:08x}: {insn.mnemonic:8s} {insn.op_str}")
