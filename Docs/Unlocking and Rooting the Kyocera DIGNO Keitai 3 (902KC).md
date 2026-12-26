Unlocking and Rooting the Kyocera DIGNO Keitai 3 (902KC)
========================================================

_2026 Jun 05_

For the longest time it’s been thought that the Kyocera DIGNO Keitai 3 phone models 902KC, 903KC, 904KC were not possible to unlock and root, other than a single post allegedly sharing their success in July 2025 on [Reddit r/flipphones](https://www.reddit.com/r/flipphones/comments/1lrodew/original_developer_for_some_special_things_here/). There have been no public steps shared on how to achieve root.

Since picking up a 902KC model for myself at the end of 2023, I’ve attempted on numerous occasions to root the device and work around the guards set by Kyocera. Each time I made some small progress and gained a better understanding of the device. In my most recent endeavours from March - May 2026, I’ve been successful in unlocking the bootloader and rooting the device.

This guide will walk you through unlocking and rooting the device yourself.

If you’re interested in the technical side, I’ll be writing a separate post covering findings from reverse engineering the device’s sbl1 binary (the secondary bootloader). It’ll document the various boot modes accessible via the SD card trigger system, including the OEM SAHARA debug protocol (which provides full read/write to the device eMMC). It’s highly likely Kyocera ships this functionality across their other Qualcomm devices.

![Screen view of the 902KC bootloader unlocked](https://j4ln.com/blog/unlocking-and-rooting-the-kyocera-digno-keitai-3-902kc/images/902kc-unlocked.webp)
Prerequisites
-------------

Before starting, you’ll require a microSD card and a memory card reader to read/write it from a system. This will hold the trigger file which the device will read during boot.

ADB and fastboot will be used throughout this guide too. Follow the steps below to set this up on the device and your system.

### Set Up ADB and fastboot

At points in this guide [adb](https://developer.android.com/tools/adb) and [fastboot](https://android.googlesource.com/platform/system/core/+/master/fastboot/#fastboot) will be used to communicate with the device.

To use with the device you must first enable USB debugging within the device’s system settings:`adb`

1. Enable developer mode: `Settings > About phone > Build number (press until you see "You are now a developer!")`
2. Enable USB debugging: `Settings > More settings > Developer options > USB debugging`

On your system you’ll then need to install Android SDK Platform Tools for access to and . This can be installed via a package manager or directly from the [Android Developers](https://developer.android.com/tools/releases/platform-tools#downloads) site.`adb``fastboot`

Once installed you can test by plugging the device into your system and running in a terminal. You will be prompted to allow debugging on your device when you do this.`adb``adb devices`
Unlocking the Bootloader
------------------------

The first step to rooting the device will require the bootloader to be unlocked.

Warning

Unlocking your bootloader will require all data to be erased if encryption is set up. Back up anything important before proceeding.

To check if your device’s storage has been encrypted navigate to . Here the option will show as encrypted or not.`Settings -> Lock/Security -> Encryption & credentials``Encrypt phone`

### Prepare for Unlocking

Before proceeding to access , the microSD card needs preparing with a trigger file, and OEM unlocking enabled on the device.`fastboot`

You can enable OEM unlocking within the device’s system settings:

1. Enable OEM unlocking: `Settings > More settings > Developer options > OEM unlocking`

Prepare the microSD card:

1. Mount the card to your system with a memory card reader
2. Format the card as (this will erase the card’s data)`MS-DOS (FAT) / FAT32`
3. Create a new file on the card with content `FASTBOOT``DEVKEYDL`
   * On macOS or Linux you can use in a terminal`echo "DEVKEYDL" > FASTBOOT`

### Entering fastboot and Unlocking

With the device and microSD card ready, insert the card into the device’s SD card slot (this is behind the removable battery) and power on the device.

You’ll have entered fastboot!

![Screen view of the 902KC fastboot menu](https://j4ln.com/blog/unlocking-and-rooting-the-kyocera-digno-keitai-3-902kc/images/902kc-fastboot-menu.webp)

Now plug the device into your system and run in a terminal. If successful you’ll see your device’s serial number output.`fastboot devices`

Tip

If you confirmed that your device’s storage is not encrypted you can skip erasing the device data. In this case only run the first command below.

Next run the following commands to unlock the bootloader and wipe the device:
    fastboot oem unlock-go
    fastboot erase userdata
    fastboot erase cache
    fastboot format userdata
    fastboot format cache

In the fastboot menu the will now display as .`DEVICE STATE``unlocked`

You can now remove the microSD card from the device and power it back on to confirm your device boots into Android (it may take 2-3 minutes the first time if userdata was wiped).
Rooting the Device
------------------

With an unlocked bootloader the next step is to root the device. TWRP (Team Win Recovery Project) and Magisk will be used for this.

### Prepare for Rooting

To root the device, Magisk will patch the of the device for us. With the patched image it can be flashed to the device from within .`boot.img``fastboot`

#### Magisk Setup

Start by preparing Magisk on the device by installing it from [F-Droid](https://f-droid.org/en/packages/com.topjohnwu.magisk/) or [GitHub](https://github.com/topjohnwu/Magisk/releases).

You can install the downloaded APK directly on the device or sideload it with . Here’s an example of sideloading v30.7 of Magisk: .`adb``adb install Magisk-v30.7.apk`

#### Dumping the boot.img

Magisk requires the device’s for it to patch. To access this, the device will be booted into a custom recovery known as TWRP. This custom recovery will provide root access in an from where the can be dumped.`boot.img``adb shell``boot.img`

A TWRP recovery image has been built for the Kyocera 902KC device by myself, and can be downloaded from my [j4ln/Action-TWRP-Builder-Kyocera_902KC](https://github.com/j4ln/Action-TWRP-Builder-Kyocera_902KC) repository under [Releases](https://github.com/j4ln/Action-TWRP-Builder-Kyocera_902KC/releases).

Note

The build of this image can be audited under the [GitHub Actions workflow runs](https://github.com/j4ln/Action-TWRP-Builder-Kyocera_902KC/actions) within the repository. The accompanying device tree used in the build is published on GitHub too at [j4ln/android_device_kyocera_902KC](https://github.com/j4ln/android_device_kyocera_902KC).

Insert the microSD card (containing the fastboot trigger file) back into the device’s SD card slot and power on the device.

Once in fastboot, boot the downloaded TWRP recovery.
    fastboot boot recovery.img

From within TWRP, dump the boot image of the device and pull the image off the device with .`adb`
    adb shell dd if=/dev/block/bootdevice/by-name/boot of=/sdcard/boot.img
    adb pull /sdcard/boot.img

You can now remove the microSD card from the device and power it back on into Android for the next steps.

#### Patching the boot.img

Once you have booted back into Android use again, this time to push the image dumped from TWRP recovery onto the device storage. This is so it can be provided to the Magisk app for patching.`adb`
    adb push boot.img /sdcard/TWRP/

Now open the Magisk app installed or sideloaded earlier and follow the steps below to patch the boot image.

Note

Leave the default options presented during install. Magisk auto-detects these.

1. Patch file: `Magisk -> Install -> Next -> Select and patch a file`
2. Select file to patch: `Data Folder -> File manager -> TWRP -> boot.img -> Let's Go`

Once Magisk has finished you’ll see an message notifying you of it having saved the patched boot image to your device’s Download folder.`All done!`

![Screen view of Magisk showing installation finished](https://j4ln.com/blog/unlocking-and-rooting-the-kyocera-digno-keitai-3-902kc/images/magisk-patched.webp)

Using pull the patched image from the device to your system.`adb`
    adb pull /sdcard/Download/magisk_patched_[random_strings].img

### Rooting the Device

With the patched boot image pulled off the device all that’s left is for it to be flashed with .`fastboot`

#### Flashing the Patched boot.img

Insert the microSD card (containing the fastboot trigger file) back into the device’s SD card slot and power on the device.

Once in fastboot, flash the patched boot image.
    fastboot flash boot magisk_patched_[random_strings].img

You can now remove the microSD card from the device and power it back on into Android for the final check.

Open Magisk and confirm you have successfully rooted the device.

![Screen view of Magisk showing rooted](https://j4ln.com/blog/unlocking-and-rooting-the-kyocera-digno-keitai-3-902kc/images/magisk-rooted.webp)
