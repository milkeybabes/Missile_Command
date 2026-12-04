#!/usr/bin/env python3
"""
MISSILE COMMAND (Atari, 1980) - a Python conversion of the original 6502 source.

    pip install pygame-ce numpy      (pygame-ce has wheels for new Pythons, incl. 3.14)
    python missile_command.py            (python missile_command.py --help for options)

Controls (MAME style)
    mouse ............ trackball (window grabs the mouse; TAB releases/re-grabs)
    left/middle/right mouse button ... fire from left / centre / right base
    LCtrl / LAlt / Space, or A S D ... fire left / centre / right
    5 ................ insert coin          1 / 2 ...... 1 or 2 player start
    F5 ............... pause                F12 ........ save snapshot (snap/missile/NNNN.png)
    F9 ............... audio on/off         F3 ......... reset
    F6 ............... single frame         F8 ......... AVI record
    F10 .............. bezel (if supplied)  F11 ........ fullscreen
    ESC .............. quit
"""
import argparse
import os
import sys
import time
import wave
from pathlib import Path

import numpy as np

try:
    import pygame
except ImportError:
    sys.exit("pygame-ce is required:  pip install pygame-ce numpy")

from mc.core import Machine, ResetMachine, FRAME_CYC, FRAME_HZ
from mc.video import Screen, WIDTH, HEIGHT
from mc.pokey import Pokey, POKEY_CLK
from mc.avi import AVIWriter
from mc.layout import KRAKERMAN_VIEW, CUSTOM_VIEW, fitted_rect, bezel_rects

BUNDLED_BEZEL = Path(__file__).resolve().parent / "artwork" / "bezel.png"

LANG = {'english': 0x00, 'french': 0x20, 'german': 0x40, 'spanish': 0x60}
COINMODE = {'free': 0x02, '1c2p': 0x03, '1c1p': 0x00, '2c1p': 0x01}   # raw DIP (game XORs bit 1)
CITIES = {6: 0, 4: 1, 5: 2, 7: 3}
BONUS = {10000: 0, 12000: 1, 14000: 2, 15000: 3, 18000: 4, 20000: 5, 8000: 6, 0: 7}


class Quit(Exception):
    pass


