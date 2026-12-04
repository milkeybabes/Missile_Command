"""
Missile Command (Atari 1980) - ROM data tables.

Every table here is transcribed from the original source listings
(A35820.1A W3DSUP, A35820.1D W3MAIN, A35820.1C W3SOUN).  The tables are laid
out in one flat 64K image *in the same order as the source*, because the
original code deliberately (and sometimes accidentally) indexes past the end
of one table into the next: e.g. DEVIVL runs into DEVIHL, VDELT into HDELT,
"DEFEND       " (.ASCII, no terminator) runs into "CITIES", WSPFIR-2 reads the
tail of CRMWAV on wave 1, FINSIN can read one byte past SMAHOL, etc.

R  : bytearray(0x10000) - the image
L  : dict label -> address
"""

R = bytearray(0x10000)
L = {}
_pc = [0x5000]


def org(a):
    _pc[0] = a


def lab(name):
    L[name] = _pc[0]


def db(*vals):
    for v in vals:
        R[_pc[0]] = v & 0xFF
        _pc[0] += 1


def dw(*vals):
    for v in vals:
        db(v & 0xFF, (v >> 8) & 0xFF)


def ascii_(s):
    db(*[ord(c) for c in s])


def ascin(s):
    """.ASCIN - ascii with D7 set on the last character"""
    b = [ord(c) for c in s]
    b[-1] |= 0x80
    db(*b)


def bump(*v):
    """BUMP macro: stores the 8 bytes in reverse order"""
    db(*reversed(v))


def neg(v):
    return v & 0xFF


# ---------------------------------------------------------------- constants
ENGLISH = 28
CITY = dict(CITY1H=0x5F, CITY1V=0x10, CITY2H=0xB4, CITY2V=0x15, CITY3H=0x94,
            CITY3V=0x12, CITY4H=0x2C, CITY4V=0x12, CITY5H=0x47, CITY5V=0x11,
            CITY6H=0xD0, CITY6V=0x11)
MISB1H, MISB1V = 0x14, 0x16
MISB2H, MISB2V = 0x7B, 0x16
MISB3H, MISB3V = 0xF0, 0x16
VCMODE = 0x40
VBONIN = 0x60

# colour codes for COLxxx registers
CWHITE, CYELLO, CPURPL, CRED, CBLUGR, CGREEN, CBLUE, CBLACK = 0, 2, 4, 6, 8, 0xA, 0xC, 0xE
# pixel patterns
YELLOW, REDMIS, FLASH, BLUE, BCKGND = 0x20, 0x40, 0x80, 0xE0, 0
PLACOL = 0x40

# message numbers (W3COMN)
(MPLAYR, MHISCR, _MGAMOV2, MPRESS, MINSER, MBONUS, MICBPTS, MABMPTS, MTHEEND, MYOUR,
 M2GP1C, M1GP1C, M1GP2C, MCREDI, MGAMOV, MB1EMP, MB2EMP, MB3EMP, MPLEAS, MTOCHG,
 MPRDLT, MDEFEN, MB1LOW, MB2LOW, MB3LOW, MEVERY, MPOINTS, MBONIN) = range(28)
# NOTE: W3COMN assigns MGAMOV twice (=2 then =14.); the later assignment wins.
MGROUND = ENGLISH + 0
MZERO = ENGLISH + 1
MCOPYR = ENGLISH + 2
MRAMOK = ENGLISH + 3
MROMOK = ENGLISH + 4
MBDRAM = ENGLISH + 5
MBDROM = ENGLISH + 6
MBADMA = ENGLISH + 7
MMAPOK = ENGLISH + 8
MFREEP = ENGLISH + 9
MCITIES = ENGLISH + 10
MBDPOK = ENGLISH + 11

# =================================================================== W3DSUP
org(0x5000)
lab('SARONO'); db(33, 34)
lab('AROHOR'); db(0x4D, 0xA8)
lab('CSTCOL'); db(1, 0, 1, 0)
lab('CSTNUM'); db(0x1E, 0x1D, 0x20, 0x1F)
lab('CSTHOF'); db(neg(-4), neg(-4), 4, 4)
lab('MISTBV'); db(2, neg(-1), neg(-1), neg(-4), neg(-4), neg(-4), neg(-7), neg(-7), neg(-7), neg(-7))
lab('MISTBH'); db(0, neg(-3), 3, neg(-6), 0, 6, neg(-3), 3, neg(-9), 9)
lab('MBAEMP'); db(MB1EMP, MB2EMP, MB3EMP)
lab('MBALOW'); db(MB1LOW, MB2LOW, MB3LOW)
lab('CMBAEMP'); db(MB3EMP, MB2EMP, MB1EMP)
lab('CMBALOW'); db(MB3LOW, MB2LOW, MB1LOW)

