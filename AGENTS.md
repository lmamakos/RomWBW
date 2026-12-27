# RomWBW port for the MiSTer FPGA system

This project is a port of RomWBW to add support for the MiSTer FPGA
game system.  The MiSTer system is Z80 based, has 128 MB of SDRAM and
64 KB of Block RAM, along with an MMU that's compatible with the MM_Z2
support (though on different ports).  That project is called **MrZ80**
and is developed in a seperate git repo.


## Port status

- Platform ID: `PLT_MRZ80` (29) in `Source/HBIOS/hbios.inc`
- Config files: `Source/HBIOS/cfg_MRZ80.asm` and
  `Source/HBIOS/Config/MRZ80_std.asm`
- Upstream base: tag `v3.7.0-dev.28`, merged (not rebased) into the `MrZ80`
  branch, so `git diff v3.7.0-dev.28 MrZ80` shows this port's changes.
  `master` is a copy of upstream at that tag.  To move on, fast-forward
  `master` to the new tag and merge the tag.
- Build: `make -B -C Source/HBIOS ROM=MRZ80_std` (`-B` because the makefile
  does not know which files `hbios.asm` includes)
  produces `Binary/MRZ80_std.rom` (plus `.upd` and `.com`).
- The 512K `MRZ80_std.rom` **is** the .BIN file the MrZ80 FPGA loads:
  4 x 32K HBIOS banks (HBIOS, loader/OS, apps, utils) followed by the
  384K ROM disk.  Rename it to `.bin` if the MiSTer tooling requires
  that extension.
- CP/M apps ship on the hard disk images, not in the ROM: `Binary/Apps/*.com`
  are packed by `make -C Source/Images` into the per-distro slices
  (`hd1k_cpm22.img`, `hd1k_cpm3.img`, ...) and then concatenated into the
  aggregates `hd1k_combo.img` and `hd1k_all.img`, which is what gets copied to
  the SD card.  Rebuild both levels after changing an app, and copy the results
  to `Binary/`.  Since 7017ab05 the aggregates depend on the slices they
  contain; before that an app change refreshed the slices and left stale
  aggregates behind, so a freshly built image could still hold the old program.
  To replace a mounted image cleanly, move the old file aside and write a new
  one (the core keeps the renamed inode open).


## Design decisions

- 512K "ROM" = the .BIN image the FPGA loads into SDRAM at physical
  address 0 (16K pages 0-31).  2048K "RAM" = the SDRAM immediately
  above it (pages 32 and up).  This is the standard Z2 layout with a
  larger RAM, so the standard `MM_Z2` memory manager is reused
  unmodified:
  - Frame registers `MPGSEL_0..3` = I/O ports 0xB0-0xB3
  - `ROMSIZE=512` / `RAMSIZE=2048` make all of the standard bank math
    work: `HBX_BNKSEL` adds `ROMSIZE/32` (16 banks) for RAM, and the
    common top-32K maps to the last two pages of RAM.
- MMU initialization (the MM_Z2 section of `Source/HBIOS/hbios.asm`)
  runs the standard setup (ROMBOOT low-page writes + common-area
  frame 2/3 setup), except the `OUT (MPGENA),A` enable write is
  skipped for `PLT_MRZ80` because the MrZ80 MMU is always enabled.
  `MPGENA` is additionally pointed at 0xBD, a reserved write-ignored
  port in the MMU window, as belt-and-suspenders.
- The FPGA preloads the .BIN into SDRAM and starts the Z80 at logical
  0x0000 with the boot ROM already disabled, so no write to the 0x38
  ROM-disable port is needed.
