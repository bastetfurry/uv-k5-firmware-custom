#!/usr/bin/env python3

import os
import sys
import time
import datetime
import argparse

os.environ["PYGAME_HIDE_SUPPORT_PROMPT"] = "hide"

import pygame
import serial
from serial.tools import list_ports

# Version
VERSION = '1.1'

# Serial configuration
DEFAULT_PORT = '/dev/ttyUSB0'  # Change if needed (/dev/cu.usbserial-11130)
BAUDRATE = 38400
TIMEOUT = 0.05

# Screen configuration
WIDTH, HEIGHT = 128, 64
FRAME_SIZE = 1024

# Protocol (radio -> PC)
HEADER = b'\xAA\x55'
TYPE_SCREENSHOT = b'\x01'
TYPE_DIFF = b'\x02'

# Protocol (PC -> radio key injection)
KEY_TYPE_SHORT = 0x03
KEY_TYPE_LONG = 0x04

# Key codes, matching driver/keyboard.h
KEY_CODES = {
    '0': 0, '1': 1, '2': 2, '3': 3, '4': 4,
    '5': 5, '6': 6, '7': 7, '8': 8, '9': 9,
    'MENU': 10, 'UP': 11, 'DOWN': 12, 'EXIT': 13,
    'STAR': 14, 'F': 15, 'PTT': 16, 'SIDE2': 17, 'SIDE1': 18,
}

# Keys that require --allow-ptt-side
GATED_KEYS = {'PTT', 'SIDE1', 'SIDE2'}

# On-screen keypad, four columns per full row
KEYPAD_ROWS = [
    ['1', '2', '3', 'MENU'],
    ['4', '5', '6', 'UP'],
    ['7', '8', '9', 'DOWN'],
    ['STAR', '0', 'F', 'EXIT'],
    ['PTT', 'SIDE1', 'SIDE2'],
]

KEYPAD_BG = (24, 24, 24)
KEY_BG = (64, 64, 64)
KEY_FG = (240, 240, 240)
KEY_DISABLED_BG = (40, 40, 40)
KEY_DISABLED_FG = (120, 120, 120)
KEY_PTT_BG = (150, 40, 40)
KEY_BORDER = (120, 120, 120)

KEYPAD_PAD = 6
KEYPAD_BTN_H = 30
KEYPAD_HINT_H = 24

# Framebuffer
framebuffer = bytearray([0] * FRAME_SIZE)
frame_buffer = b''


COLOR_SETS = {  # {key: (name, foreground, background)}
    "g": ("Grey", pygame.Color(0, 0, 0), pygame.Color(202, 202, 202)),
    "o": ("Orange", pygame.Color(0, 0, 0), pygame.Color(255, 193, 37)),
    "b": ("Blue", pygame.Color(0, 0, 0), pygame.Color(28, 134, 228)),
    "w": ("White", pygame.Color(0, 0, 0), pygame.Color(255, 255, 255)),
}

DEFAULT_COLOR = "g"  # Must be a key of "COLOR_SETS"


def send_keepalive(ser: serial.Serial):
    # Send keepalive frame
    try:
        ser.write(b'\x55\xAA\x00\x00')  # Keepalive frame
    except serial.SerialException:
        pass


def send_key(ser: serial.Serial, key: str, long: bool = False):
    """Send a short or long key press to the radio.

    Firmware protocol: AA 55 03 <key> (short), AA 55 04 <key> (long).
    The firmware holds the injected key for a few polls and then releases it.
    """
    code = KEY_CODES[key]
    frame = bytes((0xAA, 0x55, KEY_TYPE_LONG if long else KEY_TYPE_SHORT, code))
    ser.write(frame)


def read_frames(ser: serial.Serial) -> bool:
    """Read all complete frames available, update the global framebuffer.

    Buffered parsing avoids one serial read per byte, which made the initial
    full-frame refresh very slow.
    """
    global framebuffer, frame_buffer
    try:
        data = ser.read(4096)
    except serial.SerialException:
        print("[!] Your USB serial cable is probably being used by another application such as Chirp or Chrome.")
        sys.exit(1)
    if data:
        frame_buffer += data

    changed = False
    while True:
        i = frame_buffer.find(HEADER)
        if i < 0:
            frame_buffer = frame_buffer[-1:] if frame_buffer else b''
            break
        frame_buffer = frame_buffer[i:]
        if len(frame_buffer) < 5:
            break
        t = frame_buffer[2:3]
        size = int.from_bytes(frame_buffer[3:5], 'big')
        if len(frame_buffer) < 5 + size:
            break
        payload = frame_buffer[5:5 + size]
        rest = frame_buffer[5 + size:]
        if rest[:1] == b'\x0A':
            rest = rest[1:]
        frame_buffer = rest

        if t == TYPE_SCREENSHOT and size == FRAME_SIZE:
            framebuffer = bytearray(payload)
            changed = True
        elif t == TYPE_DIFF and size % 9 == 0:
            framebuffer = apply_diff(framebuffer, payload)
            changed = True
    return changed


