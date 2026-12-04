"""Classic indexed RIFF AVI: uncompressed bottom-up BGR24 DIB, optional PCM.
No external encoder. Stop cleanly before the conservative 2 GB RIFF limit.
"""
import struct
from pathlib import Path
import numpy as np


def pack(fmt, *values):
    return struct.pack('<' + fmt, *values)


def chunk(tag, data):
    return tag + pack('I', len(data)) + data + b'\0' * (len(data) & 1)


def listing(tag, data):
    return chunk(b'LIST', tag + data)


class AVIWriter:
    def __init__(self, path, width=256, height=231, rate=15625, scale=256, audio_rate=44100):
        self.width, self.height = width, height
        self.rate, self.scale, self.audio_rate = rate, scale, audio_rate
        self.stride = (width * 3 + 3) & ~3
        self.image_size = self.stride * height
        self.frames = self.samples = 0
        self.index = []
        self.closed = False
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.f = self.path.open('wb')
        self.f.write(b'RIFF\0\0\0\0AVI ')
        self.header_pos = self.f.tell()
        self.f.write(self.header())
        self.movi_pos = self.f.tell()
        self.f.write(b'LIST\0\0\0\0movi')
        self.base = self.movi_pos + 8

    def header(self):
        w, h = self.width, self.height
        avih = pack('14I', round(1e6*self.scale/self.rate),
                    int(self.image_size*self.rate/self.scale)+2*self.audio_rate,
                    0, 0x10, self.frames, 0, 1+bool(self.audio_rate),
                    self.image_size, w, h, 0, 0, 0, 0)
        def strh(kind, handler, scale, rate, length, buf, sample, rect):
            return pack('4s4sIHH8I4h', kind, handler, 0, 0, 0, 0, scale, rate,
                        0, length, buf, 0xFFFFFFFF, sample, *rect)
        vf = pack('IiiHHIIiiII', 40, w, h, 1, 24, 0, self.image_size, 0, 0, 0, 0)
        video = listing(b'strl', chunk(b'strh', strh(b'vids', b'DIB ', self.scale,
                    self.rate, self.frames, self.image_size, 0, (0,0,w,h))) + chunk(b'strf', vf))
        audio = b''
        if self.audio_rate:
            af = pack('HHIIHH', 1, 1, self.audio_rate, self.audio_rate*2, 2, 16)
            audio = listing(b'strl', chunk(b'strh', strh(b'auds', b'\0'*4, 2,
                    self.audio_rate*2, self.samples, 8192, 2, (0,0,0,0))) + chunk(b'strf', af))
        return listing(b'hdrl', chunk(b'avih', avih)+video+audio)

    def add_chunk(self, tag, data):
        offset = self.f.tell() - self.base
        self.f.write(chunk(tag, data))
        self.index.append(pack('4sIII', tag, 0x10, offset, len(data)))

    def write(self, rgb, pcm=None):
        if self.closed:
            raise ValueError('AVI is closed')
        if rgb.shape != (self.height, self.width, 3):
            raise ValueError('Unexpected RGB frame size')
        # AVI is bottom-up BGR, not RGB and not a top-down bitmap.
        pixels = np.zeros((self.height, self.stride), dtype=np.uint8)
        pixels[:, :self.width*3] = rgb[::-1, :, ::-1].reshape(self.height, -1)
        sound = b''
        if self.audio_rate and pcm is not None:
            sound = np.asarray(pcm, dtype='<i2').tobytes()
        if self.f.tell()+self.image_size+len(sound)+16*(len(self.index)+2)+64 >= 2_000_000_000:
            return False
        self.add_chunk(b'00db', pixels.tobytes())
        self.frames += 1
        if sound:
            self.add_chunk(b'01wb', sound)
            self.samples += len(sound)//2
        return True

    def close(self):
        if self.closed:
            return
        f = self.f
        end_movi = f.tell()
        f.write(chunk(b'idx1', b''.join(self.index)))
        end = f.tell()
        f.seek(self.movi_pos+4); f.write(pack('I', end_movi-self.movi_pos-8))
        f.seek(self.header_pos); f.write(self.header())
        f.seek(4); f.write(pack('I', end-8))
        f.close()
        self.closed = True

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
