# Rev B requirements: aerobatics logger + outdoor GPS navigator

Status: **draft for owner review** (2026-11-30). Nothing here is final until the decisions in section 7 are made.

One device, two roles:

1. **Flight logger** for aerobatics, everything Rev A does.
2. **Handheld outdoor navigator** in the class of a Garmin GPSMAP 65/65s. That product is a reference for features and performance only; nothing is copied (design, UI, names, branding).

Verification status in the tables: **V** = checked against the manufacturer's datasheet in this session (section and page given), **D** = distributor or retailer data only, **O** = open, still to be checked against the datasheet.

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
| L-02 | One time base: GNSS PPS and every sensor data-ready edge captured by one timer | M |
| L-03 | Camera sync out and marker in (wired, J62 type) | M |
| L-04 | Camera start/stop over BLE | S |
| L-05 | Backup copy of every flight to microSD; export over USB and Wi-Fi | M |
| L-06 | External active GNSS antenna via SMA with auto-detect and short protection (Rev A circuit) | M |
| L-07 | Static-port option for the barometer (hose barb on the sealed hood) | M |
| L-08 | Qwiic expansion (airspeed sensor etc.) | S |
| L-09 | Cockpit mount (existing dovetail concept) | M |

### 2.2 Navigator (new)

| ID | Requirement | Prio |
| --- | --- | --- |
| N-01 | Offline vector maps (e.g. OpenStreetMap-derived) stored on microSD, rendered on the device | M |
| N-02 | Waypoints, tracks, routes, track-back, go-to with bearing/distance | M |
| N-03 | Tilt-compensated electronic compass (BMM350 + IMU), usable when stationary | M |
| N-04 | Barometric altimeter fused with GNSS altitude, auto-calibration; barometer trend and storm alert | M |
| N-05 | Trip computer, odometer, sun/moon times, area measurement | S |
| N-06 | GPX import/export over USB mass storage and over BLE to a phone app | M |
| N-07 | Multi-band GNSS (L1 + L5) for accuracy near cliffs, forest, buildings | M |
| N-08 | Battery life ≥ 16 h in navigator mode (track recording at 1 s, display updating) | M |
| N-09 | IPX7 (1 m water, 30 min) for the whole device incl. vents, USB, SMA, SD door | M |
| N-10 | Lanyard point; one-hand use with gloves | M |
| N-11 | Readable at night | S, see D-4 |
| N-12 | Mass ≤ 250 g incl. cell | S |
| N-13 | Operating temperature −20 to +60 °C (display limit −20 to +70 °C per Rev A data; Li-ion charging only 0 to 50 °C via NTC) | M |

### 2.3 Controls (decided)

| ID | Requirement | Prio |
| --- | --- | --- |
| U-01 | Cross (UP, DOWN, LEFT, RIGHT) as one cross-shaped cap, about 26 mm, rocking on a centre pivot over four switches | M |
| U-02 | A = OK / PWR (stays the soft-power-latch key), B = BACK | M |
| U-03 | Usable with flight and winter gloves; tactile, positive actuation | M |
| U-04 | Layout: display on top, cross bottom-left, A/B bottom-right on a diagonal | M |
| U-05 | Centre push on the cross | C, see D-5 |
| U-06 | Every key on its own EXTI line | M |

## 3. Conflicts and resolutions

| # | Conflict | Proposed resolution |
| --- | --- | --- |
| K-1 | GNSS rate: NEO-M9N logs up to 25 Hz (Rev A); NEO-F10N gives 10 Hz with three GNSS, 20 Hz GPS-only | IMU carries the high-rate motion; GNSS at 10 Hz is enough for position. In flight optionally GPS-only for 20 Hz. **Owner decision D-1** |
| K-2 | Dynamics: u-blox specifies ≤ 4 g (airborne model) for NEO-M9N and NEO-F10N alike | No change versus Rev A; fixes may drop during high-g figures, the IMU bridges the gap. Not a new risk |
| K-3 | Vented sensor chamber, mic port, baro port vs. IPX7 | SHT40 with factory PTFE membrane (SHT40-AD1F); mic and baro behind ePTFE vents in the case; one ePTFE pressure-equalisation vent for the case (mandatory: altitude changes in the aircraft) |
| K-4 | Choc keys and hotswap sockets on the back vs. IPX7 and one-sided placement | Sealed SMD tactile switches (IP67) under printed caps, all on the top side. **D-3** |
| K-5 | USB-C: IP67 receptacle needed, and USB data is used (MSC, firmware) | 16-pin IP67 USB 2.0 receptacle (GCT USB4720 family); the 6-pin USB4715 is charge-only and therefore out |
| K-6 | microSD and SMA vs. IPX7 | microSD behind a gasketed door; SMA with an O-ring bulkhead and a tethered cap |
| K-7 | Memory LCD has no backlight vs. night use | **D-4** |
| K-8 | Map rendering vs. 564 KB internal RAM | External PSRAM on the second Octo-SPI; needs the LQFP-144 package (pins). See 4.2 |
| K-9 | Cockpit mount vs. handheld | The case carries both: dovetail on the back, lanyard eyelet, rubber edges |
| K-10 | Rev A L1 patch + BGS12WN6 switch vs. L1/L5 | L1/L5 stacked patch; keep the switch and the external-antenna path (the switch must pass 1176 MHz, **O**) |

