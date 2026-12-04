"""Noninteractive smoke test for the translated engine and native AVI writer."""
import tempfile
from pathlib import Path
import numpy as np
from mc.core import Machine, FRAME_HZ, FRAME_CYC, ATRACT, NUMPLA, NMMISB
from mc.video import Screen
from mc.pokey import Pokey, POKEY_CLK
from mc.avi import AVIWriter

class Stop(Exception):
    pass

class Probe:
    def __init__(self, writer):
        self.screen = Screen(); self.pokey = Pokey(); self.writer = writer
        self.n = 0; self.active = False; self.sound = 0; self.fired = False
        self.initial_missiles = None
    def render_rows(self, m, a, b):
        self.screen.render_rows(m, a, b)
    def frame_done(self, m):
        n = self.n
        pcm = self.pokey.render(m.pokey_log, (m.frame-1)*FRAME_CYC, m.frame*FRAME_CYC,
                                POKEY_CLK/FRAME_HZ/FRAME_CYC, 1/FRAME_HZ)
        m.pokey_log.clear()
        self.sound = max(self.sound, int(np.abs(pcm.astype(np.int32)).max(initial=0)))
        if 600 <= n < 720:
            assert self.writer.write(self.screen.rgb(m.colors), pcm)
        m.coin_bits = 0x20 if 200 <= n < 206 else 0
        m.start_bits = 0x10 if 260 <= n < 268 else 0
        m.fire_bits = (4,2,1)[(n//40)%3] if n > 600 and n%40 in (0,1,2) else 0
        if n > 400 and m.M[ATRACT] == 0xFF:
            self.active = True
        if n == 600:
            self.initial_missiles = tuple(m.M[NMMISB:NMMISB+3])
        if n > 600 and self.initial_missiles and tuple(m.M[NMMISB:NMMISB+3]) != self.initial_missiles:
            self.fired = True
        self.n += 1
        if self.n >= 1800:
            raise Stop()

def verify_two_players():
    class TwoPlayers:
        n = 0
        selected = False
        def render_rows(self, *args):
            pass
        def frame_done(self, m):
            n = self.n
            # Original coin mechanism needs time to register each coin.
            m.coin_bits = 0x20 if 200 <= n < 206 or 350 <= n < 356 else 0
            m.start_bits = 0x08 if 500 <= n < 508 else 0
            self.selected |= m.M[ATRACT] == 0xFF and m.M[NUMPLA] == 1
            m.pokey_log.clear()
            self.n += 1
            if self.n >= 1000:
                raise Stop()
    p = TwoPlayers()
    try:
        Machine(p).RESET()
    except Stop:
        pass
    assert p.selected, 'Two-player selection failed'
    print('PASS: two coins and two-player start (1,000 frames)')


def main(path):
    with AVIWriter(path) as writer:
        probe = Probe(writer)
        m = Machine(probe)
        try:
            m.RESET()
        except Stop:
            pass
        assert probe.active, 'Coin/start did not enter gameplay'
        assert probe.fired, 'Firing did not consume missiles'
        assert probe.sound > 0, 'Audio was silent'
        assert writer.frames == 120
        assert abs(writer.samples - 120*44100/FRAME_HZ) <= 2
        print(f'PASS: {probe.n} frames; coin/start/fire; peak PCM {probe.sound}; {writer.frames} AVI frames, {writer.samples} audio samples')
    verify_two_players()

if __name__ == '__main__':
    import sys
    if len(sys.argv) > 1:
        main(sys.argv[1])
    else:
        with tempfile.TemporaryDirectory() as d:
            main(Path(d)/'test.avi')
