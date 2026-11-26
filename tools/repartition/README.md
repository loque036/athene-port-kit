# athene system partition resize

> **Does not work on the Moto G4: do not use.** Tested on the phone 2026-11-26: the zip writes
> the new table correctly, but the Motorola bootloader writes the stock partition table back on
> the next boot (the disk is byte-for-byte the pre-resize table again). Nothing is lost, because
> userdata never moves and nothing is written into the moved partitions before the reboot, but the
> resize does not last. Kept for reference.

Two recovery zips that grow `/system` without touching your data.

| Partition | Stock | Resized |
|-----------|------:|--------:|
| oem (45)    |   656 MB |   16 MB |
| cache (46)  |   256 MB |   64 MB |
| system (47) |  2560 MB | 3392 MB |
| userdata (48) | unchanged | unchanged |

`oem` is Motorola's carrier-config partition. LineageOS never mounts it. `cache` only holds
recovery logs on these builds (no OTA). The three partitions are next to each other, right
before `userdata`, so only their GPT entries change. Numbers, names, type and unique GUIDs and
attributes are kept, so `/dev/block/by-name/*` keeps working.

## Use

1. Boot TWRP 14.1 for athene (it has `sgdisk`). Put the zip on internal storage or the SD card,
   not on `/cache`.
2. Flash `athene-system-resize-<date>.zip`. It checks that the phone is athene with exactly the
   stock layout and stops otherwise, saves a GPT backup (`athene-gpt-before-resize-*.bin`, next
   to the zip and in `/tmp`), rewrites the three entries, and checks the result (it puts the
   backup back if something looks wrong).
3. If the zip says so: **Reboot > Recovery**, then **Wipe > Advanced > Cache + System**.
4. Flash the ROM. ROMs built for the 2560 MB system also still install.

`athene-system-restore-<date>.zip` does the opposite. After it, flash a ROM for the stock
layout or stock firmware (stock firmware also restores the `oem` contents).

Manual restore from a backup: `sgdisk --load-backup=athene-gpt-before-resize-<stamp>.bin /dev/block/mmcblk0`.

## Build

    python3 pack.py <outdir> [YYYYMMDD]

Test on a disk image: `TEST=1 DISK=disk.img sh update-binary.sh 3 1 x.zip` (with `@MODE@`
replaced). `test.sh` builds a copy of the athene GPT and runs both directions.

Tested 2026-11-25 in TWRP 14.1 on the phone against an exact copy of its GPT (loaded from
`sgdisk --backup` into a sparse file in /tmp): resize, resize again, restore, restore again,
all OK. The real disk was not touched. Notes from the phone: the GPT holds only 48 entries,
the partitions carry Motorola attribute flags (oem 100000000000C648, cache 0058, system
100000000000C6C8), and the AOSP sgdisk in TWRP only takes long options (`--info=N`, not `-i N`).