lab('MAPTAB')
db(0x0C, 0x0D, 0x1D, 0x1E, 0x75, 0x76, 0x81, 0x82, 0xE9, 0xEA, 0xFA, 0xFB, 0xFF)
db(0x0B, 0x0E, 0x1C, 0x1F, 0x75, 0x77, 0x80, 0x83, 0xE7, 0xEA, 0xF9, 0xFC, 0xFF)
db(0x0A, 0x20, 0x74, 0x84, 0xE6, 0xFD, 0xFF)
db(0x09, 0x21, 0x73, 0x84, 0xE6, 0xFE, 0xFF)
db(0x08, 0x22, 0x73, 0x85, 0xE5, 0xFE, 0xFF)
db(0x06, 0x23, 0x72, 0x85, 0xE4, 0xFE, 0xFF)
db(0x05, 0x23, 0x71, 0x86, 0xAC, 0xBB, 0xE3, 0xFE, 0xFF)
db(0x04, 0x24, 0x38, 0x39, 0x70, 0x87, 0xAB, 0xBC, 0xE2, 0xFE, 0xFF)
db(0x03, 0x25, 0x37, 0x3A, 0x6F, 0x87, 0xAA, 0xBD, 0xE1, 0xFF, 0xFF)
db(0x01, 0x26, 0x32, 0x3B, 0x6B, 0x98, 0xA8, 0xBD, 0xDF, 0xFF, 0xFF)
db(0x00, 0x3C, 0x49, 0x58, 0x67, 0xC0, 0xDE, 0xFE, 0xFF)
db(0x00, 0x5A, 0x65, 0xFF, 0xFF)
db(0x00, 0x5C, 0x64, 0xFF, 0xFF)
lab('EOMAP'); db(0x00, 0xFF, 0xFF)


def _dblcol(a, b, c, d, e, f, g, h):
    db(a * 16 + b, c * 16 + d, e * 16 + f, g * 16 + h)


# WAVCOL holds offsets from WAVCOL to the LAST byte of each 4 byte colour set
_wavcol_order = ['WV1COL', 'WV5COL', 'WV6COL', 'WVDCOL', 'WV7COL', 'WV9COL',
                 'WVACOL', 'WVBCOL', 'WVCCOL', 'WV8COL']
lab('WAVCOL')
_wavcol_at = _pc[0]
db(*([0] * 10))
lab('WAVEND')
_cols = [
    ('WVBCOL', (CYELLO, CGREEN, CBLACK, CWHITE, CBLACK, CYELLO, CRED, CRED)),
    ('WVCCOL', (CWHITE, CRED, CPURPL, CYELLO, CPURPL, CWHITE, CGREEN, CGREEN)),
    ('WVDCOL', (CBLACK, CRED, CYELLO, CYELLO, 0, CGREEN, CBLUE, CBLUE)),
    ('WV1COL', (CBLACK, CYELLO, CRED, CBLUGR, CRED, CBLACK, CBLUE, CBLUE)),
    ('WV5COL', (CBLACK, CYELLO, CGREEN, CBLUGR, CGREEN, CBLACK, CBLUE, CBLUE)),
    ('WV6COL', (CBLACK, CBLUE, CRED, CYELLO, CRED, CPURPL, CGREEN, CGREEN)),
    ('WV7COL', (CBLUE, CYELLO, CRED, CPURPL, CRED, CBLUE, CBLACK, CBLACK)),
    ('WV8COL', (CRED, CYELLO, CBLACK, CGREEN, CBLACK, CRED, CBLUE, CBLUE)),
    ('WV9COL', (CBLUGR, CYELLO, CRED, CBLACK, CRED, CBLUGR, CBLUE, CBLUE)),
    ('WVACOL', (CPURPL, CGREEN, CBLACK, CBLACK, CPURPL, CBLUGR, CYELLO, CYELLO)),
]
for _n, _c in _cols:
    lab(_n)
    _dblcol(*_c)
for _i, _n in enumerate(_wavcol_order):
    R[_wavcol_at + _i] = (L[_n] - L['WAVCOL'] + 3) & 0xFF

lab('SPECHA'); db(0x20, 0x40, 0x3A, 0x3F, 0x23, 0x24, 0x25)
lab('TABCHA'); db(0, 8, 9, 0x0A, 0x0B, 0x0C, 0x0D)

lab('MESPAC'); db(0x20, 8, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20, 0x20)

lab('MAGNIF')
db(*([0x11] * 8), 0x3A, 0x21, *([0x11] * 18), 0x44, 0x44, *([0x11] * 10))
lab('VERCOR')
db(0x90, 0xC0, 3, 3, 3, 0x40, 0x70, 0xA0, 0xA0, 0x80, VCMODE, VCMODE, VCMODE, 3,
   0xA0, 3, 3, 3, 0x70, 0x60, 0x50, 0x38, 3, 3, 3, VBONIN, VBONIN, VBONIN, 0xA0,
   0x70, 3, 0x70, 0x90, 0x70, 0x90, 0x80, 0x80, VCMODE, 0x30, 0x80)