- Consoles = the ACIA (6850) driver, three units (`ACIACNT=3`):
  unit 0 = the serial port at 0x82 (bufferedUART, the boot console),
  unit 1 = the video terminal + keyboard (base 0x80) and unit 2 = the
  other serial port, at 0x84.  The MrZ80 has two serial ports, to the
  MiSTer's Linux and to the USER connector; its OSD says which one is at
  0x82.  A core without the port at 0x84 reads FF there, and unit 2 is not
  found.  `acia.asm` supports 1 to 4 chips here, 2 upstream; the settings
  `ACIA2*` and `ACIA3*` are in `cfg_MASTER.asm`.  All devices emulate the 6850 master reset that `ACIA_DETECT`
  relies on (MrZ80 R44: control bits 1:0 = 11 -> status 00 until the
  next control write).  `AUTOCON` lets a key pressed on any of them at the
  loader prompt take the console.  The video terminal sends VT100/xterm
  sequences for the arrow, Home/End, Ins, Page and function keys and 1B
  for Esc.  (Before MrZ80 R44 the console was the SSER simple serial
  driver on 0x82/0x83; its settings are still in `cfg_MRZ80.asm`,
  disabled.)
- The baud rate is set in the MiSTer OSD, not in software, so
  `DEFSERCFG` is report-only.  `ACIA0CLK`..`ACIA2CLK` are set to 153600
  (9600 x 16) only so that the driver's baud-rate check accepts 9600
  with its divide-by-16 setting; the video terminal has no baud rate.
- `INTMODE=1`: four sources drive the Z80 `INT` pin, ANDed (active low)
  in the MrZ80 core: the IntervalTimer (`Components/TIMER/IntervalTimer.vhd`,
  ports 0xD0-0xD3) and the three ACIAs' interrupt outputs (MrZ80 commit
  `6dc802c`).  Each handler in the IM1 call list checks its own device's
  status and returns "not handled" if the request is not its own, so they
  share the level interrupt.  Disk I/O is still polled.  The timer is
  driven by its own HBIOS module,
  `Source/HBIOS/itim.asm` (enabled by `ITIMENABLE`, base `ITIMIO`), which
  follows the `sctim.asm` pattern: PREINIT stops the timer, probes it by
  reading back the INTERVAL registers and hooks `ITIM_INT` into the IM1 call
  list; INIT programs INTERVAL = 1000 / `TICKFREQ` ms and starts it
  periodic (auto-restart).  `ITIM_INT` acknowledges the level interrupt and
  chains to `HB_TIMINT`, which maintains `HB_TICKS`/`HB_SECS` (SYSGET TIMER,
  boot timeout).  `TICKFREQ` must divide 1000 (default 50 Hz = 20 ms);
  other values fail the build.  A missed tick (interrupts masked > 1
  interval) sets the sticky OVERFLOW status bit but is not compensated.
  Wall-clock time comes from the DS12887 via the stock DS12RTC driver
  (`DS12RTC_BASE`=0x70).  The CPU runs at 10 MHz (50 MHz core clock
  divided by 5).
- `ACIAINTS=FALSE`: the ACIAs are polled, although their INT outputs are
  wired.  Characters wait in the receive FIFOs of the hardware until HBIOS
  is asked for them.  With TRUE, the IM1 handler moves each character into
  the driver's 32-character ring buffer: about 780 T-states each, when one
  arrives every 868 at 115200 baud and 10 MHz.  The ring overflows and the
  FIFOs stay empty, so flow control does not help.  `ACIAINTS` is TRUE in
  `cfg_MASTER.asm`, so other platforms are unchanged.  The timer tick uses
  the interrupt in either case.
- `ACIA_BLKIN` in `acia.asm` (polled build only) is the ACIA's own version
  of BF_CIOBLKIN, about 66 T-states a character.  RZ needs it at 10 MHz.
  Block output is the common `CIO_BLKOUT`: a faster one makes SZ slower,
  since the transmitter holds one character and each call then sends less.
