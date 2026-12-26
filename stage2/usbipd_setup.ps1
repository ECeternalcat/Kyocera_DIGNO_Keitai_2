$ErrorActionPreference = 'Continue'
$base = 'D:\Projects\Kyocera_DIGNO_Keitai_2\stage2\logs'
$usbipd = 'C:\Program Files\usbipd-win\usbipd.exe'
& $usbipd bind --hardware-id 0482:0a7f *>> "$base\usbipd_bind.log"
Start-Sleep -Milliseconds 300
& $usbipd attach --wsl --hardware-id 0482:0a7f --auto-attach *>> "$base\usbipd_attach.log"