assert L['VERCOR'] - L['MAGNIF'] == 40

# language tables (HORIZ, WORD LOC) - filled once strings are placed
_TABLES = {
    'FMTBL': [(0x60, 'FPLAYR'), (0x48, 'FHISCR'), (6, 'FGAMOV'), (0x90, 'FPRESS'),
              (0x78, 'FINSER'), (0x5C, 'FBONUS'), (0x68, 'FICBPT'), (0x50, 'FABMPT'),
              (0x60, 'FTHEEN'), (0x10, 'FYOUR'), (0x78, 'F2GP1C'), (0x78, 'F1GP1C'),
              (0x78, 'F1GP2C'), (0xB0, 'FCREDI'), (0x54, 'FGAMOV'), (4, 'FEMPTY'),
              (0x70, 'FEMPTY'), (0xE4, 'FEMPTY'), (0x24, 'FPLEAS'), (4, 'FTOCHG'),
              (4, 'FPRDLT'), (0x34, 'FDEFEN'), (MISB1H - 8, 'FLOW'), (MISB2H - 7, 'FLOW'),
              (MISB3H - 8, 'FLOW'), (0x78, 'FEVERY'), (0xC8, 'FPOINT'), (0x18, 'FBONUS')],
    'GMTBL': [(0x54, 'GPLAYR'), (0x44, 'GHISCR'), (6, 'GGAMOV'), (0x90, 'GPRESS'),
              (0x78, 'GINSER'), (0x5C, 'GBONUS'), (0x68, 'GICBPT'), (0x58, 'GABMPT'),
              (0x54, 'GTHEEN'), (0x3C, 'GYOUR'), (0x78, 'G2GP1C'), (0x78, 'G1GP1C'),
              (0x78, 'G1GP2C'), (0xB0, 'GCREDI'), (0x58, 'GGAMOV'), (4, 'GEMPTY'),
              (0x70, 'GEMPTY'), (0xE4, 'GEMPTY'), (0x14, 'GPLEAS'), (4, 'GTOCHG'),
              (4, 'GPRDLT'), (0x30, 'GDEFEN'), (4, 'GLOW'), (0x6C, 'GLOW'),
              (0xDC, 'GLOW'), (0x70, 'GEVERY'), (0xC8, 'GPOINT'), (0x18, 'GBONUS')],
    'SMTBL': [(0x5C, 'SPLAYR'), (0x64, 'SHISCR'), (6, 'SGAMOV'), (0x90, 'SPRESS'),
              (0x78, 'SINSER'), (0x5C, 'SBONUS'), (0x68, 'SICBPT'), (0x30, 'SABMPT'),
              (0x60, 'STHEEN'), (0x24, 'SYOUR'), (0x78, 'S2GP1C'), (0x78, 'S1GP1C'),
              (0x78, 'S1GP2C'), (0xB0, 'SCREDI'), (0x48, 'SGAMOV'), (MISB1H - 8, 'SEMPTY'),
              (MISB2H - 7, 'SEMPTY'), (MISB3H - 8, 'SEMPTY'), (0x38, 'SPLEAS'), (4, 'STOCHG'),
              (4, 'SPRDLT'), (0x30, 'SDEFEN'), (4, 'SLOW'), (0x70, 'SLOW'),
              (0xE4, 'SLOW'), (0x70, 'SEVERY'), (0xC8, 'SPOINT'), (8, 'SBONUS')],
    'EMTBL': [(0x60, 'EPLAYR'), (0x54, 'EHISCR'), (6, 'EGAMOV'), (0x90, 'EPRESS'),
              (0x78, 'EINSER'), (0x5C, 'EBONUS'), (0x68, 'EICBPT'), (0x50, 'EABMPT'),
              (0x36, 'ETHEEN'), (0x2C, 'EYOUR'), (0x78, 'E2GP1C'), (0x78, 'E1GP1C'),
              (0x78, 'E1GP2C'), (0xB0, 'ECREDI'), (0x5C, 'EGAMOV'), (MISB1H - 8, 'EEMPTY'),
              (MISB2H - 7, 'EEMPTY'), (MISB3H - 8, 'EEMPTY'), (0x38, 'EPLEAS'), (4, 'ETOCHG'),
              (4, 'EPRDLT'), (0x38, 'EDEFEN'), (MISB1H - 8, 'ELOW'), (MISB2H - 7, 'ELOW'),
              (MISB3H - 8, 'ELOW'), (0x68, 'EEVERY'), (0xC8, 'EPOINT'), (0x10, 'EBONUS'),
              (0x20, 'EMISIL'), (0x20, 'ECOMAN'), (0x50, 'ECOPYR'), (0x5C, 'ERAMOK'),
              (0x5C, 'EROMOK'), (0x5C, 'EBDRAM'), (0x5C, 'EBDROM'), (0x5C, 'EBADMA'),
              (0x5C, 'EMAPOK'), (0x78, 'EFREEP'), (0x88, 'ECITIE'), (0x10, 'EBDPOK')],
}
_tab_at = {}
for _t in ('FMTBL', 'GMTBL', 'SMTBL', 'EMTBL'):
    lab(_t)
    _tab_at[_t] = _pc[0]
    db(*([0] * (3 * len(_TABLES[_t]))))

