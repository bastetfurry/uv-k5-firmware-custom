# K5Viewer remote UI control — agent guide

Practical guide for driving the radio through the K5Viewer serial link. Derived
from the firmware source (`app/main.c`, `app/menu.c`, `app/app.c`,
`app/action.c`, `driver/keyboard.c`, `screenshot.c`) and from hands-on remote
testing.

The radio must be running a build with
`ENABLE_FEAT_F4HWN_K5VIEWER_REMOTE=1` and `ENABLE_FEAT_F4HWN_SCREENSHOT=1`.

## 1. Serial protocol

PC -> radio, 38400 8N1:

| Purpose | Bytes |
|---|---|
| keepalive | `55 AA 00 00` |
| short key press | `AA 55 03 <key>` |
| long key press | `AA 55 04 <key>` |

`<key>` values (firmware `KEY_Code_t`):

| 0-9 | MENU | UP | DOWN | EXIT | STAR | F | PTT | SIDE2 | SIDE1 |
|---|---|---|---|---|---|---|---|---|---|
| 0-9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 | 17 | 18 |

Radio -> PC frames: `AA 55 02 <len_hi> <len_lo> <blocks...> 0A`, each block is
`<index> <8 bytes>`; a full frame is 128 blocks (1152 bytes of payload).

## 2. Timing rules (the important part)

- **The screenshot stream blocks the main loop.** A frame is ~1.1 KB at 38400
  baud (~270 ms). Keys sent while a frame is being transmitted are often lost
  or merged. This is the main source of "the menu did something random".
- **Blind mode** (recommended for any multi-key sequence): send one keepalive,
  then send **no** keepalives for ~2.2 s. `gK5ViewerKeepAlive` expires (100
  ticks = 1 s), `UART_IsCableConnected()` goes false and the frame stream
  stops after a few more calls. Key input still works (the parser runs in
  `APP_TimeSlice10ms`). Send the sequence with 0.3-0.5 s between keys, then
  resume keepalives every 0.3 s; the first keepalive also requests a forced
  full frame, so you get a clean capture.
- **Short press**: one `AA 55 03 <key>` packet is held for ~5 polls; enough
  for a normal press/release.
- **Long press**: a single `AA 55 04 <key>` holds ~45 polls and *may* be
  enough, but if the loop is busy it can be released before the 400 ms repeat
  delay. For a guaranteed long press, resend the `04` packet every ~20-30 ms
  for 0.8-1 s. Do **not** send two separate short presses to imitate a hold:
  the F state toggles on every F release.
- **F state**: `gWasFKeyPressed` toggles on the F key **release**. Press F
  (short), release, then the digit within ~8 s. A long F toggles the keypad
  lock instead.
- **Menu timeout**: 20 s without a key closes the menu (`menu_timeout_500ms`);
  every key in the menu resets it. The cursor is kept in RAM across
  open/close; it is 0 after a normal boot and the hidden-section index after
  an F-lock boot.
- **Key-input timeout**: ~8 s for pending digit/F state.
- Keepalives are not key presses and do not reset the key-lock countdown or
  the menu timeout.

## 3. Main screen keys

Plain short presses:

| Key | Action |
|---|---|
| 0-9 | start channel/frequency or DTMF input |
| MENU | open menu |
| UP/DOWN | step frequency/channel (UP=+1) |
| EXIT | step back / cancel input |
| STAR | start DTMF string entry |
| F | arm the F function (toggle on release) |
| PTT | transmit (do not inject unless intended) |
| SIDE1/SIDE2 | configured short action |

Long presses (hold):

| Key | Action |
|---|---|
| STAR | toggle channel/frequency scan |
| 5 | toggle scan range (`ScnRng`) |
| 8 | toggle TX/RX reverse |
| F | toggle keypad lock |
| EXIT | cancel input modes, clear scan range, stop monitor |
| digit | run the F function for that digit (same as F+digit) |
| MENU | configured `M Long` action (default from EEPROM) |
| PTT | transmit |

F + key (press F, release, then key):

| Key | Action |
|---|---|
| 0 | broadcast FM radio (blocked while a VFO RX is active) |
| 2 | switch VFO A/B |
| 3 | switch frequency/channel mode |
| 4 | Close Call scan; stops an active scan first |
| 5 | spectrum (Bandscope build; NOAA on RescueOps) |
| 7 | VOX (if enabled), otherwise defined per build |
| 8 | backlight on demand |
| 9 | backlight toggle |
| STAR | CTCSS/DCS code scan; stops an active scan first |
| UP | squelch +1 (saved) |
| DOWN | squelch -1 (saved) |
| SIDE1 | next step size |
| SIDE2 | previous step size |

