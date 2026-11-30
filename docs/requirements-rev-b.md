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
| L-06 | External active GNSS antenna via SMA with auto-detect and short protection (Rev A circuit) | M |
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
| N-10 | Lanyard point; one-hand use with gloves | M |
| N-11 | Night readability: **not in Rev B** (owner, 2026-11-30) | – |
| N-12 | Mass ≤ 250 g incl. cell | S |
| N-13 | Operating temperature −20 to +60 °C (display: −20 to +70 °C, LD-29205C p. 18; Li-ion charging only 0 to 50 °C via NTC) | M |

### 2.3 Controls (decided)

| ID | Requirement | Prio |
| --- | --- | --- |
| U-01 | Cross (UP, DOWN, LEFT, RIGHT) as one cross-shaped cap, about 26 mm, rocking on a centre pivot over four sealed tactile switches | M |
| U-02 | Centre push on the cross (fifth switch under the pivot) | M |
| U-03 | A = OK / PWR (stays the soft-power-latch key), B = BACK | M |
| U-04 | Usable with flight and winter gloves; tactile, positive actuation | M |
| U-05 | Layout W (D-8): display portrait in the centre column; left column patch on top, then the cross; right column radio module at the top edge, then A and B; three softkeys in a row under the display. Board up to 100 x 100 mm | M |
| U-06 | Every cross, centre, A and B key on its own EXTI line; softkeys may be polled (only OK/PWR must wake the device) | M |
| U-07 | Three softkeys (SK1–SK3) in a row directly under the display, about 15 mm pitch, glove-usable; their function is labelled on the bottom edge of the screen and changes per page (e.g. page shortcuts, MARK, log start/stop) | M |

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
| K-8 | Rev A L1 patch + BGS12WN6 switch vs. L1/L5 | L1/L5 stacked patch (decided); keep the switch and the external-antenna path; the switch must pass 1176 MHz (**O**) |
| K-9 | 3.16" portrait display (76 mm tall) + control strip + patch vs. 100 x 100 mm board | Layout W (D-8) |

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
| GNSS antenna path | BGS12WN6 switch, INA180A1 sense, AO3401A feed switch | check BGS12WN6 at L5 (**O**) |
| Qwiic | JST SH J63 + SRV05-4 ESD | inside the case |

### 4.2 New or changed