# ---- strings, in source order ----
_S = [
    ('EPLAYR', 'n', 'PLAYER'), ('EGAMOV', 'n', 'GAME OVER'), ('EPRESS', 'n', 'PRESS START'),
    ('EINSER', 'n', 'INSERT COINS'), ('EBONUS', 'n', 'BONUS CITY'),
    ('EABMPT', 'n', 'BONUS POINTS'), ('ETHEEN', 'n', 'THE END'),
    ('E2GP1C', 'n', '1 COIN 2 PLAYS'), ('E1GP1C', 'n', '1 COIN 1 PLAY'),
    ('E1GP2C', 'n', '2 COINS 1 PLAY'), ('FCREDI', '-', ''), ('ECREDI', 'n', 'CREDITS:'),
    ('ERAMOK', 'n', 'RAM OK'), ('EROMOK', 'n', 'ROM OK'), ('EBDRAM', 'n', 'BAD RAM'),
    ('EBDROM', 'n', 'BAD ROM'), ('EBDPOK', 'n', 'BAD CHIP'), ('EYOUR', 'n', 'GREAT SCORE'),
    ('EPLEAS', 'n', 'ENTER YOUR INITIALS'), ('ETOCHG', 'n', 'SPIN BALL TO CHANGE LETTERS'),
    ('EPRDLT', 'n', 'PRESS ANY FIRE SWITCH TO SELECT'), ('EHISCR', 'n', 'HIGH SCORES'),
    ('EDEFEN', 'a', 'DEFEND       '), ('ECITIE', 'n', 'CITIES'), ('ELOW', 'n', 'LOW'),
    ('EMAPOK', 'n', 'MAP OK'), ('EBADMA', 'n', 'BAD MAP'), ('EEMPTY', 'n', 'OUT'),
    ('ECOPYR', 'n', 'ATARI @? 1980'), ('EMISIL', 'n', 'MISSILE'), ('ECOMAN', 'n', 'COMMAND'),
    ('EEVERY', 'n', 'EVERY'), ('EFREEP', 'n', 'FREE PLAY'),
    # french
    ('FPLAYR', 'n', 'JOUEUR'), ('FGAMOV', 'n', 'FIN DE PARTIE'),
    ('FPRESS', 'n', 'APPUYER SUR START'), ('FINSER', 'n', 'INTRODUIRE LES PIECES'),
    ('FBONUS', 'n', 'BONUS VILLE'), ('FABMPT', 'n', 'BONUS POINTS'),
    ('EICBPT', '-', ''), ('FICBPT', 'a', 'X '), ('EPOINT', '-', ''), ('FPOINT', 'n', 'POINTS'),
    ('STHEEN', '-', ''), ('FTHEEN', 'n', 'FIN'), ('F2GP1C', 'n', '1 PIECE 2 JOUEURS'),
    ('F1GP1C', 'n', '1 PIECE 1 JOUEUR'), ('F1GP2C', 'n', '2 PIECES 1 JOUEUR'),
    ('FYOUR', 'n', 'SPLENDIDE SCORE'), ('FPLEAS', 'n', 'SVP ENTREZ VOS INITIALES'),
    ('FTOCHG', 'n', 'ROTATIONS POUR CHANGEMENT'), ('FPRDLT', 'n', 'POUSSEZ FEU QUAND CORRECTE'),
    ('FHISCR', 'n', 'MEILLEUR SCORE'), ('FDEFEN', 'n', 'DEFENSES      VILLE'),
    ('FLOW', 'n', 'BAS'), ('FEMPTY', 'n', 'VIDE'), ('FEVERY', 'n', 'PAR'),
    # german
    ('GPLAYR', 'n', 'SPIELER'), ('GGAMOV', 'n', 'SPIELENDE'), ('GPRESS', 'n', 'STARTKN$PFE DR%CKEN'),
    ('GINSER', 'n', 'GELD EINWERFEN'), ('GBONUS', 'n', 'BONUSSTADT'), ('GABMPT', 'n', 'BONUSPUNKTE'),
    ('GICBPT', 'a', 'X '), ('GPOINT', 'n', 'PUNKTE'), ('GTHEEN', 'n', 'ENDE'),
    ('G2GP1C', 'n', '1 M%NZ 2 SPIELE'), ('G1GP1C', 'n', '1 M%NZE 1 SPIEL'),
    ('G1GP2C', 'n', '2 M%NZEN 1 SPIEL'), ('GCREDI', 'n', 'KREDITE:'),
    ('GYOUR', 'n', 'GROSSARTIGES ERGEBNIS'), ('GPLEAS', 'n', 'GEBEN SIE IHRE INITIALEN EIN'),
    ('GTOCHG', 'n', 'BALL DREHEN F%R ALLE BUCHSTABEN'), ('GPRDLT', 'n', 'FIRE DR%CKEN WENN RICHTIG'),
    ('GHISCR', 'n', 'H$CHSTERGEBNIS'), ('GDEFEN', 'n', 'ST#DTE     VERTEIDIGEN'),
    ('GLOW', 'n', 'WENIG'), ('GEMPTY', 'n', 'LEER'), ('GEVERY', 'n', 'JEDE'),
    # spanish
    ('SPLAYR', 'n', 'JUGADOR'), ('SGAMOV', 'n', 'JUEGO TERMINADO'), ('SPRESS', 'n', 'PULSAR START'),
    ('SINSER', 'n', 'INSERTE FICHAS'), ('SBONUS', 'n', 'CIUDAD EXTRA'),
    ('SABMPT', 'n', 'BONIFICACION DE PUNTOS'), ('SICBPT', 'a', 'X '), ('SPOINT', 'n', 'PUNTOS'),
    ('S2GP1C', 'n', '1 MONEDA 2 JUEGOS'), ('S1GP1C', 'n', '1 MONEDA 1 JUEGO'),
    ('S1GP2C', 'n', '2 MONEDAS 1 JUEGO'), ('SCREDI', 'n', 'CREDITOS:'), ('SYOUR', 'n', 'GRAN PUNTAJE'),
    ('SPLEAS', 'n', 'ENTRE SUS INICIALES'), ('STOCHG', 'n', 'GIRE LA BOLA PARA CAMBIAR LETRAS'),
    ('SPRDLT', 'n', 'OPRIMA FIRE POR LA LETRA'), ('SHISCR', 'n', 'RECORDS'),
    ('SDEFEN', 'n', 'DEFIENDA     CIUDADES'), ('SLOW', 'n', 'POCO'), ('SEMPTY', 'n', 'SIN'),
    ('SEVERY', 'n', 'CADA'),
]
for _n, _k, _s in _S:
    lab(_n)
    if _k == 'n':
        ascin(_s)
    elif _k == 'a':
        ascii_(_s)

