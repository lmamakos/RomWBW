#!/usr/bin/env python3
"""chkdisk.py ROMDISK FORTH.LIB -- check that the file is on the 384 KB ROM
disk in one piece, where the MrZ80's CamelForth will look for it.

The kernel (plat-hbios.azm in the MrZ80 repository) reads only the first block
number of the file from the directory, so this looks it up in the same way.
"""
import sys

disk = open(sys.argv[1], 'rb').read()
lib = open(sys.argv[2], 'rb').read()
start, records = None, 0
for i in range(0, 256 * 32, 32):
    e = disk[i:i + 32]
    if e[0] == 0 and bytes(c & 0x7F for c in e[1:12]) == b'FORTH   LIB':
        records = max(records, e[12] * 128 + e[15])
        if e[12] < 2:
            start = e[16] * 2048
if start is None:
    sys.exit('chkdisk: no FORTH.LIB on ' + sys.argv[1])
if records * 128 < len(lib) or disk[start:start + len(lib)] != lib:
    sys.exit('chkdisk: FORTH.LIB is not in one piece on ' + sys.argv[1])
print('FORTH.LIB: sector %d of the ROM disk, %d bytes' % (start // 512, len(lib)))