class Frontend:
    def __init__(self, a):
        self.a = a
        self.scale = a.scale
        self.screen = Screen()
        pygame.mixer.pre_init(44100, -16, 1, 512)
        pygame.init()
        w, h = WIDTH * self.scale, HEIGHT * self.scale
        if a.aspect43:
            w = int(round(h * 4 / 3))
        self.window_size = (w, h)
        self.fullscreen = a.fullscreen
        self.win = pygame.display.set_mode((0, 0), pygame.FULLSCREEN) if self.fullscreen else pygame.display.set_mode(self.window_size)
        self.artwork = pygame.image.load(str(a.artwork_path)).convert_alpha() if a.artwork_path else None
        self.show_artwork = bool(a.artwork and self.artwork is not None)
        self.artwork_cache = None
        if self.show_artwork and not self.fullscreen:
            self.win = pygame.display.set_mode(self.current_window_size())
        pygame.display.set_caption('Missile Command')
        self.surf = pygame.Surface((WIDTH, HEIGHT))
        self.grabbed = False
        self.set_grab(True)
        self.paused = False
        self.step = False
        self.start_hold = {0x10: 0, 0x08: 0}
        self.recorder = None
        self.wav = None
        self.total_frames = 0
        self.max_frames = max(1, round(a.seconds * FRAME_HZ)) if a.seconds is not None else None
        self.audio = not a.mute
        self.next_deadline = time.perf_counter()
        self.frame_period = 1.0 / FRAME_HZ
        # trackball
        self.pend_h = 0.0
        self.pend_v = 0.0
        self.k = 2.0 * a.sens / (w / WIDTH)     # 1 count = 1/2 game pixel
        # buttons: hold at least 3 frames so a quick click survives debounce
        self.fire_hold = {4: 0, 2: 0, 1: 0}
        self.fire_down = {4: False, 2: False, 1: False}
        self.coin_hold = 0
        self.start_down = 0
        # audio
        self.pokey = Pokey()
        mi = pygame.mixer.get_init()
        self.audio_ok = mi is not None
        self.mix_channels = mi[2] if mi else 1
        if mi and mi[0] != self.pokey.rate:
            self.pokey = Pokey(rate=mi[0])
        self.chan = pygame.mixer.Channel(0) if self.audio_ok else None
        self.abuf = []
        self.snapdir = os.path.join('snap', 'missile')
        if a.avi:
            self.start_recording(a.avi)
        if a.wav:
            Path(a.wav).parent.mkdir(parents=True, exist_ok=True)
            self.wav = wave.open(a.wav, 'wb')
            self.wav.setparams((1, 2, self.pokey.rate, 0, 'NONE', 'not compressed'))

    def start_recording(self, path=None):
        if self.recorder:
            return
        if path is None:
            folder = Path('recordings'); folder.mkdir(exist_ok=True)
            i = 0
            while (folder / f'missile_{i:04d}.avi').exists():
                i += 1
            path = folder / f'missile_{i:04d}.avi'
        self.recorder = AVIWriter(path, audio_rate=0 if self.a.no_audio else self.pokey.rate)
        print('Recording:', path)

    def stop_recording(self):
        if self.recorder:
            self.recorder.close()
            print('Saved AVI:', self.recorder.path, self.recorder.frames, 'frames')
            self.recorder = None

    def close(self):
        self.stop_recording()
        if self.wav:
            self.wav.close(); self.wav = None

    def current_window_size(self):
        if self.show_artwork:
            w, h = self.artwork.get_size()
            return (round(self.window_size[1]*w/h), self.window_size[1])
        return self.window_size

    def toggle_artwork(self):
        self.show_artwork = not self.show_artwork
        self.artwork_cache = None
        if not self.fullscreen:
            self.win = pygame.display.set_mode(self.current_window_size())
            self.set_grab(self.grabbed)

    def toggle_fullscreen(self):
        self.fullscreen = not self.fullscreen
        self.win = pygame.display.set_mode((0, 0), pygame.FULLSCREEN) if self.fullscreen else pygame.display.set_mode(self.current_window_size())
        self.artwork_cache = None
        self.set_grab(self.grabbed)

    def reset_host(self):
        self.screen = Screen()
        self.pokey = Pokey(rate=self.pokey.rate)
        self.abuf.clear()
        if self.chan:
            self.chan.stop()
        self.pend_h = self.pend_v = 0.0
        self.coin_hold = 0
        self.start_hold = {0x10: 0, 0x08: 0}
        self.fire_hold = {4: 0, 2: 0, 1: 0}
        self.fire_down = {4: False, 2: False, 1: False}
        self.paused = self.step = False
        self.next_deadline = time.perf_counter()

    # ------------------------------------------------------------ helpers
    def set_grab(self, on):
        self.grabbed = on
        pygame.event.set_grab(on)
        if hasattr(pygame.mouse, "set_relative_mode"):
            pygame.mouse.set_relative_mode(on)
        pygame.mouse.set_visible(not on)
        pygame.mouse.get_rel()

    def tb_feed(self):
        dh = int(max(-7, min(7, round(self.pend_h))))
        dv = int(max(-7, min(7, round(self.pend_v))))
        self.pend_h -= dh
        self.pend_v -= dv
        return dh, dv

    def snapshot(self, m):
        os.makedirs(self.snapdir, exist_ok=True)
        i = 0
        while os.path.exists(os.path.join(self.snapdir, '%04d.png' % i)):
            i += 1
        p = os.path.join(self.snapdir, '%04d.png' % i)
        pygame.image.save(self.surf, p)
        print('snapshot saved:', p)

    # ------------------------------------------------------------ machine callbacks
    def render_rows(self, m, y0, y1):
        self.screen.render_rows(m, y0, y1)

    def frame_done(self, m):
        rgb = self.screen.rgb(m.colors)
        pygame.surfarray.blit_array(self.surf, rgb.swapaxes(0, 1))
        self.present()
        pcm = self.do_audio(m)
        if self.recorder and not self.recorder.write(rgb, pcm):
            self.stop_recording()
            print('AVI size limit reached; start a new recording with F8.')
        if self.wav:
            self.wav.writeframesraw(np.asarray(pcm, dtype='<i2').tobytes())
        self.total_frames += 1
        if self.max_frames is not None and self.total_frames >= self.max_frames:
            raise Quit()
        self.handle_events(m)
        while self.paused and not self.step:
            self.present(paused=True)
            time.sleep(1 / 60)
            self.handle_events(m)
            self.next_deadline = time.perf_counter()
        self.step = False
        self.update_inputs(m)
        # pace to the real 61.04 Hz refresh
        self.next_deadline += self.frame_period
        now = time.perf_counter()
        dt = self.next_deadline - now
        if dt > 0:
            time.sleep(dt)
        elif dt < -0.25:
            self.next_deadline = now

    def present(self, paused=False):
        w, h = self.win.get_size()
        ratio = 4/3 if self.a.aspect43 else WIDTH/HEIGHT
        self.win.fill((0, 0, 0))
        if self.show_artwork:
            (ax, ay, aw, ah), (gx, gy, gw, gh) = bezel_rects(w, h, self.artwork.get_size(), self.a.artwork_view)
            self.win.blit(pygame.transform.scale(self.surf, (gw, gh)), (gx, gy))
            if self.artwork_cache is None:
                self.artwork_cache = pygame.transform.smoothscale(self.artwork, (aw, ah))
            self.win.blit(self.artwork_cache, (ax, ay))
        else:
            gx, gy, gw, gh = fitted_rect(w, h, ratio)
            self.win.blit(pygame.transform.scale(self.surf, (gw, gh)), (gx, gy))
        pygame.display.flip()
        cap = 'Missile Command' + ('  [PAUSED]' if self.paused else '') + \
              ('' if self.audio else '  [audio off]') + ('' if self.grabbed else '  [TAB grabs mouse]')
        if self.recorder:
            cap += '  [REC]'
        if cap != pygame.display.get_caption()[0]:
            pygame.display.set_caption(cap)

    def do_audio(self, m):
        writes = m.pokey_log
        m.pokey_log = []
        f = m.frame
        t1 = f * FRAME_CYC
        t0 = t1 - FRAME_CYC
        pcm = self.pokey.render(writes, t0, t1, POKEY_CLK / FRAME_HZ / FRAME_CYC, self.frame_period)
        if not self.audio_ok or not self.audio or self.paused:
            self.abuf = []
            return pcm
        self.abuf.append(pcm)
        if len(self.abuf) > 6:
            self.abuf = self.abuf[-3:]
        if self.chan.get_queue() is None and len(self.abuf) >= 2:
            playback = np.concatenate(self.abuf)
            if self.mix_channels > 1:       # mixer may open stereo whatever we ask for
                playback = np.ascontiguousarray(np.repeat(playback[:, None], self.mix_channels, axis=1))
            snd = pygame.sndarray.make_sound(playback)
            self.abuf = []
            if self.chan.get_busy():
                self.chan.queue(snd)
            else:
                self.chan.play(snd)
        return pcm

    def handle_events(self, m):
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                raise Quit()
            elif e.type == pygame.KEYDOWN:
                k = e.key
                if k == pygame.K_ESCAPE:
                    raise Quit()
                elif k == pygame.K_F5 or k == pygame.K_p:
                    self.paused = not self.paused
                    if self.paused and self.chan:
                        self.chan.stop(); self.abuf.clear()
                elif k == pygame.K_F6 and self.paused:
                    self.step = True
                elif k == pygame.K_F8:
                    if self.recorder:
                        self.stop_recording()
                    else:
                        self.start_recording()
                elif k == pygame.K_F10:
                    if self.artwork is not None:
                        self.toggle_artwork()
                    else:
                        print('No artwork loaded; use --artwork path/to/bezel.png')
                elif k == pygame.K_F11 or (k == pygame.K_RETURN and e.mod & pygame.KMOD_ALT):
                    self.toggle_fullscreen()
                elif k == pygame.K_F12:
                    self.snapshot(m)
                elif k == pygame.K_F9:
                    self.audio = not self.audio and not self.a.no_audio
                    if not self.audio and self.chan:
                        self.chan.stop(); self.abuf.clear()
                elif k == pygame.K_F3:
                    raise ResetMachine()
                elif k == pygame.K_TAB:
                    self.set_grab(not self.grabbed)
                elif k in (pygame.K_1, pygame.K_2):
                    self.start_hold[0x10 if k == pygame.K_1 else 0x08] = 8
                elif k in (pygame.K_5, pygame.K_6, pygame.K_7):
                    self.coin_hold = 6
                elif k in (pygame.K_LCTRL, pygame.K_a, pygame.K_z):
                    self.press(4, True)
                elif k in (pygame.K_LALT, pygame.K_s, pygame.K_x):
                    self.press(2, True)
                elif k in (pygame.K_SPACE, pygame.K_d, pygame.K_c):
                    self.press(1, True)
            elif e.type == pygame.KEYUP:
                k = e.key
                if k in (pygame.K_LCTRL, pygame.K_a, pygame.K_z):
                    self.press(4, False)
                elif k in (pygame.K_LALT, pygame.K_s, pygame.K_x):
                    self.press(2, False)
                elif k in (pygame.K_SPACE, pygame.K_d, pygame.K_c):
                    self.press(1, False)
            elif e.type == pygame.MOUSEBUTTONDOWN:
                if not self.grabbed:
                    self.set_grab(True)
                    continue
                b = {1: 4, 2: 2, 3: 1}.get(e.button)
                if b:
                    self.press(b, True)
            elif e.type == pygame.MOUSEBUTTONUP:
                b = {1: 4, 2: 2, 3: 1}.get(e.button)
                if b:
                    self.press(b, False)
            elif e.type == pygame.MOUSEMOTION and self.grabbed and not self.paused:
                dx, dy = e.rel
                self.pend_h += dx * self.k
                self.pend_v -= dy * self.k
            elif e.type == getattr(pygame, 'WINDOWFOCUSLOST', -1):
                self.set_grab(False)
                for b in self.fire_down:
                    self.fire_down[b] = False
                    self.fire_hold[b] = 0
        lim = 56
        self.pend_h = max(-lim, min(lim, self.pend_h))
        self.pend_v = max(-lim, min(lim, self.pend_v))

    def press(self, bit, down):
        self.fire_down[bit] = down
        if down:
            self.fire_hold[bit] = 3

    def update_inputs(self, m):
        f = 0
        for b in (4, 2, 1):
            if self.fire_down[b] or self.fire_hold[b] > 0:
                f |= b
            if self.fire_hold[b] > 0:
                self.fire_hold[b] -= 1
        m.fire_bits = f
        keys = pygame.key.get_pressed()
        s = 0
        if keys[pygame.K_1]:
            s |= 0x10
        if keys[pygame.K_2]:
            s |= 0x08
        for b in self.start_hold:
            if self.start_hold[b] > 0:
                s |= b
                self.start_hold[b] -= 1
        m.start_bits = s
        if self.coin_hold > 0:
            m.coin_bits = 0x20
            self.coin_hold -= 1
        else:
            m.coin_bits = 0