for _t, _rows in _TABLES.items():
    _a = _tab_at[_t]
    for _h, _lbl in _rows:
        R[_a] = _h & 0xFF
        R[_a + 1] = L[_lbl] & 0xFF
        R[_a + 2] = L[_lbl] >> 8
        _a += 3

# ---- stamps ----
lab('BLKSTP'); bump(0, 0, 0, 0, 0, 0, 0, 0)
lab('NUMBER')
bump(0x00, 0x38, 0x44, 0xC6, 0xC6, 0xC6, 0x44, 0x38)
bump(0x00, 0x30, 0x70, 0x30, 0x30, 0x30, 0x30, 0xFC)
bump(0x00, 0x7C, 0xC6, 0x0E, 0x3C, 0x78, 0xE0, 0xFE)
bump(0x00, 0x7E, 0x0C, 0x18, 0x3C, 0x06, 0xC6, 0x7C)
bump(0x00, 0x1C, 0x3C, 0x6C, 0xCC, 0xFE, 0x0C, 0x0C)
bump(0x00, 0xFC, 0xC0, 0xFC, 0x06, 0x06, 0xC6, 0x7C)
bump(0x00, 0x3C, 0x60, 0xC0, 0xFC, 0xC6, 0xC6, 0x7C)
bump(0x00, 0xFE, 0xC6, 0x0C, 0x18, 0x30, 0x30, 0x30)
bump(0x00, 0x78, 0xC4, 0xE4, 0x78, 0x9E, 0x86, 0x7C)
bump(0x00, 0x7C, 0xC6, 0xC6, 0x7E, 0x06, 0x0C, 0x78)
lab('LETTER')
bump(0x00, 0x38, 0x6C, 0xC6, 0xC6, 0xFE, 0xC6, 0xC6)  # A
bump(0x00, 0xFC, 0xC6, 0xC6, 0xFC, 0xC6, 0xC6, 0xFC)  # B
bump(0x00, 0x3C, 0x66, 0xC0, 0xC0, 0xC0, 0x66, 0x3C)  # C
bump(0x00, 0xF8, 0xCC, 0xC6, 0xC6, 0xC6, 0xCC, 0xF8)  # D
bump(0x00, 0xFC, 0xC0, 0xC0, 0xF8, 0xC0, 0xC0, 0xFC)  # E
bump(0x00, 0xFE, 0xC0, 0xC0, 0xFC, 0xC0, 0xC0, 0xC0)  # F
bump(0x00, 0x3E, 0x60, 0xC0, 0xCE, 0xC6, 0x66, 0x3E)  # G
bump(0x00, 0xC6, 0xC6, 0xC6, 0xFE, 0xC6, 0xC6, 0xC6)  # H
bump(0x00, 0xFC, 0x30, 0x30, 0x30, 0x30, 0x30, 0xFC)  # I
bump(0x00, 0x06, 0x06, 0x06, 0x06, 0x06, 0xC6, 0x7C)  # J
bump(0x00, 0xC6, 0xCC, 0xD8, 0xF0, 0xF8, 0xDC, 0xCE)  # K
bump(0x00, 0xC0, 0xC0, 0xC0, 0xC0, 0xC0, 0xC0, 0xFC)  # L
bump(0x00, 0xC6, 0xEE, 0xFE, 0xFE, 0xD6, 0xC6, 0xC6)  # M
bump(0x00, 0xC6, 0xE6, 0xF6, 0xFE, 0xDE, 0xCE, 0xC6)  # N
bump(0x00, 0x7C, 0xC6, 0xC6, 0xC6, 0xC6, 0xC6, 0x7C)  # O
bump(0x00, 0xFC, 0xC6, 0xC6, 0xC6, 0xFC, 0xC0, 0xC0)  # P
bump(0x00, 0x7C, 0xC6, 0xC6, 0xC6, 0xDE, 0xCC, 0x7A)  # Q
bump(0x00, 0xFC, 0xC6, 0xC6, 0xCE, 0xF8, 0xDC, 0xCE)  # R
bump(0x00, 0x7C, 0xC6, 0xC0, 0x7C, 0x06, 0xC6, 0x7C)  # S
bump(0x00, 0xFC, 0x30, 0x30, 0x30, 0x30, 0x30, 0x30)  # T
bump(0x00, 0xC6, 0xC6, 0xC6, 0xC6, 0xC6, 0xC6, 0x7C)  # U
bump(0x00, 0xC6, 0xC6, 0xC6, 0xEE, 0x6C, 0x38, 0x10)  # V
bump(0x00, 0xC6, 0xC6, 0xD6, 0xFE, 0xFE, 0xEE, 0xC6)  # W
bump(0x00, 0xC6, 0xEE, 0x7C, 0x38, 0x7C, 0xEE, 0xC6)  # X
bump(0x00, 0xCC, 0xCC, 0xCC, 0x78, 0x30, 0x30, 0x30)  # Y
bump(0x00, 0xFE, 0x0E, 0x1C, 0x38, 0x70, 0xE0, 0xFE)  # Z
lab('SPECIC')
bump(0, 0, 0, 0, 0, 0, 0, 0)                              # blank
bump(0x3C, 0x3C, 0xBD, 0xFF, 0xFF, 0x7E, 0x3C, 0x18)      # down arrow
db(0x7F, 0xFF, 0x7F, 0x7E, 0x34, 0x30, 0x20, 0)           # city
db(0x7C, 0x37, 0x25, 0, 0, 0, 0, 0)
db(0xFE, 0xFF, 0xFE, 0xFE, 0xFA, 0x50, 0x10, 0x10)
db(0x3E, 0x6C, 0xC8, 0xC0, 0x80, 0, 0, 0)
db(0x1C, 0x38, 0x7F, 0xFF, 0xFF, 0x7F, 0x38, 0x1C)        # left arrow
db(0x38, 0x1C, 0xFE, 0xFF, 0xFF, 0xFE, 0x1C, 0x38)        # right arrow
bump(0, 0x3C, 0x42, 0x99, 0x91, 0x99, 0x42, 0x3C)         # (C)   '@'
bump(0, 0, 0, 0x30, 0x30, 0, 0x30, 0x30)                  # colon
bump(0, 0x3C, 0x42, 0x9D, 0x95, 0x9D, 0x52, 0x3C)         # (P)   '?'
bump(0, 0x44, 0x10, 0x38, 0x6C, 0xC6, 0xFE, 0xC6)         # A-umlaut '#'
bump(0, 0x28, 0, 0x7C, 0xC6, 0xC6, 0xC6, 0x7C)            # O-umlaut '$'
bump(0, 0x28, 0, 0xC6, 0xC6, 0xC6, 0xC6, 0x7C)            # U-umlaut '%'

