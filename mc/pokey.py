"""
POKEY sound synthesis driven by the register writes the original sound
driver (W3SOUN, Rich Adam) makes.  Missile Command clocks POKEY at 1.25MHz.

Model: four channels, each a divider ticking at 64kHz (clk/28), 15kHz
(AUDCTL bit 0) or the raw clock (AUDCTL bits 6/5 for channels 1/3).  On each
tick the output either toggles (pure tone) or samples a polynomial counter
(4/5/9/17 bit), optionally gated by the 5 bit poly, exactly as the chip's
distortion bits (AUDC D7-D5) select.  D4 = volume only.  The four outputs
are summed, oversampled x4 and box-filtered down to the output rate.
"""
import numpy as np

POKEY_CLK = 1_250_000


def _lfsr(bits, taps, length):
    s = (1 << bits) - 1
    out = np.zeros(length, dtype=np.uint8)
    for i in range(length):
        out[i] = s & 1
        fb = 0
        for t in taps:
            fb ^= (s >> t) & 1
        s = (s >> 1) | (fb << (bits - 1))
    return out


POLY4 = _lfsr(4, (0, 1), 15)
POLY5 = _lfsr(5, (0, 2), 31)
POLY9 = _lfsr(9, (0, 4), 511)
POLY17 = _lfsr(17, (0, 5), 131071)


class Pokey:
    def __init__(self, rate=44100, over=4):
        self.rate = rate
        self.over = over
        self.reg = [0] * 16
        self.next_tick = [0] * 4
        self.out = [0] * 4
        self.clk = 0                 # absolute pokey clock at start of next render
        self.hp_prev_x = 0.0
        self.hp_prev_y = 0.0
        self.frac = 0.0

    def _period(self, ch):
        f = self.reg[ch * 2]
        ctl = self.reg[8]
        fast = (ch == 0 and ctl & 0x40) or (ch == 2 and ctl & 0x20)
        if fast:
            return f + 4
        div = 114 if ctl & 1 else 28
        return (f + 1) * div

    def _segment(self, c0, c1, ns):
        """synthesise ns*over subsamples covering pokey clocks [c0, c1)"""
        n = ns * self.over
        mix = np.zeros(n, dtype=np.float32)
        if n == 0:
            return mix
        st = c0 + (np.arange(n, dtype=np.float64) + 0.5) * ((c1 - c0) / n)
        ctl = self.reg[8]
        for ch in range(4):
            audc = self.reg[ch * 2 + 1]
            vol = audc & 15
            per = self._period(ch)
            nt = self.next_tick[ch]
            if nt < c0:
                nt = c0 + ((nt - c0) % per)
            if nt >= c1:
                ticks = np.zeros(0, dtype=np.int64)
            else:
                ticks = np.arange(nt, c1, per, dtype=np.int64)
            out0 = self.out[ch]
            if len(ticks):
                d = audc >> 5
                if d & 4:
                    gate = None
                else:
                    gate = POLY5[ticks % 31]
                if d & 1:                               # pure tone
                    if gate is None:
                        tog = np.arange(1, len(ticks) + 1)
                    else:
                        tog = np.cumsum(gate)
                    state = (out0 ^ (tog & 1)).astype(np.uint8)
                else:
                    if d & 2:
                        vals = POLY4[ticks % 15]
                    elif ctl & 0x80:
                        vals = POLY9[ticks % 511]
                    else:
                        vals = POLY17[ticks % 131071]
                    if gate is None:
                        state = vals
                    else:
                        idx = np.where(gate == 1, np.arange(len(ticks)), -1)
                        idx = np.maximum.accumulate(idx)
                        state = np.where(idx >= 0, vals[np.maximum(idx, 0)], out0).astype(np.uint8)
                self.out[ch] = int(state[-1])
                self.next_tick[ch] = int(ticks[-1]) + per
                pos = np.searchsorted(ticks, st, side='right') - 1
                samp = np.where(pos >= 0, state[np.maximum(pos, 0)], out0)
            else:
                self.next_tick[ch] = nt
                samp = np.full(n, out0, dtype=np.uint8)
            if vol:
                if audc & 0x10:
                    mix += vol
                else:
                    mix += samp.astype(np.float32) * vol
        return mix

    def render(self, writes, t0, t1, cyc_to_clk, seconds):
        """writes: [(t, reg, val)] in CPU-cycle time within [t0, t1)."""
        want = seconds * self.rate + self.frac
        ns_total = int(want)
        self.frac = want - ns_total
        c_start = self.clk
        c_end = c_start + (t1 - t0) * cyc_to_clk
        parts = []
        done = 0
        cur_c = c_start
        events = [(c_start + (t - t0) * cyc_to_clk, r, v) for (t, r, v) in writes]
        events.append((c_end, None, None))
        for (ce, r, v) in events:
            ce = min(max(ce, cur_c), c_end)
            if ce > cur_c:
                frac = (ce - c_start) / max(1e-9, (c_end - c_start))
                upto = int(round(frac * ns_total))
                ns = upto - done
                if ns > 0:
                    parts.append(self._segment(int(cur_c), int(ce), ns))
                    done = upto
                cur_c = ce
            if r is not None:
                self.reg[r] = v
        self.clk = c_end
        if done < ns_total:
            parts.append(self._segment(int(cur_c), int(c_end) + 1, ns_total - done))
        if not parts:
            return np.zeros(0, dtype=np.int16)
        mix = np.concatenate(parts)
        mix = mix.reshape(-1, self.over).mean(axis=1)
        # DC blocking high-pass (like the board's output coupling)
        y = np.empty_like(mix)
        px, py = self.hp_prev_x, self.hp_prev_y
        a = 0.995
        for i in range(len(mix)):
            x = mix[i]
            py = a * (py + x - px)
            px = x
            y[i] = py
        self.hp_prev_x, self.hp_prev_y = px, py
        return np.clip(y * 500.0, -32767, 32767).astype(np.int16)