def apply_diff(framebuffer: bytearray, diff_payload: bytes) -> bytearray:
    i = 0
    while i + 9 <= len(diff_payload):
        block_index = diff_payload[i]
        i += 1
        if block_index >= 128:
            break
        framebuffer[block_index * 8 : block_index * 8 + 8] = diff_payload[i : i + 8]
        i += 8
    return framebuffer


def render_radio_surface(framebuffer: bytearray, bg_color: pygame.Color, fg_color: pygame.Color,
                         pixel_size: int, pixel_lcd: int = 0) -> pygame.Surface:
    surface = pygame.Surface((WIDTH * (pixel_size - 1), HEIGHT * pixel_size))
    surface.fill(bg_color)

    def get_bit(bit_idx):
        byte_idx = bit_idx // 8
        bit_pos = bit_idx % 8
        if byte_idx < len(framebuffer):
            return (framebuffer[byte_idx] >> bit_pos) & 0x01
        return 0

    bit_index = 0
    for y in range(HEIGHT):
        for x in range(WIDTH):
            if get_bit(bit_index):
                px = x * (pixel_size - 1)
                py = y * pixel_size
                pygame.draw.rect(surface, fg_color,
                                 (px, py, pixel_size - 1 - pixel_lcd, pixel_size - pixel_lcd))
            bit_index += 1
    return surface


def window_geometry(pixel_size: int):
    radio_w = WIDTH * (pixel_size - 1)
    radio_h = HEIGHT * pixel_size
    keypad_h = KEYPAD_PAD + len(KEYPAD_ROWS) * (KEYPAD_BTN_H + KEYPAD_PAD) + KEYPAD_HINT_H
    return radio_w, radio_h + keypad_h, radio_h


def keypad_rects(window_width: int, radio_h: int):
    button_w = (window_width - KEYPAD_PAD * 5) // 4
    rects = []
    for row_index, row in enumerate(KEYPAD_ROWS):
        total_w = len(row) * button_w + (len(row) - 1) * KEYPAD_PAD
        x0 = (window_width - total_w) // 2
        y = radio_h + KEYPAD_PAD + row_index * (KEYPAD_BTN_H + KEYPAD_PAD)
        for col_index, key in enumerate(row):
            rects.append((key, pygame.Rect(
                x0 + col_index * (button_w + KEYPAD_PAD), y, button_w, KEYPAD_BTN_H)))
    return rects