- Sound = the stock AY driver (`ay.asm`) with `AYENABLE=TRUE`,
  `AYMODE=AYMODE_COLECO`, `AY_CLK=1789772`.  The MrZ80 has two YM2149s
  (`Components/PSG/MrZ80_PSG.sv`, MrZ80 `HARDWARE.md` "PSG sound"):
  device 1 at 0x50 (select) / 0x51 (data) is exactly the Coleco port
  layout, and the PSG runs at the MSX clock, so the driver needs no
  changes.  Its probe (write R2 = 55h, read it back from 0x51) finds the
  chip; the boot banner shows `AY: MODE=COLECO IO=0x50`.  RomWBW drives
  only one AY; device 2 at 0x68 (select) / 0x60 (data) is for software
  that knows about it (vibetune: VTUNECFG dual-card, second card "EB").
  Both ports of each pair read back the selected register.  Stereo
  panning (Mono/ABC/ACB) is an MrZ80 OSD option, not a RomWBW setting.
  Note that TUNE.COM does its own chip detection on top of the driver: it
  writes R2 = 0AAh and reads it back from the third column (RIN) of its
  config table.  Every Coleco row there uses 0x52, the RC Sound Module's read
  port, which the MrZ80 does not decode, so the platform-29 row uses
  RIN = 0x51 instead - the chip answers reads on both ports of its pair.
  With that row present plain `TUNE file.pt3` finds the chip too, verified on
  hardware 2026-11-04 (`TUNE VICTORY.PT3` prints
  `MrZ80 YM2149 PSG (50H/51H), timer mode` and plays); `-coleco` (which skips
  the probe) and `--hbios` (which plays through the driver) work either way.


- MrZ80 utilities slice: `Source/Images/hd_mrz80.txt` + `d_mrz80/` build `hd1k_mrz80.img`
  (8 MB; the Z3PLUS slice plus our files in user area 5; the build only scans `d_mrz80`, so
  the z3plus user-area files are listed in the .txt by glob) holding `MZINFO.COM` (source and test in the MrZ80 repo,
  `utils/`; it prints the user bank's physical address for SSP breakpoints and dumps
  MrZ80 hardware state), the MrZ80 build of vibetune (`vtune.com`, `vtunecfg.com`,
  from `~/vibetune`; `TS_PORTS_MRZ80` adds the second YM2149 at 0x68/0x60), a
  `VTUNE.CFG` preset and the PT3 tunes.  It is the last slice of `all.def` (after the two
  blanks, so no existing slice moves), hence in `hd1k_all.img`, not in combo.  Build the chain with `make -C ../MrZ80/utils
  slice` after `make -C ../vibetune`; the slice needs `Binary/Apps/mzinfo.com`,
  `vtune.com` and `vtunecfg.com` to exist.  Rebuild `hd1k_all.img` after changing it.

## MrZ80 I/O ports used by RomWBW