| Function | Part | Key data | Status | Link |
| --- | --- | --- | --- | --- |
| Display | **Sharp LS032B7DD02**, 3.16", 336 x 536, portrait | Active area 42.672 x 68.072 mm, outline 47.02 x 76.00 x 0.705 mm, 5.5 g max, 0.127 mm pitch, reflective with slight transmission, normally white (spec LD-29205C, p. 13). 10-pin FPC: 1 SCLK, 2 SI, 3 SCS, 4 EXTCOMIN, 5 DISP, 6 VDDA, 7 VDD, 8 EXTMODE, 9 VSS, 10 VSSA: the same order as the LS027B7DH01 (table 4-1, p. 14). VDD/VDDA 4.8–5.0–5.5 V, logic high 2.7–3.0 V (p. 18). SCLK 1 MHz typ, 2 MHz max; EXTCOMIN 1–10 Hz (p. 22). 30 µW hold, 250 µW typ updating (table 6-4, p. 24). Recommended socket Panasonic AYF531035 (table 8-1, p. 38), as Rev A. Operating −20 to +70 °C. The glass is 0.705 mm thick (LS027: 1.3), so the case must support it over its whole border. Sourcing via Alibaba (owner): check for genuine, new parts on arrival | V | [Spec LD-29205C](https://d7rh5s3nxmpy4.cloudfront.net/CMP7377/files/LS032B7DD02_31Oct18_Spec_LD-29205C.pdf), [DigiKey](https://www.digikey.com/en/products/detail/sharp-microelectronics/LS032B7DD02/23349498) |
| GNSS | **u-blox NEO-F10N-00B** | L1/L5; GPS, Galileo, BeiDou (default), NavIC; 10 Hz multi-GNSS, 20 Hz single GNSS; dynamics ≤ 4 g, 500 m/s; VCC 2.7–3.6 V; 21 mA tracking, 26 mA acquisition at 3.0 V; UART only; inrush up to 100 mA (data sheet R05, tables 1–3, 13, 15, pp. 4–12). Internal SAW–LNA–SAW, passive antenna supported (integration manual R04, B.1, p. 65). **Not** pin-for-pin with NEO-M9N: no I2C/SPI, pin 14 = LNA_EN, pin 9 = VCC_RF (table 10, p. 9). GPS L5 is pre-operational and off by default (p. 4) | V | [Data sheet](https://content.u-blox.com/sites/default/files/documents/NEO-F10N_DataSheet_UBX-23002117.pdf), [Integration manual](https://content.u-blox.com/sites/default/files/documents/NEO-F10N_IntegrationManual_UBXDOC-963802114-12193.pdf) |
| GNSS antenna | **Taoglas GVLB256.A** L1/L5 stacked passive patch (decided) | 25 x 25 x 6 mm, 21 g, one feed pin (through-hole), RHCP; gain 2.09 dBi L1, 1.18 dBi L5; efficiency 53 % L1, 56 % L5; tuned on a 70 x 70 mm ground plane; −40 to +105 °C (SPE-25-8-086-C, pp. 3–7). u-blox asks for typ. 3 dBic and VSWR max 2 (IM table 29, p. 68); Taoglas gives VSWR max 3:1 | V | [Datasheet](https://www.taoglas.com/datasheets/GVLB256.A.pdf) |
| Humidity/temp | **Sensirion SHT40-AD1F** (PTFE membrane) instead of AD1B | same family; IP67 claim and footprint compatibility from secondary sources | D (**O**: datasheet v7.3) | [SHT4x datasheet](https://sensirion.com/media/documents/33FD6951/6A7C10A0/HT_DS_Datasheet_SHT4x_V7.3.pdf), [Adafruit note](https://learn.adafruit.com/adafruit-sht40-temperature-humidity-sensor/overview) |
| Keys (10: cross 4 + centre, A, B, 3 softkeys) | **C&K KSC series**, IP67 sealed SMD tactile (variant, force 1.6 N vs. 3 N, travel: **O**) | top side only; the cross cap pivots over four, the centre switch sits under the pivot | D | [C&K KSC](https://www.ckswitches.com/media/1459/ksc.pdf), [KSC4](https://www.mouser.com/datasheet/2/60/ksc4-1841222.pdf) |
| USB-C | **GCT USB4720** (16-pin USB 2.0, horizontal mid-mount, IP67, gasket) | replaces the Rev A USB-C | D (**O**) | [GCT USB4720 drawing](https://www.mouser.com/catalog/specsheets/GCT_USB4720_revB.pdf), [overview](https://www.mouser.co.uk/gct-usb4720-usb4730-connectors) |
| Cell | 1S Li-ion/LiPo with 10k NTC, **≥ 2500 mAh**, behind the board (decided); size from the case | – | – | – |
| Case vents | ePTFE: acoustic vent over the mic, protective vent at the baro hood, one pressure-equalisation vent | case parts, not board | **O** | [Gore MEMS vents](https://www.gore.com/products/gore-mems-protective-vents) |

### 4.3 Removed

| Part | Reason |
| --- | --- |
| Kailh Choc V1 + hotswap sockets (SW1–3) | not sealed, back-side parts |
| Sharp LS027B7DH01 | replaced by LS032B7DD02 (same socket and supply) |
| Taoglas SGGP.18.4.A.08 L1 patch | replaced by L1/L5 patch |
| NEO-M9N | replaced by NEO-F10N |
| J62 camera/marker socket (JST SUR) | camera and marker over BLE only |
| PSRAM (considered in the first draft) | one memory chip only |

### 4.4 Assembly

- Not assembled at JLCPCB, hand-soldered by the owner: GVLB256.A patch (through-hole feed pin) and SMA J50. Both are on the board in KiCad and the BOM, marked "DNP at assembly / hand fit".
- Everything else: JLCPCB (one or both sides, see section 6).

### 4.5 MCU pins for the new keys

Checked against DS13313 rev 5, "STM32H723xx pin/ball definition" (LQFP-100 column):

| LQFP-100 pin | Port | EXTI line | Page |
| --- | --- | --- | --- |
| 2 | PE3 | 3 | p. 57 |
| 7 | PC13 | 13 | p. 57 |
| 63 | PC6 | 6 | p. 65 |
| 82 | PD1 | 1 | p. 67 |

- **New keys:** LEFT, RIGHT, BACK and CENTRE take these four pins.
- **Kept keys:** UP stays on PE8 (EXTI8), DOWN on PE9 (EXTI9), OK/PWR on PD7 (EXTI7).
- **Softkeys:**

  | Key | LQFP-100 pin | Port | Read | Page |
  | --- | --- | --- | --- | --- |
  | SK1 | 91 | PB5 | EXTI5 | p. 70 |
  | SK2 | 77 | PA15 | EXTI15 | p. 67 |
  | SK3 | 64 | PC7 | polled (EXTI7 is taken by PD7/OK) | p. 66 |

  PB5 and PA15 were freed by removing J62 (CAM_SYNC, MARKER). PA15 resets as JTDI with JTAG on; we use SWD only, so the firmware frees it.
- **PC13:** in the backup domain with limited drive (DS13313 table 53), which is fine as a key input.
- **NEO-F10N pins:** it has no I2C or SPI, so its pins go to UART, RESET_N, TIMEPULSE (to the timer capture as before) and EXTINT. LNA_EN stays open.

## 5. Power budget (estimate, to be measured)

Navigator mode, 3.3 V rail, buck efficiency taken as 85 %. MCU current from DS13313 table 22 (p. 100): 24.5 mA at 170 MHz VOS3 up to 99 mA at 550 MHz, peripherals off.

| Consumer | Assumption | mA |
| --- | --- | --- |
| MCU | mostly 170 MHz with sleep, bursts for map redraw | about 20 |
| GNSS NEO-F10N | tracking, default 3 GNSS | 21 |
| Sensors | IMU low rate, baro, mag, SHT40 | about 2 |
| Display | 250 µW updating | < 0.1 |
| Radio | BLE connected, mostly idle | about 3 (**O**) |
| Flash, microSD reads, misc. | | about 3 |
| **Total** | | **about 50 mA at 3.3 V ≈ 53 mA from a 3.7 V cell** |

- **Navigator mode:** a 2500 mAh cell gives about 45 h, against the 16 h target (N-08).
- **Logger mode:** MCU at 550 MHz, high-rate logging, radio active, about 150 mA, so about 15 h.

## 6. Board constraints for the redesign (owner, 2026-11-30)

- Board at most **100 x 100 mm**.
- At most **4 layers**.
- Components on **one side preferred**, two sides allowed. As soon as two sides give the better board, optimise for two sides (owner, 2026-11-30).

The Rev A rules carry over:

- All SMD except the patch feed pin and the SMA, which are hand-fitted (4.4).
- No board cut-outs or slots (g-loads).
- RF keep-outs, 50 ohm GCPWG RF lines, metal clearance around the patch.
- M3 corner holes with copper rings.
- Under the display only parts low enough for the display carrier.

## 7. Owner decisions

| ID | Question | Decision (2026-11-30) |
| --- | --- | --- |
| D-1 | GNSS | NEO-F10N with the Taoglas GVLB256.A L1/L5 patch |
| D-2 | Display | Sharp LS032B7DD02 (sourced via Alibaba) |
| D-3 | Keys | sealed SMD tactile switches |
| D-4 | Night readability | none in Rev B |
| D-5 | Centre push | yes |
| D-6 | Cell | ≥ 2500 mAh, size from the case |
| D-7 | Camera/marker | BLE only; J62 removed |
| D-storage | Memory | one storage chip (the 512 MB NAND) plus microSD; no PSRAM. Not needed for speed either: the display limits the frame rate (max 10 Hz frame frequency, min 100 ms vertical interval, SCLK max 2 MHz: LD-29205C p. 22), and without automatic routing the internal 564 KB RAM suffices |
| D-display-tech | Faster display (transflective TFT) | no: stay with the Sharp memory LCD, UI designed for ≤ 10 updates/s |
| D-8 | Layout | **W** (wide, handheld-console landscape style), see below |

### D-8: layout with the 3.16" portrait display

Height check for the agreed layout, everything stacked:

| Block | Height |
| --- | --- |
| LS032 display, portrait | 76 mm |
| Control strip with a 26 mm cross | about 30 mm |
| Patch | 25 mm |
| **Total** | **about 131 mm**, more than the 100 mm allowed |

So "display on top, controls below" doesn't fit, with or without the patch. Two layouts do fit:

- **Option W (chosen): wide, handheld-console landscape style.** Display portrait in the centre column. Left column: the patch at the top, 10 mm clearance, then the cross. Right column: the radio module at the top edge, then A and B. Under the display: three softkeys (owner, 2026-11-30), which brings the board to about 100 x 100 mm.
  - Width: 26 + 47 + 26 mm ≈ 100 mm.
  - Height: 76 mm plus margins, so the board can be about 100 x 85 mm.
  - The left column (26.5 mm wide) holds the 25 mm patch.
- **Option L: display turned to landscape** (76 x 47 mm, 536 x 336 pixels) at the top, controls below.
  - Height: 47 + 30 mm = 77 mm.
  - The patch then has to sit between the cross and A/B in the bottom strip, with little clearance to the switch metal. The 23 mm left at the top is too narrow for it.