def draw_keypad(window: pygame.Surface, font: pygame.font.Font, rects,
                allow_ptt_side: bool, radio_h: int):
    window.fill(KEYPAD_BG, (0, radio_h, window.get_width(), window.get_height() - radio_h))

    for key, rect in rects:
        gated = key in GATED_KEYS and not allow_ptt_side
        if gated:
            bg = KEY_DISABLED_BG
            fg = KEY_DISABLED_FG
        elif key == 'PTT':
            bg = KEY_PTT_BG
            fg = KEY_FG
        else:
            bg = KEY_BG
            fg = KEY_FG

        pygame.draw.rect(window, bg, rect)
        pygame.draw.rect(window, KEY_BORDER, rect, 1)
        text = font.render(key, True, fg)
        window.blit(text, text.get_rect(center=rect.center))

    gate = "ON" if allow_ptt_side else "OFF"
    hint = f"left-click = short   right-click = long   |   PTT/SIDE: {gate}"
    hint_color = KEY_FG if allow_ptt_side else KEY_DISABLED_FG
    hint_surface = font.render(hint, True, hint_color)
    hint_y = window.get_height() - KEYPAD_HINT_H + 4
    window.blit(hint_surface, hint_surface.get_rect(center=(window.get_width() // 2, hint_y + 8)))


def run_viewer(args: argparse.Namespace, ser: serial.Serial):
    pixel_size = 5
    pixel_lcd = 0
    pygame.init()

    window_width, window_height, radio_h = window_geometry(pixel_size)
    window = pygame.display.set_mode((window_width, window_height))
    font = pygame.font.SysFont("monospace", 14, bold=True)
    rects = keypad_rects(window_width, radio_h)

    base_title = f"Quansheng K5Viewer v{VERSION} by F4HWN"
    pygame.display.set_caption(f"{base_title} – No data")

    fg_color, bg_color = COLOR_SETS[DEFAULT_COLOR][1:]
    radio_surface = render_radio_surface(framebuffer, bg_color, fg_color, pixel_size, pixel_lcd)
    needs_render = True
    force_render = False
    last_render = 0.0
    frame_count = 0
    frame_lost = 0
    last_time = time.monotonic()

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                raise KeyboardInterrupt
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_q:
                    raise KeyboardInterrupt
                if event.key == pygame.K_SPACE:
                    filename = datetime.datetime.now().strftime("screenshot_%Y%m%d_%H%M%S.png")
                    pygame.image.save(radio_surface, filename)
                    print(f"[✔] Screenshot saved: {filename}")
                elif event.key == pygame.K_p:
                    pixel_lcd = 1 - pixel_lcd
                    force_render = True
                elif event.key == pygame.K_i:
                    if bg_color == pygame.Color(0, 0, 0):
                        bg_color, fg_color = fg_color, pygame.Color(0, 0, 0)
                    else:
                        bg_color, fg_color = pygame.Color(0, 0, 0), bg_color
                    force_render = True
                elif event.key == pygame.K_UP:
                    if pixel_size < 12:
                        pixel_size += 1
                        window_width, window_height, radio_h = window_geometry(pixel_size)
                        window = pygame.display.set_mode((window_width, window_height))
                        rects = keypad_rects(window_width, radio_h)
                        force_render = True
                elif event.key == pygame.K_DOWN:
                    if pixel_size > 3:
                        pixel_size -= 1
                        window_width, window_height, radio_h = window_geometry(pixel_size)
                        window = pygame.display.set_mode((window_width, window_height))
                        rects = keypad_rects(window_width, radio_h)
                        force_render = True
                pressed_key = event.unicode
                if pressed_key in COLOR_SETS.keys():
                    fg_color, bg_color = COLOR_SETS[pressed_key][1:]
                    force_render = True
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button in (1, 3):
                for key, rect in rects:
                    if not rect.collidepoint(event.pos):
                        continue
                    if key in GATED_KEYS and not args.allow_ptt_side:
                        print(f"[!] {key} is gated; restart with --allow-ptt-side to enable it.")
                        break
                    try:
                        send_key(ser, key, long=(event.button == 3))
                        print(f"[>] {key} {'long' if event.button == 3 else 'short'}")
                    except serial.SerialException as e:
                        print(f"[!] Serial write failed: {e}")
                    break

        frame = read_frames(ser)
        if frame:
            needs_render = True
            frame_count += 1
            now = time.monotonic()
            if now - last_time >= 1.0:
                fps = frame_count / (now - last_time)
                pygame.display.set_caption(f"{base_title} – FPS: {fps:>04.1f}")
                frame_count = 0
                last_time = now
                frame_lost = 0
        else:
            frame_lost = min(frame_lost + 1, 50)
            if frame_lost == 50:
                pygame.display.set_caption(f"{base_title} – No data")

        now = time.monotonic()
        if force_render or (needs_render and now - last_render >= 0.05):
            radio_surface = render_radio_surface(framebuffer, bg_color, fg_color, pixel_size, pixel_lcd)
            window.fill(KEYPAD_BG)
            window.blit(radio_surface, (0, 0))
            draw_keypad(window, font, rects, args.allow_ptt_side, radio_h)
            pygame.display.flip()
            needs_render = False
            force_render = False
            last_render = now

        send_keepalive(ser)


def cmd_list_ports(args: argparse.Namespace):
    ports = list_ports.comports()
    print("Available ports:")
    for port in ports:
        if port.vid is None:  # Skipping virtual or non-USB ports
            continue
        description = " - ".join(filter(None, (port.product, port.manufacturer)))
        if description:
            print(f"- {description} : {port.device}")
        else:
            print(f"- {port.device}")


def main():
    parser = argparse.ArgumentParser(
        prog="K5Viewer",
        description="A live viewer and optional remote keypad for UV-K5 radios with F4HWN firmware",
        epilog="F4HWN repo: https://github.com/armel/uv-k5-firmware-custom"
    )
    parser.add_argument("--list-ports", action="store_true", help="list available ports and exit")
    parser.add_argument("--port", type=str, help="serial port to use (in place of 'DEFAULT_PORT')")
    parser.add_argument("--allow-ptt-side", action="store_true",
                        help="enable remote PTT and side-key injection (TX-capable)")
    parser.add_argument("--version", action="version", version=f"%(prog)s {VERSION}",
                        help="show program's version number and exit")

    args = parser.parse_args()
    if args.list_ports:
        cmd_list_ports(args)
        exit(0)
    # Running viewer
    if not args.port and not DEFAULT_PORT:
        print("Please specify the serial port to use or set 'DEFAULT_PORT', do 'k5viewer.py --help' for help")
        exit(1)
    serial_port = args.port or DEFAULT_PORT
    try:
        ser = serial.Serial(serial_port, BAUDRATE, timeout=TIMEOUT)
    except serial.SerialException as e:
        print(f"[!] Serial error: {e}")
        sys.exit(1)
    try:
        run_viewer(args, ser)
    except KeyboardInterrupt:
        print("[✔] Exiting")
        ser.close()
        pygame.quit()
        sys.exit()


if __name__ == "__main__":
    main()