lab('STRINI'); ascin('MJPRDASRCDLSDFT ')
lab('SCOINI'); db(0x50, 0x69, 0, 0x05, 0x70, 0, 0x30, 0x73, 0, 0x95, 0x74, 0, 0, 0x75, 0)
lab('INTLHS'); db(0x82, 0x78, 0x6E)
lab('HDOT'); db(0, neg(-1), 0, 1, neg(-2), neg(-1), 0, 1, 2, neg(-1), 0, 1, 0)
lab('VDOT'); db(2, 1, 1, 1, 0, 0, 0, 0, 0, neg(-1), neg(-1), neg(-1), neg(-2))
lab('PDOT'); db(REDMIS, REDMIS, FLASH, REDMIS, REDMIS, FLASH, BCKGND,
                FLASH, REDMIS, REDMIS, FLASH, REDMIS, REDMIS)

# =================================================================== W3MAIN
org(0x6800)
lab('HMIN'); db(8, 45, 247, 206)          # IHMIN, IVMIN, IHMAX, IVMAX
lab('FIREMA'); db(4, 2, 1)
lab('EXPFIX'); db(0xFF, 3, 7, 11, 15, 19)
lab('OLDRAD')
db(0, 0, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13)
db(13, 12, 11, 10, 9, 8, 7, 6, 5, 4, 3, 2, 1, 0, 0)
lab('BLKTIM'); db(10, 50)
lab('ANDBIT'); db(0, 1, 3, 3, 7, 7, 7, 7)
lab('STCITY'); db(6, 4, 5, 7)
lab('STCIMA'); db(0xFC, 0xE8, 0xF8, 0xFC)
lab('BONINL'); dw(0x0100, 0x0120, 0x0140, 0x0150, 0x0180, 0x0200, 0x0080)
lab('ICBWAV'); db(12, 15, 18, 12, 16, 14, 17, 10, 13, 16, 19, 12, 14, 16, 18, 14, 16, 18, 20)
lab('WICSPL'); db(0xD0, 0xE0, 0xC0, 8, 0xA0, 0x60, 0x40, 0x20, 0x10, 0x0A, 6, 4, 2, 1, 0)
lab('WICSPH'); db(4, 2, 1, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0)
lab('CRMWAV'); db(0, 0, 0, 0, 0, 1, 1, 2, 3, 4, 4, 5, 5, 6, 6, 7, 7, 7, 7)
lab('WSPFIR'); db(0x80, 0x60, 0x40, 0x30, 0x20, 0x20, 0x10)
lab('WSPLAU'); db(0xF0, 0xA0, 0x80, 0x80, 0x60, 0x40, 0x20)
lab('HTARGS'); lab('CICPH')
db(CITY['CITY1H'], CITY['CITY2H'], CITY['CITY3H'], CITY['CITY4H'], CITY['CITY5H'], CITY['CITY6H'])
lab('MBCPH'); db(MISB1H, MISB2H, MISB3H)
lab('VTARGS'); lab('CICPV')
db(CITY['CITY1V'], CITY['CITY2V'], CITY['CITY3V'], CITY['CITY4V'], CITY['CITY5V'], CITY['CITY6V'])
lab('MBCPV'); db(MISB1V, MISB2V, MISB3V)
lab('MBCPVA'); db(MISB1V + 2, MISB2V + 2, MISB3V + 2)
lab('CIBITS'); db(0x80, 0x40, 0x20, 0x10, 8, 4, 2, 1)
lab('PLARAT'); db(1, 2)
lab('HBAMIN'); db(0, 0)
lab('HBAMAX'); db(0xFF, 0xFF)
lab('LISTRT'); db(3, 5)

