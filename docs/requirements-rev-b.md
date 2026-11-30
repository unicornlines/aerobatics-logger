# Rev B requirements: aerobatics logger + outdoor GPS navigator

Status: **draft, owner decisions of 2026-11-30 applied** (section 7).

One device, two roles:

1. **Flight logger** for aerobatics, everything Rev A does.
2. **Handheld outdoor navigator** in the class of a Garmin GPSMAP 65/65s. That product is a reference for features and performance only; nothing is copied (design, UI, names, branding).

Verification status in the tables:

- **V**: checked against the manufacturer's datasheet in this session (document, section or table and page given).
- **D**: distributor or retailer data only.
- **O**: open, still to be checked against the datasheet.

## 1. Reference: GPSMAP 65 / 65s (retailer data, D)

| Item | Value | Source |
| --- | --- | --- |
| Display | 2.6", 160 x 240, transflective colour TFT, sunlight readable | [REI](https://www.rei.com/product/188620), [T3 review](https://t3.com/reviews/garmin-gpsmap-65s-outdoor-gps) |
| GNSS | multi-band (65 and 65s) | [Bass Pro](https://www.basspro.com/shop/en/garmin-gpsmap-65-multi-band-gps-handheld-unit-3294956) |
| Sensors | 3-axis compass and barometric altimeter on the 65s only (sources disagree) | [T3 review](https://t3.com/reviews/garmin-gpsmap-65s-outdoor-gps), [Hiking Guy](https://www.hikingguy.com/hiking-gear/in-depth-garmin-gpsmap-65s-review-guide/) |
| Power | 2 x AA, about 16 h GPS mode | as above |
| Sealing | IPX7 | as above |
| Mass | about 217 g with batteries | as above |

## 2. Functional requirements

Priority: M = must, S = should, C = could.

### 2.1 Flight logger (carried over from Rev A)

| ID | Requirement | Prio |
| --- | --- | --- |
| L-01 | Log IMU (ICM-45686, ±32 g, ±4000 °/s), baro, mag, GNSS, temperature/humidity, mic-derived RPM to the soldered log flash, power-loss safe, flushed every 0.1 s | M |
| L-02 | One time base: GNSS time pulse and every sensor data-ready edge captured by one timer | M |
| L-03 | Camera start/stop and marker **over BLE only** (owner, 2026-11-30); no wired camera/marker socket | M |
| L-04 | In-flight marker also from a key press (any key, configurable) | M |
| L-05 | Backup copy of every flight to microSD; export over USB and Wi-Fi | M |
| L-06 | External active GNSS antenna via SMA with auto-detect and short protection (Rev A circuit); it takes over from the internal antenna when plugged in | M |
| L-07 | Static-port option for the barometer (hose barb on the sealed hood) | M |
| L-08 | Qwiic expansion (airspeed sensor etc.), inside the case | S |
| L-09 | Cockpit mount (existing dovetail concept) | M |

### 2.2 Navigator (new)

| ID | Requirement | Prio |
| --- | --- | --- |
| N-01 | Offline vector maps (e.g. OpenStreetMap-derived) stored on microSD, rendered on the device | M |
| N-02 | Waypoints, tracks, routes, track-back, go-to with bearing/distance | M |
| N-02a | Point-to-point navigation to entered coordinates; optional snapping of a planned line or the position to a mapped road/trail. No automatic road routing (owner, 2026-11-30) | M / C (snap) |
| N-03 | Tilt-compensated electronic compass (BMM350 + IMU), usable when stationary | M |
| N-04 | Barometric altimeter fused with GNSS altitude, auto-calibration; barometer trend and storm alert | M |
| N-05 | Trip computer, odometer, sun/moon times, area measurement | S |
| N-06 | GPX import/export over USB mass storage and over BLE to a phone app | M |
| N-07 | Multi-band GNSS (L1 + L5) | M |
| N-08 | Battery life ≥ 16 h in navigator mode (track recording at 1 s, display updating) | M |
| N-09 | IPX7 (1 m water, 30 min) for the whole device incl. vents, USB, SMA, SD door | M |
| N-10 | Lanyard point; **one-hand use** (portrait, thumb on the cross and softkeys) with gloves | M |
| N-11 | Night readability: not fitted in Rev B; the board carries a **front-light option** (DNP, hand-solderable), see 4.2 and 4.4 | C |
| N-12 | Mass ≤ 250 g incl. cell | S |
| N-13 | Operating temperature −20 to +60 °C (display: −20 to +70 °C, LD-29205C p. 18; Li-ion charging only 0 to 50 °C via NTC) | M |

### 2.3 Controls (decided)

| ID | Requirement | Prio |
| --- | --- | --- |
| U-01 | Cross (UP, DOWN, LEFT, RIGHT) as one cross-shaped cap, about 26 mm, rocking on a centre pivot over four sealed tactile switches, centred at the bottom of the face under the softkeys | M |
| U-02 | Centre push = **OK**: a separate raised cap, about 10–12 mm, decoupled from the cross so it can be pressed straight with gloves | M |
| U-03 | Three softkeys (SK1–SK3) in a row directly under the display, about 15 mm pitch, glove-usable; function labelled on the bottom edge of the screen, changes per page. **BACK** is a softkey function (SK1 by default); LEFT also goes back in menus and lists | M |
| U-04 | **Power key on the side edge**, recessed against accidental presses; it is the Rev A soft-power-latch key (VSYS to PWR_KEY, read on PD7) | M |
| U-05 | No A/B keys (owner, 2026-11-30) | – |
| U-06 | Usable with flight and winter gloves; tactile, positive actuation | M |
| U-07 | Layout: portrait, one hand. Top to bottom: display, softkeys, cross. The internal GNSS antenna sits in the top of the case, off the board. Screen content can be rotated in software (e.g. for a sideways cockpit mount) | M |
| U-08 | Cross, centre and power key on their own EXTI lines; softkeys may be polled (only the power key must wake the device) | M |

## 3. Conflicts and resolutions

| # | Conflict | Resolution |
| --- | --- | --- |
| K-1 | GNSS rate: NEO-M9N logs up to 25 Hz (Rev A); NEO-F10N gives 10 Hz with three GNSS, 20 Hz GPS-only | Accepted with the L1/L5 antenna. The IMU carries the high-rate motion; in flight optionally GPS-only for 20 Hz |
| K-2 | Dynamics: u-blox specifies ≤ 4 g (airborne model) for NEO-M9N and NEO-F10N alike | No change versus Rev A; the IMU bridges fixes lost in high-g figures |
| K-3 | Vented sensor chamber, mic port, baro port vs. IPX7 | SHT40-AD1F (PTFE membrane); mic and baro behind ePTFE vents in the case; one ePTFE pressure-equalisation vent for the case (mandatory: altitude changes in the aircraft) |
| K-4 | Choc keys and hotswap sockets on the back vs. IPX7 and one-sided placement | Sealed SMD tactile switches (IP67), top side only (decided) |
| K-5 | USB-C: IP67 receptacle needed, and USB data is used (MSC, firmware) | 16-pin IP67 USB 2.0 receptacle (GCT USB4720 family); the 6-pin USB4715 is charge-only and therefore out |
| K-6 | microSD and SMA vs. IPX7 | microSD behind a gasketed door; SMA with an O-ring bulkhead and a tethered cap |
| K-7 | Map rendering with one memory chip only (owner: one storage chip, microSD as the extension) | No PSRAM. Maps stream from microSD; rendering works in the 564 KB internal RAM (the 336 x 536 1-bit frame buffer is 22.5 KB). Firmware risk accepted |
| K-8 | Rev A on-board L1 patch + BGS12WN6 switch vs. L1/L5 | L1/L5 active antenna in the case on a U.FL cable (D-1); keep the switch and the external SMA path; the switch must pass 1176 MHz (**O**) |
| K-9 | 3.16" portrait display + keys + antenna vs. 100 x 100 mm board | The display (FPC) and the antenna (U.FL cable) are not on the board; the board only has to reach under the keys and hold the electronics. Board as small as possible (D-8) |
| K-10 | Active antenna gain 28 ± 3 dB vs. NEO-F10N default limit of 25 dB external gain | Firmware sets the receiver to low-gain mode (CFG-HW-RF_LNA_MODE), allowed up to 35 dB (integration manual R04, 4.3.1, p. 51) |
| K-11 | Antenna tuned on a 70 x 70 mm ground plane vs. no board under it | Ground plane in the case lid (copper foil or thin plate, about 60–70 mm); the case design carries it (**O**: verify reception in the case) |

## 4. Components

### 4.1 Kept from Rev A

All verified in `hardware/README.md`; Rev B keeps the circuits unless noted.

| Function | Part | Note |
| --- | --- | --- |
| MCU | ST STM32H723VGT6 (LQFP-100) | stays: without PSRAM and the camera socket the free pins cover the new keys, see 4.4 |
| IMU | TDK ICM-45686 | |
| Barometer | Bosch BMP390 | sealed hood, ePTFE vent in the case |
| Magnetometer | Bosch BMM350 + AP2112K-1.8 | keep away from buck, cell and inductors |
| Microphone | ST MP34DT06J (top port) | case acoustic vent |
| Storage | GigaDevice GD5F4GM8UE 512 MB SPI NAND (OCTOSPI1 quad) | **the only memory chip** (owner). Flight logs and track logs; maps and backups go to microSD |
| microSD | Hirose DM3AT | maps, backup, export; behind the sealed door |
| Radio | Espressif ESP32-C6-MINI-1 | BLE phone app, camera and marker, Wi-Fi download |
| LCD supply | TPS61222 5 V boost + Panasonic AYF531035 FPC socket | the new display uses the same socket and supply, see 4.2 |
| Charger | TI BQ24074 | |
| Cell protection | TI BQ29700 + 2 x AO3400A, Littelfuse 0466003 fuse | |
| Buck | TI TPS62130 | |
| Power latch | BAT54C/BAT54W network | |
| GNSS antenna path | BGS12WN6 switch, INA180A1 sense, AO3401A feed switch | check BGS12WN6 at L5 (**O**); the internal antenna branch also needs a bias feed now, see 4.2 |
| Qwiic | JST SH J63 + SRV05-4 ESD | inside the case |

### 4.2 New or changed

| Function | Part | Key data | Status | Link |
| --- | --- | --- | --- | --- |
| Display | **Sharp LS032B7DD02**, 3.16", 336 x 536, portrait | Active area 42.672 x 68.072 mm, outline 47.02 x 76.00 x 0.705 mm, 5.5 g max, 0.127 mm pitch, reflective with slight transmission, normally white (spec LD-29205C, p. 13). 10-pin FPC: 1 SCLK, 2 SI, 3 SCS, 4 EXTCOMIN, 5 DISP, 6 VDDA, 7 VDD, 8 EXTMODE, 9 VSS, 10 VSSA: the same order as the LS027B7DH01 (table 4-1, p. 14). VDD/VDDA 4.8–5.0–5.5 V, logic high 2.7–3.0 V (p. 18). SCLK 1 MHz typ, 2 MHz max; EXTCOMIN 1–10 Hz (p. 22). 30 µW hold, 250 µW typ updating (table 6-4, p. 24). Recommended socket Panasonic AYF531035 (table 8-1, p. 38), as Rev A. Operating −20 to +70 °C. The glass is 0.705 mm thick (LS027: 1.3), so the case must support it over its whole border. Sourcing via Alibaba (owner): check for genuine, new parts on arrival | V | [Spec LD-29205C](https://d7rh5s3nxmpy4.cloudfront.net/CMP7377/files/LS032B7DD02_31Oct18_Spec_LD-29205C.pdf), [DigiKey](https://www.digikey.com/en/products/detail/sharp-microelectronics/LS032B7DD02/23349498) |
| GNSS | **u-blox NEO-F10N-00B** | L1/L5; GPS, Galileo, BeiDou (default), NavIC; 10 Hz multi-GNSS, 20 Hz single GNSS; dynamics ≤ 4 g, 500 m/s; VCC 2.7–3.6 V; 21 mA tracking, 26 mA acquisition at 3.0 V; UART only; inrush up to 100 mA (data sheet R05, tables 1–3, 13, 15, pp. 4–12). Internal SAW–LNA–SAW, passive antenna supported (integration manual R04, B.1, p. 65). **Not** pin-for-pin with NEO-M9N: no I2C/SPI, pin 14 = LNA_EN, pin 9 = VCC_RF (table 10, p. 9). GPS L5 is pre-operational and off by default (p. 4) | V | [Data sheet](https://content.u-blox.com/sites/default/files/documents/NEO-F10N_DataSheet_UBX-23002117.pdf), [Integration manual](https://content.u-blox.com/sites/default/files/documents/NEO-F10N_IntegrationManual_UBXDOC-963802114-12193.pdf) |
| GNSS antenna (internal) | **Abracon APARC2511X-SG3L5**, L1/L5 active stacked patch, mounted in the top of the case, 100 mm Ø1.13 mm cable to a **U.FL socket** on the board | 25 x 25 x 11.6 mm, 18.4 g; LNA gain 27–28 ± 3 dB, noise figure 0.94–1.16 dB; supply 2.7–3.3–5.0 V, 10 mA at 3.3 V; average efficiency 75 % (L1), 37 % (L5), peak gain 4.7 / 1.7 dBic on a 70 x 70 mm ground plane; −40 to +85 °C (datasheet rev. 08-27-25, p. 3). Chosen over Taoglas AGVLB.25A, AGVLB208.A and AGVLB356.A for its noise figure, current and size | V (stock: **O**) | [Datasheet](https://abracon.com/datasheets/APARC2511X-SG3L5.pdf) |
| Internal antenna bias | DC feed on the U.FL branch (bias tee), switched off in receiver standby and protected against a short, e.g. per u-blox IM R04 B.2 (LNA_EN-controlled supply, current limit) | 3.3 V, about 10 mA | **O** (design by Fable) | [Integration manual](https://content.u-blox.com/sites/default/files/documents/NEO-F10N_IntegrationManual_UBXDOC-963802114-12193.pdf) |
| U.FL socket | I-PEX MHF I / U.FL receptacle, JLCPCB-assembled | – | **O** (part by Fable) | – |
| Front light option (DNP) | Low-side MOSFET (SOT-23) + resistors (≥ 0603, preferably 0805) + 2-pin LED connector, PWM from PB5 (TIM3_CH2). Fits an edge-lit front-light film bonded on the display, e.g. FLEx Lighting / Azumo for Sharp reflective displays | LED current a few mA at night brightness (**O**) | **O** (front-light part not chosen) | [FLEx/Azumo front light](https://www.digikey.nl/nl/product-highlight/f/flex-lighting/front-light-panel-for-sharp-reflective-displays) |
| Humidity/temp | **Sensirion SHT40-AD1F** (PTFE membrane) instead of AD1B | same family; IP67 claim and footprint compatibility from secondary sources | D (**O**: datasheet v7.3) | [SHT4x datasheet](https://sensirion.com/media/documents/33FD6951/6A7C10A0/HT_DS_Datasheet_SHT4x_V7.3.pdf), [Adafruit note](https://learn.adafruit.com/adafruit-sht40-temperature-humidity-sensor/overview) |
| Keys (9: cross 4, centre, 3 softkeys, side power key) | **C&K KSC series**, IP67 sealed SMD tactile (variant, force 1.6 N vs. 3 N, travel: **O**) | face keys on the board's front; the cross cap pivots over four, the centre switch sits under the pivot; the power key is side-actuated or reached through the case side (**O**) | D | [C&K KSC](https://www.ckswitches.com/media/1459/ksc.pdf), [KSC4](https://www.mouser.com/datasheet/2/60/ksc4-1841222.pdf) |
| USB-C | **GCT USB4720** (16-pin USB 2.0, horizontal mid-mount, IP67, gasket) | replaces the Rev A USB-C | D (**O**) | [GCT USB4720 drawing](https://www.mouser.com/catalog/specsheets/GCT_USB4720_revB.pdf), [overview](https://www.mouser.co.uk/gct-usb4720-usb4730-connectors) |
| Cell | 1S Li-ion/LiPo with 10k NTC, **≥ 2500 mAh**, behind the board (decided); size from the case | – | – | – |
| Case vents | ePTFE: acoustic vent over the mic, protective vent at the baro hood, one pressure-equalisation vent | case parts, not board | **O** | [Gore MEMS vents](https://www.gore.com/products/gore-mems-protective-vents) |

### 4.3 Removed

| Part | Reason |
| --- | --- |
| Kailh Choc V1 + hotswap sockets (SW1–3) | not sealed, back-side parts |
| Sharp LS027B7DH01 | replaced by LS032B7DD02 (same socket and supply) |
| Taoglas SGGP.18.4.A.08 L1 patch | replaced by the internal L1/L5 active antenna in the case |
| Taoglas GVLB256.A (first Rev B choice) | antenna moved off the board (U.FL), see D-1 |
| A / B keys | owner, 2026-11-30: OK on the centre push, BACK on a softkey, power on the side |
| NEO-M9N | replaced by NEO-F10N |
| J62 camera/marker socket (JST SUR) | camera and marker over BLE only |
| PSRAM (considered in the first draft) | one memory chip only |

### 4.4 Assembly and DNP parts

- **Hand-fitted by the owner, not assembled at JLCPCB:** SMA J50. It is on the board in KiCad and the BOM, marked "DNP at assembly / hand fit".
- **Front-light option:** all its parts are DNP (Do Not Populate): footprints on the board, left off at assembly, fitted by hand when needed. Rules for every DNP part:
  - packages that can be soldered with a fine iron tip: SOT-23 for transistors, resistors and capacitors 0805 (at least 0603), connectors SMD with large pads or through-hole;
  - no leadless packages (QFN, DFN, WLCSP);
  - room around them for the iron, and a clear silkscreen label.
- **Internal antenna:** plugs into the U.FL socket; nothing to solder.
- **Everything else:** JLCPCB, one or both sides (section 6).

### 4.5 MCU pins for keys and front light

Checked against DS13313 rev 5: "STM32H723xx pin/ball definition" (LQFP-100 column) and table 8 "pin alternate functions".

| Function | LQFP-100 pin | Port | Read / use | Page |
| --- | --- | --- | --- | --- |
| UP | as Rev A | PE8 | EXTI8 | – |
| DOWN | as Rev A | PE9 | EXTI9 | – |
| LEFT | 2 | PE3 | EXTI3 | p. 57 |
| RIGHT | 7 | PC13 | EXTI13 | p. 57 |
| CENTRE (OK) | 63 | PC6 | EXTI6 | p. 65 |
| Power key (side) | as Rev A | PD7 (PWR_BTN) | EXTI7 | – |
| SK1 | 77 | PA15 | EXTI15 | p. 67 |
| SK2 | 82 | PD1 | EXTI1 | p. 67 |
| SK3 | 64 | PC7 | polled (EXTI7 is taken by PD7) | p. 66 |
| Front light PWM (DNP option) | 91 | PB5 | TIM3_CH2 (AF2) | p. 70, table 8 p. 75 |

- **Freed:** PB5 and PA15 were freed by removing J62 (CAM_SYNC, MARKER).
- **PA15:** resets as JTDI with JTAG on. We use SWD only, so the firmware frees it.
- **PC13:** in the backup domain with limited drive (DS13313 table 53), which is fine as a key input.
- **TIM3:** free since the camera-sync output is gone. TIM2 stays reserved for timestamp capture.
- **NEO-F10N:** UART, RESET_N, TIMEPULSE (to the timer capture as before), EXTINT. LNA_EN may control the internal antenna bias (4.2).

## 5. Power budget (estimate, to be measured)

Navigator mode, 3.3 V rail, buck efficiency taken as 85 %. MCU current from DS13313 table 22 (p. 100): 24.5 mA at 170 MHz VOS3 up to 99 mA at 550 MHz, peripherals off.

| Consumer | Assumption | mA |
| --- | --- | --- |
| MCU | mostly 170 MHz with sleep, bursts for map redraw | about 20 |
| GNSS NEO-F10N | tracking, default 3 GNSS | 21 |
| Internal active antenna | Abracon LNA at 3.3 V | 10 |
| Sensors | IMU low rate, baro, mag, SHT40 | about 2 |
| Display | 250 µW updating | < 0.1 |
| Radio | BLE connected, mostly idle | about 3 (**O**) |
| Flash, microSD reads, misc. | | about 3 |
| **Total** | | **about 60 mA at 3.3 V ≈ 63 mA from a 3.7 V cell** |

- **Navigator mode:** a 2500 mAh cell gives about 40 h, against the 16 h target (N-08). The front light, if fitted and on, adds a few mA.
- **Logger mode:** MCU at 550 MHz, high-rate logging, radio active, about 150 mA, so about 15 h.

## 6. Board constraints for the redesign (owner, 2026-11-30)

- Board at most **100 x 100 mm**, and **as small as possible**: the less PCB area the better.
- At most **4 layers**.
- Components on **one side preferred**, two sides allowed. As soon as two sides give the better board, optimise for two sides.
- The display (FPC) and the internal antenna (U.FL cable) are not on the board. The board must reach under the face keys (cross with centre, three softkeys) and hold the FPC socket where the display's FPC reaches it within Sharp's bending rules (LD-29205C p. 38 ff.).

The Rev A rules carry over:

- All SMD except the SMA (hand-fitted) and the DNP front-light parts (4.4).
- No board cut-outs or slots (g-loads).
- RF keep-outs, 50 ohm GCPWG RF lines.
- Radio module antenna at a board edge with nothing metal (display, battery) over it.
- M3 mounting holes with copper rings.
- Where the board sits under the display, only parts low enough for the display carrier.

## 7. Owner decisions

| ID | Question | Decision (2026-11-30) |
| --- | --- | --- |
| D-1 | GNSS | NEO-F10N; internal L1/L5 active antenna Abracon APARC2511X-SG3L5 in the case on U.FL (replaces the on-board Taoglas GVLB256.A); external SMA kept |
| D-2 | Display | Sharp LS032B7DD02 (sourced via Alibaba) |
| D-3 | Keys | sealed SMD tactile switches |
| D-4 | Night readability | none fitted in Rev B; front-light option on the board as hand-solderable DNP parts |
| D-5 | Centre push | yes |
| D-6 | Cell | ≥ 2500 mAh, size from the case |
| D-7 | Camera/marker | BLE only; J62 removed |
| D-storage | Memory | one storage chip (the 512 MB NAND) plus microSD; no PSRAM. Not needed for speed either: the display limits the frame rate (max 10 Hz frame frequency, min 100 ms vertical interval, SCLK max 2 MHz: LD-29205C p. 22), and without automatic routing the internal 564 KB RAM suffices |
| D-display-tech | Faster display (transflective TFT), OLED, larger Sharp panels | no: stay with the LS032 (most pixels in Sharp's memory LCD range; OLED fails in sunlight and on power; LS044 4.4" has only 320 x 240). UI designed for ≤ 10 updates/s |
| D-8 | Layout | portrait, one hand: display, softkeys, cross; antenna in the case top; power key on the side; no A/B. Board as small as possible, ≤ 100 x 100 mm. (Layout W, two-handed, was dropped.) |
| D-9 | A/B keys | dropped: OK = centre push, BACK = softkey, power = side key |