## 4. Components

### 4.1 Kept from Rev A

All of these are verified in `hardware/README.md`; Rev B keeps the circuits unless noted.

| Function | Part | Note |
| --- | --- | --- |
| IMU | TDK ICM-45686 | |
| Barometer | Bosch BMP390 | sealed hood, now with ePTFE vent in the case |
| Magnetometer | Bosch BMM350 + AP2112K-1.8 | keep away from buck, cell and speaker/buzzer |
| Microphone | ST MP34DT06J (top port) | case acoustic vent |
| Log flash | GigaDevice GD5F4GM8UE 512 MB (OCTOSPI1 quad) | |
| microSD | Hirose DM3AT | maps + backup; behind the sealed door |
| Radio | Espressif ESP32-C6-MINI-1 | BLE phone app, camera control, Wi-Fi download |
| Display | Sharp LS027B7DH01, 2.7", 400 x 240, + TPS61222 5 V boost, AYF531035 socket | baseline; alternative in **D-2** |
| Charger | TI BQ24074 | cell size changes the 1 A step, see 4.2 |
| Cell protection | TI BQ29700 + 2 x AO3400A, Littelfuse 0466003 fuse | |
| Buck | TI TPS62130 | |
| Power latch | BAT54C/BAT54W network | |
| GNSS antenna path | BGS12WN6 switch, INA180A1 sense, AO3401A feed switch, edge SMA Samtec SMA-J-P-H-ST-EM1 | check BGS12WN6 at L5 (**O**) |
| Camera/marker | JST SUR J62 + SRV05-4 | inside the case; cable through a sealed grommet |
| Qwiic | JST SH J63 | inside the case |

### 4.2 New or changed