_HPLEAD = [3, 3, 4, 4, 4, 3, 3, 1, 1, 5, 4, 4, 5, -5, -4, -4, -5, 0, 0, 0, -4, -4, -4]
_HPLTRA = [5, 4, 3, 3, 4, 5, -2, -2, -7, -6, -5, -4, -4, -5, -5, -5, -4, -4, -5, -6, -7]
_HTIPS = [6, 6, -6, -6]
_HWINDO = [2, 2, 2, -2, -2, -2]
_HBMLEA = [7, 5, 3, -1, -2, -3, 0, -1, -2, -3, -4, -7, -6]
_HBMTRA = [-5, -4, -4, -8, -8, -8, -9, -6, -5, -5, -6, -6, -7]
_VPLEAD = [3, 2, 1, 0, -1, -2, -3, 4, -4, 5, 4, -4, -5, 5, 4, -4, -5, 1, 0, -1, 1, 0, -1]
_VPLTRA = [6, 5, 4, -4, -5, -6, 4, -4, 6, 5, 4, 3, 2, 1, 0, -1, -2, -3, -4, -5, -6]
_VTIPS = [6, -6, 6, -6]
_VWINDO = [1, 0, -1, 1, 0, -1]
_VBMLEA = [0, 1, 2, 3, 4, 5, -1, -2, -3, -4, -5, 4, 3]
_VBMTRA = [5, 4, 3, 4, 3, 2, 1, 0, -1, -2, -3, -4, -5]
_hl = [_HPLEAD, _HPLTRA, _HTIPS, _HWINDO, _HBMLEA, _HBMTRA]
_vl = [_VPLEAD, _VPLTRA, _VTIPS, _VWINDO, _VBMLEA, _VBMTRA]
for _a, _b in zip(_hl, _vl):
    assert len(_a) == len(_b)
_offs, _o = [], 0
for _a in _hl:
    _offs.append(_o)
    _o += len(_a)
