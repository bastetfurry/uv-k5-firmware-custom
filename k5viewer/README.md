# Quansheng K5Viewer

K5Viewer is a lightweight viewer that displays the live screen output of the Quansheng K5 transceiver (running F4HWN firmware), transmitted via UART to your computer through a Baofeng/Kenwood-style USB-to-Serial cable.

https://github.com/user-attachments/assets/578c8605-9820-4a2c-90e4-5a93b2be7d2b

> [!WARNING]
> The released K5Viewer is a viewer, not a remote control. This feature branch
> adds an optional remote keypad. **PTT and side keys are TX-capable** and stay
> disabled unless `--allow-ptt-side` is passed.

K5Viewer displays the live screen of the Quansheng K5 on your computer and allows
you to take screenshots. In this feature branch it can also inject key presses
through the same UART link, using an on-screen keypad.
It can be useful for illustrating documentation, creating tutorials, or demonstrating how K5Viewer works — whether by screen sharing or using a video projector.
It's also a handy tool for development and debugging, especially for display-related features and UI checks.

## 🚀 Features

- Realtime display of 128×64 monochrome screen via serial connection (UART)
- Delta frame updates to minimize bandwidth usage
- Capture screen snapshots in PNG format
- On-screen remote keypad: digits, MENU, UP, DOWN, EXIT, STAR, F
- Short press with left click, long press with right click
- PTT, SIDE1 and SIDE2 injection, disabled by default (`--allow-ptt-side`)
- Switch background color (gray, blue, or orange)
- Toggle inverted video mode
- Toggle LCD pixel rendering mode
- Resize the window (zoom in/out)
- Display current FPS in the window title

## 🛠️ Requirements

- Python **3.6+**
- pip (Python package installer)

### 📦 Install dependencies:

If necessary, use this command to install dependencies: 

```bash
pip install pyserial pygame
```

## ▶️ How to Run

1. Connect your **Quansheng K5** (running **F4HWN firmware** v4.2 or newer) to your computer using a Baofeng/Kenwood-style USB-to-Serial cable.

2. Run the `k5viewer` with the appropriate serial port:

   ```bash
   ./k5viewer.py --port /dev/ttyUSB0             # Linux
   ./k5viewer.py --port /dev/cu.usbserial-xxxx   # macOS
   ./k5viewer.py --port COM3                     # Windows
   ```

   To enable the TX-capable keys (PTT, SIDE1, SIDE2):

   ```bash
   ./k5viewer.py --port /dev/ttyUSB0 --allow-ptt-side
   ```

 > [!NOTE]   
 > If no --port is provided, the script defaults to /dev/ttyUSB0.
 >
 > The remote keypad requires firmware that implements the key-injection
 > protocol below. The stock V1 screenshot firmware only sends screen frames;
>  this feature branch is paired with `feature/k5viewer-remote` firmware work.

Alternatively, you can manually edit the script and change the `DEFAULT_PORT` variable near the top of the file:

   ```python
	DEFAULT_PORT = '/dev/ttyUSB0'              # Linux
	# or
	DEFAULT_PORT = '/dev/cu.usbserial-xxxx'    # macOS
	# or
	DEFAULT_PORT = 'COM3'                      # Windows
   ```

You can also list available serial ports to help you choose:

   ```bash
	./k5viewer.py --list-ports
   ```

## 🎮 Controls

| Key       | Action                          |
|-----------|---------------------------------|
| `Q`       | Quit the viewer                 |
| `G`       | Set background to **gray**      |
| `B`       | Set background to **blue**      |
| `O`       | Set background to **orange**    |
| `W`       | Set background to **white**     |
| `I`       | Toggle **video inversion**      |
| `P`       | Toggle **LCD pixel mode**       |
| `SPACE`   | Save a screenshot as PNG        |
| `UP`      | Increase window size            |
| `DOWN`    | Decrease window size            |

### Mouse / remote keypad

| Input | Action |
|---|---|
| Left click on a keypad button | Short radio key press |
| Right click on a keypad button | Long radio key press |
| `PTT`, `SIDE1`, `SIDE2` | Disabled without `--allow-ptt-side` |

The keypad is drawn below the radio screen. PTT is a short TX pulse: the
firmware holds the injected key for a fixed number of polls and auto-releases it.
There is no indefinitely held PTT in this version.

Screenshots contain only the radio screen, not the keypad.

## 🔌 Remote keypad protocol

PC → radio (UART 38400):

```
AA 55 03 <key>   short press
AA 55 04 <key>   long press
```

Key codes (match `driver/keyboard.h`):

| Code | Key | Code | Key |
|---:|---|---:|---|
| 0–9 | digits | 13 | EXIT |
| 10 | MENU | 14 | STAR |
| 11 | UP | 15 | F |
| 12 | DOWN | 16 | PTT |
| | | 17 | SIDE2 |
| | | 18 | SIDE1 |

The firmware parses these frames, injects the key through `KEYBOARD_Poll()`,
and auto-releases it. The current mainline V1 build does not yet implement this;
it is the firmware half of the `feature/k5viewer-remote` experiment.


Screenshots are saved as `screenshot_YYYYMMDD_HHMMSS.png` in the same directory.

## 📬 Contact

If you encounter issues or have suggestions, feel free to open an issue or submit a pull request. Enjoy building with your Quansheng K5! 📡
