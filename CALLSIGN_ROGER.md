# Callsign roger beep (CW-ID)

Adds a roger mode that identifies the station with its callsign in Morse at
the end of a transmission.

## Behaviour

- The `Roger` menu gains a fourth value, `CW-ID`, next to `OFF`, `ROGER` and
  `MDC`. It is stored as value 3 in the existing `ROGER` byte.
- On PTT release with `Roger = CW-ID` the callsign is sent:
  - on the first keyup after power-on,
  - then on the first keyup after a ~10 minute RAM-only timer (the timer
    resets at power-off).
- The callsign is the first startup welcome line (EEPROM `0x0EB0`, set with
  CHIRP), upper-cased and reduced to `A-Z`, `0-9` and `/`. The line is cut at
  the first space, so a name or voltage string after the callsign is ignored.
- If the line is empty or has no usable character, the normal `ROGER` beep is
  played instead.
- A channel with `PTT ID = APOLLO` keeps its own end tone; the roger beep and
  the CW-ID are skipped there.

## CW format

- 800 Hz tone at 25 WPM: dot 50 ms, dash 150 ms, 50 ms element gap and a
  150 ms extra inter-character gap.
- The ID is sent while the radio is still in the end-of-TX sequence. The local
  speaker stays muted, so it is not heard on the radio itself.
- A long callsign keeps the transmitter keyed for several seconds after PTT
  release (a 16-character callsign is roughly 7-9 s). This is the main cost of
  the mode.

## Build option

`ENABLE_FEAT_F4HWN_CALLSIGN_ROGER`, default 0. With the option off the mode is
not offered and the stored value is clamped to `OFF` on load, as before.

Note: the stored `ROGER` byte keeps value 3 while the option is on. Flashing a
build with the option off turns a stored `CW-ID` into `OFF` the next time the
settings are saved.

## EEPROM

No layout change: the welcome lines stay read-only input and no new byte is
used. The `ROGER` byte at `0x0EA9` gains the value 3.

## Limitations

- Only welcome line 1 is used; line 2 is not a fallback.
- The welcome text is not editable from the radio (CHIRP only).
- The timer is RAM-only, so the first keyup after every boot identifies.