| Function | Part | Key data | Status | Link |
| --- | --- | --- | --- | --- |
| MCU | **STM32H723ZGT6** (LQFP-144, 20 x 20 mm) instead of VGT6 (LQFP-100) | same family: 550 MHz, 1 MB flash, 564 KB RAM, 2 x Octo-SPI with XiP, up to 114 I/O (DS13313 rev 5, p. 1). Run current 24.5 mA at 170 MHz (VOS3) to 99 mA at 550 MHz, peripherals off (table 22, p. 100). Reason: Rev A has 10 free pins; keys (3–4) + PSRAM (6–11) do not fit | V | [DS13313](https://www.st.com/resource/en/datasheet/stm32h723zg.pdf) |
| GNSS | **u-blox NEO-F10N-00B** | L1/L5; GPS, Galileo, BeiDou (default), NavIC; 10 Hz multi-GNSS, 20 Hz single GNSS; dynamics ≤ 4 g, 500 m/s; VCC 2.7–3.6 V; 21 mA tracking, 26 mA acquisition at 3.0 V (default config); UART only; inrush up to 100 mA (data sheet R05, tables 1–3, 13, 15, pp. 4–12). Internal SAW–LNA–SAW, passive antenna supported (integration manual R04, B.1, p. 65). **Not** pin-for-pin with NEO-M9N: same NEO 24-pin form factor, but no I2C/SPI, pin 14 = LNA_EN, VCC_RF on pin 9 (table 10, p. 9) | V | [Data sheet](https://content.u-blox.com/sites/default/files/documents/NEO-F10N_DataSheet_UBX-23002117.pdf), [Integration manual](https://content.u-blox.com/sites/default/files/documents/NEO-F10N_IntegrationManual_UBXDOC-963802114-12193.pdf) |
| GNSS antenna | **Taoglas GVLB256.A** L1/L5 stacked passive patch | 25 x 25 x 6 mm, 21 g, single pin feed (through-hole pin), RHCP; gain 2.09 dBi L1, 1.18 dBi L5; efficiency 53 % L1, 56 % L5; tuned on a 70 x 70 mm ground plane; −40 to +105 °C (SPE-25-8-086-C, pp. 3–7). u-blox asks for a passive element with typ. 3 dBic and VSWR max 2 (IM table 29, p. 68); the Taoglas spec gives VSWR max 3:1, so expect some margin loss | V | [Datasheet](https://www.taoglas.com/datasheets/GVLB256.A.pdf) |
| PSRAM (map rendering) | **AP Memory APS6408L-3OBM** (64 Mbit, octal, **3.3 V**, 133 MHz) on OCTOSPI2. Not the 1.8 V APS6408L-OBM: the H723 I/O runs at 3.3 V | 24-ball BGA 6 x 8 mm, 1.0 mm pitch | D (pinout, JLCPCB stock: **O**) | [AP Memory OPI PSRAM](https://www.apmemory.com/en/product/iotram/OPIHPI), [datasheet (Mouser)](https://www.mouser.com/datasheet/2/1127/APM_PSRAM_OPI_OctaRAM_APS6408L_3OCx_v1_8_PKG-3313068.pdf) |
| Humidity/temp | **Sensirion SHT40-AD1F** (PTFE membrane) instead of AD1B | same family as Rev A; IP67 claim and footprint compatibility from secondary sources | D (**O**: datasheet v7.3 to check) | [SHT4x datasheet](https://sensirion.com/media/documents/33FD6951/6A7C10A0/HT_DS_Datasheet_SHT4x_V7.3.pdf), [Adafruit note](https://learn.adafruit.com/adafruit-sht40-temperature-humidity-sensor/overview) |
| Keys (6, or 7 with centre push) | **C&K KSC series**, IP67 sealed SMD tactile (exact variant, force 1.6 N vs. 3 N, travel: **O**) | top side only; cross cap pivots over four, A/B with own caps | D | [C&K KSC](https://www.ckswitches.com/media/1459/ksc.pdf), [KSC4](https://www.mouser.com/datasheet/2/60/ksc4-1841222.pdf) |
| USB-C | **GCT USB4720** (16-pin USB 2.0, horizontal mid-mount, IP67, gasket) | replaces the Rev A USB-C | D (**O**) | [GCT USB4720 drawing](https://www.mouser.com/catalog/specsheets/GCT_USB4720_revB.pdf), [overview](https://www.mouser.co.uk/gct-usb4720-usb4730-connectors) |
| Cell | 1S Li-ion/LiPo with 10k NTC, **≥ 2500 mAh**, behind the board; exact size from the case | see power budget, 5 | **O** | – |
| Case vents | ePTFE: acoustic vent over the mic, protective vent at the baro hood, one pressure-equalisation vent | case parts, not board | **O** | [Gore MEMS vents](https://www.gore.com/products/gore-mems-protective-vents) |

### 4.3 Removed

| Part | Reason |
| --- | --- |
| Kailh Choc V1 + hotswap sockets (SW1–3) | not sealed, back-side parts (K-4) |
| Taoglas SGGP.18.4.A.08 L1 patch | replaced by L1/L5 patch |
| NEO-M9N | replaced by NEO-F10N |

## 5. Power budget (estimate, to be measured)

Navigator mode, 3.3 V rail, buck efficiency taken as 85 %:

| Consumer | Assumption | mA |
| --- | --- | --- |
| MCU | mostly 170 MHz VOS3 with sleep, bursts for map redraw | about 20 |
| GNSS NEO-F10N | tracking, default 3 GNSS | 21 |
| Sensors | IMU low rate, baro, mag, SHT40 | about 2 |
| Display | memory LCD, a few µW | < 0.1 |
| Radio | BLE connected, mostly idle | about 3 (**O**) |
| PSRAM, flash, misc. | | about 3 |
| **Total** | | **about 50 mA at 3.3 V ≈ 53 mA from a 3.7 V cell** |

- **Navigator mode:** a 2500 mAh cell gives about 45 h, which clears N-08 (16 h) with plenty of margin.
- **Logger mode:** MCU at 550 MHz, high-rate logging, radio active, about 150 mA, so about 15 h.
- Figures marked **O** are estimates and must be measured on the Rev B board.

## 6. Board constraints for the redesign (owner, 2026-11-30)

- Board at most **100 x 100 mm**.
- At most **4 layers**.
- Components on **one side preferred**, two sides allowed.

The Rev A rules carry over: all SMD where possible (the GVLB256.A feed pin is the one through-hole part), no cut-outs or slots (g-loads), RF keep-outs, 50 ohm GCPWG RF lines, metal clearance around the patch, M3 corner holes with copper rings, parts that JLCPCB can assemble.

Fit check:

| Block | Size |
| --- | --- |
| Patch | 25 mm |
| Display (LS027) | 43 mm |
| Control strip | about 30 mm |
| **Stack, top to bottom** | **about 98 mm** |

The display is 63 mm wide, so the patch could also sit beside it instead of above. The 70 x 70 mm ground plane Taoglas recommends for the patch fits inside 100 x 100.

## 7. Owner decisions

| ID | Question | Recommendation |
| --- | --- | --- |
| D-1 | GNSS NEO-F10N (L1/L5, 10/20 Hz) instead of NEO-M9N (L1, up to 25 Hz)? | NEO-F10N |
| D-2 | Display: LS027B7DH01 (2.7", 400 x 240 landscape, verified) or Sharp LS032B7DD02 (3.16", 336 x 536 portrait, active at DigiKey, 28 weeks lead time, about 39 USD; datasheet not yet readable)? | LS027 as baseline; LS032 only once its datasheet is checked |
| D-3 | Keys: sealed SMD tactile switches under printed caps (IPX7, one-sided) or keep Choc + silicone boot? | sealed tactile switches |
| D-4 | Night readability: none (as Rev A), an external light, or a display with a backlight (none verified as available at this size) | none for Rev B; revisit |
| D-5 | Centre push on the cross (one more key and pin)? | yes, the pins are there on LQFP-144 |
| D-6 | Cell capacity and size (sets the case depth) | ≥ 2500 mAh, size from the case |
| D-7 | Keep the wired camera/marker lead (sealed grommet) or BLE only? | keep wired, BLE as an addition |
