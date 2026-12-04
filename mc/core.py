"""
Missile Command - Python translation of the original Atari 6502 source
(W3MAIN / W3DSUP / W3INT / W3SOUN / COIN65, Dave Theurer & Rich Adam, 1980).

Design
------
* All RAM is one 16K bytearray `M`, exactly like the board: zero page and the
  ASECT arrays at $0100/$0600 live inside it, and so does the bitmapped video
  RAM.  The "NX" (zp,X) pixel writes/reads go through the same MADSEL logic as
  the real hardware (2 bit pixels, plus the 3rd colour bit plane for the
  bottom 32 lines), so screen contents are bit-for-bit what the 6502 code builds.
* Every routine keeps the original label as its name and follows the original
  instruction flow, including its quirks (the 810,000-point bonus city bug
  from decimal-mode SBC flags, tables that read past their ends, etc).
* Timing: the main loop is driven by the 4-per-frame IRQ exactly as on the
  PCB (SYNC is bumped by the VBLANK IRQ only).  Game code reports its cost in
  6502 cycles via self.cy(); IRQs fire inside the main loop when their raster
  time arrives, so input sampling, SYNC overruns and slowdown behave like the
  original.  Cycle costs are estimates of the original instruction counts.
"""
from .rom import R, L
from . import rom as K

MASK = 0xFF


class ResetMachine(Exception):
    pass


# ======================================================== zero page layout
_zp = [0]


def _z(n=1):
    a = _zp[0]
    _zp[0] += n
    return a


# --- W3DSUP base page
NWSTMP = _z(2); RA = _z(); SCRCH1 = _z(); SCRCH2 = _z(); FLAG = _z(); OLDPOS = _z(2)
NOBKGD = _z(); OLDCPH = _z(); OLDCPV = _z(); PATRN1 = _z(); PATRN0 = _z(); STMPLO = _z(2)
UCVTAB = _z(7); UCHTAB = _z(7); MESAGE = _z(2); MSPOS = _z(2); MGNFYV = _z(); MGNFYH = _z()
DSAVEX = _z(); DSAVEY = _z(); SCRTAB = _z(); SCRCHA = _z(); BETMES = _z(); SPMESA = _z()
NUMCRE = _z(); LITRAL = _z(2); INITAL = _z(15); HSCORL = _z(15)
HSCORM = HSCORL + 1
HSCORH = HSCORL + 2
# --- W3MAIN base page
ICBONS = _z(); ICBTOL = _z(); EXPLCT = _z(); DEFEXP = _z(); OFFEXP = _z(); SETUPC = _z()
STATE = _z(); NXTSTA = _z(); ATRACT = _z(); TBHD = _z(); TBVD = _z(); EXPLOP = _z()
MISIND = _z(); J = _z(); KK = _z(); RANGE = _z(); H2 = _z(); V2 = _z(); H1 = _z(); V1 = _z()
SYNC = _z(); NMMISB = _z(3); CRCPHL = _z(); CRCPVL = _z(); CRCPHH = _z(); CRCPVH = _z()
WAVENO = _z(); MQ = _z(); QUOTH = _z(); QUOTL = _z(); MSAVEX = _z(); SAVEXX = _z()
DIVSOR = _z(); NUMPLA = _z(); PAUST = _z(); HADR = _z(); VADR = _z(); ICBFRL = _z()
ICBFRH = _z(); EXPFRA = _z(); RADIUS = _z(); PATERN = _z()
HDISP = H1
VDISP = V1
ICSPDL = _z(); ICSPDH = _z(); PLAYUP = _z(); ICBPTL = _z(); ICBPTM = _z(); ABMONS = _z()
LOICBV = _z(); HIICBV = _z(); ALIVE = _z(); PLIVES = _z(2); MIRVIX = _z(); BONLVL = _z(2)
CILEFT = _z(2); PLATIM = _z(); PLAVEL = _z(); HORFIR = _z(); FRAME = _z(); CITARG = _z()
MBTARG = _z(); MBLEFT = _z(); SCOCOL = _z(); CIDOWN = _z()
TARGET = _z()
CMANGL = TARGET
TRIPLE = _z(3); RQSCOR = _z()
FASABM = _z()
DANGER = FASABM
SOBJID = _z(); BLINKS = _z(); BLINKT = _z(); ICBTYP = _z(); CRMONS = _z(); CRMTOL = _z()
XLOOP = _z(); SMULTI = _z(); POTENT = _z(); NEWPLA = _z(); SLAMSN = _z(); SPUTDS = _z()
SPUTAC = _z(); SPUTIM = _z()
# --- W3INT base page
COL000 = _z(8); FLSHCO = _z(); INPUT = _z(); LAM = _z(); DBSW = _z(2); SWSTAT = _z(2)
OPTION = _z(); OPTIO2 = _z(); TOUT0 = _z(); TBCTR = _z(); OTB = _z(); NEWTB = _z()
OLDFIR = _z(); FIRESW = _z(); INTCNT = _z(); COCKTA = _z(); OLDOP1 = _z(); OLDOP2 = _z()
NOPDIS = _z()
COINA = INPUT
CMODE = OPTION
INFIRE = SWSTAT + 1
COFIRE = SWSTAT
COL110 = COL000 + 6
# --- W3SOUN base page
SOUNDN = _z(); POINT = _z(8); CURRENT = _z(8); FRAMES = _z(8); COUNT = _z(8)
MRBILL = _z(); MBTIME = _z()
# --- W3COIN base page
CNSTT = _z(3); LMTIM = _z(); PSTSL = _z(3); CCTIM = _z(3); CRDT = _z(); CNCT = _z()
assert _zp[0] <= 0x100, hex(_zp[0])

# ======================================================== ASECT arrays
ABCPHL = 0x100; ICCPHL = 0x108
ABCPHH = 0x110; ICCPHH = 0x118; PLCPH = 0x120; EXCPH = 0x121
ABCPVL = 0x135; ICCPVL = 0x13D
ABCPVH = 0x145; ICCPVH = 0x14D; PLCPV = 0x155; EXCPV = 0x156
ABOPH = 0x16A; ICOPH = 0x172
ABOPV = 0x17A; ICOPV = 0x182
ABTAH = 0x18A; ICTAH = 0x192
ABTAV = 0x19A; ICTAV = 0x1A2
EXTIME = 0x1AA
NEWEND = EXTIME
OLDEND = EXTIME + 1
LSCORL = 0x1BE; LSCORM = 0x1C0; LSCORH = 0x1C2
ABVEHL = 0x600; ICVEHL = 0x608
ABVEHH = 0x610; ICVEHH = 0x618
ABVEVL = 0x620; ICVEVL = 0x628
ABVEVH = 0x630; ICVEVH = 0x638

# ======================================================== constants
NABMS = 8; NICBMS = 8; NEXPLO = 20; NCITY = 6; NMISBA = 3; MAXMIS = 10
S_SETU, S_PAUS, S_PLAY = 0x40, 0x80, 0x00
CNEWGA, CNEWAV, CENDG1, CENDW1, CENDW2, CENDW3, CENDW4, CENDW5 = 0, 2, 6, 8, 0xA, 0xC, 0xE, 0x10
CENDG2, CPRGM1, CPRGM2, C5HI, CGETIN, CDLADR = 0x12, 0x14, 0x16, 0x18, 0x1A, 0x1C
TOPSCV = 0x18; TOPSCR = 222
IHMIN, IHMAX, IVMIN, IVMAX = 8, 247, 45, 206
LOWEST = 45 - 12
MISB2H = 0x7B
MIRVLO, MIRVHI = 0x80, 0xA0
SCLDRV, SCLDRH, INTLH, INTLV = 0xB0, 0x80, 0x50, 0xC0
LAUHGT, LAULOW = 0xCA, 0xB4
VCITBO, VABMBO, HBONPT, VBONIN = 0x60, 0x80, 0x40, 0x60
STOPLI = TOPSCR + 4
MXICON = 7; SCITYM = 3; BONMSK = 0x70; MAXDEX = 16; MAXMUL = 6; SPUTWV = 2; MIRVWV = 1
CURLEN = 7; FLIPHS = 0x40; COCMSK = 0x80; CFLMSK = 0x3F; CFLMSK_INT = 0x3E
MAXCOI = 40; MESAGN, NUM2DI, SPECIAL, ENTABL = 0, 1, 2, 3
EXDONE = 27; PSECNS = 15; ALLBAD = 0xFF; STUPID = 9; AUTSPD = 2
YELLOW = 0x20; REDMIS = 0x40; REDPAT = 0x40; PLACOL = 0x40; FLASH = 0x80; BLUE = 0xE0
CITCLT = 0x60; CITCLB = 0xE0; BCKGND = 0; CURCOL = BLUE; ABMCOL = BLUE; LNDCOL = YELLOW
MSCOL = BLUE; GAMEFL = 0x30
CRED, CBLACK, CWHITE = 6, 0x0E, 0
MSTRT1, MSTRT2 = 0x10, 0x08
MTEST = 0x40; LMBIT = 0x20
MFIREL, MFIREC, MFIRER = 4, 2, 1
ALLFIR = 7
MFLIP0 = 0x40
SLOABM, SEXPLO, SABLAU, SUNABM, SNEWAV, SENDGA, SBONUS, SNSHOT = 1, 2, 4, 8, 0x10, 0x20, 0x40, 0x80
SOHNO = 2
ENDMAX, ENDUPD, HENDEX, VENDEX = 0x6D, 1, 0x80, 0x73
XPMULT, YPMULT, XPLANO, YPLANO = 0x58, 0x70, 0x9C, 0x90
SARROW, AROHIT = 28, 0x24
SLAROW, SRAROW = 33, 34
VPLMIN = 0x64

# message codes
from .rom import (MPLAYR, MHISCR, MPRESS, MINSER, MBONUS, MICBPTS, MABMPTS, MTHEEND, MYOUR,
                  MCREDI, MGAMOV, MB1EMP, MPLEAS, MTOCHG, MPRDLT, MDEFEN, MEVERY, MPOINTS,
                  MBONIN, MGROUND, MZERO, MCOPYR, MFREEP, M2GP1C, M1GP1C, M1GP2C, ENGLISH)

CMOTAB = (MFREEP, M2GP1C, M1GP1C, M1GP2C)
# scroll table (MESDAT / MESTYP) - base page refs use our zp addresses
MESDAT = (MPRESS, MCREDI, NUMCRE, MCOPYR, 0, MGAMOV, MINSER, SPMESA, MCOPYR, 5)
MESTYP = (MESAGN, MESAGN, NUM2DI, MESAGN, ENTABL, MESAGN, MESAGN, SPECIAL, MESAGN, ENTABL)
YESCRE, NOCRED = 0, 5

# rom label shortcuts
_l = L
LNGPTL = (L['EMTBL'], L['FMTBL'], L['GMTBL'], L['SMTBL'])
ITYPE = (L['NUMBER'], L['LETTER'] - 8, L['BLKSTP'], L['SPECIC'])
ISTMPL = L['LETTER'] - 8
IBLANK = L['BLKSTP']
EMTBL = L['EMTBL']


def r(label, i=0):
    return R[(L[label] + i) & 0xFFFF]


def sx(v):
    return v - 256 if v & 0x80 else v


def adc_d(a, b, c):
    """NMOS 6502 decimal ADC -> (result, carry)"""
    al = (a & 15) + (b & 15) + c
    if al > 9:
        al += 6
    ah = (a >> 4) + (b >> 4) + (1 if al > 15 else 0)
    if ah > 9:
        ah += 6
    return ((ah << 4) | (al & 15)) & 0xFF, 1 if ah > 15 else 0


def sbc_d(a, b, c):
    """NMOS 6502 decimal SBC -> (result, carry, N flag) (N/Z from binary diff)"""
    bc = 0 if c else 1
    diff = a - b - bc
    al = (a & 15) - (b & 15) - bc
    alneg = al < 0
    if alneg:
        al -= 6
    ah = (a >> 4) - (b >> 4) - (1 if alneg else 0)
    d8 = diff & 0xFF
    n = (d8 != 0) and (d8 & 0x80) != 0
    carry = 0 if diff < 0 else 1
    if ah < 0:
        ah -= 6
    return ((ah << 4) | (al & 15)) & 0xFF, carry, n


def bit3addr(p):
    return (((p & 0x0800) >> 1) | ((~p & 0x0800) >> 2) |
            ((p & 0x07F8) >> 2) | ((p & 0x1000) >> 12))


_DLOOK = (0x00, 0x0F, 0xF0, 0xFF)
_MASK2 = (0xEE, 0xDD, 0xBB, 0x77)

# timing: 5MHz pixel clock, 320 x 256 raster; CPU 1.25MHz, half speed lines 224-255
LINE_CYC = 80
FRAME_CYC = 224 * 80 + 32 * 40       # 19200
IRQ_LINES = (0, 64, 128, 192)
VBLANK_END_LINE = 25
FRAME_HZ = 5_000_000 / (320 * 256)   # 61.035 Hz


def line_cyc(line):
    return line * 80 if line <= 224 else 224 * 80 + (line - 224) * 40


# POKEY 17 bit poly (as MAME pokey.cpp)
def _poly17():
    out = []
    lfsr = 0
    for _ in range((1 << 17) - 1):
        in8 = (((lfsr >> 8) & 1) ^ 1) ^ ((lfsr >> 13) & 1)
        inb = lfsr & 1
        lfsr >>= 1
        lfsr = (lfsr & 0xFF7F) | (in8 << 7)
        lfsr = (inb << 16) | lfsr
        out.append(lfsr & 0xFF)
    return bytes(out)


POLY17 = _poly17()


