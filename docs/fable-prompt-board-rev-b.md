# Task: redesign the logger board as Rev B

You are working in the repository `unicornlines/aerobatics-logger`. Your job is the **circuit board only**: schematic, placement, routing and the hardware README. The case is out of scope; another session will refit it to your board.

## Read first

1. `docs/requirements-rev-b.md`: the agreed requirements, the component list with datasheet references, the owner decisions (section 7) and the MCU pin plan (section 4.5). **This document is binding.** Do not add, remove or swap parts beyond it. If you think something in it is wrong, stop and say so instead of working around it.
2. `hardware/README.md`: how Rev A is built, its verified pin tables, its land patterns and its open items.
3. `hardware/tools/`, the generator scripts:
   - `design.py`: parts and nets
   - `mklib.py`: symbols
   - `gen.py`: schematic sheets
   - `check.py`: netlist checks
   - `pcb.py`: placement and hand-routed RF tracks
   - `seed.py`, `route.py`: routing, pours, DRC

## Hard constraints

- Board outline **at most 100 x 100 mm**, plain rounded rectangle. No cut-outs or slots: the board takes repeated g-loads in aerobatics.
- **At most 4 layers.** Keep the Rev A stack unless there is a documented reason: F.Cu signals + GND, In1 solid GND, In2 +3V3 pour, B.Cu signals + GND.
- **Components on one side (top) preferred, two sides allowed.** As soon as two-sided placement gives the better board (layout, RF, thermal, routing, size), switch to it and optimise the whole board for two sides. There is no need to justify each bottom-side part. Display, keys, patch and the edge connectors' mating faces stay where the case needs them. In the step-2 review, say in one paragraph which way you went and why.
- **Layout W** (requirements D-8 and U-05):
  - **Centre column:** Sharp LS032B7DD02 in portrait. Outline 47.02 x 76.00 x 0.705 mm, active area 42.672 x 68.072 mm. Its FPC goes into the existing Panasonic AYF531035 socket. Only low parts under the panel; give the maximum height you allow.
  - **Under the display:** three softkeys SK1–SK3 in a row, about 15 mm pitch.
  - **Left column:** the Taoglas GVLB256.A L1/L5 patch (25 x 25 x 6 mm) at the top, then at least 10 mm clearance to any metal, then the cross. The cross is five switches: UP, DOWN, LEFT, RIGHT under one about 26 mm cross cap, and CENTRE under its pivot.
  - **Right column:** the ESP32-C6-MINI-1 at the top edge (antenna keep-out on every layer, flush with the edge), then A (OK / PWR) and B (BACK).
- **Hand-fitted parts:** the GVLB256.A patch (one through-hole feed pin) and the edge SMA J50 are on the board and in the BOM, but **not assembled by JLCPCB**. The owner hand-solders them. Mark them in the BOM/CPL as DNP for assembly, give their footprints courtyard and solder access, and say so in the README. Every other part must be assemblable by JLCPCB. Prefer LCSC stock and flag every part that needs global sourcing.
- **GNSS RF:**
  - NEO-F10N to the BGS12WN6 switch to the patch and to the SMA, as 50 ohm grounded coplanar waveguide over In1, hand-routed and locked in `pcb.py` with a via fence, as in Rev A.
  - Ground plane around the patch as large as the board allows (Taoglas tunes on 70 x 70 mm).
  - Keep the Rev A external-antenna detection circuit (Q50, INA180A1, 1 + 22 ohm). Check from the Infineon datasheet whether the BGS12WN6 is specified at 1176 MHz (L5). If it is not, stop and report; do not choose a replacement yourself.
- **Keep the Rev A rules:**
  - Magnetometer far from the buck, the inductors and the battery current paths.
  - Barometer with its part-free seal ring for the case hood.
  - SHT40-AD1F and the top-port mic in one environmental chamber at a board edge.
  - M3 corner holes with 7 mm copper rings.
  - IMU axes on the silkscreen.
  - Logo and texts on the silkscreen as in Rev A, where space allows.