| Port(s) | Function |
|---------|----------|
| `0x38`  | ROM-disable trigger. Any write disables the boot ROM at 0x0000-0x1FFF. Not needed when the .BIN is preloaded (ROM is already off). |
| `0x50`-`0x51` | PSG device 1 (YM2149): 0x50 register select, 0x51 data; both read the selected register. Driven by `ay.asm` (`AYMODE_COLECO`). Select values 0x80-0x99 reach the MrZ80 stereo mixer registers (not used by RomWBW). |
| `0x60`, `0x68` | PSG device 2 (YM2149): 0x68 register select, 0x60 data. Not used by RomWBW (vibetune's "EB" second card). |
| `0x80`  | Video terminal + keyboard (6850 model): status (read) / control (write). ACIA unit 1. |
| `0x81`  | Video terminal: keyboard (read) / display (write). |
| `0x82`  | bufferedUART: status (read) / control (write). ACIA unit 0. |
| `0x83`  | bufferedUART: data. |
| `0x84`, `0x85` | The other serial port, the same registers. ACIA unit 2. |
| `0x88`-`0x8F` | SPI SD card controller (`sd_controller.vhd`), driven by `mrz80sd.asm` (unit 2 of the MRZ80SD driver, `MRZ80SDCNT=2`). The capacity comes from the controller (control command `$02`, 4 bytes, the same on both devices). MrZ80 cores without that command ignore it; the driver then uses `MRZ80SD1BLKS` (default `$3B00000` = 30208 MB, just under the real size of a typical "32 GB" card; set it to the real card size, because on those cores a read past the card end hangs the controller until reset). Block numbers are 32 bits: LBA0-LBA3 at +2..+5 (write). LBA3 needs an MrZ80 core with commit `0141f56`; older cores ignore it, so with more than `$1000000` blocks (which includes the default) accesses above 8 GB wrap to the start of the card. The driver uses at most 1 TB of a card; the limit is HBIOS's: the seek call uses bit 31 as the LBA flag. Status bit 4 = init busy (stays set when no card is present). |
| `0x90`-`0x97` | HPS image block device (`hps_blockdev.vhd`), driven by `mrz80sd.asm` (unit 1 of the MRZ80SD driver). Capacity from control command `$02`, with the size registers at +5..+7 (read) as the fallback on older cores; +5 is LBA3 on write (always 0 here, images are at most 8 GB). |
| `0xB0`-`0xB3` | MMU frame 0-3 page registers, low byte (Z2-compatible). |
| `0xB4`-`0xB7` | MMU frame 0-3 page registers, high byte (pages > 255; unused here since the max page number is 63). |
| `0xB8`-`0xBC` | MMU direct-access window: 4 pointer bytes (LSB at 0xB8) + data port 0xBC (post-increments). Used by `HBX_BNKCPY`, `HBX_PEEK` and `HBX_POKE` when `MRZ80DAENABLE` (`MRZ80DABASE`=0xB8). |
| `0xBD`-`0xBF` | MMU reserved (reads 0, writes ignored). `MPGENA` is set to 0xBD. |
| `0xD0`-`0xD3` | Interval timer / Z80 `INT` source (`IntervalTimer.vhd`), driven by `itim.asm` (`ITIMIO`). INTERVAL lo/hi at +0/+1, CONTROL (w) / STATUS (r) at +2, COMMAND (w) / STATUS (r) at +3. Level interrupt; STATUS bit 3 = INTREQ, ACK = COMMAND bit 1. |


## Technical background details

More detail about the hardware implementation of the MrZ80 system is
available in ../MrZ80/HARDWARE.md that describes the memory layout
and various peripherals.

### MMU

The MMU maps 16K memory segments into 4 frames. The MMU is
compatible with the MM_Z2 in the basic ways.  The differences come
from supporting a 256MB address space, where the 128 MB of SDRAM
occupies the region starting at physical address 0, and the small
Block RAM starts right above it at the 128 MB mark.  The 8 bits
available in each of the page frame registers is not sufficient to
map all the address space, so there are additional registers to
allow the remaining address bits to be specified.

When writing the low bits of a page frame offset, the high bits are
zeroed, and then a subsequent write can supply those.  If only the
lower part of the address space is required, then the existing
Z2-compatible mapping registers are all that are required.

### ROM software

The FPGA loads an up to 512K long .BIN file into SDRAM at physical
address 0 and sets up the MMU so that the first 16K of Z80 logical
memory maps to the loaded image (reset mapping: frame 0 -> SDRAM
page 0, frames 1-3 -> SDRAM pages 1-3).  The boot ROM (in the 64K
Block RAM at physical 0x8000000) is disabled whenever the SDRAM
image is preloaded and execution starts at logical 0x0000.

#### CamelForth and the ROM disk

The MRZ80 ROMs have their own CamelForth (boot loader key `F`) and ROM disk;
other platforms are not affected.

- `Source/Forth/MrZ80/camel80wbw.bin` is appended to ROM bank 3 (`FTM_xxx` in
  `layout.inc`, 10K, checked in `HBIOS/Makefile`).  `romldr.asm` uses that
  entry when `PLATFORM == PLT_MRZ80`.  The upstream one stays in bank 2.
- `Source/RomDsk/rom384_mrz80.dat` replaces `rom384_wbw.dat`: `FDU.COM` and
  `FLASH.COM` left out (no such hardware), `FORTH.LIB` added.  The kernel
  needs `FORTH.LIB` in one piece, so it is copied last and
  `Source/Forth/MrZ80/chkdisk.py` checks it.
- Both files are built in ../MrZ80 (`forth/plat-hbios.azm`,
  `forth/romwbw/mklib.py`) and copied here by `make -C ../MrZ80 romwbw`.
  Do not edit them here.
- Test: `python3 ../MrZ80/forth/romwbw/wbw_check.py` boots
  `Binary/MRZ80_std.rom` in an emulator.

#### Inter-bank copy, peek and poke through the direct-access port

`MRZ80DAENABLE` (default FALSE in `cfg_MASTER.asm`, TRUE in
`cfg_MRZ80.asm`) replaces the bounce-buffer bank copy and the
bank-switching peek/poke in the HBIOS proxy (`hbios.asm`) with the MMU
direct-access port.  All other platforms build byte-identical ROMs, as
does MRZ80 with the flag FALSE.

- `HBX_DAPTR` loads the pointer with the physical address of bank A,
  address HL, using the same mapping as `HBX_BNKSEL`: 32K bank index =
  ROM bank ID, or RAM bank ID - $80 + `ROMSIZE`/32; an address at or
  above $8000 is always in the common bank (`BID_COM`).  It sits above
  the IVT, in space freed from `HBX_BUF`.
- `HBX_BNKCPY` maps the destination bank once and reads the source
  through port 0xBC with `INIR`.  The pointer walks physical memory but
  a logical source crossing $8000 must continue in common, so the source
  moves in pieces that end on its 256-byte page boundaries and the
  pointer is reloaded for each piece.  Interrupts stay masked during the
  copy, as before.  Roughly 22 T-states per byte instead of 48, before
  SDRAM wait states.  It returns like `LDIR` (and like the bounce copy):
  HL = source + length, DE = destination + length, BC = 0.  CP/M 3's
  `?MOVE` (`Source/CPM3/move.z80`) calls `HB_BNKCPY` at FFF6h directly
  and keeps HL/DE as the next addresses; the first version returned them
  swapped, and CP/M 3 and ZPM3/Z3PLUS fell back to the boot loader
  while CP/M 2.2 and ZSDOS ran.  `testing/bnktest.asm` in the MrZ80
  repo checks this (its pass 1b).
- Verified on hardware 2026-11-24: `BNKTEST` passes; CP/M 2.2 and
  Z-System from the ROM disk, and CP/M 3 and Z3PLUS from SD slices, boot
  and run.  Timings from `BNKTEST` (HBIOS calls included): bank copy
  1992 us/KB against 4160 us/KB with the bounce buffer (2.09x); one
  SYSPEEK 108 us against 119 us (the HBIOS call itself is about 70 us of
  that).
- `HBX_PEEK`/`HBX_POKE` load the pointer and do one `IN`/`OUT`: no bank
  switch, no stack switch.  `SYS_PEEK`/`SYS_POKE` still mask interrupts
  around the call, which keeps loading the pointer and the access atomic.
- `HBX_BUFSIZ` drops from 64 to 16 bytes: the buffer is now only
  `HBX_INVOKE`'s temporary stack.  The build therefore rejects
  `MDFFENABLE` (flash routines run from `HBX_BUF`), and any memory
  manager other than `MM_Z2` on a Z80.  Proxy space: INT stack 64 bytes
  (was 44), TEMP stack 36 bytes (was 22).
- Rule: nothing that runs at interrupt level may use ports 0xB8-0xBC.

### RAM disk

The 2048K of RomWBW RAM occupies the SDRAM immediately above the 512K
ROM image (starting at page 32).  The build reports 16 ROM banks (12 of
them the 384K ROM disk), 64 RAM banks (48 of them the 1536K RAM disk)
and 11 application banks.

### Serial ports

There are 3 emulated serial ports available.  The MiSTer OSD
(on-screen display) menus are used to specify the baud rate.  It's
not possible to presently set the baud rate, bits per character or
parity from code.  This may change in the future.

The port wired into the Z80 I/O space is the `bufferedUART`
(../MrZ80/Components/UART/bufferedUART.vhd): a 6850 ACIA compatible
device with a 64-byte RX FIFO and hardware flow control.  It is 8N1
only with no parity.  Note that it only transmits when `n_cts` is
low; `n_dcd` is hardwired low but `n_cts` comes from the FPGA pin.


## Future work / TODO

- Sound: hardware-test vibetune single-chip and dual-card.  Plain
  `TUNE file.pt3` (auto-detect) and `TUNE file.pt3 -coleco` both play on
  hardware (2026-11-04).  A second AY driver instance for device 2
  (0x68/0x60) would need `ay.asm` changes; not planned.
