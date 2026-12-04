"""
Video output - decodes the Missile Command bitmap exactly the way the PCB
(and MAME's missile.cpp) does: 2 bits per pixel in RAM rows $19-$FF, plus a
3rd colour bit for scanlines 224-255 taken from the scattered bit plane at
$0200-$05FF.  Colour RAM entries are 4 bit inverted RGB (bit3=R, 2=G, 1=B).
"""
import numpy as np
from .core import bit3addr

VIS_TOP = 25            # first visible scanline (VBEND)
WIDTH, HEIGHT = 256, 231

_x = np.arange(256)
# 3rd-bit plane address + bit for every pixel of scanlines 224..255
_A3 = np.zeros((32, 256), dtype=np.int64)
_B3 = np.zeros((32, 256), dtype=np.uint8)
for _y in range(224, 256):
    for _xx in range(256):
        p = (_y << 8) | _xx
        _A3[_y - 224, _xx] = bit3addr(p)
        _B3[_y - 224, _xx] = p & 7


def palette_rgb(colors):
    out = np.zeros((8, 3), dtype=np.uint8)
    for i, d in enumerate(colors):
        out[i, 0] = 255 if (~d >> 3) & 1 else 0
        out[i, 1] = 255 if (~d >> 2) & 1 else 0
        out[i, 2] = 255 if (~d >> 1) & 1 else 0
    return out


class Screen:
    """Keeps a 256x256 index buffer that is updated band-by-band at IRQ time."""

    def __init__(self):
        self.idx = np.zeros((256, 256), dtype=np.uint8)

    def render_rows(self, mach, y0, y1):
        if y1 <= y0:
            return
        y0 = max(y0, 0)
        y1 = min(y1, 256)
        ram = np.frombuffer(mach.M, dtype=np.uint8)
        b = ram[:0x4000].reshape(256, 64)[y0:y1]
        out = self.idx[y0:y1]
        for k in range(4):
            out[:, k::4] = (((b >> (k + 4)) & 1) << 2) | (((b >> k) & 1) << 1)
        if y1 > 224:
            s0 = max(y0, 224)
            a3 = _A3[s0 - 224:y1 - 224]
            bits = (ram[a3] >> _B3[s0 - 224:y1 - 224]) & 1
            self.idx[s0:y1] |= bits.astype(np.uint8)

    def rgb(self, colors):
        pal = palette_rgb(colors)
        return pal[self.idx[VIS_TOP:256]]          # (231, 256, 3)
