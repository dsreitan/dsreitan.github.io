## Pico-LCD-2 Network Clock

This folder contains a self-contained MicroPython project for turning a Raspberry Pi Pico 2 W with the Waveshare Pico-LCD-2 add-on into an always-on network clock.

### Features
- Connects the Pico 2 W to Wi-Fi, syncs time through NTP, and keeps the onboard RTC updated.
- Renders a large digital clock plus date on the 2.0" 240x320 ST7789 LCD.
- Smooth backlight PWM control and automatic reconnect loop with on-screen status.
- Designed for editing inside Cursor IDE and deploying with `mpremote`.

### Hardware Checklist
| Part | Notes |
| --- | --- |
| Raspberry Pi Pico 2 W | Flash with the latest Wi-Fi-enabled MicroPython UF2. |
| Waveshare Pico-LCD-2 | Uses the onboard ST7789 SPI display, joystick, and buttons. |
| USB-C data cable | Needed for flashing and serial access. |

The LCD board is designed to sit directly on top of the Pico; no jumper wires are required. The default pin map used by this project follows Waveshare's documentation:

| Signal | Pico Pin |
| --- | --- |
| LCD_SCK | GP10 / SPI1 SCK |
| LCD_MOSI | GP11 / SPI1 MOSI |
| LCD_CS | GP9 |
| LCD_DC | GP8 |
| LCD_RST | GP12 |
| LCD_BL | GP13 (PWM capable) |

If Waveshare revises the board, adjust the constants in `lib/pico_lcd_2.py`.

### Repo Layout
```
pico_clock/
  config.py        # Copy your Wi-Fi credentials and timezone offsets here.
  main.py          # Clock application logic (boot entry point).
  lib/
    pico_lcd_2.py  # Minimal ST7789 driver + helper utilities for this LCD.
```

### Quick Start (Cursor IDE)
1. **Open the repo in Cursor** – connect to the devcontainer or local checkout that includes this folder.
2. **Set Wi-Fi details** – edit `config.py` and fill in `WIFI_SSID`, `WIFI_PASSWORD`, and your timezone offset or IANA zone string.
3. **Flash MicroPython** – download the latest Pico 2 W MicroPython UF2, hold `BOOTSEL`, and drag the UF2 to the `RPI-RP2` drive.
4. **Deploy files** – from the repo root run:
   ```
   mpremote connect /dev/ttyACM0 fs cp -r pico_clock :/
   mpremote connect /dev/ttyACM0 reset
   ```
   Adjust the serial device path for your platform.
5. **Watch the serial logs** (optional) – `mpremote connect /dev/ttyACM0` will mirror the REPL so you can inspect connection messages.

### Customization Ideas
- Add alarms or Pomodoro timers by reusing the `ClockFace` drawing helpers in `main.py`.
- Hook the joystick pins (exposed on the LCD) to implement brightness shortcuts.
- Swap the typeface by porting a bitmap font and calling `blit()` inside `ClockFace.render_digits`.

### Troubleshooting
- **Blank screen:** double-check that `pico_lcd_2.py` pin definitions match the silk labels on your board revision.
- **Wi-Fi never connects:** ensure `config.py` uses 2.4 GHz credentials; Pico 2 W cannot see 5 GHz networks.
- **NTP errors:** the default server is `pool.ntp.org`. You can switch to a local router or gateway by editing `NTP_HOST`.

All logic lives in plain MicroPython so you can keep iterating inside Cursor without extra toolchains.
