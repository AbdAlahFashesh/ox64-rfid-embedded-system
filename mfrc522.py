# Low-level driver: talks to GPIO (via kernel ioctl) and the RC522 (via bit-banged SPI).
import os, struct, fcntl, time

_CHIP = "/dev/gpiochip0"
_GET   = 0xC16CB403
_READV = 0xC040B408
_SETV  = 0xC040B409
OUT      = 0x02
IN       = 0x01
PULL_UP  = 0x20

_chip = os.open(_CHIP, os.O_RDONLY)

def _request(pins, flags, defaults=None):
    n = len(pins)
    off = list(pins)+[0]*(64-n)
    dv  = list(defaults or [0]*n)+[0]*(64-n)
    buf = bytearray(struct.pack("64II64B32sIi", *off, flags, *dv, b"drv", n, 0))
    fcntl.ioctl(_chip, _GET, buf, True)
    return struct.unpack("64II64B32sIi", buf)[-1]

def _set(fd, vals):
    v = list(vals)+[0]*(64-len(vals))
    fcntl.ioctl(fd, _SETV, bytearray(struct.pack("64B", *v)), True)

def _get(fd):
    buf = bytearray(struct.pack("64B", *([0]*64)))
    fcntl.ioctl(fd, _READV, buf, True)
    return struct.unpack("64B", buf)[0]


class Pin:
    """A single GPIO pin as input or output."""
    def __init__(self, number, mode, pull_up=False):
        if mode == "out":
            self.fd = _request([number], OUT, [0]); self._out = True; self._v = 0
        else:
            flags = IN | (PULL_UP if pull_up else 0)
            self.fd = _request([number], flags); self._out = False
    def on(self):  self._v = 1; _set(self.fd, [1])
    def off(self): self._v = 0; _set(self.fd, [0])
    def toggle(self): self.off() if self._v else self.on()
    def value(self): return self._v if self._out else _get(self.fd)
    def blink(self, n, t=0.08):
        for _ in range(n):
            self.on(); time.sleep(t); self.off(); time.sleep(t)
    def pressed(self):
        # debounced active-low button read
        if _get(self.fd) != 0: return False
        for _ in range(3):
            time.sleep(0.005)
            if _get(self.fd) != 0: return False
        return True

class RC522:
    """MIFARE RC522 RFID reader over bit-banged SPI."""
    def __init__(self, cs=20, sck=21, mosi=32, miso=33):
        self.spi  = _request([cs, sck, mosi], OUT, [1,0,0])
        self.miso = _request([miso], IN)
        self._init()

    def _xfer(self, data):
        out = []; _set(self.spi,[1,0,0]); _set(self.spi,[0,0,0])
        for byte in data:
            rx = 0
            for i in range(8):
                mosi = (byte>>(7-i)) & 1
                _set(self.spi,[0,0,mosi]); rx=(rx<<1)|_get(self.miso); _set(self.spi,[0,1,mosi])
            out.append(rx)
        _set(self.spi,[1,0,0]); return out

    def _rd(self, a): return self._xfer([((a<<1)&0x7E)|0x80, 0])[1]
    def _wr(self, a, v): self._xfer([(a<<1)&0x7E, v])

    def _init(self):
        self._wr(0x01,0x0F); time.sleep(0.05)
        self._wr(0x2A,0x8D); self._wr(0x2B,0x3E); self._wr(0x2D,30); self._wr(0x2C,0)
        self._wr(0x15,0x40); self._wr(0x11,0x3D)
        v = self._rd(0x14)
        if not (v & 0x03): self._wr(0x14, v|0x03)

    def version(self): return self._rd(0x37)

    def read_uid(self):
        # 1) is a card present?
        self._wr(0x0D,0x07); self._wr(0x04,0x7F); self._wr(0x0A,0x80)
        self._wr(0x09,0x26); self._wr(0x01,0x0C); self._wr(0x0D,0x87)
        for _ in range(30):
            if self._rd(0x04) & 0x30: break
        self._wr(0x0D,0x07)
        if self._rd(0x06) & 0x1B: return None
        if (self._rd(0x0C) & 0x07) != 0: return None
        # 2) get its UID
        self._wr(0x0D,0x00); self._wr(0x04,0x7F); self._wr(0x0A,0x80)
        self._wr(0x09,0x93); self._wr(0x09,0x20); self._wr(0x01,0x0C); self._wr(0x0D,0x80)
        for _ in range(30):
            if self._rd(0x04) & 0x30: break
        self._wr(0x0D,0x00)
        if self._rd(0x0A) < 5: return None
        uid = [self._rd(0x09) for _ in range(4)]
        return None if uid == [0,0,0,0] else uid
