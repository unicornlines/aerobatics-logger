# Hardware

Rev B schematic and board for the logger and navigator, in KiCad 7 format. The requirements are in
[`docs/requirements-rev-b.md`](../docs/requirements-rev-b.md) (pin plan 4.5, owner decisions 7). Everything is generated
from code; **edit the scripts, not the `.kicad_*` files**:

- `tools/design.py`: every part and every pin's net.
- `tools/mklib.py`: builds `kicad/logger.kicad_sym` for parts KiCad doesn't ship (ICM-45686, BMP390, BMM350, NEO-F10N, ESP32-C6-MINI-1, GD5F4GM8UE), with pin tables from the datasheets.
- `tools/mkfp.py`: writes the footprints drawn from a manufacturer drawing named in each one's SOURCE line (GCT USB4730, C&K KSC4 gull-wing). The rest of `kicad/logger.pretty` holds the Rev A custom footprints and Espressif's ESP32-C6-MINI-1 footprint (from [espressif/kicad-libraries](https://github.com/espressif/kicad-libraries), unmodified).
- `tools/gen.py`: writes the sheets under `kicad/`, joining nets with global labels and flagging unused pins.
- `tools/check.py`: connectivity checks on the exported netlist (every assigned pin is on its net, power nets are driven, no output conflicts). It stands in for ERC, which the KiCad 7 command line doesn't have.
- `tools/pcb.py`: outline, placement, keep-outs, hand-routed RF copper and fanouts, silkscreen. `route.py`, `finish.py`, `maze.py`, `negotiate.py`, `transplant.py`, `widen.py`, `tighten.py` and `shorten.py` route the rest (below).
- `tools/bom.py` and `tools/fab.py`: BOM, placement and Gerber files for JLCPCB under `fab/`.

```sh
cd hardware/tools
python3 mklib.py && python3 mkfp.py && python3 gen.py
kicad-cli sch export netlist ../kicad/logger.kicad_sch -o /tmp/logger.net
python3 check.py /tmp/logger.net
kicad-cli sch export pdf ../kicad/logger.kicad_sch -o ../kicad/logger.pdf
```

`kicad/logger.pdf` is the latest export, for review without KiCad.

## Board

![Board, hero view](renders/board-hero.png)

- **48 x 84 mm** (4032 mm², 47 % of Rev A's 138 x 62), 4 layers, 1.6 mm: F.Cu signals and GND pour, In1 solid GND, In2 +3V3 pour with some signal runs, B.Cu signals and GND pour. The outline is a plain rectangle with 2 mm corners: no cut-outs or slots, since the board takes repeated g loads.
- Rules: signal tracks 0.127 mm from the autorouter and 0.1 mm where the last connections were finished, 0.1 mm clearance, inside JLCPCB's standard 4-layer process (0.09 / 0.09 mm, [capabilities](https://jlcpcb.com/capabilities/pcb-capabilities)); 0.5 / 0.25 mm vias; 0.4 mm for the power path; +3V3 tracks widened to 0.2-0.5 mm wherever the clearance allows; RF lines below. The first floor plan was 48 x 78 mm with 0.15 mm rules; it did not route (the same MCU pins stayed boxed in at their pads in every attempt), so the board reaches 6 mm further under the display, where it costs nothing outside: the display sets the device's length.
- **DRC (KiCad 7): 0 errors, 0 unconnected pads.** Warnings only: library-link notes for the footprints (164, the board's footprints are embedded), silkscreen over copper or overlapping (19), text height (5) and 12 track ends the DRC calls dangling although a pour connects them.
- **Two-sided.** The display covers the top 36 mm of the front, where only parts up to 2.9 mm tall fit, and the nine keys take most of the rest of the front. On one side the back's parts would need about 1000 mm² more, so the board would grow by 20-25 mm to about 100 mm long, at the limit. Two-sided keeps the board no longer than the key field, keeps the RF lines on F.Cu over the In1 plane, and JLCPCB assembles both sides. The front carries what has to face the display or the case front (keys, display socket, LEDs, GNSS module and RF, the 3.3 V buck, sensors that need the face's air or a hood); the back carries the radio, charger, battery and cell protection, log flash, microSD, USB protection and the rest. The back under and beside the MCU is kept clear for its escape vias: the charger sits in the back's centre, the radio at the top edge with its antenna over it, the MCU's decoupling caps in its corners.
- **Face (portrait, one hand)**, top to bottom: the Sharp LS032B7DD02 3.16-inch display, whose glass ends 36 mm below the board's top edge and stands 40 mm past it; three softkeys SK1-SK3 at 15 mm pitch 8 mm below the glass edge; the 26 mm cross (UP / DOWN / LEFT / RIGHT under one rocking cap, 10 mm from the centre) with the centre OK switch under its own 10-12 mm cap. OK is also the power key (hold about 1 s to turn on, about 3 s to turn off); there is no separate power key.
- **Under the display** (y < 36) only front parts up to **2.9 mm**, with the glass back at 3.5 mm or more above F.Cu: the MCU and its crystals, the NEO-F10N (2.4 mm), the 3.3 V buck, the LCD's 5 V boost and the FPC socket (1.0 mm). Outside the display, only the keys (5.2 mm) stand higher than the USB-C receptacle (about 3.3 mm).
- **Display FPC:** it leaves the glass edge at y 36, centred, and folds 180° back under the glass into J61 at (24, 32). Sharp's rule (LD-29205C section 8-2, fig. 8-2, p. 39): bend 0.8-6.0 mm from the glass edge, inner radius at least 0.45 mm; the 3.5 mm gap between the glass and the board gives a radius of about 2 mm. The strip under the fold (x 19.25-28.75, y 28-39) is free of parts.
- **Keys:** eight C&K KSC441G70SHLFS, IP67, 6.2 x 6.2 mm, 5.2 mm high with the soft actuator, 4 N, 0.75 mm travel, gull-wing (SMD). One part for every key so they all feel the same; the highest force and longest travel of the stocked KSC parts, for gloves and against presses under g load. OK (SW5) switches VSYS onto the power latch (PWR_KEY) and is read on PD7 (PWR_BTN, active high), so it is the OK key and the power key in one.
- **GNSS:** u-blox NEO-F10N (L1 / L5) on the front, under the display. Its RF_IN leaves toward the left edge and turns down (u-blox IM R04 fig. 14, p. 54) to a 47 pF C0G DC block (C54), the bias tee and the U.FL (J51, Hirose U.FL-R-SMT-1(80)) for the Abracon APARC2511X-SG3L5 in the top of the case on a 100 mm cable; the U.FL also takes a test cable. No external SMA, no RF switch (cut 2026-12-01).
- **Antenna supply:** VCC_RF through a P-FET switched by LNA_EN (off in software standby and backup), current-limited by two BC857C after u-blox IM R04 appendix B.2, fig. 22 (values in the GNSS sheet notes; limit about 38 mA, about 2.9 V at the antenna's 10 mA).
- **RF lines** (GNSS_RF_IN, ANT_INT): 50 Ω grounded coplanar waveguide on F.Cu over the In1 plane, 0.34 mm wide with 0.45 mm gaps (a rule in `kicad/logger.kicad_dru`; the router keeps 0.45 mm from these nets), hand-routed and locked in `tools/pcb.py` (`RF_TRACKS`) with a ground via fence every 2 mm.
- **Radio:** ESP32-C6-MINI-1 with its own PCB antenna (since 2026-12-04; was the MINI-1U on a cable to an antenna in the case), on the back at the top edge, right of the battery socket, 5 mm right of the board centre so its UART column has room past the crystals. The module's antenna end (5.15 mm) overhangs the top edge into the free space behind the display, as Espressif's [design guidelines](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32c6/pcb-layout-design.html) ask: "place the module's on-board PCB antenna outside the base board, and the feed point of the antenna close to the edge of the base board". So the board needs no keep-out and stays a plain rectangle, and the module takes less board (13.2 x 11.3 mm) than the MINI-1U did (13.2 x 12.5). The edge cuts the module 0.55 mm past its nearest pad (GND pad 53). Planned uses: camera start/stop and markers over BLE, wireless firmware updates, flight download.
- **Bottom edge:** every plug connector in one wall: the microSD (centre, on the back, card in through the wall) and USB-C (right, GCT USB4730, IP67 with its gasket). The battery socket (back, top edge) is for the cell lead inside the case.
- **Sensors:** the IMU (ICM-45686) near the board's middle below the NEO; the magnetometer in the cross's lower-right corner, away from the buck and LCD boost inductors and the cell currents; the barometer at the right edge with a part-free ring for the case's hood seal; the SHT40-AD1F and the top-port mic together in an environmental chamber at the left edge, the SHT40 on a copper-free island (no pour on any layer, thin traces).
- **RTC / GNSS backup from the cell:** a Torex XC6206P332MR (U20, 3.3 V, about 1 µA) on the back feeds VBAT_BKP (MCU VBAT, NEO V_BCKP) from VSYS, which the cell holds up whenever USB is absent. It replaces the 0.1 F supercap C34 with D20 / R21, which charged only from +3V3 and so ran down within hours of switching off.
- **Silkscreen:** references for ICs and connectors (function labels where they say more: SK1-3, UP, DOWN, LEFT, RIGHT, OK/PWR, USB, GNSS, LCD, STATUS, CHG, BAT 1S, SWD, microSD), IMU axes next to U6. Passive references are on F.Fab / B.Fab for assembly. Dwgs.User carries the display outline, its active area and FPC, the key caps, the chamber and the hood ring for the case design. Back: the 9.5 mm Unicornlines logo at the left edge (behind the environmental chamber); in the centre column "UNICORNLINES®", *Never Stop Dreaming*, *INVENIAM VIAM AUT FACIAM* ("I shall find a way or make one"), the revision and *PER PERFECTIONEM AD FELICITATEM*. The front has no room for them outside the display and the keys.
- Four M3 holes, grounded, each with a 7 mm copper ring on every layer: (4, 4) and (44, 4) under the display (screw heads on the back; nothing over 2.9 mm in front), (13.8, 74.4) in the cross's lower-left corner and (44, 72) above the USB-C.

### Mechanical data for the case

mm from the board's top-left corner seen from the front, y down; heights above F.Cu or below B.Cu. (`tools/pcb.py` keeps the first floor plan's origin, 6 mm below the top edge: add 6 to its y values.)

| Item | Position | Height | Notes |
| --- | --- | --- | --- |
| Board | 48 x 84 x 1.6, corners R2 | – | no cut-outs |
| Holes H1-H4 | (4, 4), (44, 4), (13.8, 74.4), (44, 72) | – | M3, 7 mm copper ring; H1 / H2 under the display |
| Display LS032B7DD02 | glass x 0.49-47.51, y −40.0 to 36.0 (FPC edge at y 36) | glass back ≥ 3.5; glass 0.705 thick | active area 42.672 x 68.072, centred on x 24 at y −3.8. Support the glass on its whole border (LD-29205C p. 13) |
| Display FPC | 9.47 wide, centred on x 24 | – | leaves the glass edge at y 36, folds 180° back under the glass, fold to about y 39 |
| Front under the display (y < 36) | – | **≤ 2.9** | – |
| FPC socket J61 | (24, 32), entry toward +y | 1.0 | – |
| Softkeys SK1-SK3 (SW6-SW8) | (9, 44), (24, 44), (39, 44) | 5.2 | KSC441G70SHLFS: 6.2 x 6.2 body, 0.75 mm travel, 4 N |
| Cross UP / DOWN / LEFT / RIGHT (SW1-SW4) | (24, 54), (24, 74), (14, 64), (34, 64) | 5.2 | one rocking cap, 26 mm |
| Centre OK / power (SW5) | (24, 64) | 5.2 | own cap, 10-12 mm; hold to turn on / off |
| Power | OK (SW5) is the power key | – | no separate power key |
| Tallest front part outside the display and the keys | USB-C J1 | **about 3.3** | – |
| microSD J60 | back, bottom edge, card axis x 25.2 | 1.7 below B.Cu | an inserted card stands about 4.8 past the edge; sealed door in the bottom wall near the back |
| USB-C J1 (GCT USB4730) | bottom edge, centre x 40.7 | about 3.3 | front 1.5 past the edge (2.0 with the USBTJ-04 gasket). Panel cut-out per GCT drawing sheet 2: opening 9.14 x 3.36 (R1.43), counterbore 10.90 x 5.25 (R1.60), 0.90 deep, wall 1.80 |
| SWD J20 (Tag-Connect TC2030-NL) | back (42, 55), right of the cell's top end where the radio sat until 2026-12-04 | flat pads, 3 guide holes through to the front between SK3, the LEDs and the barometer hood | the TC2030-NL cable needs the back open here (lid and cell off) |
| U.FL J51 (internal GNSS antenna) | front (9.0, 37.6) | ≤ 2.0 mated | 100 mm cable to the antenna in the top of the case |
| Radio U11 (ESP32-C6-MINI-1) | back, x 22.4-35.6, y −5.15 to 11.45 (the board ends at y 0) | 2.4 below B.Cu | its PCB antenna is the part past the top edge (y −5.15 to 0): keep the case clear round it, no metal, no foil |
| Battery J2 (JST PH 3-pin, side entry) | back, courtyard x 8.0-19.2, y 0.1-10.3, opening at the top edge | about 4.85 below B.Cu | pins at y 8.05, x 11.6 / 13.6 / 15.6 = − / NTC / +; plug in from the top |
| Environmental chamber | front, x 0.5-10.3, y 48.6-56.6, left edge | SHT40 0.63, mic 1.0 | the case walls it off and vents it through the left wall; free air over both, no foam or glue on the SHT40 |
| Barometer U7 (BMP390) | front (42, 64.6) | 0.8 | front part-free in x 38.95-45.05, y 61.55-67.65 for the hood's seal ring |
| LEDs | STATUS (33.6, 50), CHG (36.8, 50), front | – | light pipe or window |
| Back, everything else | – | ≤ 2.9 below B.Cu | – |

### Rebuild

Needs KiCad 7 Python, a Freerouting 2.x jar (tested with 2.1.0), numpy and OpenCV (`opencv-python-headless`, for maze.py):

```sh
cd hardware/tools
python3 pcb.py                                         # placed board with the hand copper
ROUTE_WORK=/tmp/r python3 route.py --dsn               # Specctra DSN for Freerouting
java -jar freerouting.jar -de /tmp/r/logger.dsn -do /tmp/r/logger.ses --gui.enabled=false --router.max_passes=100 --router.job_timeout=00:45:00
ROUTE_WORK=/tmp/r python3 route.py --import --no-stitch   # its copper, GND fanouts
export MAZE_W=0.1 MAZE_CLR=0.1 MAZE_RES=0.025 MAZE_MARGIN=0.02
FINISH_RIPUP=0 python3 finish.py 4                     # maze.py closes what the router left open
ROUTE_WORK=/tmp/r python3 route.py --stitch            # GND stitching, pours, DRC and repair
python3 finish.py --clean 3                            # take up flagged router copper, route the gaps
python3 negotiate.py --board ... x0 y0 x1 y1 NET ...   # knots: all nets of a window at once (below)
python3 widen.py                                       # +3V3 tracks as wide as the clearance allows
python3 tighten.py --board ...                         # pull the tracks tight: fewer segments, no staircases
python3 shorten.py --board ...                         # re-route detours net by net, keep what got shorter
ROUTE_WORK=/tmp/r python3 route.py --stitch            # pours, stitching and DRC once more
python3 fab.py                                         # Gerbers, drill, BOM and placement under ../fab/
```

`pcb.py` builds the placed board with the hand copper from `design.py` plus its placement table (`--place-only --drc` for the floor plan alone). The board sits at the limit of what Freerouting finishes: it ends with 11-20 nets unfinished (it is random; run it twice and take the better one). `route.py --import --no-stitch` takes its copper; `finish.py` hands each open connection from the DRC to `maze.py`, a grid router with the board's rules; on the 0.05 mm grid its safety margins close gaps that are legal, so the last connections need the 0.025 mm grid (`MAZE_RES`, `MAZE_MARGIN`). The router's copper stays unlocked, so later passes may move it; locked copper is `pcb.py`'s hand copper.

The committed copper is not one script run: the last connections were closed by hand-guided steps on a working copy, each kept only when the DRC showed fewer open connections and no new errors: placement changes carried over with `transplant.py --allow-moved` (it moves the routed copper onto a fresh `pcb.py` board and drops what is in the moved parts' way), `negotiate.py` (PathFinder-style: all open connections of the nets in a window routed at once on a 0.025 mm grid, overlaps costing more each round until no two nets share room), segment rip-up with `MAZE_RIPUP=seg` and re-routing of what it displaced, and short hand tracks where a via had exactly one legal spot. To change the board, edit `pcb.py`, run it and carry the copper over with `transplant.py` (`--allow-moved` for moved parts), then close the gaps with `finish.py` and `negotiate.py`. The review pass came last: `tighten.py` replaces each chain of track segments between fixed points (pads, vias, junctions, layer changes) by as few 45 / 90 degree segments as keep the clearance, and `shorten.py` takes up one net at a time (or a bus with `--group`), routes it again with `maze.py` against the rest of the board, tightens it and keeps it only if its length plus 2 mm per via fell by 5 % with no new open or error. Boards are worked on as `logger.kicad_pcb` in a folder with `logger.kicad_pro` and `logger.kicad_dru` (`finish.py --board`, `route.py` with `ROUTE_BOARD`): a board file with another name loads without the project's rules, and its pours and DRC are then wrong.

### Fabrication and assembly (`fab/`)

- `logger-gerbers.zip`: Gerbers and Excellon drill files, 4 layers, 1.6 mm. Order with a controlled-impedance stack-up whose prepreg between F.Cu and In1 matches the 0.34 / 0.45 mm GCPWG (JLC04161H-7628: about 50 Ω; check with JLCPCB's impedance calculator before ordering).
- `logger-bom.csv`: every part with its MPN, LCSC number where checked, assembly (JLCPCB, DNP, hand-fit) and sourcing notes. `logger-bom-jlcpcb.csv` and `logger-cpl-jlcpcb.csv`: only what JLCPCB assembles, in its upload format; `logger-cpl.csv`: every placement, DNP marked.
- JLCPCB assembles every part; nothing is DNP or hand-fitted.
- JLCPCB global sourcing (not LCSC stock on 2026-11-30): NEO-F10N-00B (LCSC C21709333, 0 in stock), SHT40-AD1F-R2, USB4730-GF-A-KIT. The radio, ESP32-C6-MINI-1-N4, is [LCSC C5736265](https://www.lcsc.com/product-detail/C5736265.html) (917 in stock on 2026-12-04, JLCPCB extended part).
- The radio module overhangs the top edge by 5.15 mm: order the panel with rails on the left and right edges only (or none), so nothing sits in front of the antenna end during assembly.

### Renders

`tools/render/` turns the board into a GLB (KiCad STEP export, then OCCT), plots the layers into board textures and renders the views with three.js in headless Chromium; see its README. Parts without a 3D model here (NEO-F10N, KSC switches, USB4730, Bosch and ST packages, JST PH, FPC socket, flash, inductor, crystal) are plain boxes. The display is left off so the parts under it show.

| Top | Bottom |
| --- | --- |
| ![](renders/board-top.png) | ![](renders/board-bottom.png) |

`renders/floorplan.png` shows the placement with the display, key caps and case notes from Dwgs.User (`node tools/render/floorplan.js kicad/logger.kicad_pcb renders/floorplan.png`).

## Sheets

| Sheet | Contents |
| --- | --- |
| Power | USB-C sink (CC level read by the ADC), TVS and USB ESD, TI BQ24074 1S Li-ion charger with power path (0.25 A / 0.44 A input by hardware, 1.0 A / 1.39 A switched in by the MCU; 0-50 °C from the pack's NTC), soft power latch on the buck's EN (OK key, MCU hold line, USB power), charge LED, cell protection (BQ29700, two AO3400A) and a 3 A fuse, JST PH battery socket with reverse-polarity PMOS, battery voltage to the ADC, TPS62130 buck to 3.3 V, VDDA filter, MCP65R41 power-fail comparator |
| MCU | STM32H723VGT6, decoupling, 25 MHz and 32.768 kHz crystals, RTC / GNSS backup LDO from the cell (XC6206), SWD on Tag-Connect TC2030-NL pads, status LED |
| Sensors | TDK ICM-45686 IMU (SPI1), BMP390 barometer (SPI2), BMM350 magnetometer (I2C1) with its 1.8 V LDO, Sensirion SHT40-AD1F (I2C1, 0x44), ST MP34DT06J PDM microphone (DFSDM1) |
| GNSS | NEO-F10N (L1 / L5) on USART2 with PPS, EXTINT, RESET_N, SAFEBOOT pad; active antenna on U.FL with the switched, current-limited VCC_RF supply |
| IO | GD5F4GM8UEYIG 512 MB log flash (OCTOSPI1, quad), microSD (SDMMC1), Sharp LS032B7DD02 memory LCD on SPI4 (AYF531035 socket, TPS61222 5 V boost, VCOM from TIM15_CH1), eight KSC441G keys (cross and SK1-SK2 on their own EXTI lines, SK3 polled, OK on the power latch) |
| Radio | ESP32-C6-MINI-1 (Wi-Fi 6, BLE 5, PCB antenna) as an SPI4 slave sharing SCK / MOSI with the LCD, IRQ line, EN and boot straps driven by the MCU, UART0 through the MCU for flashing and its console (no USB test pads since 2026-12-04) |

MCU pins for the keys (STM32H723 data sheet DS13313 rev 5, LQFP100): UP PE8 (38), DOWN PE9 (39), LEFT PE3 (2), RIGHT PC13 (7), SK1 PA15 (77), SK2 PD1 (82), SK3 PC7 (64, polled: EXTI7 is OK's), OK / power PD7 (88, PWR_BTN, active high), GNSS EXTINT PE7 (37). SD_DET on PC6 (63, since 2026-12-04; was PD3) shares EXTI line 6 with CHG_STAT_N (PD6), and both are polled. SWO (PB3) is not wired (2026-12-04): SWD and RTT need no trace pin. Free: PD3, PB3, PE0, PE1, PC2_C, PB5, PB8, PB9.

## Open items and checks

Checked for Rev B against the manufacturers' documents (a few could only be fetched through distributor copies, as noted):

- [x] **NEO-F10N:** pin table from data sheet UBX-23002117 R05, table 10 (pp. 9-10); reserved pins 2, 5, 6, 7, 15-19 open (pin 7 was VDD_USB on the NEO-M9N and grounded; on the F10N it must stay open). VCC_RF VCC − 0.1 V, 50 mA max (table 13); LNA_EN low in software standby (table 11). RF_IN layout as IM R04 fig. 14 (p. 54); TIMEPULSE shares its pin function with SAFEBOOT_N, so nothing pulls GNSS_PPS low at start-up (IM R04 3.2.2.3). Firmware: `CFG-HW-RF_LNA_MODE` low gain for the Abracon (28 ± 3 dB; IM R04 4.3.1). [Data sheet](https://content.u-blox.com/sites/default/files/documents/NEO-F10N_DataSheet_UBX-23002117.pdf), [integration manual](https://content.u-blox.com/sites/default/files/documents/NEO-F10N_IntegrationManual_UBXDOC-963802114-12193.pdf).
- [x] **Antenna supply:** after u-blox IM R04 appendix B.2, fig. 22 (pp. 66-67) and C.2-C.5 (pp. 68-69), with an AO3401A / 2N7002 for the Si1016X. R56 is **22 Ω instead of u-blox's 10 Ω**: limit about 38 mA, inside VCC_RF's 50 mA (10 Ω would allow about 80 mA); the antenna sees about 2.9 V at 10 mA (Abracon: 2.7-3.3-5.0 V, 10 mA at 3.3 V, [APARC2511X-SG3L5 data sheet](https://abracon.com/datasheets/APARC2511X-SG3L5.pdf) rev 08-27-25 p. 3). Bias tee L51 47 nH LQG15HS47NJ02 (> 500 Ω at L1 and L5), C150 10 nF.
- [x] **Keys:** C&K KSC441G70SHLFS from the KSC catalogue (B-54 and the gull-wing termination page) in its 2018 edition, via [LCSC's copy](https://lcsc.com/datasheet/lcsc_datasheet_2304140030_C-K-KSC421J70SHLFS_C221743.pdf); C&K's current PDFs ([ksc4.pdf](https://www.ckswitches.com/media/1970/ksc4.pdf)) answered HTTP 403 here. [LCSC C221747](https://www.lcsc.com/product-detail/C221747.html). Worth one look at the current C&K drawing before ordering.
- [x] **USB-C:** GCT USB4730-GF-A-KIT (top mount, IP67 with gasket) instead of the mid-mount USB4720, so the board stays 1.6 mm. Land pattern from the [GCT drawing rev A3](https://gct.co/files/drawings/usb4730.pdf) sheet 1 in `mkfp.py`. **Open:** the board-edge position is not dimensioned on the drawing; scaled from it, the edge lies 1.50 mm in front of the front shell slots. Confirm with GCT before ordering.
- [x] **Display:** LS032B7DD02 pin order as the LS027B7DH01 (LD-29205C table 4-1, p. 14), recommended socket AYF531035 (table 8-1, p. 38), FPC bend rule section 8-2 (p. 39). [Spec LD-29205C](https://d7rh5s3nxmpy4.cloudfront.net/CMP7377/files/LS032B7DD02_31Oct18_Spec_LD-29205C.pdf).
- [x] **Radio:** ESP32-C6-MINI-1 pin table and land pattern ([data sheet v1.5](https://www.espressif.com/sites/default/files/documentation/esp32-c6-mini-1_mini-1u_datasheet_en.pdf) section 3.1, table 3-1, and section 11; the MINI-1U has the same pads, so it can go on the same land if the PCB antenna disappoints); module 13.2 x 16.6 x 2.4 mm (table 1-1), footprint antenna area y −8.3 to −2.9; strapping as Rev A.
- [x] **SHT40-AD1F:** same land pattern and pin-out as the AD1B ([SHT4x data sheet v7.3](https://sensirion.com/media/documents/33FD6951/6A7C10A0/HT_DS_Datasheet_SHT4x_V7.3.pdf)); the F variant has the filter membrane for the chamber.
- [x] **Backup LDO:** Torex XC6206 data sheet ETR0305_007: SOT-23 (MR) pin 1 VSS, 2 VOUT, 3 VIN (p. 2); VIN 1.8-6.0 V operating, 7.0 V absolute (pp. 3-4); supply current 1.0 µA typ, 3.0 µA max (p. 4); 1 µF ceramic in and out. NEO-F10N data sheet UBX-23002117 R05: V_BCKP pin 22 (table 10), 1.65-3.6 V (table 13), 31 µA typ in hardware backup at 3.0 V (table 16). With the MCU's RTC the unit draws about 35 µA from the cell when off: a 2500 mAh cell keeps the backup for years (the charger's own drain aside). [XC6206 data sheet](https://www.mikrocontroller.net/attachment/361364/XC6206.pdf), [JLCPCB C5446](https://jlcpcb.com/partdetail/C5446).
- [ ] **2.4 GHz range on the first unit:** Espressif asks for 15 mm of free space round a PCB antenna in its housing. The board's top edge is the only edge free of the cell (behind the back) and the keys and hand (in front), and the display covers the space past it: the antenna has the display glass 5 mm in front of it (the memory LCD's reflective pixel electrodes are metal), the lid floor with the GNSS foil 11.5 mm behind it, the cell's end 8.5 mm below it and the GNSS patch 36 mm above it (case `RADIO` line). Check BLE range to the camera and Wi-Fi download distance in the closed case. Fallback without a board change: the MINI-1U on the same land with a cable antenna.
- [ ] **Before ordering:** the global-sourcing parts above; the impedance stack-up.
- [ ] **Layout review:** the scripted review pass is done (2026-12-01): `tighten.py` pulled every chain straight, `shorten.py` re-routed the detours net by net. Signal copper 5347 → 5081 mm (−5 %), signal vias 348 → 339; the biggest gains ANT_SEL_N 68 → 30 mm, PWR_KEY 83 → 52 mm, USB D+ / D− 109 / 97 → 85 / 76 mm (full speed, 12 Mbit/s), CHG_STAT_N 82 → 69 mm. What is still long works at its speed but would be shorter by hand: microSD 65-124 mm (about 0.4 ns skew: default and high speed, 25 / 50 MHz, are fine; firmware should not try UHS), I2C1 113-119 mm with up to 14 vias (400 kHz), BTN_SK2 107 mm for 44 mm between its pads. These cross the band under the MCU, where a re-route by the maze router opened other connections every time, and the bus re-routes (`--group`) came out longer; a hand pass in KiCad on the runs round the MCU is what is left. After the part cuts (2026-12-01) the pass ran again: `tighten.py` on the whole board, then `shorten.py` took 132 mm out (SD_D1 124 → 78 mm, SD_D3 102 → 85 mm, CC_SENSE 93 → 75 mm, MAG_INT 73 → 52 mm with 10 → 4 vias, CHG_TS 58 → 45 mm, the antenna bias 34 → 20 mm).
- [ ] **+3V3 distribution:** In2 carries signals as well, so its +3V3 pour is in pieces and the rail's copper is partly tracks. DC resistance from the buck output (L1 pad 2), with the pour pieces taken as ideal: ESP32 3V3 pin 30 mΩ (10 mV at its 350 mA transmit peak), MCU VDD pins 6-120 mΩ, feedback divider top R7 21 mΩ, IMU 14 mΩ, barometer 5 mΩ, magnetometer 33 mΩ. Fine for this load; a hand-routed +3V3 trunk would do better.
- [ ] Run full ERC in KiCad 8 or later on a desktop.

The Rev A checks (ICM-45686, BMP390, BMM350, GD5F4GM8UE, BQ24074, BQ29700, MP34DT06J, power latch, ESD) carry over unchanged; see this file's history.

### Owner decisions for Rev B

| Date | Decision |
| --- | --- |
| 2026-11-30 | BGS12WN6 replaced by the SKY13351-378LF (L5 coverage); switch cut 2026-12-01 |
| 2026-11-30 | USB-C GCT USB4730 (top mount), board stays 1.6 mm |
| 2026-11-30 | Keys KSC441G70SHLFS |
| 2026-11-30 | Back silk: *INVENIAM VIAM AUT FACIAM* instead of "AEROBATICS LOGGER" |
| 2026-11-30 | All plug connectors on the bottom edge; radio ESP32-C6-MINI-1U with an external antenna |
| 2026-12-01 | Part cuts ("always challenge parts for their existence"): power key SW9 gone, OK is the power key; external SMA path gone (J50, U18, Q50, Q51, Q56, U19 and 16 passives), U.FL only; Qwiic J63 with U14, F1, R70, R71 gone (sealed case); front-light option gone (J64, Q70, R73-R75); supercap C34 with D20, R21 replaced by a cell-fed 3.3 V LDO (U20, C35, C36). 36 parts out, 3 in |
| 2026-12-04 | Radio ESP32-C6-MINI-1 with its PCB antenna instead of the MINI-1U and a case antenna: antenna over the top edge; SWD pads J20 to the radio's old spot (back, right); radio CS / IRQ on IO1 / IO0; cut: the radio's USB test pads (it is flashed over UART0 through the MCU) and the SWO trace (SWD and RTT need none); SD_DET to PC6 |
| 2026-12-01 | Board size free up to 100 x 100 mm, placement free as long as the face stays as it is; the LQFP-144 MCU allowed if its extra pins are used (not taken: the limit was via room at the pins, not pin count) |

Open for the owner:

1. The 2.4 GHz range check on the first unit (above).
2. JLCPCB global sourcing for the four parts above, or consign them.
3. The board reaches 36 mm under the display (6 mm more than the first floor plan) so that it routes: the space behind the display for the cell is 6 mm shorter, 40 mm from the glass's top edge to the board.
4. Face spacing assumed for the case: softkeys 8 mm below the glass edge, cross centre 20 mm below them, caps as in the table. Each millimetre here is a millimetre of board length.
5. The C&K and GCT checks above before ordering.
6. The SWD Tag-Connect J20 sits on the back at the right, where the radio was, since 2026-12-04 (the top edge went to the radio): debugging needs the lid and the cell off, as before.
