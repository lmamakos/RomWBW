CamelForth for the MrZ80
========================

These files replace the CamelForth of the parent directory in the MrZ80
ROMs.  They are built in the MrZ80 repository; "make romwbw" there copies
them here before it builds the ROMs.  Do not edit them here.

camel80wbw.bin  The kernel, a ROM application at the end of ROM bank 3
                (FTM_xxx in Source/HBIOS/layout.inc).  Boot loader key F.
                Source: forth/camel80.azm, forth/plat-hbios.azm
FORTH.LIB       Its library, text on the ROM disk (rom384_mrz80.dat in
                Source/RomDsk/Makefile).
                Source: forth/romwbw/mklib.py

chkdisk.py belongs here.  The ROM disk build uses it to check that FORTH.LIB
is on the disk in one piece, which the kernel depends on.

The Windows build (Build.cmd) puts the kernel in the ROM but not the
library on the ROM disk; the kernel then starts without it.