class Machine:
    """The Missile Command board + program."""

    def __init__(self, frontend=None, dipsw=0x00, allpot=0x7F):
        self.M = bytearray(0x4000)
        self.fe = frontend
        self.dipsw = dipsw          # switch bank R8 (read at $4A00)
        self.allpot = allpot        # switch bank R10 via POKEY ALLPOT
        self.colors = [0x0E] * 8    # hardware colour RAM
        self.pokey = bytearray(16)
        self.pokey_log = []         # (t, reg, val)
        self.poly_origin = 0
        # inputs
        self.coin_bits = 0          # active-high request: 0x80 R, 0x40 C, 0x20 L
        self.start_bits = 0         # 0x10 P1, 0x08 P2
        self.fire_bits = 0          # 4 L, 2 C, 1 R
        self.tb_h = 0
        self.tb_v = 0
        self.tb_feed = None         # callback() -> (dh, dv) counts for this IRQ
        # timing
        self.t = 0
        self.frame = 0
        self.irq_k = 0
        self.next_irq = 0
        self.render_line = 0
        self.overruns = 0

    # ------------------------------------------------------------------ time
    def cy(self, n):
        self.t += n
        if self.t >= self.next_irq:
            self._irqs()

    def _irqs(self):
        while self.t >= self.next_irq:
            k = self.irq_k
            start = self.next_irq
            line = IRQ_LINES[k]
            fe = self.fe
            if fe is not None:
                if k == 0:
                    fe.render_rows(self, self.render_line, 256)
                    fe.frame_done(self)
                    self.render_line = 0
                else:
                    fe.render_rows(self, self.render_line, line)
                    self.render_line = line
            if self.tb_feed is not None:
                dh, dv = self.tb_feed()
                self.tb_h = (self.tb_h + dh) & 15
                self.tb_v = (self.tb_v + dv) & 15
            self.IRQ(k == 0)
            if k == 0:
                end = start + line_cyc(VBLANK_END_LINE) + 60
            else:
                end = start + 620
            self.t += end - start
            self.irq_k = (k + 1) & 3
            if self.irq_k == 0:
                self.frame += 1
            self.next_irq = self.frame * FRAME_CYC + line_cyc(IRQ_LINES[self.irq_k])

    # ------------------------------------------------------------------ I/O
    def random(self):
        # LDA RANDOM: the poly counter free-runs at the CPU clock
        self.t += 4
        return (~POLY17[(self.t - self.poly_origin) % 131071]) & 0xFF

    def pokey_w(self, reg, val):
        reg &= 15
        val &= 0xFF
        if reg == 0x0F:
            if (val & 3) == 0:
                self.poly_origin = self.t
        self.pokey[reg] = val
        self.pokey_log.append((self.t, reg, val))

    def in0_switches(self):
        v = 0xFF
        v &= ~self.coin_bits
        v &= ~self.start_bits
        return v & 0xFF

    def in0_tball(self):
        return ((self.tb_v & 15) << 4) | (self.tb_h & 15)

    def in1(self, vblank):
        v = 0x7F & ~self.fire_bits          # test off (1), slam off (1), dirs 1
        if vblank:
            v |= 0x80
        return v & 0xFF

    # -------------------------------------------------------------- video RAM
    def pw(self, addr, data):
        """STA NX - pixel write through MADSEL"""
        M = self.M
        addr &= 0xFFFF
        va = addr >> 2
        mask = _MASK2[addr & 3]
        M[va] = (M[va] & mask) | (_DLOOK[data >> 6] & ~mask & 0xFF)
        if (addr & 0xE000) == 0xE000:
            a3 = bit3addr(addr)
            bm = 1 << (addr & 7)
            if data & 0x20:
                M[a3] |= bm
            else:
                M[a3] &= ~bm & 0xFF
            self.t += 1

    def pr(self, addr):
        """LDA NX - pixel read through MADSEL"""
        M = self.M
        addr &= 0xFFFF
        res = 0xFF
        vd = M[addr >> 2] & (0x11 << (addr & 3))
        if not (vd & 0xF0):
            res &= ~0x80
        if not (vd & 0x0F):
            res &= ~0x40
        if (addr & 0xE000) == 0xE000:
            if not (M[bit3addr(addr)] & (1 << (addr & 7))):
                res &= ~0x20
            self.t += 1
        return res & 0xFF

    def zpw(self, p):
        M = self.M
        return M[p] | (M[p + 1] << 8)

    def pwz(self, p, data):
        M = self.M
        self.pw(M[p] | (M[p + 1] << 8), data)

    def prz(self, p):
        M = self.M
        return self.pr(M[p] | (M[p + 1] << 8))

    # ================================================================ W3INT
    def RESET(self):
        M = self.M
        for i in range(0x200):
            M[i] = 0
        self.START()

    def IRQ(self, vblank):
        M = self.M
        M[INTCNT] = (M[INTCNT] + 1) & MASK
        if vblank:
            M[SYNC] = (M[SYNC] + 1) & MASK
            if M[BLINKT]:
                M[BLINKT] -= 1
            o = M[FLSHCO]
            for x in range(7, -1, -1):
                c = o & 0x80
                o = (o << 1) & MASK
                if c:
                    M[COL000 + x] = (M[COL000 + x] + 1) & MASK
                self.colors[x] = M[COL000 + x]
            M[OPTION] = self.dipsw ^ 2
            y = M[TOUT0] & ~MFLIP0 & MASK
            if (M[COCKTA] & CFLMSK_INT) == 0:
                y |= MFLIP0
            M[TOUT0] = y
        M[INPUT + 1] = self.in1(vblank)
        # trackball distance
        M[TBCTR] = self.in0_tball()
        M[INPUT] = self.in0_switches()
        M[NEWTB] = self.in0_tball()
        a = (M[TBCTR] - M[OTB]) & 0x0F
        if a >= 8:
            a |= 0xF0
        M[TBHD] = (a + M[TBHD]) & MASK
        a = (((M[TBCTR] | 0x0F) - M[OTB]) & MASK) >> 4
        if a >= 8:
            a |= 0xF0
        M[TBVD] = (a + M[TBVD]) & MASK
        M[OTB] = M[NEWTB]
        self.pokey_w(0x0F, 7)
        self.pokey_w(0x0B, 7)
        M[OPTIO2] = self.allpot ^ 0x7F
        if M[SWSTAT + 1] & 0x40:
            self.MODSND()
            self.MOOLAH()
        # debounce
        for x in (1, 0):
            new = M[INPUT + x]
            old = M[DBSW + x]
            M[DBSW + x] = new
            M[SWSTAT + x] = (old & new) | M[SWSTAT + x]
            M[SWSTAT + x] = (old | new) & M[SWSTAT + x]
        # fire switches
        y = M[INFIRE]
        if M[COCKTA] & CFLMSK_INT:
            y = M[COFIRE]
        M[FIRESW] = (((~y) & MASK) & M[OLDFIR]) ^ M[FIRESW]
        M[OLDFIR] = y
        # LEDs & counters (output only)
        a = (M[TOUT0] & MFLIP0) | 6
        M[TOUT0] = a

    # ================================================================ COIN65
    def MOOLAH(self):
        M = self.M
        x = 2
        while x >= 0:
            a = M[COINA]
            shifts = 3 if x == 0 else (2 if x == 1 else 1)
            c = (a << (shifts - 1)) & 0x80 != 0
            st = M[CNSTT + x] & 31
            if not c:                       # coin present (low true)
                if st == 0:
                    pass
                elif st >= 27:
                    st -= 1
                else:
                    if (M[INTCNT] & 7) == 7:
                        st -= 1
                carry = None
                M[CNSTT + x] = st
                carry = self._coin_post(x)
            else:                           # coin absent
                if st >= 27:
                    c6 = True
                    M[CNSTT + x] = 31
                    carry = self._coin_post(x)
                else:
                    v = M[CNSTT + x] + 32
                    if v < 256:
                        M[CNSTT + x] = v
                        carry = self._coin_post(x)
                    else:
                        if (v & 0xFF) == 0:
                            M[CNSTT + x] = 31
                            carry = self._coin_post(x)
                        else:
                            # valid coin
                            M[CNSTT + x] = 31
                            carry = 1 if M[PSTSL + x] else 0
                            M[PSTSL + x] = 30 * 4
            if carry:
                if x < 1:
                    a = 0
                elif x == 1:
                    a = M[CMODE] & 0x10
                    if a:
                        a = 1
                else:
                    a = (M[CMODE] & 0x0C) >> 2
                    if a:
                        a += 2
                M[CNCT] = (a + M[CNCT] + 1) & MASK
                M[CCTIM + x] = (M[CCTIM + x] + 1) & MASK
            x -= 1
        # CONVRT
        a = M[CMODE] & 3
        y = a
        if a == 0:
            M[CNCT] = 0
            return
        price = (a >> 1) + (a & 1)
        rem = M[CNCT] - price
        if rem < 0:
            return
        if y < 2:
            M[CRDT] = (M[CRDT] + 1) & MASK
        M[CRDT] = (M[CRDT] + 1) & MASK
        M[CNCT] = rem & MASK

    def _coin_post(self, x):
        """label 1$ onward: slam handling and post-coin timer. returns carry"""
        M = self.M
        if (M[LAM] & LMBIT) == 0:
            M[LMTIM] = 30 * 8
        if M[LMTIM]:
            M[LMTIM] -= 1
            M[CNSTT + x] = 0
            M[PSTSL + x] = 0
        c = 0
        if M[PSTSL + x]:
            M[PSTSL + x] -= 1
            if M[PSTSL + x] == 0:
                c = 1
        return c

    # ================================================================ W3SOUN
    def EXSNON(self):
        self.SNDON(SEXPLO)

    def SNDON(self, a):
        M = self.M
        if not (M[ATRACT] & 0x80):
            return
        M[RA] = a
        M[SOUNDN] = a
        x = a
        if x:
            x = 8
            while True:
                c = M[RA] & 0x80
                M[RA] = (M[RA] << 1) & MASK
                x -= 1
                if c:
                    break
        y = (x << 3) + 7
        if y < L['PTLEN'] + 7:
            for xx in range(7, -1, -1):
                p = R[L['PNTRS'] + y]
                if p:
                    M[POINT + xx] = p
                    M[FRAMES + xx] = 1
                    M[COUNT + xx] = 1
                y -= 1
        self.cy(150)

    def MODSND(self):
        M = self.M
        S = L['SOUND']
        if M[SLAMSN]:
            self.pokey_w(0, 0x18)
            self.pokey_w(1, 0xAF)
            return
        x = 7
        while x >= 0:
            M[FRAMES + x] = (M[FRAMES + x] - 1) & MASK
            if M[FRAMES + x] == 0:
                y = M[POINT + x]
                if y:
                    M[COUNT + x] = (M[COUNT + x] - 1) & MASK
                    if M[COUNT + x] == 0:
                        M[CURRENT + x] = R[S + y]
                        fr = R[S + y + 1]
                        M[FRAMES + x] = fr
                        if fr == 0:
                            M[POINT + x] = 0
                            if x == 0:
                                M[CURRENT + x] = 0
                                self.pokey_w(x, 0)
                                M[POINT + x] = 0
                                x -= 1
                                break          # BMI PMRBIL
                        else:
                            M[COUNT + x] = R[S + y + 3]
                            M[POINT + x] = (M[POINT + x] + 4) & MASK
                    else:
                        M[FRAMES + x] = R[S + y + 1 - 4]
                        a = (M[CURRENT + x] + R[S + y + 2 - 4]) & MASK
                        if (M[SOUNDN] & 0x40) and x != 1:
                            a = self.random() & 0x1E
                            if a == 0:
                                a = 0x1E
                        M[CURRENT + x] = a
            self.pokey_w(x, M[CURRENT + x])
            x -= 1
        # PMRBIL
        if M[POINT + 6] == 0:
            a = M[MRBILL]
            if a:
                xi = ((a >> 7) << 1) | ((a >> 6) & 1)
                if M[MBTIME] == r('BOTTOM', xi - 1):
                    a = r('TOP', xi - 1)
                else:
                    a = (M[MBTIME] - 2) & MASK
                self.pokey_w(6, a)
                M[MBTIME] = a
                self.pokey_w(7, 0xA4)
                M[CURRENT + 7] = 0xA4

    def CMSNON(self):
        M = self.M
        M[MBTIME] = 0x30
        M[MRBILL] |= 0x80

    def STSNON(self):
        M = self.M
        M[MRBILL] |= 0x40
        if not (M[MRBILL] & 0x80):
            M[MBTIME] = 0x70

    def CMSNOF(self):
        M = self.M
        if M[CRMONS] == 0:
            M[MRBILL] &= 0x7F
            if M[MRBILL] & 0x40:
                self.STSNON()
                return
            self._stsnof_body()

    def STSNOF(self):
        self._stsnof_body()

    def _stsnof_body(self):
        M = self.M
        M[MRBILL] &= 0xBF
        if M[CRMONS] == 0:
            M[MRBILL] = 0
            self.pokey_w(6, 0)
            self.pokey_w(7, 0)

    def INISOU(self):
        M = self.M
        self.pokey_w(0x0F, 0)
        self.pokey_w(0x0F, 3)
        for x in range(7, -1, -1):
            self.pokey_w(x, 0)
            M[POINT + x] = 0
            M[CURRENT + x] = 0
        self.pokey_w(8, 0x20)

    # ================================================================ W3DSUP
    # ---- cursor
    def MOVCUR(self):
        self.GENCUR(CURCOL)

    def ERACUR(self):
        self.GENCUR(BCKGND)

    def GENCUR(self, a):
        M = self.M
        M[J] = a
        if M[OLDCPV] >= 0x18:
            M[OLDPOS + 1] = ((M[OLDCPV] + 3) ^ 0xFF) & MASK
            M[OLDPOS] = M[OLDCPH]
            M[SCRCH1] = (M[OLDCPH] - 3) & MASK
            M[SCRCH1 + 1] = M[OLDCPV] ^ 0xFF
            a = M[CRCPVH]
            if a >= 0x18:
                M[OLDCPV] = a
                M[NWSTMP + 1] = ((a + 3) ^ 0xFF) & MASK
                M[OLDCPH] = M[CRCPHH]
                M[NWSTMP] = M[CRCPHH]
                M[STMPLO] = (M[CRCPHH] - 3) & MASK
                M[STMPLO + 1] = M[CRCPVH] ^ 0xFF
                for y in range(CURLEN - 1, -1, -1):
                    if (self.prz(SCRCH1) & 0xE0) == CURCOL:
                        self.pwz(SCRCH1, M[UCHTAB + y])
                    if (self.prz(OLDPOS) & 0xE0) == CURCOL:
                        self.pwz(OLDPOS, M[UCVTAB + y])
                    M[SCRCH1] = (M[SCRCH1] + 1) & MASK
                    M[OLDPOS + 1] = (M[OLDPOS + 1] + 1) & MASK
                    self.cy(56)
                for y in range(CURLEN - 1, -1, -1):
                    M[UCVTAB + y] = self.prz(NWSTMP)
                    self.pwz(NWSTMP, M[J])
                    M[NWSTMP + 1] = (M[NWSTMP + 1] + 1) & MASK
                    M[UCHTAB + y] = self.prz(STMPLO)
                    self.pwz(STMPLO, M[J])
                    M[STMPLO] = (M[STMPLO] + 1) & MASK
                    self.cy(60)
        self.cy(80)

    def ACTCUR(self):
        M = self.M
        M[OLDCPH] = M[CRCPHH] = 0x80
        M[OLDCPV] = M[CRCPVH] = 0x50
        for x in range(CURLEN * 2):
            M[UCVTAB + x] = BCKGND

    def DEACUR(self):
        M = self.M
        self.ERACUR()
        M[CRCPVH] = 0
        M[OLDCPV] = 0

    # ---- markers
    def DSPMRK(self):
        M = self.M
        M[PATRN1] = FLASH
        a = ((M[CRCPVH] ^ 0xFF) - 2) & MASK
        M[OLDPOS + 1] = a
        M[NWSTMP + 1] = a
        self.GENMRK(M[CRCPHH])

    def ERAMRK(self):
        M = self.M
        M[PATRN1] = BCKGND
        x = M[MISIND]
        a = ((M[ABTAV + x] ^ 0xFF) - 2) & MASK
        M[OLDPOS + 1] = a
        M[NWSTMP + 1] = a
        self.GENMRK(M[ABTAH + x])

    def GENMRK(self, a):
        M = self.M
        M[OLDPOS] = (a + 2) & MASK
        M[NWSTMP] = (M[OLDPOS] - 4) & MASK
        M[J] = 4
        p = M[PATRN1]
        while True:
            self.pwz(OLDPOS, p)
            self.pwz(NWSTMP, p)
            M[OLDPOS + 1] = (M[OLDPOS + 1] + 1) & MASK
            M[OLDPOS] = (M[OLDPOS] - 1) & MASK
            M[NWSTMP + 1] = (M[NWSTMP + 1] + 1) & MASK
            M[NWSTMP] = (M[NWSTMP] + 1) & MASK
            M[J] = (M[J] - 1) & MASK
            self.cy(45)
            if M[J] & 0x80:
                break

    # ---- player arrows
    def ARROW(self):
        self.BARROW(BLUE)

    def BARROW(self, y):
        M = self.M
        self.OUTARO(M[PLAYUP], y)
        self.OUTARO(M[PLAYUP] ^ 1, BCKGND)

    def OUTARO(self, a, y):
        M = self.M
        M[PATRN1] = y
        x = a
        self.WSTAMP(r('SARONO', x), r('AROHOR', x), STOPLI)

    def BLNKAR(self):
        M = self.M
        if M[BLINKS] == 0:
            self.ARROW()
        else:
            self.BARROW(BCKGND)

    # ---- stamps
    def WSTAMP(self, a, x, y):
        M = self.M
        v = ((a << 3) + ISTMPL) & 0xFFFF
        M[STMPLO] = v & 0xFF
        M[STMPLO + 1] = v >> 8
        M[NWSTMP] = x & MASK
        M[NWSTMP + 1] = y & MASK
        M[NOBKGD] = 0xFF
        self.STMPX1()

    def STMPX1(self):
        M = self.M
        M[MGNFYH] = 1
        M[MGNFYV] = 1
        self.STMPOT()

    def STMPOT(self):
        M = self.M
        pw, pr = self.pw, self.pr
        M[OLDPOS + 1] = ((M[NWSTMP + 1] + 4) ^ 0xFF) & MASK
        base = M[STMPLO] | (M[STMPLO + 1] << 8)
        flip = M[COCKTA] & 0x40
        mh = M[MGNFYH]
        nob = M[NOBKGD] & 0x80
        p1 = M[PATRN1]
        p0 = M[PATRN0]
        cyc = 0
        for y in range(7, -1, -1):
            M[SCRCH2] = M[MGNFYV]
            while True:
                a = (M[NWSTMP] - 4) & MASK
                if flip:
                    a ^= 0xFF
                ox = a
                oy = M[OLDPOS + 1]
                d = R[(base + y) & 0xFFFF]
                for _ in range(8):
                    c = d & 0x80
                    d = (d << 1) & MASK
                    if c:
                        v = p1
                    elif nob:
                        v = pr(ox | (oy << 8))
                        cyc += 8
                    else:
                        v = p0
                    n = mh
                    while True:
                        pw(ox | (oy << 8), v)
                        ox = (ox - 1) & MASK if flip else (ox + 1) & MASK
                        n = (n - 1) & MASK
                        cyc += 22
                        if n == 0:
                            break
                    cyc += 30
                M[OLDPOS] = ox
                M[OLDPOS + 1] = (oy + 1) & MASK
                M[SCRCH2] = (M[SCRCH2] - 1) & MASK
                cyc += 40
                if M[SCRCH2] == 0:
                    break
        M[J] = 0xFF
        self.cy(cyc + 30)

    # ---- missile trails
    def ERAMIS(self):
        M = self.M
        y = M[MISIND]
        M[J] = 0
        M[KK] = 0xFF
        M[OLDPOS + 1] = M[ABOPV + y] ^ 0xFF
        M[OLDPOS] = M[ABOPH + y]
        M[SCRCH1] = M[ABVEHL + y]
        M[SCRCH2] = M[ABVEVL + y]
        M[NWSTMP] = M[ABVEHH + y]
        M[NWSTMP + 1] = M[ABVEVH + y]
        M[RA] = M[ABCPVH + y] ^ 0xFF
        cyc = 60
        if M[RA] != M[OLDPOS + 1]:
            j, k = 0, 0xFF
            ox, oy = M[OLDPOS], M[OLDPOS + 1]
            hl, vl, hh, vh, ra = M[SCRCH1], M[SCRCH2], M[NWSTMP], M[NWSTMP + 1], M[RA]
            pw = self.pw
            done = True
            while True:
                pw(ox | (oy << 8), BCKGND)
                t = j + hl
                j = t & MASK
                ox = (ox + hh + (t >> 8)) & MASK
                t = k - vl
                k = t & MASK
                oy = (oy - vh - (1 if t < 0 else 0)) & MASK
                cyc += 46
                if oy < TOPSCV:
                    done = False
                    break
                if oy == ra:
                    break
            if done:
                pw(ox | (oy << 8), BCKGND)
            M[J], M[KK], M[OLDPOS], M[OLDPOS + 1] = j, k, ox, oy
        self.cy(cyc)

    def MISTIP(self, x):
        self.MOVMIS(FLASH, self.M[MISIND], x)

    def MISTRA(self, x):
        M = self.M
        a = BLUE
        y = M[MISIND]
        if y >= NABMS:
            a = REDMIS
        self.MOVMIS(a, y, x)

    def MOVMIS(self, a, y, x):
        M = self.M
        M[PATRN1] = a
        M[J] = x & MASK
        M[OLDPOS] = M[ABCPHH + y]
        M[OLDPOS + 1] = M[ABCPVH + y] ^ 0xFF
        self.pwz(OLDPOS, a)
        self.cy(40)

    # ---- map
    def MAKMAP(self):
        M = self.M
        for x in range(8):
            M[COL000 + x] = CBLACK
        self.BLEWIT()
        self.COAST()
        self.ALLCIT()
        self.SETCOL()
        self.INILIT()

    def INILIT(self):
        M = self.M
        y = ((M[OPTION] >> 4) & 6) >> 1
        v = LNGPTL[y]
        M[LITRAL] = v & 0xFF
        M[LITRAL + 1] = v >> 8
        a = 0
        if M[OPTIO2] & 0x80:
            a |= COCMSK
            if M[PLAYUP]:
                a |= CFLMSK | FLIPHS
        M[COCKTA] = a

    def ERACIT(self, y):
        self.FLPCIT(r('CICPH', y), r('CICPV', y), 0)

    def ALLCIT(self):
        M = self.M
        M[KK] = NCITY - 1
        while True:
            k = M[KK]
            if M[CILEFT + M[PLAYUP]] & r('CIBITS', k):
                self.FLPCIT(r('CICPH', k), r('CICPV', k), CITCLB + (CITCLT >> 4))
            M[KK] = (M[KK] - 1) & MASK
            if M[KK] & 0x80:
                break

    def FLPCIT(self, x, y, a):
        M = self.M
        M[COCKTA] &= ~FLIPHS & MASK
        self.DACITY(x, y, a)
        if M[COCKTA] & CFLMSK:
            M[COCKTA] |= FLIPHS | COCMSK

    def DACITY(self, x, y, a):
        M = self.M
        M[MESAGE] = x & MASK
        M[MESAGE + 1] = y & MASK
        M[MSPOS] = a & MASK
        M[MSPOS + 1] = (a << 4) & MASK
        M[FLAG] = 3
        while True:
            f = M[FLAG]
            M[PATRN1] = M[MSPOS + r('CSTCOL', f)]
            self.WSTAMP(r('CSTNUM', f), (M[MESAGE] + r('CSTHOF', f)) & MASK, M[MESAGE + 1])
            M[FLAG] = (M[FLAG] - 1) & MASK
            if M[FLAG] & 0x80:
                break

    # ---- base missiles
    def ERAABM(self, y):
        self.DRAMIS(self.M[NMMISB + y] + 1, YELLOW, y)

    def DRAMIS(self, x, a, y):
        M = self.M
        M[OLDPOS] = (r('MBCPH', y) + r('MISTBH', x - 1)) & MASK
        M[OLDPOS + 1] = ((r('MBCPV', y) + r('MISTBV', x - 1)) & MASK) ^ 0xFF
        self.ONEMIS(a)

    def ONEMIS(self, a):
        M = self.M
        x, yv = M[OLDPOS], M[OLDPOS + 1]
        pw = self.pw
        pw(x | yv << 8, a)
        yv = (yv + 1) & MASK; pw(x | yv << 8, a)
        yv = (yv + 1) & MASK; pw(x | yv << 8, a)
        yv = (yv + 1) & MASK; pw(x | yv << 8, a)
        x = (x - 1) & MASK; pw(x | yv << 8, a)
        yv = (yv + 1) & MASK; pw(x | yv << 8, a)
        x = (x + 2) & MASK; pw(x | yv << 8, a)
        yv = (yv - 1) & MASK; pw(x | yv << 8, a)
        M[OLDPOS], M[OLDPOS + 1] = x, yv
        self.cy(110)

    def BASLOW(self, a):
        M = self.M
        msg = r('CMBALOW', a) if M[COCKTA] & 0x40 else r('MBALOW', a)
        self.DTABMS(msg)

    def BASEMP(self, a):
        M = self.M
        M[RA] = a
        msg = r('CMBALOW', a) if M[COCKTA] & 0x40 else r('MBALOW', a)
        self.DTABER(msg)
        x = M[RA]
        msg = r('CMBAEMP', x) if M[COCKTA] & 0x40 else r('MBAEMP', x)
        self.DTABMS(msg)

    def MISUPD(self, y):
        M = self.M
        x = M[NMMISB + y]
        while x:
            M[RA] = x
            self.DRAMIS(x, ABMCOL, y)
            x = M[RA] - 1

    # ---- coast
    def COAST(self):
        M = self.M
        mt = L['MAPTAB']
        lim = L['EOMAP'] - mt
        y = 0
        M[OLDPOS + 1] = 0xE6
        cyc = 0
        while True:
            M[OLDPOS] = R[mt + y]
            y += 1
            while True:
                self.pwz(OLDPOS, YELLOW)
                a = M[OLDPOS]
                c = a >= R[mt + y]
                M[OLDPOS] = (a + 1) & MASK
                cyc += 25
                if c:
                    break
            y += 1
            if R[mt + y] == 0xFF:
                y += 1
                if y >= lim + 1:
                    y = lim
                M[OLDPOS + 1] = (M[OLDPOS + 1] + 1) & MASK
                if M[OLDPOS + 1] == 0:
                    break
        self.cy(cyc)

    def SETCOL(self):
        M = self.M
        a = ((M[WAVENO] - 1) & MASK) >> 1
        while True:
            if a >= 10:
                a -= 10
            if a < 10:
                break
        y = r('WAVCOL', a)
        x = 6
        while True:
            b = r('WAVCOL', y)
            M[COL000 + 1 + x] = b & 0x0F
            M[COL000 + x] = b >> 4
            y = (y - 1) & MASK
            x -= 2
            if x < 0:
                break

    def CLRTOP(self):
        self.COMCLR(0x06, 0x28)

    def BLEWIT(self):
        self.COMCLR(0x02, 0x3D)

    def COMCLR(self, page, x):
        M = self.M
        z = bytes(256)
        for p in range(page, page + x + 1):
            M[p * 256:p * 256 + 256] = z
            M[OLDPOS + 1] = p & MASK
            self.cy(256 * 11 + 12)     # STA NY / INY / BNE per byte
        M[OLDPOS + 1] = (page + x + 1) & MASK
        M[OLDPOS] = 0

    # ---- text
    def ASCSTP(self, a):
        M = self.M
        a &= 0x7F
        if a >= 0x41:
            a &= 0x3F
            x = 2
        elif a >= 0x3A or a < 0x30:
            a, x = self.SPECAR(a)
        else:
            a &= 0x0F
            x = 0
        v = ((a << 3) & MASK) + ITYPE[x >> 1]
        M[STMPLO] = v & 0xFF
        M[STMPLO + 1] = (v >> 8) & 0xFF

    def SPECAR(self, a):
        for x in range(6, -1, -1):
            if a == r('SPECHA', x):
                return r('TABCHA', x), 6
        return 0, 4

    def MESOUT(self):
        M = self.M
        y = 0
        while True:
            a = R[(self.zpw(MESAGE) + y) & 0xFFFF]
            M[FLAG] = a
            self.ASCSTP(a)
            M[NWSTMP] = M[MSPOS]
            M[NWSTMP + 1] = M[MSPOS + 1]
            self.STMPOT()
            M[MSPOS] = (((M[MGNFYH] << 3) & MASK) + M[MSPOS]) & MASK
            y += 1
            if M[FLAG] & 0x80:
                break

    def LANGAG(self, y):
        M = self.M
        lt = self.zpw(LITRAL)
        a = R[(lt + y) & 0xFFFF]
        if y >= ENGLISH * 3:
            M[MSPOS] = R[EMTBL + y]
            M[MESAGE] = R[EMTBL + y + 1]
            a = R[EMTBL + y + 2]
        else:
            M[MSPOS] = a
            y += 1
            M[MESAGE] = R[(lt + y) & 0xFFFF]
            y += 1
            a = R[(lt + y) & 0xFFFF]
        M[MESAGE + 1] = a

    def DTABEL(self, a):
        self.DTGEN(a, 0xA0)

    def DTABER(self, a):
        self.DTGEN(a, 0x80)

    def DTABML(self, a):
        self.DTGEN(a, 0x00)

    def DTABMS(self, a):
        self.DTGEN(a, 0xFF)

    def DTGEN(self, a, nob):
        M = self.M
        M[NOBKGD] = nob
        y = a
        mg = r('MAGNIF', y)
        M[MGNFYV] = mg & 0x0F
        M[MGNFYH] = mg >> 4
        M[MSPOS + 1] = r('VERCOR', y)
        M[MSPOS] = a
        y = ((a << 1) + a) & MASK
        self.LANGAG(y)
        M[PATRN1] = MSCOL
        M[PATRN0] = BCKGND
        if M[NOBKGD] == 0x80:
            self.ERAMSG()
        elif M[NOBKGD] == 0xA0:
            self.ERALIN()
        else:
            self.MESOUT()

    def NUMOUT(self, a, x, y):
        M = self.M
        M[MSPOS] = x & MASK
        M[MSPOS + 1] = y & MASK
        self.NUMBRE(a)

    def NUMBRE(self, a):
        M = self.M
        M[RA] = a
        if a < 0x13:
            if a >= 0x0A:
                M[RA] = a - 0x0A
                self.NUMOT1(1)
            a = M[RA]
        else:
            a = 0xFF
        self.NUMOT1(a)

    def NUMOT1(self, a):
        M = self.M
        v = (((a + 1) << 3) & MASK) + IBLANK
        M[STMPLO] = v & 0xFF
        M[STMPLO + 1] = v >> 8
        M[NWSTMP] = M[MSPOS]
        M[NWSTMP + 1] = M[MSPOS + 1]
        M[PATRN0] = BCKGND
        M[NOBKGD] = 0
        self.STMPX1()
        M[MSPOS] = (M[MSPOS] + 8) & MASK

    def DSPNUM(self, x, y, a):
        M = self.M
        M[MSPOS] = x & MASK
        M[MSPOS + 1] = y & MASK
        M[PATRN1] = a
        M[FLAG] = 0
        for x in (2, 1, 0):
            self.BLNKCK(M[TRIPLE + x] >> 4)
            a = M[TRIPLE + x]
            if x == 0:
                M[FLAG] = 0xFF
            self.BLNKCK(a & 0x0F)

    def BLNKCK(self, a):
        M = self.M
        if a:
            M[FLAG] = a
        else:
            a = 0
            if M[FLAG] == 0:
                a = 0xFF
        self.NUMBRE(a)

    def ERALIN(self):
        M = self.M
        M[MSPOS] = 4
        self.ERAGEN(0x20)

    def ERAMSG(self):
        y = 0
        base = self.zpw(MESAGE)
        while not (R[(base + y) & 0xFFFF] & 0x80):
            y += 1
        self.ERAGEN(y + 1)

    def ERAGEN(self, y):
        M = self.M
        k = ((y << 1) - 1) & MASK
        M[KK] = k
        a = (M[MSPOS] - 4) & MASK
        flip = M[COCKTA] & 0x40
        if flip:
            a ^= 0xFF
        M[MSPOS] = a
        M[MSPOS + 1] = ((M[MSPOS + 1] ^ 0xFF) - 4) & MASK
        M[J] = 7
        v = (M[MSPOS + 1] << 8 | M[MSPOS]) >> 2
        M[MSPOS] = v & 0xFF
        M[MSPOS + 1] = v >> 8
        if flip:
            M[MSPOS] = (M[MSPOS] - k) & MASK
        cyc = 0
        while True:
            base = M[MSPOS] | (M[MSPOS + 1] << 8)
            for yy in range(k, -1, -1):
                M[(base + yy) & 0x3FFF] = BCKGND
            cyc += (k + 1) * 11 + 30
            s = M[MSPOS] + 0x40
            M[MSPOS] = s & MASK
            if s > 0xFF:
                M[MSPOS + 1] = (M[MSPOS + 1] + 1) & MASK
            M[J] = (M[J] - 1) & MASK
            if M[J] & 0x80:
                break
        self.cy(cyc)

    # ---- bottom line scroller
    def PRSCRO(self):
        M = self.M
        M[PLAYUP] = 0
        M[COCKTA] &= COCMSK
        if M[CRDT] >= MAXCOI:
            M[CRDT] = MAXCOI
        n = M[CRDT]
        j = ((n // 10) << 4) | (n % 10)
        M[KK] = 0
        M[J] = j
        if j != M[NUMCRE]:
            M[NUMCRE] = j
            if M[CRDT]:
                x = YESCRE
            else:
                M[SPMESA] = CMOTAB[M[OPTION] & 3]
                x = NOCRED
            M[SCRTAB] = x
            self.SCRERA()
            M[BETMES] = 0
            M[SCRCHA] = 0
        if M[BETMES]:
            M[BETMES] -= 1
        else:
            x = M[SCRTAB]
            t = MESTYP[x]
            if t == MESAGN:
                self.DSCROM(MESDAT[x])
            else:
                a = M[MESDAT[x]]
                if t == SPECIAL:
                    self.DSCROM(a)
                else:
                    self.DSCRON(a)
            if M[BETMES] == 0xFF:
                x = M[SCRTAB]
                M[BETMES] = r('MESPAC', x)
                x += 1
                if MESTYP[x] == ENTABL:
                    x = MESDAT[x]
                M[SCRTAB] = x
        self.cy(120)

    def ATRMSG(self):
        self.M[NUMCRE] = 0xFF

    def DSCRON(self, a):
        M = self.M
        if M[SCRCHA]:
            M[BETMES] = 0xFF
            M[SCRCHA] = 0
        else:
            M[BETMES] = 7
            M[SCRCHA] += 1
            a >>= 4
            if a == 0:
                a = 0xFF
        a &= 0x0F
        if a < 10:
            self.SCROST(a + 0x30)

    def DSCROM(self, a):
        M = self.M
        M[MESAGE] = a
        self.LANGAG(((a << 1) + a) & MASK)
        y = M[SCRCHA]
        M[SCRCHA] = (M[SCRCHA] + 1) & MASK
        M[BETMES] = 7
        a = R[(self.zpw(MESAGE) + y) & 0xFFFF]
        if a & 0x80:
            M[BETMES] = 0xFF
            M[SCRCHA] = 0
        self.SCROST(a)

    def SCROST(self, a):
        M = self.M
        self.ASCSTP(a)
        M[NWSTMP] = 252
        M[NWSTMP + 1] = 3
        M[NOBKGD] = 0
        M[PATRN1] = BCKGND
        M[PATRN0] = LNDCOL
        self.STMPX1()

    def SCRERA(self):
        M = self.M
        for y in range(0, 256, 2):
            M[0x401 + y] = 0xFF
            M[0x501 + y] = 0xFF
        self.cy(128 * 17)

    # ---- bonus city message / hi scores
    def BONCIT(self):
        M = self.M
        if (M[OPTIO2] & BONMSK) != BONMSK:
            self.DTABML(MBONIN)
            self.DTABML(MEVERY)
            self.DTABML(MPOINTS)
            M[TRIPLE] = 0
            x = (M[OPTIO2] & BONMSK) >> 3
            M[TRIPLE + 1] = r('BONINL', x)
            M[TRIPLE + 2] = r('BONINL', x + 1)
            self.DSPNUM(0x90, VBONIN, REDMIS)

    def INIINI(self):
        M = self.M
        for x in range(14, -1, -1):
            M[INITAL + x] = r('STRINI', x)
            M[HSCORL + x] = r('SCOINI', x)

    def DSPHI(self):
        M = self.M
        M[TRIPLE] = M[HSCORL + 12]
        M[TRIPLE + 1] = M[HSCORM + 12]
        M[TRIPLE + 2] = M[HSCORH + 12]
        self.DSPNUM(0x64, STOPLI, REDMIS)
        self.DSPSCO()

    def NUHICK(self):
        M = self.M
        self.CLEARI()
        if M[ATRACT] == 0:
            M[SETUPC] = CDLADR
            return
        M[ICBTOL] = 1
        for x in (1, 0):
            y = 12
            while True:
                hs = (M[HSCORH + y], M[HSCORM + y], M[HSCORL + y])
                pl = (M[LSCORH + x], M[LSCORM + x], M[LSCORL + x])
                if hs < pl:
                    y = self.NEWHI(y, x)
                y = (y - 3) & MASK
                if y & 0x80:
                    break
        self.ATRMSG()
        if M[ICBTOL] & 0x80:
            self.SETCOL()
            self.INTLDR()
        else:
            M[SETUPC] = CENDG1

    def NEWHI(self, y, x):
        M = self.M
        M[J] = y
        y = 0
        while True:
            if y == M[J]:
                M[HSCORH + y] = M[LSCORH + x]
                M[HSCORM + y] = M[LSCORM + x]
                M[HSCORL + y] = M[LSCORL + x]
                M[INITAL + y] = x + 1
                M[INITAL + y + 1] = 26 + 0x41
                M[INITAL + y + 2] = 26 + 0x41
                M[ICBTOL] = 0xFF
                return 0
            M[HSCORH + y] = M[HSCORH + y + 3]
            M[HSCORM + y] = M[HSCORM + y + 3]
            M[HSCORL + y] = M[HSCORL + y + 3]
            M[INITAL + y + 2] = M[INITAL + y + 5]
            M[INITAL + y + 1] = M[INITAL + y + 4]
            M[INITAL + y] = M[INITAL + y + 3]
            y += 3

    def INTLDR(self):
        M = self.M
        y = 12
        while True:
            a = M[INITAL + y]
            if a and a < 3:
                M[PLAYUP] = a - 1
                M[UCHTAB] = y
                self.CLRTOP()
                M[SETUPC] = CGETIN
                self.INILIT()
                self.DPLANO()
                self.ARROW()
                self.DSPHI()
                self.DTABML(MYOUR)
                self.DTABML(MPLEAS)
                self.DTABML(MTOCHG)
                self.DTABML(MPRDLT)
                M[UCVTAB] = 0xFF
                M[CRCPHH] = 0
                M[FIRESW] = 0
                M[OLDCPV] = 2
                M[SETUPC] = CGETIN
                return
            y = (y - 3) & MASK
            if y & 0x80:
                break
        self.ABORT()

    def ABORT(self):
        M = self.M
        self.CLRTOP()
        M[PLAYUP] = 0
        M[COCKTA] &= COCMSK
        M[SETUPC] = CDLADR

    def GETINI(self):
        M = self.M
        if ((M[SWSTAT] ^ 0xFF) & (MSTRT1 | MSTRT2)):
            self.ABORT()
            return
        if (M[FRAME] & 0x0F) == 0:
            M[UCVTAB] = (M[UCVTAB] - 1) & MASK
            if M[UCVTAB] == 0:
                self.ABORT()
                return
        a = M[TBHD]
        M[TBHD] = 0
        a = (a + M[TBVD]) & MASK
        M[TBVD] = 0
        a = (a << 2) & MASK
        if a & 0x80:
            M[CRCPHH] = (M[CRCPHH] - 1) & MASK
        t = a + M[CRCPHL]
        M[CRCPHL] = t & MASK
        a = (M[CRCPHH] + (t >> 8)) & MASK
        if a & 0x80:
            a = 26
        elif a >= 27:
            a = 0
        M[CRCPHH] = a
        y = M[OLDCPV]
        M[MESAGE] = r('INTLHS', y)
        M[MESAGE + 1] = INTLV
        self.LETOUT((M[CRCPHH] + 0x41) & MASK)
        if M[FIRESW] & ALLFIR:
            M[INITAL + M[UCHTAB]] = (M[CRCPHH] + 0x41) & MASK
            M[UCHTAB] = (M[UCHTAB] + 1) & MASK
            M[UCVTAB] = 0x84
            M[FIRESW] = 0
            M[CRCPHH] = 0
            M[OLDCPV] = (M[OLDCPV] - 1) & MASK
            if M[OLDCPV] & 0x80:
                self.INTLDR()

    def LETOUT(self, a):
        M = self.M
        self.ASCSTP(a)
        M[NWSTMP] = M[MESAGE]
        M[NWSTMP + 1] = M[MESAGE + 1]
        M[NOBKGD] = 0
        M[PATRN1] = REDMIS
        M[PATRN0] = BCKGND
        self.STMPX1()
        M[MESAGE] = (M[MESAGE] + 0x0A) & MASK

    def CLEARI(self):
        M = self.M
        for y in (12, 9, 6, 3, 0):
            a = M[INITAL + y]
            if a and a < 3:
                M[INITAL + y] = M[INITAL + y + 1] = M[INITAL + y + 2] = 26 + 0x41

    def DSPHSC(self):
        M = self.M
        self.CLRTOP()
        M[PLAYUP] = 0
        M[ATRACT] = 0
        M[NUMPLA] = 0
        M[COCKTA] &= COCMSK
        self.DSPHI()
        self.DTABML(MHISCR)
        M[MSPOS + 1] = SCLDRV
        self.SETCOL()
        self.CLEARI()
        y = 12
        while True:
            if (M[HSCORL + y + 2] | M[HSCORL + y + 1] | M[HSCORL + y]) == 0:
                y = 0
            else:
                M[TRIPLE + 2] = M[HSCORH + y]
                M[TRIPLE + 1] = M[HSCORM + y]
                M[TRIPLE] = M[HSCORL + y]
                self.DSPNUM(SCLDRH, M[MSPOS + 1], REDMIS)
                M[MESAGE] = INTLH
                M[MESAGE + 1] = M[MSPOS + 1]
                self.LETOUT(M[INITAL + y])
                self.LETOUT(M[INITAL + y + 1])
                self.LETOUT(M[INITAL + y + 2])
                M[MSPOS + 1] = (M[MSPOS + 1] - 0x0A) & MASK
            y = (y - 3) & MASK
            if y & 0x80:
                break
        self.BONCIT()
        M[SETUPC] = CPRGM1
        M[STATE] = S_PAUS
        M[PAUST] = 255
        M[NXTSTA] = S_SETU

    # ---- cruise missile picture
    def CMDRAW(self):
        self.GENDRA(0xFF)

    def CMERAS(self):
        self.GENDRA(0)

    def GENDRA(self, j):
        M = self.M
        M[J] = j
        x = M[MISIND]
        for y in range(12, -1, -1):
            yy = ((M[ABCPVH + x] + r('VDOT', y)) & MASK) ^ 0xFF
            xx = (M[ABCPHH + x] + r('HDOT', y)) & MASK
            self.pw(xx | (yy << 8), r('PDOT', y) & j)
        M[OLDPOS], M[OLDPOS + 1] = xx, yy
        self.cy(13 * 42)

    # ================================================================ W3MAIN
    def START(self):
        M = self.M
        self.INIINI()
        self.INILIT()
        self.INISOU()
        M[SETUPC] = CPRGM1
        M[STATE] = S_SETU
        while True:
            # sync up with I/O
            while True:
                c = M[SYNC] & 1
                M[SYNC] >>= 1
                if c:
                    break
                if M[SYNC] == 0:
                    self.cy(max(8, self.next_irq - self.t))
                else:
                    self.cy(8)
            M[SYNC] = 0
            st = M[STATE]
            if st == 0:
                self.PLAY()
            elif st & 0x80:
                self.PAUSE()
            else:
                self.SETUP()
            self.ALWAYS()

    def PLAY(self):
        self.ICBLAU()
        self.ABMLAU()
        self.PROPLA()
        self.UPABMS()
        self.UPICBM()
        self.PREXPL()
        self.UPCURS()
        self.TALIVE()

    def SETUP(self):
        M = self.M
        self.cy(30)
        {CNEWGA: self.NEWGAM, CNEWAV: self.NEWWV1, CENDG1: self.ENDGM1,
         CENDW1: self.ENDWV1, CENDW2: self.ENDWV2, CENDW3: self.ENDWV3,
         CENDW4: self.ENDWV4, CENDW5: self.ENDWV5, CENDG2: self.ENDGM2,
         CPRGM1: self.PREGM1, CPRGM2: self.PREGM2, C5HI: self.NUHICK,
         CGETIN: self.GETINI, CDLADR: self.DSPHSC}[M[SETUPC]]()

    def PAUSE(self):
        M = self.M
        if (M[FRAME] & 3) == 0:
            if M[PAUST]:
                M[PAUST] -= 1
            if M[PAUST] == 0:
                M[STATE] = M[NXTSTA]
                if M[STATE] == S_PLAY:
                    if M[ATRACT]:
                        self.DTABEL(MPLAYR)
                        self.DTABEL(MICBPTS)
                        self.DTABEL(MCOPYR)
                        self.DTABEL(MDEFEN)
                        M[FIRESW] = 0
                        M[TBVD] = 0
                        M[TBHD] = 0
        self.UPCURS()

    def ALWAYS(self):
        M = self.M
        if M[ATRACT] == 0:
            self.REFRESH()
            if M[CRDT]:
                y = 0
                c = M[CRDT] >= 2
                a = (M[SWSTAT] ^ 0xFF) & (MSTRT2 | MSTRT1)
                if a:
                    if not c:
                        if a & MSTRT1:
                            M[CRDT] = (M[CRDT] - 1) & MASK
                            y += 1
                    else:
                        y += 1
                        M[CRDT] = (M[CRDT] - 1) & MASK
                        if a & MSTRT2:
                            M[CRDT] = (M[CRDT] - 1) & MASK
                            y += 1
                    M[NUMPLA] = y
                    if y:
                        M[ATRACT] = 0xFF
                        M[SETUPC] = CNEWGA
                        M[STATE] = S_SETU
                        M[NUMPLA] = (M[NUMPLA] - 1) & MASK
            if (M[OPTION] & 3) == 0:
                M[CRDT] = 2
        M[FRAME] = (M[FRAME] + 1) & MASK
        self.cy(60)
        # spare time jobs
        if M[SYNC] == 0:
            if M[RQSCOR]:
                self.DSPNUP(M[PLAYUP])
            if M[BLINKT] == 0:
                self.ADVICE()
                M[BLINKS] ^= 1
                M[BLINKT] = r('BLKTIM', M[BLINKS])
        else:
            self.overruns += 1
        if M[LMTIM]:
            M[SLAMSN] = 4 * 60
        if M[SLAMSN]:
            M[SLAMSN] -= 1

    def UPCURS(self):
        M = self.M
        if M[CRCPVH]:
            if M[ATRACT] == 0:
                self.AUTCUR()
            else:
                a = M[TBVD]; M[TBVD] = 0; M[VADR] = a
                a = M[TBHD]; M[TBHD] = 0; M[HADR] = a
            self.UPDCUR()
            self.MOVCUR()

    def AUTCUR(self):
        M = self.M
        M[VADR] = 0
        M[HADR] = 0
        x = M[TARGET]
        if M[ICCPVH + x] == 0:
            self.NEWTAR()
        x = M[TARGET]
        a = M[ICCPVH + x]
        if a < M[CRCPVH]:
            a = (-AUTSPD) & MASK
        else:
            a = (a - M[CRCPVH]) & MASK
            if a == 0x0E:
                a = 0
            else:
                c = a >= 0x0E
                a = AUTSPD if c else (-AUTSPD) & MASK
        M[VADR] = a
        v = (M[ICVEHH + x] << 8 | M[ICVEHL + x]) >> 4
        M[J] = M[ICVEHH + x] >> 4
        a = ((v & MASK) + M[ICCPHH + x]) & MASK
        if a < M[CRCPHH]:
            a = (-AUTSPD) & MASK
        elif a == M[CRCPHH]:
            a = 0
        else:
            a = AUTSPD
        M[HADR] = a
        if (a | M[VADR]) == 0:
            if M[ABMONS] < 2:
                x = 2
                if M[CRCPHH] < 0x60:
                    x = 0
                elif M[CRCPHH] < 0xA0:
                    x = 1
                if ((M[ABMONS] + M[EXPLCT]) & MASK) < M[ICBONS]:
                    self.LAUABM(x)
                    M[HADR] = 0
                    M[VADR] = 0xFF
                    self.NEWTAR()
        self.cy(150)

    def NEWTAR(self):
        M = self.M
        x = M[TARGET]
        while True:
            x = (x - 1) & MASK
            if x & 0x80:
                x = NICBMS - 1
            if x == M[TARGET]:
                return
            if M[ICCPVH + x]:
                break
        M[TARGET] = x

    def ADCURS(self, x):
        M = self.M
        y = 0xFF if M[HADR + x] & 0x80 else 0
        M[H1 + x] = y
        n = 7
        if (M[COCKTA] & M[ATRACT]) & 0x80:
            n = 8
        v = (M[H1 + x] << 8 | M[HADR + x]) << n
        M[HADR + x] = v & MASK
        M[H1 + x] = (v >> 8) & MASK
        t = M[CRCPHL + x] + M[HADR + x]
        M[CRCPHL + x] = t & MASK
        t2 = M[CRCPHH + x] + M[H1 + x] + (t >> 8)
        a = t2 & MASK
        old = M[CRCPHH + x]
        if a != old:
            c = a >= old
            if M[H1 + x] & 0x80:
                if c:
                    a = 0
            else:
                if not c:
                    a = 0xFF
        return a

    def UPDCUR(self):
        self.DOCURS(0)
        self.DOCURS(1)

    def DOCURS(self, x):
        M = self.M
        a = self.ADCURS(x)
        if a < r('HMIN', x):
            a = r('HMIN', x)
        if a >= r('HMIN', x + 2):
            a = r('HMIN', x + 2)
        M[CRCPHH + x] = a
        self.cy(90)

    def ABMLAU(self):
        M = self.M
        if M[ATRACT]:
            if (M[ICBTOL] | M[ICBONS] | M[CRMTOL] | M[CRMONS] | M[PLCPV]):
                a = M[DEFEXP] + M[ABMONS]
                c = (a & MASK) >= MAXDEX
                a &= MASK
                if not c:
                    a = a + M[ICBONS]
                    a = (a & MASK) + M[CRMONS]
                    a &= MASK
                    cin = 1 if M[PLCPV] else 0
                    a = a + M[OFFEXP] + cin
                    a &= MASK
                    c = a >= NEXPLO
                if not c:
                    for x in (2, 1, 0):
                        if M[FIRESW] & r('FIREMA', x):
                            if M[NMMISB + x]:
                                self.LAUABM(x)
                            else:
                                self.SNDON(SNSHOT)
                else:
                    if M[FIRESW] & ALLFIR:
                        self.SNDON(SNSHOT)
            else:
                self.DEACUR()
        M[FIRESW] = 0
        self.cy(80)

    def LAUABM(self, x):
        M = self.M
        for y in range(7, -1, -1):
            if M[ABCPVH + y] == 0:
                M[MISIND] = y
                M[ABCPVL + y] = 0
                M[ABCPHL + y] = 0
                M[ABOPH + y] = M[ABCPHH + y] = r('MBCPH', x)
                M[ABOPV + y] = M[ABCPVH + y] = r('MBCPVA', x)
                M[ABTAH + y] = M[CRCPHH]
                M[ABTAV + y] = M[CRCPVH]
                self.DSPMRK()
                self.ABMVEL(y)
                if M[ATRACT]:
                    if M[NMMISB + x] == 4:
                        self.BASLOW(x)
                        a = SLOABM
                    else:
                        a = SABLAU
                    self.SNDON(a)
                M[NMMISB + x] = (M[NMMISB + x] - 1) & MASK
                if M[NMMISB + x] == 0:
                    if M[ATRACT]:
                        self.BASEMP(x)
                self.ERAABM(x)
                self.cy(120)
                return True
            self.cy(12)
        return False

    def UPICBM(self):
        M = self.M
        if M[ICBFRH]:
            M[ICBFRH] -= 1
            return
        t = M[ICBFRL] + M[ICSPDL]
        M[ICBFRL] = t & MASK
        M[ICBFRH] = (M[ICBFRH] + M[ICSPDH] + (t >> 8)) & MASK
        M[XLOOP] = NICBMS - 1
        M[LOICBV] = 0xFF
        M[MIRVIX] = 0xFF
        M[ICBONS] = 0
        M[CRMONS] = 0
        M[HIICBV] = 0
        while True:
            x = M[XLOOP]
            if M[ICCPVH + x]:
                M[MISIND] = x + NABMS
                a = M[ICCPVH + x]
                if a < M[LOICBV]:
                    M[LOICBV] = a
                if a >= M[HIICBV]:
                    M[HIICBV] = a
                self.ICPOSI(a & M[ATRACT], x)
            self.cy(25)
            M[XLOOP] = (M[XLOOP] - 1) & MASK
            if M[XLOOP] & 0x80:
                break
        if M[EXPLCT] >= 12:
            M[MIRVIX] = 0xFF

    def ICPOSI(self, a, x):
        M = self.M
        y = a
        if (M[ICBTYP] & r('CIBITS', x)) == 0:
            if y >= MIRVLO and y < MIRVHI:
                M[MIRVIX] = x
            self.MISTRA(x)
            c = self.UPDPOS()
        else:
            self.CMERAS()
            c = self.CMNEWP()
        x = M[XLOOP]
        if c:
            if M[ICBTYP] & r('CIBITS', x):
                self.CMSNOF()
            else:
                self.ERAMIS()
                x = M[XLOOP]
            self.DETONA()
            self.DESTROY()
        else:
            if (M[ICBTYP] & r('CIBITS', x)) == 0:
                self.MISTIP(x)
                M[ICBONS] = (M[ICBONS] + 1) & MASK
            else:
                self.CMDRAW()
                M[CRMONS] = (M[CRMONS] + 1) & MASK

    def UPABMS(self):
        M = self.M
        M[ABMONS] = 0
        for x in range(NABMS - 1, -1, -1):
            if M[ABCPVH + x]:
                M[MISIND] = x
                y = 6 if M[ABOPH + x] == MISB2H else 2
                M[FASABM] = y
                while True:
                    self.MISTRA(x)
                    if self.UPDPOS():
                        self.ERAMRK()
                        self.ERAMIS()
                        self.DETONA()
                        M[FASABM] = 0
                    M[FASABM] = (M[FASABM] - 1) & MASK
                    if M[FASABM] & 0x80:
                        break
                if M[ABCPVH + x]:
                    self.MISTIP(x)
                    M[ABMONS] = (M[ABMONS] + 1) & MASK
            self.cy(20)

    def UPDPOS(self):
        M = self.M
        y = M[MISIND]
        t = M[ABCPHL + y] + M[ABVEHL + y]
        M[ABCPHL + y] = t & MASK
        M[ABCPHH + y] = (M[ABCPHH + y] + M[ABVEHH + y] + (t >> 8)) & MASK
        t = M[ABCPVL + y] + M[ABVEVL + y]
        M[ABCPVL + y] = t & MASK
        a = (M[ABCPVH + y] + M[ABVEVH + y] + (t >> 8)) & MASK
        M[ABCPVH + y] = a
        self.cy(80)
        tv = M[ABTAV + y]
        if a != tv:
            c = 0x80 if a >= tv else 0
            a = (c | (a >> 1)) ^ M[ABVEVH + y]
            if a & 0x80:
                return True
        a = M[ABCPHH + y]
        th = M[ABTAH + y]
        if a != th:
            c = 0x80 if a >= th else 0
            a = (c | (a >> 1)) ^ M[ABVEHH + y]
            if a & 0x80:
                return True
        return False

    def PREXPL(self):
        M = self.M
        y = (M[EXPFRA] - 1) & MASK
        if y & 0x80:
            y = 6 - 2
        M[EXPFRA] = y
        if M[EXPLCT]:
            x = r('EXPFIX', y + 1)
            while True:
                a = M[EXCPV + x]
                if a:
                    M[V2] = a
                    M[EXTIME + x] = (M[EXTIME + x] + 1) & MASK
                    a = M[EXTIME + x] & 0x7F
                    yy = a
                    if a >= EXDONE:
                        if M[EXTIME + x] & 0x80:
                            M[OFFEXP] = (M[OFFEXP] - 1) & MASK
                        else:
                            M[DEFEXP] = (M[DEFEXP] - 1) & MASK
                        M[EXPLCT] = (M[EXPLCT] - 1) & MASK
                        M[EXCPV + x] = 0
                    else:
                        M[H2] = M[EXCPH + x]
                        M[RADIUS] = r('OLDRAD', yy)
                        M[RANGE] = r('OLDRAD', yy + 1)
                        self.DSPEXP(x)
                        self.DAMAGE(x)
                self.cy(40)
                x = (x - 1) & MASK
                if x == r('EXPFIX', M[EXPFRA]):
                    break

    def DAMAGE(self, x):
        M = self.M
        M[DANGER] = M[RANGE]
        if M[V2] >= LOWEST:
            for y in range(NICBMS, -1, -1):
                a = M[ICCPVH + y]
                if a:
                    M[V1] = a
                    M[H1] = M[ICCPHH + y]
                    if y == NICBMS:
                        a = 6
                    elif (M[ICBTYP] & r('CIBITS', y)) == 0:
                        a = 1
                    else:
                        a = 3
                    M[RANGE] = (a + M[DANGER]) & MASK
                    if self.DELTA():
                        M[MISIND] = y + NABMS
                        if y == M[MIRVIX]:
                            M[MIRVIX] = 0xFF
                        if y >= NICBMS:
                            self.SPUTKI()
                        elif (M[ICBTYP] & r('CIBITS', y)) == 0:
                            self.ICKILL()
                        else:
                            self.CMKILL()
                        self.DETONA()
                self.cy(35)

    def SPUTKI(self):
        M = self.M
        self.STSNOF()
        M[HORFIR] = 0
        M[SPUTIM] = 0
        self.GEKILL(3)

    def ICKILL(self):
        M = self.M
        M[ICBONS] = (M[ICBONS] - 1) & MASK
        self.DETARG()
        self.ERAMIS()
        y = M[MISIND]
        if M[ABCPVH + y] >= LOWEST:
            self.GEKILL(0)

    def CMKILL(self):
        M = self.M
        M[CRMONS] = (M[CRMONS] - 1) & MASK
        self.DETARG()
        self.CMSNOF()
        self.GEKILL(4)

    def GEKILL(self, x):
        M = self.M
        self.ICMULT(x)
        self.UPSCOR(M[PLAYUP])
        self.EXSNON()

    def DETARG(self):
        M = self.M
        y = M[MISIND]
        a = M[ABTAH + y]
        M[ABTAH + y] = 0
        for y in range(NICBMS - 1, -1, -1):
            if a == M[ICTAH + y]:
                return
        y = NCITY + NMISBA
        while True:
            y = (y - 1) & MASK
            if a == r('HTARGS', y):
                break
        self.SETARG(0, y)

    def DESTROY(self):
        M = self.M
        a = M[ABTAH + M[MISIND]]
        y = 9
        while True:
            y = (y - 1) & MASK
            if a == r('HTARGS', y):
                break
        self.SETARG(0, y)
        if y >= NCITY:
            M[NMMISB + y - NCITY] = 0
            a = (r('CIBITS', y - NCITY) ^ 0xE0) & M[MBLEFT]
            if a != M[MBLEFT]:
                M[MBLEFT] = a
                self.SNDON(SOHNO)
                self.BASEMP(y - NCITY)
        else:
            a = r('CIBITS', y) ^ 0xFC
            p = M[PLAYUP]
            a &= M[CILEFT + p]
            if a != M[CILEFT + p]:
                M[CILEFT + p] = a
                if M[PLIVES + p]:
                    M[PLIVES + p] -= 1
                M[CIDOWN] = (M[CIDOWN] + 1) & MASK
                self.SNDON(SOHNO)

    def ICBLAU(self):
        M = self.M
        if (M[ICBTOL] | M[CRMTOL]) == 0:
            return
        a = ((M[WAVENO] << 1) & MASK) ^ 0xFF
        a = (a + LAUHGT + 1) & MASK
        if a < LAULOW:
            a = LAULOW
        if a < M[HIICBV]:
            return
        c = 0 if M[PLCPV] else 1
        a = MXICON - M[OFFEXP] - (1 - c)
        a = (a & MASK) - M[ICBONS]
        a = (a & MASK) - M[CRMONS]
        a &= MASK
        n = a & 0x80
        if not n:
            M[POTENT] = a
            a = (a + NEXPLO - MXICON - 1) & MASK
            a = (a - M[DEFEXP]) & MASK
            a = (a - M[ABMONS]) & MASK
            n = a & 0x80
        if n:
            return
        if a < M[POTENT]:
            M[POTENT] = a
        self.ACTPLA()
        if M[POTENT] & 0x80:
            return
        if M[CRMTOL] == 0:
            self.ICNORM()
        else:
            a = M[CRMONS]
            if a < 3:
                a = (a + M[ICBONS]) & MASK
                if a < 5:
                    if M[ICBTOL] == 0:
                        self.CMLAUN()
                    elif (self.random() & 3) == 0:
                        self.CMLAUN()
                    else:
                        self.ICNORM()
            else:
                self.ICNORM()
        self.cy(120)

    def ICNORM(self):
        M = self.M
        x = 0xFF
        if M[ICBTOL]:
            c = 0 if M[PLCPV] else 1
            a = MXICON - M[CRMONS] - (1 - c)
            a = (a & MASK) - M[CRMONS]
            a = (a & MASK) - M[ICBONS]
            a &= MASK
            if not (a & 0x80):
                x = (a + 1) & MASK
                if x >= 4:
                    x = 4
                if x >= M[ICBTOL]:
                    x = M[ICBTOL]
                M[POTENT] = (M[POTENT] + 1) & MASK
                if x >= M[POTENT]:
                    x = M[POTENT]
                x = (x - 1) & MASK
        M[POTENT] = x
        if M[POTENT] & 0x80:
            return
        if M[WAVENO] >= SPUTWV:
            if M[PLCPV]:
                if M[HORFIR] >= M[SPUTDS]:
                    a = M[PLCPH]
                    if a >= 0x30 and a < 0xD0:
                        M[HORFIR] = 0
                        self.SPUTFIR()
                        return
        if M[WAVENO] >= MIRVWV:
            y = M[MIRVIX]
            if not (y & 0x80):
                self.MIRVER(y)
                return
        self.FROMTOP()

    def LAUICB(self):
        M = self.M
        self.ICOPEN()
        x = M[MISIND]
        if not (x & 0x80):
            M[ICCPVH + x] = TOPSCR
            M[ICOPV + x] = TOPSCR
            a = self.random()
            xx = NICBMS - 1
            while True:
                if a == M[ICOPH + xx]:
                    a = self.random()
                    xx = NICBMS
                self.t += 12
                xx = (xx - 1) & MASK
                if xx & 0x80:
                    break
            x = M[MISIND]
            M[ICOPH + x] = a
            M[ICCPHH + x] = a
            self.GUICBM()
            M[HIICBV] = 0xFF
        self.cy(80)

    def CMLAUN(self):
        M = self.M
        self.LAUICB()
        x = M[MISIND]
        if not (x & 0x80):
            self.CMSNON()
            M[CRMONS] = (M[CRMONS] + 1) & MASK
            M[CRMTOL] = (M[CRMTOL] - 1) & MASK
            M[ICBTOL] = (M[ICBTOL] + 1) & MASK
            M[ICBONS] = (M[ICBONS] - 1) & MASK
            M[ICBTYP] |= R[(L['CIBITS'] - NABMS + x) & 0xFFFF]

    def FROMTOP(self):
        M = self.M
        while True:
            self.LAUICB()
            M[POTENT] = (M[POTENT] - 1) & MASK
            if M[POTENT] & 0x80:
                break

    def SPUTFIR(self):
        self.MIRVER(NICBMS)

    def MIRVER(self, y):
        M = self.M
        if M[POTENT] >= 2:
            M[POTENT] = 2
        M[SAVEXX] = y
        while True:
            self.ICOPEN()
            x = M[MISIND]
            if x & 0x80:
                break
            y = M[SAVEXX]
            a = 0
            if y == NICBMS + 1:
                a = (-4) & MASK if M[PLAVEL] & 0x80 else 4
            if M[COCKTA] & 0x40:
                a ^= 0xFF
            a = (a + M[ICCPHH + y]) & MASK
            M[ICCPHH + x] = a
            M[ICOPH + x] = a
            M[ICCPVH + x] = M[ICCPVH + y]
            M[ICOPV + x] = M[ICCPVH + y]
            self.GUICBM()
            M[POTENT] = (M[POTENT] - 1) & MASK
            if M[POTENT] & 0x80:
                break

    def ICOPEN(self):
        M = self.M
        x = NICBMS - 1
        while True:
            if M[ICCPVH + x] == 0:
                M[MISIND] = x
                x = 0
            x = (x - 1) & MASK
            if x & 0x80:
                break
        self.cy(60)

    def GUICBM(self):
        M = self.M
        x = M[PLAYUP]
        M[J] = (M[CILEFT + x] ^ M[CITARG]) & M[CILEFT + x]
        M[KK] = (M[MBLEFT] ^ M[MBTARG]) & M[MBLEFT]
        y = M[CIDOWN]
        a = M[CITARG] & M[CILEFT + x]
        while True:
            if a & 0x80:
                y += 1
            a = (a << 1) & MASK
            if a == 0:
                break
        if y < 3:
            y = 0
            if M[J]:
                y = self.RANBIT(M[J], 0)
            else:
                y = 6
                if M[KK]:
                    y = self.RANBIT(M[KK], 6)
                else:
                    y = self.ANYTHG()
        else:
            y = 6
            if M[KK]:
                y = self.RANBIT(M[KK], 6)
            else:
                y = self.NOTLCI()
        self.SETARG(0xFF, y)
        x = M[MISIND]
        M[ICTAH + x] = r('HTARGS', y)
        M[ICTAV + x] = r('VTARGS', y)
        M[ICCPHL + x] = 0
        M[ICCPVL + x] = 0
        M[ICBTYP] = (r('CIBITS', x) ^ 0xFF) & M[ICBTYP]
        self.ICBVEL(x)
        M[ICBTOL] = (M[ICBTOL] - 1) & MASK
        M[ICBONS] = (M[ICBONS] + 1) & MASK
        self.cy(200)

    def ANYTHG(self):
        a = self.random()
        c = a & 1
        y = (a >> 1) & 7
        if c:
            y += 1
        return y

    def NOTLCI(self):
        return self.RANBIT(self.M[J] ^ 0xFF, 0)

    def RANBIT(self, a, y):
        M = self.M
        bits = a
        x = 0
        t = a
        while True:
            if t & 0x80:
                x += 1
            t = (t << 1) & MASK
            if t == 0:
                break
        M[J] = x
        while True:
            v = self.random() & r('ANDBIT', x - 1)
            self.cy(12)
            if v < M[J]:
                break
        x = v
        a = bits
        y = (y - 1) & MASK
        while True:
            while True:
                c = a & 0x80
                a = (a << 1) & MASK
                y = (y + 1) & MASK
                if c:
                    break
            x = (x - 1) & MASK
            if x & 0x80:
                break
        return y

    def SETARG(self, a, y):
        M = self.M
        M[J] = a
        M[KK] = y
        x = 0
        if y >= 6:
            y -= 6
            x = 1
        a = (r('CIBITS', y) ^ 0xFF) & M[CITARG + x]
        if M[J] & 0x80:
            a |= r('CIBITS', y)
        M[CITARG + x] = a

    def DETONA(self):
        M = self.M
        x = M[MISIND]
        if M[ABCPVH + x] < TOPSCR - (EXDONE // 2) + 1:
            y = M[EXPLOP]
            M[EXPLOP] = (M[EXPLOP] - 1) & MASK
            if M[EXPLOP] & 0x80:
                M[EXPLOP] = NEXPLO - 1
            M[EXPLCT] = (M[EXPLCT] + 1) & MASK
            M[EXCPH + y] = M[ABCPHH + x]
            M[EXCPV + y] = M[ABCPVH + x]
            if x >= 8:
                M[OFFEXP] = (M[OFFEXP] + 1) & MASK
                a = 0x80
            else:
                M[DEFEXP] = (M[DEFEXP] + 1) & MASK
                a = 0
            M[EXTIME + y] = a
        M[ABCPVH + x] = 0
        M[ABCPHH + x] = 0
        self.cy(70)

    def DELTA(self):
        M = self.M
        self.cy(60)
        v1, v2 = M[V1], M[V2]
        a = v1 - v2 if v1 >= v2 else v2 - v1
        rg = M[RANGE]
        if a >= rg:
            return False
        M[VADR] = a
        h1, h2 = M[H1], M[H2]
        a = h1 - h2 if h1 >= h2 else h2 - h1
        if a >= rg:
            return False
        if a < M[VADR]:
            M[J] = a
            M[KK] = M[VADR]
        else:
            M[KK] = a
            M[J] = M[VADR]
        j = M[J]
        a = (((j >> 1) + j) & MASK) >> 2
        a = (a + M[KK]) & MASK
        return a < rg

    def ABMVEL(self, y):
        self.M[MISIND] = y
        self.GENVEL()

    def ICBVEL(self, x):
        self.M[MISIND] = (x + NABMS) & MASK
        self.GENVEL()

    def GENVEL(self):
        M = self.M
        x = M[MISIND]
        tv, cv = M[ABTAV + x], M[ABCPVH + x]
        M[VADR] = tv - cv if tv >= cv else cv - tv
        th, ch = M[ABTAH + x], M[ABCPHH + x]
        M[HADR] = th - ch if th >= ch else ch - th
        if M[HADR] < M[VADR]:
            M[J] = M[HADR]
            M[KK] = M[VADR]
        else:
            M[KK] = M[HADR]
            M[J] = M[VADR]
        j = M[J]
        a = (((j >> 1) + j) & MASK) >> 2
        a = a + M[KK]
        if a > 0xFF:
            a = 0xFF
        M[J] = a
        self.DIVIDE(M[VADR], M[J])
        M[ABVEVH + x] = M[QUOTH]
        M[ABVEVL + x] = M[QUOTL]
        self.DIVIDE(M[HADR], M[J])
        M[ABVEHH + x] = M[QUOTH]
        M[ABVEHL + x] = M[QUOTL]
        if M[ABTAV + x] < M[ABCPVH + x]:
            v = (-(M[ABVEVH + x] << 8 | M[ABVEVL + x])) & 0xFFFF
            M[ABVEVL + x] = v & MASK
            M[ABVEVH + x] = v >> 8
        if M[ABTAH + x] < M[ABCPHH + x]:
            v = (-(M[ABVEHH + x] << 8 | M[ABVEHL + x])) & 0xFFFF
            M[ABVEHL + x] = v & MASK
            M[ABVEHH + x] = v >> 8
        self.cy(220)

    def DIVIDE(self, a, y):
        M = self.M
        M[DIVSOR] = y
        M[MQ] = a
        a, c = self._divit1(0, 0)
        M[QUOTH] = M[MQ]
        M[MQ] = 0
        a, c = self._divit1(a, c)
        M[QUOTL] = M[MQ]
        self.cy(2 * 8 * 28 + 40)

    def _divit1(self, a, c):
        M = self.M
        d = M[DIVSOR]
        mq = M[MQ]
        for _ in range(8):
            nc = mq >> 7
            mq = ((mq << 1) | c) & MASK
            c = nc
            nc = a >> 7
            a = ((a << 1) | c) & MASK
            c = nc
            if c:
                a = (a - d) & MASK
                c = 1
            else:
                if a >= d:
                    a = (a - d) & MASK
                    c = 1
                else:
                    c = 0
        nc = mq >> 7
        mq = ((mq << 1) | c) & MASK
        M[MQ] = mq
        return a, nc

    def TALIVE(self):
        M = self.M
        y = M[PLAYUP]
        k = M[NMMISB] | M[NMMISB + 1] | M[NMMISB + 2]
        M[KK] = k
        if k == 0:
            z = True
            a = M[CILEFT + y]
            if a:
                z = M[CIDOWN] >= 3
            if z:
                M[HORFIR] = 0
                M[ICBTOL] = 0
                M[CRMTOL] = 0
                if (M[PLCPV] | M[ABMONS] | M[EXPLCT]) == 0:
                    M[STATE] = S_SETU
                    M[SETUPC] = CENDW1
        if (M[ABMONS] | M[EXPLCT] | M[KK]) == 0:
            M[ALIVE] = 0xFF
        if M[ALIVE]:
            M[PLATIM] = 0
            M[ICBFRH] = 0
            M[ICSPDH] = 0
            M[ICSPDL] = 0
            self.DEACUR()
        if (M[ICBTOL] | M[ABMONS] | M[CRMTOL] | M[ICBONS] | M[CRMONS] |
                M[PLCPV] | M[EXPLCT]) == 0:
            M[STATE] = S_SETU
            M[SETUPC] = CENDW1
        self.cy(80)

    def ADVICE(self):
        M = self.M
        if M[ATRACT]:
            self.BLNKAR()
            return
        if M[STATE] == S_PLAY:
            y = BCKGND
            if M[BLINKS] == 0:
                y = PLACOL
            M[PATERN] = y
            for x in range(NCITY - 1, -1, -1):
                M[MSAVEX] = x
                M[PATRN1] = M[PATERN]
                self.WSTAMP(SARROW, r('CICPH', x), AROHIT)

    def PREGM1(self):
        M = self.M
        M[ICBFRH] = 0x10
        M[ICBFRL] = 0x40
        M[ATRACT] = 0
        M[FLSHCO] = 0
        for x in range(8):
            M[COL000 + x] = CBLACK
        self.BLEWIT()
        self.DTABML(MGROUND)
        self.DTABML(MZERO)
        M[COL110] = CRED
        M[SETUPC] = CPRGM2

    def PREGM2(self):
        M = self.M
        if M[ICBFRL]:
            M[ICBFRL] -= 1
        else:
            M[ICBFRH] = (M[ICBFRH] - 1) & MASK
            if M[ICBFRH] == 0:
                M[SETUPC] = CNEWGA
            else:
                self.POPS()

    def NEWGAM(self):
        M = self.M
        self.INILIT()
        M[SCOCOL] = REDPAT
        if M[ATRACT]:
            self.CLRSCO()
        M[NEWPLA] = 0
        M[PLIVES + 1] = 0
        M[CILEFT + 1] = 0
        M[BONLVL] = 0
        M[BONLVL + 1] = 0
        M[WAVENO] = 1
        x = M[NUMPLA]
        y = M[OPTIO2] & SCITYM
        while True:
            M[PLIVES + x] = r('STCITY', y)
            M[CILEFT + x] = r('STCIMA', y)
            x = (x - 1) & MASK
            if x & 0x80:
                break
        M[SETUPC] = CNEWAV
        self._last_y = y

    def NEWWV1(self):
        M = self.M
        M[PLAYUP] = M[NEWPLA]
        self.INISOU()
        self.SNDON(SNEWAV)
        if M[ATRACT] == 0:
            M[WAVENO] = 1
            a = 18
            y = getattr(self, '_last_y', 0)   # Y left over from NEWGAM
        else:
            y = M[WAVENO]
            if y >= 19:
                y = 19
            a = r('ICBWAV', y - 1)
        M[ICBTOL] = a
        M[CRMTOL] = r('CRMWAV', y - 1)
        M[FLSHCO] = GAMEFL
        self.MAKMAP()
        self.SETICS()
        M[MIRVIX] = 0xFF
        for v in (ALIVE, EXPLOP, EXPLCT, OFFEXP, DEFEXP, CRMONS, HORFIR, ICBTYP, ICBONS,
                  TARGET, FIRESW, EXPFRA, MBTARG, CITARG, ICBFRH, CIDOWN):
            M[v] = 0
        for i in range(EXTIME - ABCPHL):
            M[ABCPHL + i] = 0
        self.cy(0xAA * 12)
        M[MBLEFT] = 0xE0
        if M[ATRACT]:
            self.ARROW()
        self.WARMSG()
        for y in (2, 1, 0):
            M[NMMISB + y] = MAXMIS
            self.MISUPD(y)
        self.ACTCUR()
        M[NXTSTA] = S_PLAY
        M[STATE] = S_PAUS
        M[PAUST] = 2 * PSECNS

    def SETICS(self):
        M = self.M
        M[ICBPTL] = 0
        M[ICBPTM] = 0
        a = (M[WAVENO] + 1) >> 1
        if a >= MAXMUL:
            a = MAXMUL
        M[SMULTI] = a
        x = a
        while True:
            l, c = adc_d(M[ICBPTL], 0x25, 0)
            M[ICBPTL] = l
            M[ICBPTM], _ = adc_d(M[ICBPTM], 0, c)
            x = (x - 1) & MASK
            if x == 0:
                break
        y = M[WAVENO]
        if y >= 15:
            y = 15
        M[ICSPDL] = r('WICSPL', y - 1)
        M[ICSPDH] = r('WICSPH', y - 1)
        if y >= 7 + SPUTWV - 1:
            y = 7 + SPUTWV - 1
        M[SPUTDS] = r('WSPFIR', y - SPUTWV)
        M[SPUTAC] = r('WSPLAU', y - SPUTWV)
        M[SPUTIM] = M[SPUTAC]

    def ENDWV1(self):
        M = self.M
        self.CLEANU()
        self.DEACUR()
        self.CLRTRI()
        M[MISIND] = 0
        x = CENDW5
        if M[ATRACT]:
            if M[NMMISB] | M[NMMISB + 1] | M[NMMISB + 2]:
                self.DTABMS(MABMPTS)
                x = CENDW2
            else:
                if M[CILEFT + M[PLAYUP]]:
                    self.DTABMS(MABMPTS)
                    x = CENDW3
        M[SETUPC] = x

    def ENDWV2(self):
        M = self.M
        M[EXPFRA] = (M[EXPFRA] - 1) & MASK
        if not (M[EXPFRA] & 0x80):
            return
        for y in (2, 1, 0):
            if M[NMMISB + y]:
                M[NMMISB + y] -= 1
                self.ERAABM(y)
                self.ABMADD()
                self.DSPNUM(HBONPT, VABMBO, REDPAT)
                M[OLDPOS + 1] = (VABMBO + 2) ^ 0xFF
                a = ((M[MISIND] << 2) + 0x7A) & MASK
                if M[COCKTA] & 0x40:
                    a ^= 0xFF
                M[OLDPOS] = a
                self.ONEMIS(BLUE)
                M[MISIND] = (M[MISIND] + 1) & MASK
                M[EXPFRA] = 5
                self.SNDON(SUNABM)
                return
        M[SETUPC] = CENDW3
        x = PSECNS
        y = M[PLAYUP]
        if M[CILEFT + y]:
            x = 0
        M[PAUST] = x
        self.UPSCOR(y)
        M[NXTSTA] = S_SETU
        M[STATE] = S_PAUS

    def ENDWV3(self):
        M = self.M
        M[SETUPC] = CENDW5
        a = M[CILEFT + M[PLAYUP]] & M[ATRACT]
        if a:
            x = 0
            while True:
                c = a & 0x80
                a = (a << 1) & MASK
                if c:
                    x += 1
                if a == 0:
                    break
            M[MISIND] = x
            M[ICBTOL] = 0
            M[SETUPC] = CENDW4
            self.CLRTRI()

    def ENDWV4(self):
        M = self.M
        M[EXPFRA] = (M[EXPFRA] - 1) & MASK
        if not (M[EXPFRA] & 0x80):
            return
        M[J] = M[CILEFT + M[PLAYUP]]
        x = M[MISIND]
        y = NCITY
        while True:
            y -= 1
            if M[J] & r('CIBITS', y):
                x = (x - 1) & MASK
            if x == 0:
                break
        self.ERACIT(y)
        self.ICMUL2(3)
        self.DSPNUM(HBONPT, VCITBO, REDPAT)
        a = M[ICBTOL]
        M[ICBTOL] = (M[ICBTOL] + 1) & MASK
        a = ((a << 4) + M[ICBTOL] + 0x80) & MASK
        self.DACITY(a, VCITBO, BLUE + (PLACOL >> 4))
        self.SNDON(SUNABM)
        M[EXPFRA] = 10
        M[MISIND] = (M[MISIND] - 1) & MASK
        if M[MISIND] == 0:
            M[SETUPC] = CENDW5
            M[STATE] = S_PAUS
            M[PAUST] = PSECNS
            M[NXTSTA] = S_SETU
            self.UPSCOR(M[PLAYUP])

    def ENDWV5(self):
        M = self.M
        M[SETUPC] = CNEWAV
        M[NXTSTA] = S_SETU
        M[PAUST] = 0
        M[STATE] = S_PAUS
        self.REGEN()
        if ((M[PLIVES] | M[PLIVES + 1]) & M[ATRACT]) == 0:
            M[SETUPC] = C5HI
            return
        if M[NUMPLA]:
            y = M[PLAYUP]
            if M[PLIVES + y] == 0:
                self.DTABEL(MABMPTS)
                self.DTABEL(MYOUR)
                self.DTABMS(MGAMOV)
                self.DPLANO()
                M[PAUST] = PSECNS
        M[NEWPLA] = M[PLAYUP]
        while True:
            if M[NUMPLA]:
                if M[NUMPLA] == M[NEWPLA]:
                    M[NEWPLA] = (M[NEWPLA] - 1) & MASK
                    M[WAVENO] = (M[WAVENO] + 1) & MASK
                else:
                    M[NEWPLA] = (M[NEWPLA] + 1) & MASK
            else:
                M[WAVENO] = (M[WAVENO] + 1) & MASK
            if M[PLIVES + M[NEWPLA]]:
                break

    def ENDGM1(self):
        M = self.M
        x = CDLADR
        if M[ATRACT]:
            for c in (0, 1, 2, 3, 5, 6, 7):
                M[COL000 + c] = CRED
            M[SCOCOL] = FLASH
            self.DSPSCO()
            self.SNDON(SENDGA)
            x = CENDG2
        M[SETUPC] = x
        M[OLDEND] = 0
        M[NUMPLA] = 0
        M[ATRACT] = 0
        M[NEWEND] = ENDUPD

    def ENDGM2(self):
        M = self.M
        a = M[NEWEND]
        M[RADIUS] = a
        if a:
            if a >= ENDMAX:
                a = ENDMAX - ENDUPD
            elif a < M[OLDEND]:
                a = (a - ENDUPD) & MASK
            else:
                a = (a + ENDUPD) & MASK
                if a == 0x62:
                    self.DTABMS(MTHEEND)
                M[RADIUS] = (M[RADIUS] - 1) & MASK
            M[NEWEND] = a
            M[RANGE] = a
            M[OLDEND] = M[RADIUS]
            M[H2] = HENDEX
            M[V2] = VENDEX
            self.DSPEXP(0)
        else:
            M[SETUPC] = CDLADR
            self.INISOU()

    def REGEN(self):
        M = self.M
        if M[ATRACT] == 0:
            return
        self.CHEKBO()
        y = M[PLAYUP]
        x = M[PLIVES + y]
        if x >= NCITY:
            x = NCITY
        a = M[CILEFT + y]
        M[J] = a
        while True:
            c = a & 0x80
            a = (a << 1) & MASK
            if c:
                x = (x - 1) & MASK
            if a == 0:
                break
        if x:
            M[XLOOP] = x
            while True:
                a = M[CILEFT + M[PLAYUP]] ^ 0xFC
                y = self.RANBIT(a, 0)
                p = M[PLAYUP]
                M[CILEFT + p] |= r('CIBITS', y)
                M[XLOOP] = (M[XLOOP] - 1) & MASK
                if M[XLOOP] == 0:
                    break
            self.SNDON(SBONUS)
            self.DTABMS(MBONUS)
            M[PAUST] = 3 * PSECNS

    def CLEANU(self):
        M = self.M
        if M[ICBONS] | M[CRMONS]:
            M[XLOOP] = NICBMS - 1
            while True:
                x = M[XLOOP]
                if M[ICCPVH + x]:
                    M[MISIND] = x + NABMS
                    if (M[ICBTYP] & r('CIBITS', x)) == 0:
                        self.ERAMIS()
                    else:
                        self.CMERAS()
                        M[CRMONS] = 0
                        self.CMSNOF()
                M[XLOOP] = (M[XLOOP] - 1) & MASK
                if M[XLOOP] & 0x80:
                    break
        self.INISOU()
        self.DTABEL(MB1EMP)

    def DSPEXP(self, x):
        M = self.M
        M[SAVEXX] = x
        if M[RANGE] != M[RADIUS]:
            if M[RANGE] < M[RADIUS]:
                M[PATERN] = BCKGND
                while True:
                    self.CIRCLE()
                    a = M[RADIUS]
                    M[RADIUS] = (M[RADIUS] - 1) & MASK
                    if a == M[RANGE]:
                        break
            else:
                M[PATERN] = FLASH
                while True:
                    self.CIRCLE()
                    a = M[RADIUS]
                    c = a >= M[RANGE]
                    M[RADIUS] = (M[RADIUS] + 1) & MASK
                    if c:
                        break

    def CIRCLE(self):
        M = self.M
        rad = M[RADIUS]
        h2, v2, pat = M[H2], M[V2], M[PATERN]
        hd, vd = rad, 0
        pw, pr = self.pw, self.pr
        cyc = 0
        while True:
            for (a, b) in ((hd, vd), (vd, hd)):
                # QUAD
                hx = (h2 + a) & MASK
                vy = ((v2 + b) & MASK) ^ 0xFF
                p = hx | (vy << 8); pw(p, (pr(p) & 0x20) | pat)
                hx2 = (h2 - a) & MASK
                p = hx2 | (vy << 8); pw(p, (pr(p) & 0x20) | pat)
                vy = ((v2 - b) & MASK) ^ 0xFF
                p = hx2 | (vy << 8); pw(p, (pr(p) & 0x20) | pat)
                p = hx | (vy << 8); pw(p, (pr(p) & 0x20) | pat)
                cyc += 139
            # after swap HDISP=vd, VDISP=hd ; INC HDISP ; VDISP=HDISP
            vd = (vd + 1) & MASK
            a = vd >> 1
            a = (a + vd) & MASK
            a >>= 2
            a = (rad - a) & MASK
            hd = a
            cyc += 55
            if a < vd:
                break
        M[HDISP], M[VDISP] = hd, vd
        M[HADR], M[VADR] = hx, vy
        M[J] = hx
        self.cy(cyc)

    def WARMSG(self):
        M = self.M
        if M[ATRACT]:
            self.DPLANO()
            self.DTABMS(MICBPTS)
            M[PATRN1] = REDPAT
            self.NUMOUT(M[SMULTI], XPMULT, YPMULT)
            self.DTABMS(MCOPYR)
        else:
            self.ATRMSG()
        if M[WAVENO] < 4:
            self.DTABML(MDEFEN)
        self.DSPHI()

    def DPLANO(self):
        M = self.M
        self.DTABMS(MPLAYR)
        M[PATRN1] = REDPAT
        self.NUMOUT((M[PLAYUP] + 1) & MASK, XPLANO, YPLANO)

    def REFRESH(self):
        M = self.M
        if M[ATRACT]:
            return
        a = M[STATE]
        if a == S_PLAY:
            z = True
        elif a == S_PAUS:
            if M[SETUPC] != CPRGM1:
                z = M[NXTSTA] == S_PLAY
            else:
                z = True
        else:
            z = False
        if z:
            if (M[FRAME] & 1) == 0:
                self.SCROLL()

    def SCROLL(self):
        M = self.M
        self.PRSCRO()
        for col in range(0, 0x40, 2):
            x = col
            for _ in range(4):
                if (x & 0x3F) == 0x3E:
                    c = 0x80
                    M[0x401 + x] = c | (M[0x401 + x] >> 1)
                    M[0x501 + x] = c | (M[0x501 + x] >> 1)
                else:
                    c = (M[0x403 + x] & 1) << 7
                    M[0x401 + x] = c | (M[0x401 + x] >> 1)
                    c = (M[0x503 + x] & 1) << 7
                    M[0x501 + x] = c | (M[0x501 + x] >> 1)
                x += 0x40
        self.cy(128 * 40)

    def CLRTRI(self):
        M = self.M
        M[TRIPLE] = M[TRIPLE + 1] = M[TRIPLE + 2] = 0

    def ICMULT(self, x):
        self.CLRTRI()
        self.ICMUL2(x)

    def ICMUL2(self, x):
        M = self.M
        while True:
            M[TRIPLE], c = adc_d(M[ICBPTL], M[TRIPLE], 0)
            M[TRIPLE + 1], c = adc_d(M[TRIPLE + 1], M[ICBPTM], c)
            M[TRIPLE + 2], c = adc_d(M[TRIPLE + 2], 0, c)
            x = (x - 1) & MASK
            if x & 0x80:
                break

    def ABMADD(self):
        M = self.M
        x = M[SMULTI]
        while True:
            M[TRIPLE], c = adc_d(5, M[TRIPLE], 0)
            M[TRIPLE + 1], c = adc_d(0, M[TRIPLE + 1], c)
            M[TRIPLE + 2], c = adc_d(M[TRIPLE + 2], 0, c)
            x = (x - 1) & MASK
            if x == 0:
                break

    def CLRSCO(self):
        M = self.M
        for x in range(6):
            M[LSCORL + x] = 0

    def DSPSCO(self):
        M = self.M
        if M[ATRACT] == 0:
            a = M[LSCORL + 1] | M[LSCORM + 1] | M[LSCORH + 1]
        else:
            a = M[NUMPLA]
        if a:
            self.DSPNUP(1)
        self.DSPNUP(0)

    def DSPNUP(self, y):
        M = self.M
        self.CLRTRI()
        self.UPSCOR(y)
        x = (0x1D, 0xB0)[y]
        M[RQSCOR] = 0
        self.DSPNUM(x, STOPLI, M[SCOCOL])

    def UPSCOR(self, y):
        M = self.M
        if M[ATRACT] == 0:
            self.CLRTRI()
        a, c = adc_d(M[TRIPLE], M[LSCORL + y], 0)
        M[LSCORL + y] = a; M[TRIPLE] = a
        a, c = adc_d(M[LSCORM + y], M[TRIPLE + 1], c)
        M[LSCORM + y] = a; M[TRIPLE + 1] = a
        a, c = adc_d(M[LSCORH + y], M[TRIPLE + 2], c)
        M[LSCORH + y] = a; M[TRIPLE + 2] = a
        M[RQSCOR] = 0xFF

    def CHEKBO(self):
        M = self.M
        a = M[OPTIO2] & BONMSK
        if a == BONMSK:
            return
        y = a >> 3
        M[ICBTOL] = 0
        x = M[PLAYUP]
        M[J] = M[LSCORM + x]
        M[KK] = M[LSCORH + x]
        while True:
            M[J], c = sbc_d(M[J], r('BONINL', y), 1)[:2]
            M[KK], c, n = sbc_d(M[KK], r('BONINL', y + 1), c)
            if not n:
                M[ICBTOL] = (M[ICBTOL] + 1) & MASK
            self.cy(30)
            if n:
                break
        a = (M[ICBTOL] - M[BONLVL + x] + M[PLIVES + x]) & MASK
        M[PLIVES + x] = a
        M[BONLVL + x] = M[ICBTOL]

    # ---- plane / satellite
    def ACTPLA(self):
        M = self.M
        if M[ICBTOL] == 0 or M[PLCPV]:
            return
        y = M[WAVENO]
        if y < SPUTWV:
            return
        if M[SPUTIM] < M[SPUTAC]:
            return
        x = 0
        M[PLATIM] = 0
        M[HORFIR] = 0
        a = self.random()
        if a & 0x80:
            x = 0xFF
        M[PLAVEL] = x
        M[PLCPH] = x
        M[SOBJID] = a & 1
        a = self.random()
        c = (a >> 2) & 1
        a = (a >> 3) + VPLMIN + c
        if y < SPUTWV + 4:
            a += 0x20
        if y < SPUTWV + 2:
            a += 0x10
        M[PLCPV] = a & MASK
        self.STSNON()
        M[POTENT] = (M[POTENT] - 1) & MASK

    def PROPLA(self):
        M = self.M
        M[SPUTIM] = (M[SPUTIM] + 1) & MASK
        if M[SPUTIM] == 0:
            M[SPUTIM] = 0xFF
        if M[PLCPV]:
            M[VADR] = M[PLCPV]
            M[PLATIM] = (M[PLATIM] - 1) & MASK
            if M[PLATIM] & 0x80:
                M[HORFIR] = (M[HORFIR] + 1) & MASK
                y = M[SOBJID]
                M[PLATIM] = r('PLARAT', y)
                z, a = self.OUTLST(M[PLCPH], y)
                if z:
                    M[PLCPV] = 0
                    M[HORFIR] = 0
                    M[SPUTIM] = 0
                    self.STSNOF()
                else:
                    M[PLCPH] = a
        self.cy(40)

    def OUTLST(self, a, y):
        M = self.M
        M[MSAVEX] = y
        M[HADR] = a
        if M[PLAVEL] & 0x80:
            M[HADR] = (M[HADR] - 1) & MASK
        else:
            M[HADR] = (M[HADR] + 1) & MASK
        hadr = M[HADR]
        vadr = M[VADR]
        pv = M[PLAVEL]
        k = r('LISTRT', y)
        hoff, voff = L['HOFF'], L['VOFF']
        cyc = 0
        while True:
            x = k
            j = r('NUMDOT', x)
            pat = r('DOTCOL', x)
            yy = r('OFFSTA', x)
            hmin, hmax = r('HORMIN', x), r('HORMAX', x)
            while True:
                oy = ((R[voff + yy] + vadr) & MASK) ^ 0xFF
                a = R[hoff + yy] ^ pv
                ok = True
                if a & 0x80:
                    a = (a + hadr) & MASK
                    if a >= hadr:
                        ok = False
                else:
                    a = (a + hadr) & MASK
                    if a < hadr:
                        ok = False
                if ok and a >= hmin and a < hmax:
                    self.pw(a | (oy << 8), pat)
                cyc += 48
                yy += 1
                j = (j - 1) & MASK
                if j & 0x80:
                    break
            yk = k
            k = (k - 1) & MASK
            if r('ENDFLG', yk) & 0x80:
                break
        M[KK] = k
        M[J] = j
        M[PATERN] = pat
        self.cy(cyc)
        y = M[MSAVEX]
        a = M[HADR]
        z = (a == r('HBAMIN', y)) or (a == r('HBAMAX', y))
        return z, a

    def POPS(self):
        M = self.M
        M[RANGE] = 0
        for x in range(NEXPLO - 1, -1, -1):
            if M[EXCPV + x]:
                M[V2] = M[EXCPV + x]
                M[H2] = M[EXCPH + x]
                M[RADIUS] = M[EXTIME + x]
                self.DSPEXP(x)
                M[EXCPV + x] = 0
        M[FLSHCO] = 0xFC
        for x in range(NEXPLO - 1, -1, -1):
            a = (self.random() & 7) | 3
            M[EXTIME + x] = a
            M[RANGE] = a
            a = self.random()
            M[EXCPH + x] = a
            M[H2] = a
            while True:
                a = self.random()
                self.cy(14)
                if a < 0xD0 and a >= 0x38:
                    break
            M[EXCPV + x] = a
            M[V2] = a
            M[RADIUS] = 0
            self.DSPEXP(x)

    # ---- cruise missiles
    def CMNEWP(self):
        M = self.M
        self.ANDANG()
        d = M[DANGER]
        if d == 0:
            return self.UPDPOS()
        if d == ALLBAD:
            return self.UPDPOS()
        self.ANGLE()
        a = M[DANGER]
        if M[WAVENO] < STUPID:
            a |= 1
        M[DANGER] = a
        z, y = self.FINDBL()
        if z:
            return self.CMDEVI(y)
        z, y = self.FINSIN()
        if z:
            return self.CMDEVI(y)
        return self.UPDPOS()

    def ANDANG(self):
        M = self.M
        M[DANGER] = 0
        x = M[MISIND]
        for y in range(7, -1, -1):
            vy = ((M[ABCPVH + x] + r('VDELT', y)) & MASK) ^ 0xFF
            hx = (M[ABCPHH + x] + r('VDELT', y + 2)) & MASK
            if (self.pr(hx | (vy << 8)) & 0xC0) == FLASH:
                M[DANGER] |= r('SMAHOL', y)
        M[VADR], M[HADR] = vy, hx
        self.cy(8 * 40)

    def ANGLE(self):
        M = self.M
        self.ABMVEL(M[MISIND])
        y = M[HADR]
        a = M[VADR]
        if a == 0:
            a = 4
        else:
            self.DIVIDE(a, y)
            y = 4
            while True:
                qh = M[QUOTH]
                sh = r('SLOPEH', y)
                if qh == sh:
                    c = M[QUOTL] >= r('SLOPEL', y)
                else:
                    c = qh >= sh
                y = (y - 1) & MASK
                if c:
                    break
            a = (y + 1) & MASK
        M[J] = a
        x = M[MISIND]
        if (M[ABVEHH + x] ^ M[ABVEVH + x]) & 0x80:
            M[J] = (4 - M[J]) & MASK
        q = ((M[ABVEHH + x] >> 7) << 1) | (M[ABVEVH + x] >> 7)
        M[CMANGL] = (r('ANGADD', q) + M[J]) & MASK
        self.cy(120)

    def FINDBL(self):
        M = self.M
        y = M[CMANGL]
        x = M[CMANGL]
        M[J] = 8
        d = M[DANGER]
        while True:
            if (d & r('BIGHOL', y)) == 0:
                return True, y
            if (d & r('BIGHOL', x)) == 0:
                return True, x
            y = (y - 1) & MASK
            if y & 0x80:
                y = 15
            x += 1
            if x >= 16:
                x = 0
            M[J] = (M[J] - 1) & MASK
            self.cy(40)
            if M[J] & 0x80:
                return False, y

    def FINSIN(self):
        M = self.M
        a = M[CMANGL] >> 1
        y = x = a
        M[J] = 4
        d = M[DANGER]
        while True:
            if (d & r('SMAHOL', y)) == 0:
                return True, (y << 1) & MASK
            if (d & r('SMAHOL', x)) == 0:
                return True, (x << 1) & MASK
            y = (y - 1) & MASK
            if y & 0x80:
                y = 7
            x += 1
            if x >= 8:
                x = 0
            M[J] = (M[J] - 1) & MASK
            self.cy(40)
            if M[J] & 0x80:
                return False, y

    def CMDEVI(self, y):
        M = self.M
        x = M[MISIND]
        a = M[ABCPHH + x]
        if IHMIN <= a < IHMAX:
            a = M[ABCPVH + x]
            if IVMIN <= a < IVMAX:
                self.UPDEVI(y)
                self.ABMVEL(M[MISIND])
                return False
        return self.UPDPOS()

    def UPDEVI(self, y):
        M = self.M
        x = M[MISIND]
        t = r('DEVIHL', y) + M[ABCPHL + x]
        M[ABCPHL + x] = t & MASK
        M[ABCPHH + x] = (r('DEVIHH', y) + M[ABCPHH + x] + (t >> 8)) & MASK
        t = r('DEVIVL', y) + M[ABCPVL + x]
        M[ABCPVL + x] = t & MASK
        M[ABCPVH + x] = (r('DEVIVH', y) + M[ABCPVH + x] + (t >> 8)) & MASK
