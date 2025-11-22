"""
Runtime configuration for the Pico clock demo.

Rename this file to the board (e.g. `config.py` on the device root) and
fill in your Wi-Fi credentials before copying the project to the Pico.
"""

# --- Wi-Fi credentials (2.4 GHz only) ---
WIFI_SSID = "YOUR_WIFI"
WIFI_PASSWORD = "YOUR_PASSWORD"

# --- Time keeping ---
# Change these to match your local time. Example: CET winter time == +1, summer +2.
UTC_OFFSET_HOURS = 0
DST_OFFSET_HOURS = 0
NTP_HOST = "pool.ntp.org"

# --- Display ---
# Brightness is a float between 0.0 (off) and 1.0 (full). Default ~85%.
DEFAULT_BRIGHTNESS = 0.85

# Reconnect / refresh intervals (seconds)
WIFI_RETRY_INTERVAL = 5
NTP_RESYNC_INTERVAL = 60 * 60  # once per hour