- **Connectors at the board edges:**
  - USB-C: GCT USB4720, IP67.
  - microSD: the case puts a sealed door over it.
  - Battery JST-PH, plugged from an edge: the cell sits behind the board.
  - SMA, and Qwiic J63 (inside the case).
  - Place them so that the case can seal each one. Do not put USB-C and the SMA on the same edge as the radio antenna.

## Changes from Rev A (details and datasheet references in the requirements, section 4)

- **NEO-M9N becomes NEO-F10N.** Use the pin table from the data sheet UBX-23002117 R05, table 10, p. 9. It is UART only; pin 9 is VCC_RF (unused), pin 14 is LNA_EN (open). TIMEPULSE goes to the timer capture as GNSS_PPS was.
- **SGGP.18.4.A.08 becomes GVLB256.A.** Make a new footprint from the Taoglas spec SPE-25-8-086-C (mechanical drawing p. 6, integration guide p. 7).
- **LS027B7DH01 becomes LS032B7DD02.** The FPC pin order is the same (spec LD-29205C table 4-1, p. 14), and so are the socket and the TPS61222 5 V supply. Place the socket so the FPC folds as the spec allows (bend rules on p. 38 ff.).
- **SHT40-AD1B becomes SHT40-AD1F.** Confirm from the Sensirion SHT4x datasheet v7.3 that the land pattern is the same.
- **Keys.** The Choc V1 keys and their hotswap sockets go; there are now 10 C&K KSC sealed SMD tactile switches, all on the top side. Pick the exact KSC variant from the C&K datasheet (actuation force, travel, height, LCSC availability) and justify it.
- **USB-C becomes the GCT USB4720** (16-pin USB 2.0, IP67). Use GCT's drawing for the land pattern and the panel cut-out data for the case.
- **J62 camera/marker socket is removed.** Camera and marker go over BLE.
- **MCU pins (STM32H723VGT6, LQFP-100):**

  | Key | Pin | Port | Read |
  | --- | --- | --- | --- |
  | LEFT, RIGHT, BACK, CENTRE | 2 / 7 / 63 / 82 | PE3 / PC13 / PC6 / PD1 | EXTI3 / 13 / 6 / 1 |
  | SK1 | 91 | PB5 | EXTI5 |
  | SK2 | 77 | PA15 | EXTI15 |
  | SK3 | 64 | PC7 | polled |
  | UP, DOWN, OK/PWR | as Rev A | PE8 / PE9 / PD7 | |

  Decide which new key gets which of the four pins from the layout. Re-check every pin against DS13313 rev 5.
- **No PSRAM.** The 512 MB GD5F4GM8UE is the only memory chip, plus the microSD.

## Working rules

- **Assume nothing.** Check every pin table, land pattern, electrical value and claim against the manufacturer's datasheet. Note document, revision and page in the README "Open items" style.
- If a datasheet cannot be fetched or read, say so and mark the item open. Never fill a gap from memory.
- Always give links to the parts and datasheets you used.
- Edit the generator scripts, never the `.kicad_*` files by hand.
- After each step: `check.py` clean, and, once routed, DRC with 0 errors and 0 unconnected.
- Stop for owner review after each of these steps:
  1. Schematic changes in `design.py` and `mklib.py`, the pin map, `check.py` result.
  2. Floor plan: placement only, with a top-view render and the mechanical table for the case (as in the Rev A README).
  3. Routed board: DRC report and renders.
  4. README update.
- Commit in small, explained steps on your working branch. No pull request unless asked.

## Deliverables

- Updated `hardware/tools/*.py`, regenerated KiCad files, `kicad/logger.pdf`.
- DRC-clean board with BOM and CPL, the hand-fitted parts marked.
- Renders: top, bottom, hero.
- An updated `hardware/README.md` with:
  - the mechanical data table for the case
  - verified open items
  - a short list of anything that needs an owner decision