def main():
    p = argparse.ArgumentParser(description='Missile Command - Python conversion of the 1980 Atari source')
    p.add_argument('--scale', type=int, default=3, help='window scale (default 3)')
    p.add_argument('--aspect43', action='store_true', help='stretch to a 4:3 monitor shape like MAME')
    p.add_argument('--sens', type=float, default=1.0, help='mouse -> trackball sensitivity')
    p.add_argument('--mute', action='store_true', help='start with audio off')
    p.add_argument('--lang', choices=LANG, default='english')
    p.add_argument('--coins', choices=COINMODE, default='1c1p', help='coin mode (free = free play)')
    p.add_argument('--cities', type=int, choices=CITIES, default=6, help='cities at start')
    p.add_argument('--bonus', type=int, choices=BONUS, default=10000, help='bonus city every N points (0 = none)')
    p.add_argument('--fullscreen', action='store_true')
    p.add_argument('--avi', metavar='FILE', help='record native 256x231 uncompressed AVI')
    p.add_argument('--wav', metavar='FILE', help='record original POKEY mono PCM separately')
    p.add_argument('--no-audio', action='store_true', help='disable playback and AVI audio (WAV still available)')
    p.add_argument('--seconds', type=float, help='quit after this many emulated seconds')
    p.add_argument('--artwork', nargs='?', const='bezel', metavar='PNG', help='start with bundled bezel or custom transparent PNG')
    p.add_argument('--artwork-view', type=float, nargs=4, default=None, metavar=('X','Y','W','H'), help='normalized viewport in overlay')
    a = p.parse_args()
    if a.scale < 1 or a.sens <= 0 or (a.seconds is not None and a.seconds <= 0):
        p.error('scale, sensitivity and seconds must be positive')
    use_bundled = a.artwork in (None, 'bezel')
    a.artwork_path = BUNDLED_BEZEL if use_bundled and BUNDLED_BEZEL.is_file() else (Path(a.artwork) if not use_bundled else None)
    if a.artwork and a.artwork_path is None:
        p.error('bundled bezel not found in artwork/bezel.png')
    if a.artwork_view is None:
        a.artwork_view = KRAKERMAN_VIEW if use_bundled else CUSTOM_VIEW
    x,y,w,h = a.artwork_view
    if min(x,y) < 0 or min(w,h) <= 0 or x+w > 1 or y+h > 1:
        p.error('artwork viewport must be inside the unit rectangle')
    if a.no_audio:
        a.mute = True

    dipsw = LANG[a.lang] | COINMODE[a.coins]
    opt2 = CITIES[a.cities] | (BONUS[a.bonus] << 4)
    allpot = opt2 ^ 0x7F
    fe = Frontend(a)
    try:
        while True:
            m = Machine(fe, dipsw=dipsw, allpot=allpot)
            m.tb_feed = fe.tb_feed
            fe.reset_host()
            try:
                m.RESET()
            except ResetMachine:
                continue
    except Quit:
        pass
    finally:
        fe.close()
        pygame.quit()


if __name__ == '__main__':
    main()
