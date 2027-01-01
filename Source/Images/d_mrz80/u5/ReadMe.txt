===== MrZ80 Utilities Disk for RomWBW =====

This disk is the Z3PLUS disk (Z-System on CP/M 3, bootable, with the
usual RomWBW utilities in user areas 0, 10 and 15) with the MrZ80
programs added in USER AREA 5.  From any drive that can see this
disk, for example M:

    A>USER 5
    A>M:
    M5>MZINFO

(or MZINFO M5: ... however your shell addresses a drive and user).
Everything below is in user area 5.

== MZINFO.COM ==

Reports where the program is running and what the MrZ80 hardware is
doing.  Its first job is to give you the physical address needed to
set a breakpoint in the SSP monitor, because the SSP compares PHYSICAL
addresses and a logical address you type is translated through the
map of the bank the Z80 happens to be parked in (often the HBIOS
bank, not the program's).

    MZINFO              MMU frames, HBIOS bank IDs, this program's
                        physical address, the SSP B command to use
    MZINFO ADDR hhhh    physical address of a logical address
    MZINFO BANK bb oooo physical address of RomWBW bank bb, offset
    MZINFO PANEL        front-panel switches S31..S0, encoder, controls
    MZINFO PANEL BRIGHTNESS [n|+|-] LED brightness 0-255 (+ and - step 20)
    MZINFO PANEL PROFILE [n|+|-]    panel profile 0-7 (+ and - step 1)
                            (with no value, each just reports the current one)
    MZINFO SYS          HBIOS version, CPU clock, ROM/RAM banks
    MZINFO PSG          both YM2149s: registers, tones, mixer, volumes
    MZINFO PSG TONE d ch hz [vol]   play a tone (d = chip 1 or 2, ch = A B C,
                        28-20000 Hz, volume 0-15, default 12)
    MZINFO PSG OFF [d [ch]]         silence everything, one chip or one channel
    MZINFO PSG MIX d ch mode        chip mixer: TONE, NOISE, BOTH or OFF
    MZINFO PSG PAN d ch pos         LEFT, CENTRE, RIGHT, or two gains 0-255 (L R)
    MZINFO PSG MASTER n [n]         stereo master volume 0-255 (128 = 100%)
    MZINFO PSG PLAY [d] [ch] [/vol] [/H] source   play an RTTTL ringtone (see RTTTL)
    MZINFO TIMER        uptime counter and interval timer
    MZINFO RTC          real-time clock
    MZINFO ALL          everything
    MZINFO DZOFF        Dazzler and bitmap graphics off: the normal screen
    MZINFO HELP

Commands may be shortened to a prefix (P = PANEL, PS = PSG, S = SYS).
Addresses are hexadecimal.  Physical addresses are 7 hex digits, as
the SSP monitor shows them after its PHY command.

Example (CP/M 2.2, a program at 0100h in the user bank BEh):

    A>MZINFO
    ...
    This program runs at 0100h in frame 0:
      physical 0270100  RAM bank BEh +0100h  (user bank)
    To break on it from the SSP monitor:
      PHY
      B 0 0270100 X

To count how often it runs instead of stopping, give the breakpoint a
Forth word (see doc/OVERVIEW.md, "Breakpoint hooks").

MZINFO refuses to run on anything but a MrZ80 (HBIOS platform 29).
It only reads the hardware; the PSG select latch, the RTC index and
the interval timer's tick latch are touched with interrupts off.

== MZSHOW.COM and the .PNG pictures ==

Shows a picture in place of the terminal until you press a key.  The
core must have the bitmap graphics page; MZSHOW says so if it has not.

    MZSHOW              the picture built into the program
    MZSHOW name         the picture in the file NAME.PNG

    M5>MZSHOW DIE

The pictures here are CHIP, DIE, PANEL and STRIPES.  Add your own: PNG
files of 320x200 or 320x180 pixels with an 8-bit palette, not
interlaced.  A 320x180 picture fills the whole screen.  Each color is
shown as the nearest of the 256 that the display has.

== GFXDEMO.COM ==

Test pictures for the bitmap graphics page: all 256 colors, a frame and
a grid at 320x200 and at 320x180, and two scrolling pictures.  Any key
goes on to the next picture, Esc ends the program.  The core must have
the bitmap graphics page; GFXDEMO says so if it has not.

== TMSDEMO.COM ==

Test picture for the TMS9918A video chip at ports 98h and 99h: 16 bars,
one for each color (the first two are black), with a fine checkerboard in
the bottom third and eight balls moving in front.  Any key ends it.  If it
says that there is no TMS9918A, set Graphics Device in the OSD's Settings
to Auto.

== WASTENOT.COM ==

WASTE NOT, a game for the TMS9918A video chip that plays itself.  Unused
logic gates fall out of the FPGA, and a Z-80 has to catch them before they
go to waste.  Bugs are worth catching, too (they become features); stay
away from the light bulbs, which are sensible ideas.  The round is won when
the FPGA is full, and lost with the tenth wasted gate.

Leave it alone and it goes on for ever, with three other scenes between
the rounds, and with music on the first sound chip.  To play, press a key
on the title page:

    left, right arrow   or A and D: run that way
    space bar           stop
    M                   sound off and on
    Esc                 back to CP/M, from anywhere

After five seconds without a key the Z-80 takes over again.

== TEKDEMO.COM and the .TEK files ==

Graphics on the Tektronix 4014 screen of the video terminal.  Run it at
the MrZ80's own screen and keyboard; at any other console it says that no
4014 answers.  Choose from the menu:

    1       a plot, with all types of lines and sizes of letters
    2       bold strokes, and a cube that turns without being stored
    3       a sketch pad: draw with the mouse, or the cursor keys
    4       three pictures of a battle computer, BATTLE1.TEK to BATTLE3.TEK
    5       a gallery: the Earth, a knot and a sea shell
    6       equations, computed by the Z-80 while you watch.  They need the
            floating point unit; without it there is a message
    7       all .TEK files of this user area, one after the other
    Space   all but the sketch pad, one after the other
    Esc     back, and from the menu to CP/M

While a picture is drawn, a key switches to full speed and back.  When it
is finished, a key shows the next one.

A .TEK file has the bytes for a 4014, as gnuplot writes them with "set
terminal xterm".  TEKDEMO can begin with files:

    M5>TEKDEMO DRAGON         DRAGON.TEK
    M5>TEKDEMO B:             all .TEK files of drive B

Shift-Home shows the text screen, and the picture again.  The coastlines are
from Natural Earth, which is in the public domain.  The ships are
drawings by Monty McGraw, 2025, under the license CC BY-NC 4.0: not for
commercial use, and with his name.  The same goes for
BATTLE2.TEK and BATTLE3.TEK.
https://github.com/mmcgraw74/Tektronix-4051-4052-4054-Program-Files

== BNKTEST.COM ==

Tests how HBIOS copies, reads and writes memory in other banks, and
measures the time.  It overwrites the first two application banks.

== CAMELF.COM and FORTH.BLK ==

CamelFORTH for CP/M.  This version uses the custom instructions of the
MrZ80's processor, which make it much faster; on any other Z80 it says so
and returns to CP/M.  Start it in the drive and user area where FORTH.BLK
is, and type INIT, in capitals, to load the block library:

    M5>CAMELF
    INIT

    CAMELF B:WORK.BLK   uses another block file

"bye" goes back to CP/M.  Conway's Life in color, on a core with the
bitmap graphics page:

    144 151 THRU
    4000 1234 GLIFE!

== FPBASIC.COM, NSBASIC.COM and the others ==

North Star's own BASIC, release 5.5.  It calculates in decimal.  North Star
Computers no longer exists; to preserve its BASIC, the whole source,
disassembled, is in the MrZ80 repository (nsbasic/).

    digits    with the floating point unit    without
       8      FPBASIC                         NSBASIC
      14      FPBAS14                         NSBAS14

With a C before the name (CFPBASIC, CNSBAS14), BASIC works with files of
CP/M.  Programs are .NSB files:

    M5>CFPBASIC               start BASIC
    M5>CFPBASIC DEMO          load DEMO.NSB and run it

Without the C, its files are on a North Star disk, and that is one file here:
NSBASIC.NSI, which it offers to make (350 KB).  Name other ones, also
images of original disks, up to four:

    M5>FPBASIC GAMES WORK

    CAT               the files on drive 1 (CAT 2: on drive 2)
    NSAVE name        save the program as a new file
    SAVE name         save it over an old one
    LOAD name,2       load it, here from drive 2
    BYE               back to CP/M

NSCOPY copies files from a North Star disk, for the BASIC with the C:

    M5>NSCOPY GAMES           what is on GAMES.NSI
    M5>NSCOPY GAMES *         copy all of it

== RTTTL.COM and the .RTX tunes ==

Plays Nokia RTTTL ringtones on one channel of one YM2149 (a stand-alone
copy of the player inside MZINFO, "MZINFO PSG PLAY").  Any key stops it.

    RTTTL [d] [ch] [/vol] [/H] source

    d       chip 1 or 2 (default 1)
    ch      channel A, B or C (default A)
    /vol    volume 0-15 (default 12)
    /H      use only HBIOS: its 50 Hz tick counter for timing and its sound
            API for the notes, no ports (d is then the HBIOS sound unit;
            works on any RomWBW system with an AY sound driver)
    source  a file (type .RTX unless you give one; the first line is the
            tune), or the tune itself, which has two colons:

    A>RTTTL NOKIA
    A>RTTTL 2 C /9 MARIO
    A>RTTTL Nokia:d=4,o=5,b=225:8e6,8d6,f#,g#,8c#6,8b,d,e,8b,8a,c#,e,2a

A file may hold up to three RTTTL lines (one voice each) and inline text
up to three tunes separated by | (an extension: Nokia's format is one
voice).  The voices play together on channels ch, ch+1, ch+2, each with its
own defaults and tempo, so a three-voice tune needs the default channel A.
Pauses at the start stagger the entries: see FRERE (Frere Jacques), a three-voice round.

RTTTL is  name:d=4,o=6,b=63:notes  where d is the default duration
(1 2 4 8 16 32), o the default octave (2-8) and b the beats per minute
(4-999).  A note is [duration] letter [#] [.] [octave] [.], the letter
A-H (H is B), or P for a pause; notes are separated by commas.  C4 is 262 Hz and
A4 is 440 Hz.  Timing comes from the millisecond counter, so tempo does
not depend on the CPU clock or the interrupt tick.

The tunes here are NOKIA, MARIO, SMOKE, ENTRTNR, SIMPSONS, STARWARS,
SCALE (written from memory: judge them by ear), MISSION (Mission:
Impossible), TAKEONME, YESTERDA, SWEETCHI, WEARETHE, DANCEOFT,
MEXICANH, ODE2JOY, FURELISE, HAPPYBDA, FRERE (three voices), CANOND (Pachelbel's Canon in D, three
voices, about three minutes), and the short test tones TWOSHORT, LONG, SIREN and SCALEUP.
Add your own: a file holding one RTTTL line.

== VTUNE.COM and VTUNECFG.COM ==

VibeTune, a PT2/PT3 music player (author: fackie; see the VibeTune
README), built with MrZ80 support: on the MrZ80 it finds the second
YM2149 (ports 68h/60h) by itself and plays TurboSound files on both
chips.  The first chip (50h/51h) is the one RomWBW's AY driver reports.

    VTUNE -list           play every tune on this drive, with the UI
    VTUNE -list -loop     the same, repeating
    VTUNE tune.pt3        play one file
    VTUNECFG show         print the settings in VTUNE.CFG

VTUNE.CFG on this disk selects an ANSI colour terminal of 80x25, the
primary chip as reported by RomWBW (50h/51h) and a second chip, the
"EB" card, at 68h/60h.  Do not pick the Coleco card in VTUNECFG: it
swaps the select and data ports, which is wrong for the MrZ80.
Run VTUNECFG to change the settings.  The OSD item "PSG Stereo" (Mono, ABC,
ACB) pans the six voices.

Escape quits, Space pauses, N and P step through the playlist.
