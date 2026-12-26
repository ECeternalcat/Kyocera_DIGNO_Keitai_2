import os, sys, struct
BASE=os.path.dirname(os.path.abspath(__file__))
def extract(name):
    data=open(os.path.join(BASE,'ramdisks',name,'ramdisk.cpio'),'rb').read()
    out=os.path.join(BASE,'ramdisks',name,'root')
    os.makedirs(out,exist_ok=True)
    i=0; entries=[]
    while i+110<=len(data):
        if data[i:i+6]!=b'070701':
            # find next magic
            j=data.find(b'070701',i+1)
            if j<0: break
            i=j; continue
        hdr=data[i:i+110]
        fields=[int(hdr[6+k*8:6+(k+1)*8],16) for k in range(13)]
        ino,mode,uid,gid,nlink,mtime,filesize,devmajor,devminor,rdevmajor,rdevminor,namesize,check=fields
        name=data[i+110:i+110+namesize-1].decode('utf-8','replace')
        i+=110+namesize
        i=(i+3)&~3
        filedata=data[i:i+filesize]
        i+=filesize
        i=(i+3)&~3
        entries.append((name,mode,filesize))
        if name=='TRAILER!!!': break
        rel=name.lstrip('/')
        p=os.path.join(out,rel)
        if mode & 0o170000 == 0o040000:
            os.makedirs(p,exist_ok=True)
        elif mode & 0o170000 == 0o120000:
            try: os.makedirs(os.path.dirname(p),exist_ok=True)
            except: pass
            try: os.symlink(filedata.decode('utf-8','replace'),p)
            except OSError: open(p+'.symlink','w').write(filedata.decode('utf-8','replace'))
        elif mode & 0o170000 == 0o100000:
            os.makedirs(os.path.dirname(p),exist_ok=True)
            open(p,'wb').write(filedata)
            os.chmod(p,mode&0o777)
    return entries
for n in ['boot','recovery','fota','fotabk']:
    entries=extract(n)
    with open(os.path.join(BASE,'logs',f'cpio_list_{n}.txt'),'w',encoding='utf-8') as f:
        for name,mode,size in entries:
            f.write(f"{mode:07o} {size:8d} {name}\n")
    print(n,len(entries),'entries')
