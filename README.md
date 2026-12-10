# K5V1 — Community Firmware for the Quansheng UV-K5/K6 V1

K5V1 is a community continuation of **Armel F4HWN's v4.3** firmware for the original
Quansheng UV-K5/K6 (V1: DP32G030 + BK4819). It is **not** an official Armel
release. The code base is Armel's `feature_update_v4` plus bug fixes
backported from the actively developed UV-K1/K5V3 tree; no new features are
added. The EEPROM layout and CHIRP compatibility are unchanged from v4.3.

**K5V1 v4.4** · Apache-2.0 · UV-K5/K6 V1 only.

## Editions

| Edition | Bandscope | FM broadcast | VOX | AirCopy | K5Viewer | Notes |
|---|---|---|---|---|---|---|
| Bandscope | yes | no | no | yes | yes | spectrum / scanner |
| Broadcast | no | yes | yes | yes | yes | FM broadcast |
| RescueOps | no | no | yes | yes | yes | first responders, NOAA |
| Basic | yes (simplified) | yes | no | no | no | smallest feature set |
| Game | no | yes | no | yes | no | breakout game |

All editions fit the 60 KiB application flash; the free space per edition is
listed in the release notes.

## Flash

1. **Back up the EEPROM** (k5prog or UVTools) before changing firmware.
2. Download the packed binary for your edition from the
   [Releases](../../releases) page.
3. Flash it with [UVTools](https://armel.github.io/uvtools/) in a
   Chrome-based browser, or with k5prog.

The CHIRP driver is the dedicated F4HWN driver
([armel/uv-k5-chirp-driver](https://github.com/armel/uv-k5-chirp-driver)).
The v4.3 driver still matches this release.

## Build

The edition flag sets live in `compile-with-docker.sh` (Docker toolchain).
That script prunes unused Docker images and volumes, so run it in a dedicated
environment if other Docker state matters. A plain Makefile build works too;
use the Docker image for reproducible binaries. The project manual is in the
vendored [`wiki/Home.md`](wiki/Home.md), taken from the upstream F4HWN wiki.

## Credits

- **Armel F4HWN** — original firmware and the v4.3 release this project continues.
- **Egzumer, OneOfEleven, fagci, DualTachyon** and the upstream contributors.
- **The UV-K1/K5V3 project** — source of the backported bug fixes.
- **Donors** — the list is inherited from the original F4HWN project; see
  [DONORS.md](DONORS.md).

## License

Apache License 2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).

> Use at your own risk. A failed flash can brick the radio; keep an EEPROM
> backup and a recovery path.
