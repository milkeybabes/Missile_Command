"""Headless runner: run the machine without a window, save PNG frames.

    python headless.py --frames 3000 --every 100 --out shots
    python headless.py --script coin   (insert coin + start + fire around)
"""
import argparse
import os
import time

from PIL import Image

from mc.core import Machine
from mc.video import Screen


class Stop(Exception):
    pass


class Headless:
    def __init__(self, args):
        self.screen = Screen()
        self.args = args
        self.n = 0
        os.makedirs(args.out, exist_ok=True)
        self.t0 = time.time()
        self.script = args.script
        self.mx = 0
        self.my = 0

    def render_rows(self, m, a, b):
        self.screen.render_rows(m, a, b)

    def frame_done(self, m):
        n = self.n
        a = self.args
        if (n % a.every == 0) or n in a.at:
            img = Image.fromarray(self.screen.rgb(m.colors), 'RGB')
            img.save(os.path.join(a.out, 'f%05d.png' % n))
        self.n += 1
        if self.script == 'coin':
            m.coin_bits = 0x20 if 200 <= n < 206 else 0
            m.start_bits = 0x10 if 260 <= n < 330 else 0
            # fire bursts from each base during play
            f = 0
            if n > 600 and n % 40 in (0, 1, 2):
                f = (4, 2, 1)[(n // 40) % 3]
            m.fire_bits = f
        if self.n >= a.frames:
            raise Stop()


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--frames', type=int, default=2000)
    p.add_argument('--every', type=int, default=200)
    p.add_argument('--at', type=int, nargs='*', default=[])
    p.add_argument('--out', default='shots')
    p.add_argument('--script', default='')
    a = p.parse_args()
    fe = Headless(a)
    m = Machine(fe)
    if a.script == 'coin':
        import math
        st = {'i': 0}

        def feed():
            st['i'] += 1
            i = st['i']
            dh = int(round(5 * math.sin(i / 37.0)))
            dv = int(round(5 * math.cos(i / 53.0)))
            return dh, dv
        m.tb_feed = feed
    t = time.time()
    try:
        m.RESET()
    except Stop:
        pass
    dt = time.time() - t
    print('frames %d in %.1fs (%.1f fps)  overruns=%d' % (fe.n, dt, fe.n / dt, m.overruns))


if __name__ == '__main__':
    main()
