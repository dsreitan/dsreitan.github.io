"""
Lightweight ST7789 driver and helpers for the Waveshare Pico-LCD-2 board.

The implementation is intentionally small so it can live alongside a project
without extra dependencies. It exposes a `PicoLCD2` helper that returns a
FrameBuffer-compatible object with `fill`, `text`, `rect`, and `show` methods.
"""

from __future__ import annotations

import framebuf
import time
from machine import Pin, PWM, SPI

# ST7789 command set (subset)
_SWRESET = 0x01
_SLPOUT = 0x11
_COLMOD = 0x3A
_MADCTL = 0x36
_INVON = 0x21
_NORON = 0x13
_DISPON = 0x29
_CASET = 0x2A
_RASET = 0x2B
_RAMWR = 0x2C


def clamp(value: float, min_value: float, max_value: float) -> float:
    return max(min_value, min(max_value, value))


def rgb565(r: int, g: int, b: int) -> int:
    """Convert 0-255 RGB values to a packed RGB565 integer."""
    return ((r & 0xF8) << 8) | ((g & 0xFC) << 3) | ((b & 0xF8) >> 3)


class ST7789(framebuf.FrameBuffer):
    def __init__(
        self,
        spi: SPI,
        width: int,
        height: int,
        dc: Pin,
        cs: Pin,
        reset: Pin | None = None,
        backlight: Pin | None = None,
        rotation: int = 0,
        *,
        color_order_bgr: bool = True,
    ) -> None:
        self.spi = spi
        self._dc = dc
        self._cs = cs
        self._rst = reset
        self._backlight = backlight
        self._rotation = rotation
        self._color_order = 0x08 if color_order_bgr else 0x00
        self._width = width
        self._height = height
        self.buffer = bytearray(self._width * self._height * 2)
        super().__init__(self.buffer, width, height, framebuf.RGB565)
        self._dc.init(Pin.OUT, value=0)
        self._cs.init(Pin.OUT, value=1)
        if self._rst:
            self._rst.init(Pin.OUT, value=1)
        self._init_panel()
        self.set_rotation(rotation)

        if self._backlight:
            self._pwm = PWM(self._backlight)
            self._pwm.freq(1000)
        else:
            self._pwm = None

    @property
    def width(self) -> int:
        return self._width

    @property
    def height(self) -> int:
        return self._height

    def _write_cmd(self, command: int) -> None:
        self._dc.value(0)
        self._cs.value(0)
        self.spi.write(bytearray([command]))
        self._cs.value(1)

    def _write_data(self, data: bytes) -> None:
        self._dc.value(1)
        self._cs.value(0)
        self.spi.write(data)
        self._cs.value(1)

    def _hard_reset(self) -> None:
        if not self._rst:
            return
        self._rst.value(0)
        time.sleep_ms(20)
        self._rst.value(1)
        time.sleep_ms(120)

    def _init_panel(self) -> None:
        self._hard_reset()
        self._write_cmd(_SWRESET)
        time.sleep_ms(150)
        self._write_cmd(_SLPOUT)
        time.sleep_ms(120)
        self._write_cmd(_COLMOD)
        self._write_data(b"\x55")  # RGB565
        self._write_cmd(_INVON)
        self._write_cmd(_NORON)
        self._write_cmd(_DISPON)
        time.sleep_ms(100)

    def set_rotation(self, rotation: int) -> None:
        """Set screen rotation (only landscape 90/270 is supported)."""
        rotation = rotation % 360
        madctl = self._color_order
        if rotation == 90:
            madctl |= 0x60
            self._width, self._height = 320, 240
        elif rotation == 270:
            madctl |= 0xA0
            self._width, self._height = 320, 240
        else:
            raise ValueError("Rotation must be 90 or 270 for this frame buffer")
        self._write_cmd(_MADCTL)
        self._write_data(bytearray([madctl]))

    def set_backlight(self, level: float) -> None:
        if not self._pwm:
            return
        level = clamp(level, 0.0, 1.0)
        self._pwm.duty_u16(int(level * 65535))

    def _set_window(self, x0: int, y0: int, x1: int, y1: int) -> None:
        self._write_cmd(_CASET)
        self._write_data(bytearray([x0 >> 8, x0 & 0xFF, x1 >> 8, x1 & 0xFF]))
        self._write_cmd(_RASET)
        self._write_data(bytearray([y0 >> 8, y0 & 0xFF, y1 >> 8, y1 & 0xFF]))
        self._write_cmd(_RAMWR)

    def show(self) -> None:
        """Flush the frame buffer to the LCD."""
        self._set_window(0, 0, self._width - 1, self._height - 1)
        self._dc.value(1)
        self._cs.value(0)
        self.spi.write(self.buffer)
        self._cs.value(1)


class PicoLCD2(ST7789):
    """Preset driver for Waveshare's Pico-LCD-2 module."""

    def __init__(
        self,
        *,
        baudrate: int = 62_500_000,
        rotation: int = 270,
        brightness: float = 0.85,
    ) -> None:
        spi = SPI(
            1,
            baudrate=baudrate,
            polarity=0,
            phase=0,
            sck=Pin(10),
            mosi=Pin(11),
        )
        dc = Pin(8, Pin.OUT)
        cs = Pin(9, Pin.OUT)
        rst = Pin(12, Pin.OUT)
        bl = Pin(13, Pin.OUT)
        super().__init__(
            spi,
            width=320,
            height=240,
            dc=dc,
            cs=cs,
            reset=rst,
            backlight=bl,
            rotation=rotation,
        )
        self.set_backlight(brightness)


def draw_centered_text(
    display: framebuf.FrameBuffer, text: str, y: int, color: int
) -> None:
    """Render a string centered horizontally using the FrameBuffer 8x8 font."""
    text_width = len(text) * 8
    x = max(0, (display.width - text_width) // 2)
    display.text(text, x, y, color)
