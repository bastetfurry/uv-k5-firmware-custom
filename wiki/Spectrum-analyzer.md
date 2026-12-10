# Spectrum Sweep screen
Press `F` + `5 NOAA` to turn on the **Spectrum analyzer**.<br>
The current VFO/Memory frequency will be the **_center frequency_** of the spectrum sweep

![Spectrum Analyzer](https://github.com/user-attachments/assets/89020660-e3aa-472f-a1c8-43d0ef4fe7be)

Spectrum analyzer can also be used with [**ScnRng** mode](Radio-operation.md#scan-frequency-range-function)<br>
NOTE: in this mode blacklist is limited to 15 frequecies

##  Button functions
* `1` / `7` - increases/decreases frequency step between consecutive bars
* `4` - toggles the number of bars (channels) in the graph
* `2` / `8` - increases/decreases frequency step size by which the graph is scrolled with UP/DOWN buttons
* `5` - shows a frequency input box for lower sweep frequency (value in **MHz**, `*` - decimal point)
* `3` / `9` - increases/decreases maximum dB value (vertical scale)
* `6` - toggles receiver bandwidth
* `*` / `F` - increases/decreases squelch level
* `0` - toggles modulation type (FM / AM / USB)
* `Side button 1️⃣` - excludes current frequency from the spectrum scan
* `Side button 2️⃣` - toggles backlight
* `EXIT` - exits to a previous screen/function
* `PTT` - switches screen to _**detail monitoring**_ of last received frequency (_see below_)

# Detail Monitor screen
![LNA](https://github.com/user-attachments/assets/2488cf36-5ec7-47ce-84a5-d1240c017d1f)

##  Button functions
* `M` - Scrolls through the parameters displayed at the bottom of the screen which can be adjusted with `UP` and `DOWN` buttons
   * LNAs - Short Low Noise Amplifier
   * LNA - Low Noise Amplifier
   * VGA - Variable Gain Amplifier (_PGA - Programmable Gain Amplifier on old versions < 4.1_)
   * BPF - Band Pass Filter (_IF - Intermediate Frequency on old versions < 4.1_)

* `EXIT` - exits to the previous screen of the spectrum analyzer

> [!IMPORTANT]
> So starting from version 4.1, VGA (Variable Gain Amplifier) replaces the previously used PGA (Programmable Gain Amplifier), and BPF (Band Pass Filter) replaces IF (Intermediate Frequency).
> In particular, the term IF was incorrect — it is indeed a band-pass filter, not an intermediate frequency.

# Documentation
* 🇺🇸 Spectrum Analyzer Guide
[QuanSheng.UV.K5.Spectrum.analyzer.guide.EN.pdf](https://github.com/egzumer/uv-k5-firmware-custom/files/13242741/QuanSheng.UV.K5.Spectrum.analyzer.guide.EN.pdf), thank you José 🙏🏻 
* 🇫🇷 Guide de l'Analyseur de Spectre
[QuanSheng.UV_K5.Bandscope_F4HWN_v4.0.guide.FR.pdf](https://github.com/user-attachments/files/19721932/QuanSheng.UV_K5.Bandscope_F4HWN_v4.0.guide.FR.pdf), merci Stéphane 🙏🏻