lab('OFFSTA'); db(*_offs)
lab('NUMDOT'); db(*[len(a) - 1 for a in _hl])
lab('DOTCOL'); db(PLACOL, BCKGND, FLASH, BLUE, PLACOL, BCKGND)
lab('HORMIN'); db(8, 8, 8, 8, 9, 9)
lab('HORMAX'); db(248, 248, 248, 248, 247, 247)
lab('ENDFLG'); db(0xFF, 0, 0, 0, 0xFF, 0)
lab('HOFF')
for _a in _hl:
    db(*[neg(v) for v in _a])
lab('VOFF')
for _a in _vl:
    db(*[neg(v) for v in _a])

lab('VDELT'); db(8, 6)
lab('HDELT'); db(0, neg(-6), neg(-8), neg(-6), 0, 6, 8, 6)
lab('ANGADD'); db(12, 8, 0, 4)
lab('SLOPEH'); db(0, 0, 0, 1, 5)
lab('SLOPEL'); db(0, 0x32, 0xAB, 0x7F, 6)
lab('BIGHOL'); db(0x83, 0x87, 0x07, 0x0F, 0x0E, 0x1E, 0x1C, 0x3C,
                  0x38, 0x78, 0x70, 0xF0, 0xE0, 0xE1, 0xC1, 0xC3)
lab('SMAHOL'); db(1, 2, 4, 8, 0x10, 0x20, 0x40, 0x80)
db(0xA4)   # first opcode byte of FINDBL (LDY zp) - read if CMANGL/2 == 8
lab('DEVIVL'); db(0, 0xEC, 0xB4, 0x62)
lab('DEVIHL'); db(0, 0x9E, 0x4C, 0x14, 0, 0x14, 0x4C, 0x9E, 0, 0x62, 0xB4, 0xEC, 0, 0xEC, 0xB4, 0x62)
lab('DEVIVH'); db(1, 0, 0, 0)
lab('DEVIHH'); db(0, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0xFF, 0, 0, 0, 0, 1, 0, 0, 0)

# =================================================================== W3SOUN
org(0x7000)
# PNTRS (8 sounds x 8 channels), then the SOUND data block
lab('PNTRS')
_pn_at = _pc[0]
db(*([0] * 64))
lab('SOUND'); db(0)
_snd = {}


def _sl(name, *vals):
    _snd[name] = _pc[0] - L['SOUND']
    db(*vals)


_sl('EX1', 0xA0, 0x10, 4, 0x10, 0, 0)
_sl('EX2', 0x86, 0x40, 0xFE, 4, 0, 0)
_sl('EX3', 0xC0, 0x10, 4, 0x10, 0, 0)
_sl('EX4', 0x86, 0x40, 0xFE, 4, 0, 0)
_sl('LA5', 0x60, 0x10, 0, 1, 0x50, 0x10, 0xF8, 1, 0x48, 0x10, 0x18, 1, 0x60, 0x18, 0xF0, 1,
    0x60, 0x10, 0xF8, 1, 0x60, 0x10, 8, 0x10, 0, 0)
_sl('LA6', 0x82, 0x20, 2, 1, 0x84, 0x10, 0, 4, 0x84, 0x38, 0xFF, 4, 0, 0)
_sl('TK1', 0x10, 4, 0, 1, 0, 0)
_sl('TK2', 0x2F, 4, 0x0F, 1, 0, 0)
_sl('BN1', 0x18, 0x18, 0, 0x18, 0, 0)
_sl('BN2', 0xA4, 0x18, 0, 0x18, 0xA0, 0x10, 0, 2, 0, 0)
_sl('WP1', *([0x10, 2, 1, 0x20] * 6), 0, 0)
_sl('WP2', 0xA4, 2, 0, 0xC0, 0, 0)
_sl('LO7', 0x20, 0x80, 0, 3, 0, 0)
_sl('LO8', 0xA3, 0x40, 0xFD, 2, 0xA3, 0x40, 0xFD, 2, 0xA3, 0x40, 0xFD, 2, 0, 0)
_sl('XX1', 0x40, 0xFF, 2, 8, 0, 0)
_sl('XX2', 0x88, 0xFF, 0xFF, 8, 0, 0)
_sl('XX3', 0xC0, 0xFF, 2, 8, 0, 0)
_sl('XX4', 0x88, 0xFF, 0xFF, 8, 0, 0)
_sl('NS7', 0x18, 2, 0xFF, 0x10, 8, 0x20, 0, 1, 0, 0)
_sl('NS8', 0xA4, 0x10, 0xFF, 4, 0, 0)
_a = _pn_at
for _p in ('LO', 'EX', 'LA', 'TK', 'WP', 'XX', 'BN', 'NS'):
    for _x in range(1, 9):
        R[_a] = _snd.get('%s%d' % (_p, _x), 0)
        _a += 1
L['PTLEN'] = 64
lab('BOTTOM'); db(0x30, 0, 0)
lab('TOP'); db(0x70, 0x30, 0x30)