Notes:
- **F+8 and F+9 are backlight**, not reverse. Reverse is **long 8**.
- F+5 on Broadcast (no spectrum, no NOAA) does nothing.
- Squelch via F+UP/DOWN sets `gRequestSaveSettings`, so it is persisted.

## 4. Menu model

- Short MENU opens the menu. The screen shows three items; the **middle one is
  the cursor**. The counter at the bottom is `cursor+1 / item_count`
  (1-based).
- The list length is edition-dependent: 68 items normally / 73 in F-lock boot
  on Bandscope, 70 / 75 on RescueOps. **F-lock boot** appends the five hidden
  items (`F Lock`, `350 En`, `BatCal`, `BatTyp`, `Reset`).
- UP/DOWN move one item; **both wrap** (UP at the top goes to the last item,
  DOWN at the bottom goes to the first). There is no clamp.
- Short MENU enters the selected submenu. In a submenu, UP/DOWN change the
  value; **both wrap between min and max** (UP increments, DOWN decrements).
  MENU confirms and returns to the list; EXIT cancels.
- **Direct number select**: while in the list, a digit `1..9` jumps to that
  item number immediately and the input box keeps that digit; a second digit
  forms a 2-digit item number (10..count) and jumps again. Example: `7` jumps
  to item 7, then `1` jumps to item 71. Because the first digit causes a
  redraw, the second digit is often lost while frames are streaming - use
  blind mode, or navigate with UP/DOWN. If the 2-digit number exceeds the item
  count, the last digit is treated as a 1-digit jump.
- Special submenu inputs:
  - `TxOffs` (and other frequency entries): **six digits** set the offset
    directly, e.g. `005000` = 5.00000 MHz.
  - `ChName`: digits 0-9 set the character at the cursor; MENU advances;
    short EXIT steps back one character (and leaves at position 0); long EXIT
    also steps back; F clears the character and advances.
  - `ChSave` / `ChDel` / `1 Call` / `ChName` selection: **three digits** select
    the memory channel.
  - `Reset`: `VFO` / `ALL`. Confirmation is two MENU presses: first shows
    `SURE?`, second shows `WAIT!` and reboots (ALL) or resets (VFO).
  - `F Lock`: 11 values; `UNLOCK ALL` requires selecting it repeatedly (three
    times in F4HWN) to confirm.
  - `KeyLck`: 0-40, each step 15 s.
- Menu lock (RescueOps): with `MENU_LOCK` set the menu is forced main-only and
  F-lock boot is ignored, so the hidden menu cannot be reached.

## 5. Boot modes (power-on key holds)

| Hold at power-on | Mode |
|---|---|
| nothing | normal |
| PTT only | flash bootloader (flasher, not the firmware) |
| PTT + SIDE1 (upper side) | F-lock boot: hidden menu, menu cursor at `F Lock` |
| PTT + SIDE2 | AirCopy |
| PTT + (MENU + `SET_KEY`) | RescueOps boot: toggles `MENU_LOCK` |

## 6. Recommended sequence

1. Send a keepalive; capture a frame to learn the current screen.
2. For anything longer than one key: enter **blind mode** (one keepalive, wait
   ~2.2 s, no keepalives).
3. Send the sequence with 0.3-0.5 s spacing; use direct item numbers where
   possible, otherwise count UP/DOWN from a known cursor and remember that
   both wrap.
4. Resume keepalives for ~2 s; the forced-full-frame path delivers a complete
   screen. Save it and inspect.
5. For settings, verify with an EEPROM read (`k5prog -r`) rather than trusting
   the screen: the firmware may not redraw after a value change.

## 7. Pitfalls observed

- F+8/F+9 adjust the backlight; reverse is long 8.
- A long press of F toggles the keypad lock; always short-press F.
- UP/DOWN wrap in both the list and submenus; do not assume clamping.
- A single long key packet is not reliable; repeat the `04` packet to hold.
- Raw frame streaming makes multi-key menu sequences unreliable; blind mode
  fixes it.
- The menu closes after 20 s; the cursor persists but the submenu state does
  not.
- Direct number select: the first digit jumps immediately, so a 2-digit item
  needs the second digit within the input timeout and without frame traffic.
- Use `-B` when restoring an EEPROM dump with `k5prog`; `-w` skips some
  settings blocks. The firmware rewrites the build-option bytes at `0x1FF0`
  on boot, so those two bytes will not match an older dump.
