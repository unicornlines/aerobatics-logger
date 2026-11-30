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

## The device (for orientation)

A portrait handheld, used with one hand, also mounted in an aerobatic cockpit. On the face, top to bottom:

1. Sharp LS032B7DD02 3.16" memory LCD (portrait).
2. Three softkeys in a row.
3. A cross with a centre push (OK), centred under them.

A power key sits on the side edge. The internal L1/L5 active GNSS antenna sits in the top of the case on a U.FL cable. The cell sits behind the board.

## Hard constraints

- **Board size:** at most 100 x 100 mm and **as small as possible**. Less PCB area is better. Plain rounded outline, no cut-outs or slots: the board takes repeated g-loads in aerobatics.
- **Layers:** at most 4. Keep the Rev A stack unless there is a documented reason: F.Cu signals + GND, In1 solid GND, In2 +3V3 pour, B.Cu signals + GND.
- **Component sides:** one side preferred, two sides allowed. As soon as two-sided placement gives the better board (size, RF, thermal, routing), switch to it and optimise the whole board for two sides. There is no need to justify each bottom-side part. In the step-2 review, say in one paragraph which way you went and why.
- **What the board must and need not carry:**
  - The display connects by its FPC and the antenna by its cable, so neither has to sit on the board.
  - The board must reach under the face keys and carry them on its front side: the four cross switches, the centre switch and SK1–SK3.
  - It must hold the AYF531035 FPC socket where the LS032's FPC reaches it within Sharp's bending rules (LD-29205C p. 38 ff.; outline 47.02 x 76.00 x 0.705 mm, p. 13).
  - Wherever the board sits under the display, give the maximum part height you allow there.
- **Keys:**
  - Cross: about 26 mm, four sealed tactile switches under one rocking cap.
  - Centre: a separate switch under a raised 10–12 mm cap.
  - Softkeys: about 15 mm pitch, directly under the display.
  - Power key: on the side edge. A side-actuated sealed switch at the board edge, or a top switch reached through the case side; propose one.
  - All keys are C&K KSC-series IP67 sealed switches. Pick the exact variants from the C&K datasheets (force, travel, height, side-actuated option, LCSC stock) and justify them.
- **GNSS RF:**
  - NEO-F10N to the BGS12WN6 switch, then to the U.FL socket (internal antenna) and to the edge SMA J50 (external antenna). 50 ohm grounded coplanar waveguide over In1, hand-routed and locked in `pcb.py` with a via fence, as in Rev A.
  - Both antennas are active, so both branches need a bias feed. Keep the Rev A external-antenna detection and short protection on the SMA branch (Q50, INA180A1, 1 + 22 ohm).
  - The internal branch: 3.3 V, about 10 mA, switched off in receiver standby and short-protected. Follow u-blox integration manual R04 appendix B.2 (LNA_EN-controlled supply, current limit) and document the values.
  - The internal antenna stays the hardware default (ANT_SEL pull-up as Rev A). Define how firmware switches to the SMA when an external antenna is detected.
  - Check from the Infineon datasheet whether the BGS12WN6 is specified at 1176 MHz (L5). If it is not, stop and report; do not choose a replacement yourself.
- **Radio:** ESP32-C6-MINI-1 antenna at a board edge, with its keep-out on every layer, flush with the edge. Nothing metal over it (display, cell). Do not put USB-C or the SMA on that edge.
- **Hand-fitted and DNP parts:**
  - The SMA J50 is on the board and in the BOM but **not assembled by JLCPCB**; the owner hand-solders it.
  - The **front-light option** is DNP (Do Not Populate):
    - Parts: a low-side MOSFET (SOT-23), resistors (0805, at least 0603) and a 2-pin LED connector (SMD with large pads, or through-hole).
    - Driven by PWM from PB5 (TIM3_CH2).
    - No leadless packages, room for a soldering iron, clear silkscreen.
  - Mark all of these as DNP in the BOM/CPL and say so in the README. Every other part must be assemblable by JLCPCB. Prefer LCSC stock and flag every part that needs global sourcing.
