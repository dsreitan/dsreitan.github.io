"""
Network-connected clock for Raspberry Pi Pico 2 W + Waveshare Pico-LCD-2.

Copy the entire `pico_clock` directory to the root of the MicroPython file
system (e.g. using `mpremote fs cp -r pico_clock :/`) so that `main.py` is
picked up on boot.
"""

import gc
import time

import network
import ntptime

import config
from lib.pico_lcd_2 import PicoLCD2, draw_centered_text, rgb565

UTC_OFFSET_SECONDS = int((config.UTC_OFFSET_HOURS + config.DST_OFFSET_HOURS) * 3600)

WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
MONTHS = (
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
)

GLYPH_ROWS = 7
GLYPH_COLS = 5
GLYPHS = {
    "0": (
        "11111",
        "10001",
        "10001",
        "10001",
        "10001",
        "10001",
        "11111",
    ),
    "1": (
        "00100",
        "01100",
        "00100",
        "00100",
        "00100",
        "00100",
        "01110",
    ),
    "2": (
        "11111",
        "00001",
        "00001",
        "11111",
        "10000",
        "10000",
        "11111",
    ),
    "3": (
        "11111",
        "00001",
        "00001",
        "01111",
        "00001",
        "00001",
        "11111",
    ),
    "4": (
        "10001",
        "10001",
        "10001",
        "11111",
        "00001",
        "00001",
        "00001",
    ),
    "5": (
        "11111",
        "10000",
        "10000",
        "11111",
        "00001",
        "00001",
        "11111",
    ),
    "6": (
        "11111",
        "10000",
        "10000",
        "11111",
        "10001",
        "10001",
        "11111",
    ),
    "7": (
        "11111",
        "00001",
        "00010",
        "00100",
        "01000",
        "01000",
        "01000",
    ),
    "8": (
        "11111",
        "10001",
        "10001",
        "11111",
        "10001",
        "10001",
        "11111",
    ),
    "9": (
        "11111",
        "10001",
        "10001",
        "11111",
        "00001",
        "00001",
        "11111",
    ),
    ":": (
        "00000",
        "00100",
        "00100",
        "00000",
        "00100",
        "00100",
        "00000",
    ),
    " ": (
        "00000",
        "00000",
        "00000",
        "00000",
        "00000",
        "00000",
        "00000",
    ),
}


class WiFiManager:
    def __init__(self, ssid, password):
        self._ssid = ssid
        self._password = password
        self._wlan = network.WLAN(network.STA_IF)
        self._wlan.active(True)

    def connect(self, timeout=15):
        if self._wlan.isconnected():
            return True
        if not self._ssid:
            raise RuntimeError("WIFI_SSID is empty in config.py")
        self._wlan.connect(self._ssid, self._password)
        for _ in range(timeout * 2):
            if self._wlan.isconnected():
                return True
            time.sleep_ms(500)
        return False

    def is_connected(self):
        return self._wlan.isconnected()

    def ip(self):
        if not self._wlan.isconnected():
            return None
        return self._wlan.ifconfig()[0]


class NtpService:
    def __init__(self, host):
        self._host = host
        ntptime.host = host

    def sync(self):
        try:
            ntptime.settime()
            return True
        except OSError:
            return False


class ClockFace:
    def __init__(self, display: PicoLCD2) -> None:
        self.display = display
        self.bg = rgb565(6, 8, 20)
        self.fg = rgb565(238, 241, 255)
        self.accent = rgb565(110, 182, 255)
        self.dim = rgb565(80, 100, 140)
        self.scale = 10  # pixel multiplier for glyphs

    def clear(self) -> None:
        self.display.fill(self.bg)

    def _glyph_width(self) -> int:
        return GLYPH_COLS * self.scale

    def _glyph_height(self) -> int:
        return GLYPH_ROWS * self.scale

    def _string_width(self, text: str) -> int:
        if not text:
            return 0
        spacing = self.scale
        return len(text) * self._glyph_width() + (len(text) - 1) * spacing

    def draw_big_text(self, text: str, y: int, *, color: int) -> None:
        x = (self.display.width - self._string_width(text)) // 2
        self.draw_big_text_at(text, x, y, color=color)

    def draw_big_text_at(self, text: str, x: int, y: int, *, color: int) -> None:
        spacing = self.scale
        for ch in text:
            glyph = GLYPHS.get(ch, GLYPHS[" "])
            for row, row_bits in enumerate(glyph):
                for col, bit in enumerate(row_bits):
                    if bit == "1":
                        self.display.fill_rect(
                            x + col * self.scale,
                            y + row * self.scale,
                            self.scale,
                            self.scale,
                            color,
                        )
            x += self._glyph_width() + spacing

    def render(self, tm: tuple, wifi_ok: bool, ip) -> None:
        colon_on = (tm[5] % 2) == 0
        time_str = "{:02d}:{:02d}".format(tm[3], tm[4])
        if not colon_on:
            time_str = time_str.replace(":", " ")
        self.clear()
        self.draw_big_text(time_str, y=40, color=self.fg)

        seconds = "{:02d}".format(tm[5])
        sec_width = self._string_width(seconds)
        self.draw_big_text_at(
            seconds,
            x=self.display.width - sec_width - 12,
            y=160,
            color=self.accent,
        )

        date_str = "{} {:02d} {}".format(
            WEEKDAYS[tm[6]], tm[2], MONTHS[tm[1] - 1]
        )
        draw_centered_text(self.display, date_str, 10, self.accent)
        status = "Wi-Fi {}".format(ip if wifi_ok and ip else "offline")
        draw_centered_text(self.display, status, self.display.height - 20, self.dim)
        self.display.show()

    def show_message(self, line1: str, line2: str = "") -> None:
        self.clear()
        draw_centered_text(self.display, line1, 80, self.accent)
        if line2:
            draw_centered_text(self.display, line2, 110, self.dim)
        self.display.show()


def main() -> None:
    display = PicoLCD2(brightness=config.DEFAULT_BRIGHTNESS)
    clock_face = ClockFace(display)
    wifi = WiFiManager(config.WIFI_SSID, config.WIFI_PASSWORD)
    ntp = NtpService(config.NTP_HOST)
    last_ntp = 0

    clock_face.show_message("Pico Clock", "booting…")
    time.sleep(1)

    while True:
        try:
            if not wifi.is_connected():
                clock_face.show_message("Connecting Wi-Fi", config.WIFI_SSID)
                wifi.connect()
                time.sleep(config.WIFI_RETRY_INTERVAL)
                continue

            now = time.time()
            if now - last_ntp > config.NTP_RESYNC_INTERVAL:
                clock_face.show_message("Syncing time", config.NTP_HOST)
                if ntp.sync():
                    last_ntp = time.time()
                else:
                    clock_face.show_message("NTP failed", "retrying…")
                    time.sleep(2)

            local_time = time.localtime(time.time() + UTC_OFFSET_SECONDS)
            clock_face.render(local_time, wifi.is_connected(), wifi.ip())
            gc.collect()
            time.sleep(0.25)
        except KeyboardInterrupt:
            clock_face.show_message("Stopped", "Ctrl+C received")
            break
        except OSError as err:
            clock_face.show_message("Error", str(err)[:18])
            time.sleep(2)


if __name__ == "__main__":
    main()
