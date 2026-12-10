# Quansheng K5ctrl

K5ctrl is a local Python client for the Quansheng UV-K5/K6 V1 (K5V1
firmware). It shows the radio's live 128×64 screen and provides a remote
keypad: digits, MENU, UP, DOWN, EXIT, STAR, F, and optionally PTT, SIDE1 and
SIDE2.

The v4.4 release shipped the viewer-only **K5Viewer** client. K5ctrl adds
remote key input to the V1 firmware. The frames match the K1 firmware, so the
browser [K5Viewer](https://armel.github.io/k5viewer/) can drive the V1 build
too.

> [!WARNING]
> **PTT and side keys are TX-capable.** They stay disabled unless
> `--allow-ptt-side` is passed. PTT is a short pulse; the firmware
> auto-releases it.

## Features

- Realtime display of the 128×64 monochrome screen over UART
- Delta frame updates and a forced full frame on reconnect
- PNG screenshots of the radio screen
- On-screen remote keypad: digits, MENU, UP, DOWN, EXIT, STAR, F
- Short press with left click, long press with right click
- PTT, SIDE1 and SIDE2 injection, disabled by default
- Background color, inverted video, LCD pixel mode, window resize, FPS display
- Spectrum-screen support: keys are queued and the keepalive is aged on the
  spectrum's own tick

## Requirements

- Python 3.6+
- `pip install pyserial pygame`

## Run

```bash
./k5ctrl.py --port /dev/ttyUSB0             # Linux
./k5ctrl.py --port /dev/cu.usbserial-xxxx   # macOS
./k5ctrl.py --port COM3                     # Windows
```

Enable the TX-capable keys:

```bash
./k5ctrl.py --port /dev/ttyUSB0 --allow-ptt-side
```

Without `--port`, the client uses `/dev/ttyUSB0`. `--list-ports` lists the
available serial ports. You can also edit `DEFAULT_PORT` near the top of the
script.

## Keys

| Key | Action |
|---|---|
| `Q` | Quit |
| `G` / `B` / `O` / `W` | Background gray / blue / orange / white |
| `I` | Toggle video inversion |
| `P` | Toggle LCD pixel mode |
| `SPACE` | Save a screenshot |
| `UP` / `DOWN` | Increase / decrease window size |

### Remote keypad

| Input | Action |
|---|---|
| Left click | Short radio key press |
| Right click | Long radio key press |
| `PTT`, `SIDE1`, `SIDE2` | Disabled without `--allow-ptt-side` |

The keypad is drawn below the radio screen. Screenshots contain only the radio
screen.

## Protocol

PC → radio, 38400 8N1:

```text
AA 55 03 <key>   short press
AA 55 04 <key>   long press
55 AA 00 00      keepalive
```

Key codes match `driver/keyboard.h`:

| Code | Key | Code | Key |
|---:|---|---:|---|
| 0–9 | digits | 13 | EXIT |
| 10 | MENU | 14 | STAR |
| 11 | UP | 15 | F |
| 12 | DOWN | 16 | PTT |
| | | 17 | SIDE2 |
| | | 18 | SIDE1 |

The firmware parses these frames and auto-releases the key after a short
hold. The format is the one the K1 firmware and the browser K5Viewer use.

## Firmware build

Use a K5V1 build with the remote keypad enabled; the edition matrix in the
main [README](../README.md) lists which editions include it.

## Spectrum screen

`APP_RunSpectrum()` runs its own loop, so:

- the 10 ms system tick does not run; the keepalive is aged on the spectrum's
  own tick, so a disconnect stops the frame stream and a reconnect gets a
  forced full frame;
- input is blocked during a sweep; injected keys are queued (four plus the
  current one) and delivered afterwards. One key per blind group is still the
  most reliable way to drive step changes.

## Credits

K5ctrl is based on the original K5Viewer client by Armel F4HWN, extended with
the remote keypad and the spectrum/reconnect fixes. K5V1 is the community
continuation of the F4HWN firmware.