- **Keep the Rev A rules:**
  - Magnetometer far from the buck, the inductors, the cell current paths and the front-light LED lines.
  - Barometer with its part-free seal ring for the case hood.
  - SHT40-AD1F and the top-port mic in one environmental chamber at a board edge.
  - M3 mounting holes with 7 mm copper rings.
  - IMU axes on the silkscreen.
  - Logo and texts on the silkscreen as in Rev A, where space allows.
- **Connectors at the board edges,** placed so the case can seal each one:
  - USB-C: GCT USB4720, IP67.
  - microSD: the case puts a sealed door over it.
  - Battery JST-PH: the cell sits behind the board.
  - SMA J50.
  - Qwiic J63: inside the case.

## Changes from Rev A (details and datasheet references in the requirements, section 4)

- **NEO-M9N becomes NEO-F10N.** Use the pin table from the data sheet UBX-23002117 R05, table 10, p. 9. It is UART only; pin 9 is VCC_RF, pin 14 is LNA_EN. TIMEPULSE goes to the timer capture as GNSS_PPS was. The receiver runs in low-gain LNA mode because of the active antennas (IM 4.3.1); note this for firmware.
- **On-board SGGP.18.4.A.08 patch goes.** Add a U.FL socket for the internal Abracon APARC2511X-SG3L5 instead (datasheet rev. 08-27-25).
- **LS027B7DH01 becomes LS032B7DD02.** The FPC pin order is the same (spec LD-29205C table 4-1, p. 14), and so are the AYF531035 socket and the TPS61222 5 V supply.
- **SHT40-AD1B becomes SHT40-AD1F.** Confirm from the Sensirion SHT4x datasheet v7.3 that the land pattern is the same.
- **Keys.** The Choc V1 keys and their hotswap sockets go; there are now 9 C&K KSC sealed switches (see above). There are no A/B keys. The power latch circuit stays as Rev A, with the side power key in place of the old OK key.
- **USB-C becomes the GCT USB4720** (16-pin USB 2.0, IP67). Use GCT's drawing for the land pattern and the panel cut-out data for the case.
- **J62 camera/marker socket is removed.** Camera and marker go over BLE.
- **MCU pins (STM32H723VGT6, LQFP-100), from requirements 4.5:**

  | Function | Port | Read / use |
  | --- | --- | --- |
  | UP | PE8 | EXTI8 |
  | DOWN | PE9 | EXTI9 |
  | LEFT | PE3 | EXTI3 |
  | RIGHT | PC13 | EXTI13 |
  | CENTRE | PC6 | EXTI6 |
  | Power key | PD7 / PWR_BTN | EXTI7 |
  | SK1 | PA15 | EXTI15 |
  | SK2 | PD1 | EXTI1 |
  | SK3 | PC7 | polled |
  | Front light | PB5 | TIM3_CH2 |

  Re-check every pin against DS13313 rev 5. You may swap pins between keys of the same kind if the layout needs it.
- **No PSRAM.** The 512 MB GD5F4GM8UE is the only memory chip, plus the microSD.

## Working rules

- **Assume nothing.** Check every pin table, land pattern, electrical value and claim against the manufacturer's datasheet. Note document, revision and page in the README "Open items" style.
- If a datasheet cannot be fetched or read, say so and mark the item open. Never fill a gap from memory.
- Always give links to the parts and datasheets you used.
- Edit the generator scripts, never the `.kicad_*` files by hand.
- After each step: `check.py` clean, and, once routed, DRC with 0 errors and 0 unconnected.
- Stop for owner review after each of these steps:
  1. Schematic changes in `design.py` and `mklib.py`, the pin map, `check.py` result.
  2. Floor plan: board outline and placement only, with a top-view render, the board area, and the mechanical table for the case (as in the Rev A README, incl. key centres, FPC socket, U.FL, SMA, USB-C, microSD, battery plug, mounting holes).
  3. Routed board: DRC report and renders.
  4. README update.
- Commit in small, explained steps on your working branch. No pull request unless asked.

## Deliverables

- Updated `hardware/tools/*.py`, regenerated KiCad files, `kicad/logger.pdf`.
- DRC-clean board with BOM and CPL, the hand-fitted and DNP parts marked.
- Renders: top, bottom, hero.
- An updated `hardware/README.md` with:
  - the mechanical data table for the case
  - verified open items
  - a short list of anything that needs an owner decision
