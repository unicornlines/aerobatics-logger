"""Build the rev B board (../kicad/logger.kicad_pcb) from design.py and the placement below.

Nets come straight from design.py, so the board and schematic share one source.
Placement is by hand, block by block, in board coordinates (mm from the top-left corner, y down, seen from the front;
parts on the back are given in the same front-view coordinates). Hand copper (RF lines, fanouts) is locked here,
then route.py autoroutes the rest.

    python3 pcb.py               # placed board with the hand copper, ready for seed.py / route.py
    python3 pcb.py --place-only  # outline, parts, keep-outs and drawings only (floor-plan review)
    python3 pcb.py --drc         # also print the placement DRC (courtyards, clearances, edges)

Board: 48 x 78 mm, 4 layers, 1.6 mm: F.Cu signal + GND, In1 GND plane, In2 +3V3 pour, B.Cu signal + GND.
Two-sided: the front carries the keys and everything that has to face the display or the case front, the back the rest.
"""
import math, os, sys
import pcbnew
import design

HERE = os.path.dirname(os.path.abspath(__file__))
KICAD = os.path.join(HERE, "..", "kicad")
SYSFP = "/usr/share/kicad/footprints"
W, H = 48.0, 78.0              # width; H = y of the bottom edge
# The board reaches EXT mm further under the display than the first floor plan: its top edge sits at y = TOP, above
# y = 0, so the MCU, the GNSS module and the power blocks have room to spread (the board did not route at 78 mm).
# Coordinates below keep the first floor plan's origin; the case drawing counts from the top edge (y + EXT).
EXT = 6.0
TOP = -EXT
OX, OY = 100.0, 100.0 + EXT    # board top-left corner on the page at (100, 100)
MM = pcbnew.FromMM
SIG = 0.127                    # signal track width (default net class)
SIG_CLR = 0.1                  # signal clearance and narrowest track (maze.py's finishing runs; JLCPCB 4-layer: 0.09)

# Extra pads the footprint has but the symbol doesn't.
EXTRA_PADS = {("J60", "11"): "GND", ("J61", "MP"): "GND", ("J63", "MP"): "GND", ("J2", "MP"): "GND", ("J64", "MP"): "GND"}

# ref: (x, y, rotation, side) in board coordinates; side "F" or "B"
P = {}
def at(ref, x, y, rot=0, side="F"):
    P[ref] = (x, y, rot, side)
def row(refs, x, y, dx, dy, rot=0, side="F"):
    for i, r in enumerate(refs):
        at(r, x + i * dx, y + i * dy, rot, side)

# ---------------------------------------------------------------------------------------------------- the face
# Portrait, one hand. Top to bottom: the LS032B7DD02 display, three softkeys at 15 mm pitch, the 26 mm cross with its
# separate centre push. The display's FPC leaves its bottom (key-side) glass edge, centred, and folds 180 deg back under
# the glass (never toward the front polariser) into J61. The board covers the keys and the bottom 30 mm of the display.
CX = W / 2                         # centre line of the face: display, softkeys, cross
YE = 30.0                          # display glass edge on the FPC side (the display extends 76 mm up from here)
YS = YE + 8.0                      # softkey row: clears the FPC fold (to YE + 3) and the display bezel
YC = YS + 20.0                     # cross centre: 26 mm cross under the softkey caps with a 3 mm gap
ARM = 10.0                         # cross switches under the arms, 10 mm from the centre
LCD = dict(w=47.02, h=76.0, aa_w=42.672, aa_h=68.072, aa_c=39.784, fpc_w=9.47, fpc_l=13.63, stiff=4.5)  # LD-29205C fig. 14-1
UNDER_LCD_MAX = 2.9                # tallest front part under the display (glass back at 3.5 mm or more above F.Cu)

# --- Keys: nine C&K KSC441G (6.2 x 6.2, 5.2 mm high) on the front --------------------------------------------------------
KEYS = {"SW6": (CX - 15, YS, 0), "SW7": (CX, YS, 0), "SW8": (CX + 15, YS, 0),            # SK1, SK2, SK3
        "SW1": (CX, YC - ARM, 0), "SW2": (CX, YC + ARM, 0),                                # UP, DOWN
        "SW3": (CX - ARM, YC, 90), "SW4": (CX + ARM, YC, 90), "SW5": (CX, YC, 0)}          # LEFT, RIGHT, OK
for r, (x, y, rot) in KEYS.items():
    at(r, x, y, rot)
# Side power key: the same top-actuated switch near the right edge (actuator 3.5 mm from it), pressed by a lever or
# plunger in the case side wall.
at("SW9", W - 3.5, YC - 9.5, 90)

# --- Display connector J61: the FPC (13.63 mm from the glass edge) folds back under the glass; its tip ends about 6.4 mm
# inside the glass edge, so the socket's entry is 3.2 mm inside it. FPC strip and fold (x CX +- 4.75, y J61 .. YE + 3)
# stay free of parts. 5 V boost beside it.
at("J61", CX, YE - 4.0, 180)
row(["C64", "C65"], CX + 5.8, YE - 7.0, 0, 1.5, 0)          # at VDD / VDDA
row(["R67", "R72"], CX + 5.8, YE - 4.0, 0, 1.5, 0)          # SCS and DISP pull-downs
at("U16", CX + 9.6, YE - 4.6, 0); at("L60", CX + 14.2, YE - 4.4, 90)
at("C62", CX + 9.6, YE - 7.6, 0); at("C63", CX + 9.6, YE - 1.6, 0)

# --- MCU (front, under the display), decoupling all round, crystals and the VDDA filter in the gap to the NEO ---------
MX, MY = 30.5, 12.0
at("U5", MX, MY)
# top: pins 99/100 and BOOT0 (94), 4.6 mm above the pin row so the top pins can escape under them
at("C24", MX - 6.9, -3.8, 0); at("C25", MX - 4.1, -3.8, 0); at("R20", MX - 1.1, -3.8, 0)
# right: VCAP 73 (C26) and pins 74/75 (C22) in the top-right corner, VCAP 48 (C27) and pins 49/50 (C23) under the
# bottom-right corner, each beside its pins, so the right pin row keeps a free band for its vias (absolute positions,
# placed after the shift below)
CORNER_CAPS = {"C26": (40.0, 1.0, 90), "C22": (38.0, -1.2, 0), "C27": (36.6, 19.2, 0), "C23": (39.6, 18.6, 0)}
# Crystals as two compact groups left of their pins (LSE 8/9, HSE 12/13), between the NEO and the MCU, with a 2.4 mm
# band in front of the left pin row left free for the other pins' escapes; C20 at pins 10/11. (The first floor plan
# had them as one column right along the pin row, which boxed in the left pins.) VDDA filter below the lower-left corner.
at("Y2", 18.3, 3.2, 90); at("C32", 16.4, 2.4, 180); at("C33", 16.4, 4.0, 180)   # GND ends outward
at("Y1", 18.0, 7.5, 90); at("C30", 15.25, 6.1, 180); at("C31", 15.25, 8.2, 180)
at("C20", 20.9, 7.25, 90)
at("C10", 18.9, 18.6, 90); at("FB1", 20.6, 18.6, 90); at("C11", 18.9, 21.2, 90); at("C28", 20.6, 21.0, 0)   # VDDA
at("C29", 22.6, 12.6, 90, "B"); at("C21", 22.6, 15.4, 90, "B")                         # NRST, pins 19/20: behind
# --- IMU below the NEO, near the board's middle
at("U6", 14.5, 29.6, 0); at("C40", 13.0, 32.6, 90); at("C41", 15.0, 32.6, 90)

# --- 3.3 V buck (front, right of the MCU, under the display) ---------------------------------------------------------------
# U3 turned so each pin group faces its parts: PVIN (top) under the input caps, SW (bottom) onto the inductor, FB
# (right) beside its divider, EN / VOS / PGND (left). Input loop C5/C6 -> PVIN / PGND and the SW node stay short.
at("C5", 43.9, 8.47, 180); at("C6", 43.9, 10.45, 180)                                     # VSYS in, VSYS pads over PVIN
at("U3", 44.4, 13.6, 90); at("L1", 44.15, 18.1, 270)
at("C8", 43.0, 22.1, 270); at("C9", 45.4, 22.1, 270)                                    # 3V3 out, under the inductor
at("C7", 46.6, 10.4, 90)                                                                # soft start, at SS
at("R7", 47.05, 13.6, 270); at("R8", 47.05, 15.5, 270)                                    # FB divider, FB node at pin 5

# --- GNSS (front, left, under the display) --------------------------------------------------------------------------------
# NEO-F10N with RF_IN (pin 11) at its bottom-left; the RF switch, DC blocks and the internal antenna's U.FL in the strip
# between the module and the softkeys; the SMA line runs down the left edge to J50. RF lines: 50 ohm GCPWG on F.Cu.
# The RF_IN pad (pin 11) faces the left edge with 2.9 mm to spare, so the line leaves it outward and turns down, as in
# u-blox's layout (IM R04 fig. 14, p. 54).
NEO = (9.9, 18.6)
at("U10", *NEO, 0)
at("FB2", 5.0, 8.9, 0); at("C50", 8.1, 8.9, 0); at("C51", 10.6, 8.9, 0)               # VCC filter above the module
SWX, SWY = 2.2, 30.4
at("U18", SWX, SWY, 90)                                    # SKY13351: INPUT top, OUTPUT1 (SMA) bottom-left, OUTPUT2 bottom-right
at("C59", SWX, 28.0, 270)                                  # DC block NEO -> switch INPUT
at("C58", 1.3, 32.3, 90, "B"); at("C151", 3.4, 32.6, 90, "B")  # control-line RF bypass, at the control vias
at("C55", 1.85, 32.4, 270)                                 # DC block switch OUTPUT1 -> SMA
at("C54", 4.1, 31.1, 0)                                    # DC block switch OUTPUT2 -> internal antenna
at("J51", 9.0, 31.6, 0)                                    # U.FL to the internal antenna (cable to the case top)
at("L51", 6.0, 32.6, 90); at("C150", 5.2, 34.0, 180)         # internal antenna bias tee
# SMA branch: edge SMA at the bottom-left corner (all plug connectors on the bottom edge). The RF line runs down the
# left edge (x ~2) and turns in above the jack, where its bias tee and ESD sit; the switched feed and the current
# sense in the left column between the environmental chamber and the jack.
SMA_X = 6.0
at("J50", SMA_X, H - 2.1, 0)
at("D50", 2.9, H - 6.8, 0); at("L50", 7.0, H - 5.2, 180); at("C52", 8.6, H - 6.6, 90); at("FB51", 9.6, H - 7.6, 90)
at("R50", 8.4, YC - 0.6, 90); at("R51", 5.0, YC - 2.6, 90); at("C56", 5.0, YC + 0.4, 90)
at("Q50", 6.0, YC + 4.6, 0); at("R54", 9.0, YC + 4.6, 90)
at("U19", 6.0, YC + 8.8, 90); at("R52", 9.0, YC + 7.6, 90); at("C57", 9.0, YC + 9.8, 90)

# --- Bottom edge: SMA (left), microSD (centre, on the back), USB-C (right): every plug connector in one wall -----------
USB_X = 40.7
at("J1", USB_X, H - 4.5, 0)                                # GCT USB4730: plug from the bottom edge
# Environmental chamber at the left edge under SK1 (nothing else within 1.2 mm): the case walls it off and vents it
# through the left side wall. SHT40 on a copper-free island (no pour on any layer, thin traces), mic beside it. The
# SMA's RF line runs under the chamber along the edge (x ~2), outside the island.
at("U17", 5.6, 45.0, 0); at("C49", 8.6, 45.0, 90)
at("MK1", 6.4, 48.3, 0); at("C53", 9.6, 48.3, 90)
SHT_ISLAND = (4.0, 43.8, 7.2, 46.2)
CHAMBER = (0.5, 42.6, 10.3, 50.6)

# --- Right edge, key region: power key (above), barometer with its seal ring, magnetometer -----------------------------
# Barometer: the case seals a hood onto the front round it (cockpit air, or a hose to the static port), so the front
# keeps a part-free ring of 1.8 mm round its courtyard; its caps sit just outside.
BARO = (42.0, YC + 0.6)
at("U7", *BARO, 0)
at("C42", BARO[0] + 4.7, BARO[1] - 1.4, 90); at("C43", BARO[0] + 4.7, BARO[1] + 1.0, 90)
# Magnetometer: in the cross's lower-right corner, far from the buck, the inductors, the cell and its currents, and the
# front-light lines; its 1.8 V LDO and the I2C pull-ups beside it
at("U9", 33.0, YC + 9.2, 0)
at("C46", 31.4, YC + 11.4, 0); at("C47", 33.6, YC + 11.4, 0); at("C48", 35.0, YC + 8.8, 90)
at("U8", 38.0, YC + 9.0, 90)
row(["C44", "C45", "R40", "R41"], 38.4, YC + 8.0, 0, 1.6, 0, "B")                       # LDO caps and I2C pull-ups behind it
# Status and charge LEDs in the cross's upper-right corner (visible through the case face)
at("D21", 33.0, YS + 6.0, 0); at("R22", 33.0, YS + 7.8, 0)
at("D22", 36.8, YS + 6.0, 0); at("R104", 36.8, YS + 7.8, 0)
# RTC / GNSS backup supercap (5.4 mm tall): front, cross's upper-left corner
at("C34", 14.1, YC - 11.4, 90)

# ------------------------------------------------------------------------------------------------------------ the back
# Radio: ESP32-C6-MINI-1U on the back, right (no edge needed: its 2.4 GHz antenna sits in the top of the case on the
# module's MHF III connector)
at("U11", 39.6, YS + 3.6, 0, "B")
at("C80", 30.8, YS + 0.4, 90, "B"); row(["C81", "R80", "C82", "R84"], 30.8, YS + 3.4, 0, 1.9, 90, "B")
row(["R83", "R82", "R81"], 37.4, YS + 11.4, 1.5, 0, 90, "B"); at("R85", 42.4, YS + 11.4, 90, "B")
row(["TP81", "TP80"], 44.6, YS + 11.6, 2.0, 0, 0, "B")
at("D20", 12.0, 46.0, 90, "B"); at("R21", 12.0, 49.0, 90, "B")                          # backup cap charge diode and 1k

# microSD: back, centred on the bottom edge, card in through the bottom wall (the case puts a sealed door over it)
at("J60", CX + 1.2, H - 9.0, 180, "B")
row(["R60", "R61", "R62", "R63", "R64", "R65"], 13.4, 55.6, 0, 1.25, 0, "B")
at("C60", 10.6, 57.6, 90, "B"); at("C61", 10.6, 60.6, 90, "B")

# Log flash: back, under the MCU's OCTOSPI corner (pins 36-41 and 58-60), its decoupling and pull-ups below it
at("U12", MX + 3.5, MY + 4.2, 0, "B")
row(["C90", "C91", "R90", "R91", "R92"], MX + 0.3, MY + 9.4, 1.5, 0, 90, "B")

# Battery: JST PH 3-pin side entry on the back at the top edge, opening at the edge (the cell behind the board plugs in
# from above); cell protection below it
at("J2", 13.6, 5.2, 0, "B")
at("F2", 9.0, 13.0, 90, "B")
at("Q3", 12.2, 12.6, 0, "B"); at("Q4", 12.2, 16.4, 0, "B")
at("U15", 16.8, 12.6, 0, "B"); row(["R113", "R112", "C109"], 15.6, 15.4, 1.4, 0, 90, "B")
at("R111", 20.0, 12.0, 0, "B"); at("R110", 20.0, 13.4, 0, "B")
at("Q1", 8.2, 19.2, 0, "B"); at("R105", 12.0, 19.8, 90, "B")
# Charger: back, centre, below the SWD pads. Not under the MCU: the back under and round the LQFP-100 stays free for
# its escape vias. VBAT cap on the BAT side (pins 2/3), VSYS caps on the OUT side (10/11), input cap at IN (13);
# ISET / ILIM / TMR resistors under it, the two current-step FETs below them.
CHX, CHY = 23.6, 38.6
at("U13", CHX, CHY, 0, "B")
at("C106", CHX - 3.7, CHY, 90, "B")
at("C104", CHX + 4.0, CHY - 2.6, 0, "B"); at("C105", CHX + 4.0, CHY - 0.6, 0, "B"); at("C2", CHX + 4.0, CHY + 1.6, 0, "B")
row(["R117", "R101", "R102", "R115", "R114"], CHX - 2.6, CHY + 3.7, 1.4, 0, 90, "B")
at("Q5", CHX - 3.4, CHY + 6.4, 0, "B"); at("R103", CHX - 1.0, CHY + 6.4, 90, "B")
at("Q6", CHX + 1.4, CHY + 6.4, 0, "B"); at("R116", CHX + 4.0, CHY + 6.4, 90, "B")
at("R100", CHX - 2.6, CHY - 2.8, 0, "B"); at("R118", CHX + 0.4, CHY - 2.8, 0, "B")

# Power latch, power-fail comparator, VBAT divider, 3V3 power-good pull-up: back, right, under the buck
at("D23", 41.8, 10.2, 0, "B"); at("D24", 45.7, 10.2, 0, "B")       # x 39.3-39.8 left free for the MCU pins' vias
row(["R119", "R120", "C110", "R121", "R122"], 40.0, 13.4, 1.5, 0, 90, "B")
at("U4", 43.9, 18.2, 90, "B"); row(["C12", "C13"], 46.6, 17.2, 0, 2.0, 90, "B")
row(["R10", "R11", "R12"], 40.9, 16.8, 0, 1.4, 0, "B")
row(["R106", "R107", "C107", "R9"], 40.2, 22.6, 1.5, 0, 90, "B")

# USB-C protection, CC pull-downs and CC sense: back, behind the receptacle (clear of its shell slots)
at("U1", 35.0, YS + 12.4, 90, "B"); at("D1", 35.0, YS + 17.2, 90, "B")
row(["R1", "R2", "R3", "C1", "R108", "R109", "C108"], 35.0, YS + 20.6, 0, 1.2, 0, "B")

# GNSS antenna switch control and the internal antenna's switched, current-limited supply: back, under the module
# (clear of the U.FL's all-layer keep-out)
row(["Q51", "Q53", "Q55", "Q54"], 6.4, 22.6, 4.1, 0, 0, "B")      # clear of the vias round the NEO's RF_IN pad
row(["Q52", "Q56"], 6.4, 26.4, 4.1, 0, 0, "B")
row(["R53", "R59", "R55", "R56", "R57", "R58"], 13.6, 26.4, 1.4, 0, 90, "B")

# MCU odds and ends on the back: SWD pads (Tag-Connect TC2030-NL, no height; its locating holes land in the part-free
# FPC strip on the front), mic clock resistor at PB0, SAFEBOOT pad
at("J20", 35.0, -3.3, 0, "B")      # Tag-Connect above the MCU beside its SWD pins, out of the crowded band under it
at("R42", 26.6, 23.6, 0, "B")
at("TP50", 1.8, 9.2, 0, "B")

# Qwiic socket (cable inside the case) with its PTC, pull-ups and ESD: back, right, below the radio
at("J63", 44.0, YC - 3.4, 90, "B")
at("U14", 38.6, YC - 2.4, 90, "B"); row(["F1", "R70", "R71"], 38.4, YC + 1.0, 0, 1.3, 0, "B")

# Front-light option (DNP, hand-fitted): back, left, 0805 / SOT-23 with room for the iron round them
at("J64", 5.4, 38.6, 90, "B")
at("Q70", 15.8, 34.0, 0, "B"); at("R73", 15.8, 37.2, 0, "B"); at("R74", 15.8, 39.6, 0, "B"); at("R75", 15.8, 42.0, 0, "B")

# Blocks moved up into the extension (y offsets against the first floor plan above): the MCU with its side caps, flash
# and SWD odds; the buck; and on the back the latch / power-fail block and the battery block (J2 stays at the top edge).
# The GNSS module, its RF chain and the IMU stay where the first floor plan had them, which leaves the room above the
# module for the crystals. The FPC socket J61 and its parts stay where the display's FPC reaches.
MOVE_UP = [
    (3.5, "U5 C29 C21 U12 C90 C91 R90 R91 R92 R42"),
    (5.0, "C5 C6 U3 L1 C8 C9 C7 R7 R8 D23 D24 R119 R120 C110 R121 R122 U4 C12 C13 R10 R11 R12 R106 R107 C107 R9"),
    (EXT, "J2"), (5.0, "F2 Q3 Q4 U15 R113 R112 C109 R111 R110 Q1 R105"),
]
for dy, refs in MOVE_UP:
    for r in refs.split():
        x, y, rot, side = P[r]
        P[r] = (x, y - dy, rot, side)
for r, (x, y, rot) in CORNER_CAPS.items():
    at(r, x, y, rot)
RF_UP = 0.0                        # the GNSS block's shift, for its hand copper (it stays where the first floor plan had it)


def shift_rf(pts):
    """Hand RF / control copper round the antenna switch moves with the GNSS block; the SMA line's lower end stays."""
    return [(x, y - RF_UP if y < 34.5 else y) for x, y in pts]


def set_model(f, name, rz):
    m = pcbnew.FP_3DMODEL()
    m.m_Filename = "${KIPRJMOD}/3d/" + name
    m.m_Rotation = pcbnew.VECTOR3D(0, 0, rz)
    f.Models().clear()
    f.Models().push_back(m)


def load(fp):
    lib, name = fp.split(":")
    path = os.path.join(KICAD, "logger.pretty") if lib == "logger" else os.path.join(SYSFP, lib + ".pretty")
    f = pcbnew.FootprintLoad(path, name)
    if f is None:
        raise SystemExit(f"footprint not found: {fp}")
    f.SetFPID(pcbnew.LIB_ID(lib, name))
    return f


def edge_line(board, x1, y1, x2, y2):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pcbnew.VECTOR2I(MM(OX + x1), MM(OY + y1)))
    s.SetEnd(pcbnew.VECTOR2I(MM(OX + x2), MM(OY + y2)))
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1))
    board.Add(s)


def edge_arc(board, cx, cy, sx, sy, angle):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetCenter(pcbnew.VECTOR2I(MM(OX + cx), MM(OY + cy)))
    s.SetStart(pcbnew.VECTOR2I(MM(OX + sx), MM(OY + sy)))
    s.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(angle, pcbnew.DEGREES_T), True)
    s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1))
    board.Add(s)


def outline(board, r=2.0):
    """Plain rounded rectangle: no cut-outs or slots anywhere, the board takes repeated g loads. The radio antenna has
    its copper keep-out (in the module footprint) instead of a notch."""
    t = TOP
    edge_line(board, r, t, W - r, t); edge_line(board, W, t + r, W, H - r)
    edge_line(board, W - r, H, r, H); edge_line(board, 0, H - r, 0, t + r)
    edge_arc(board, W - r, t + r, W - r, t, 90); edge_arc(board, W - r, H - r, W, H - r, 90)
    edge_arc(board, r, H - r, r, H, 90); edge_arc(board, r, t + r, 0, t + r, 90)


def island(board, x0, y0, x1, y1, layers=None, tracks=True):
    """Copper-free island round the humidity sensor: no pour on any layer, tracks allowed (its own thin ones).
    Also the patch antenna's feed keep-out (layers and tracks given)."""
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True); z.SetLayerSet(layers or pcbnew.LSET.AllCuMask(4))
    z.SetDoNotAllowCopperPour(True); z.SetDoNotAllowTracks(not tracks); z.SetDoNotAllowVias(not tracks)
    z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False)
    ol = z.Outline(); ol.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)):
        ol.Append(MM(OX + x), MM(OY + y))
    board.Add(z)


def zone(board, net, layer, inset=0.3):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer); z.SetNet(net)
    pts = [(inset, TOP + inset), (W - inset, TOP + inset), (W - inset, H - inset), (inset, H - inset)]
    ol = z.Outline(); ol.NewOutline()
    for x, y in pts:
        ol.Append(MM(OX + x), MM(OY + y))
    z.SetMinThickness(MM(0.2)); z.SetLocalClearance(MM(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(MM(0.25)); z.SetThermalReliefSpokeWidth(MM(0.3))
    board.Add(z)
    return z


# ------------------------------------------------------------------------------------------------ holes, hand copper
# Top corners; the bottom pair moved in, since the bottom edge carries the plug connectors: one in the cross's lower-left
# corner, one at the right edge above the USB-C.
HOLES = [(4.0, TOP + 4.0), (W - 4.0, TOP + 4.0), (13.8, YC + 10.4), (W - 4.0, YC + 8.0)]   # board coordinates
HOLE_KEEPOUT = 7.0             # mm: hole pad diameter, so parts, tracks and vias stay off it on every layer; the case bosses clamp here

# Hand copper, locked before autorouting (filled in for the routing step; empty for the floor plan):
#   RF_TRACKS (net, points, width) on F.Cu; TRACKS (net, points, side, width); HAND_VIAS (net, x, y);
#   FANOUT (ref, pad or net, dx, dy) -> GND via at pad + (dx, dy); FANOUT_INWARD / FANOUT_AXIAL; PREROUTE pad-to-pad.
RF_NETS = ["GNSS_RF_IN", "ANT_COM", "ANT_INT_SW", "ANT_INT", "ANT_EXT_SW", "GNSS_EXT_RF"]
# GNSS RF, board coordinates: (net, points, width). 50 ohm GCPWG on F.Cu over In1 (0.34 mm, 0.45 mm gaps); 0.2 mm only
# where the lines meet the 0.35 mm-pitch switch. NEO RF_IN leaves outward and turns down (u-blox IM R04 fig. 14),
# the SMA line runs down the left edge and turns in above the jack.
RF_TRACKS = [
    ("GNSS_RF_IN", [(3.9, 24.5), (2.6, 24.5), (2.2, 24.9), (2.2, 27.52)], 0.34),
    ("ANT_COM", [(2.2, 28.48), (2.2, 29.2)], 0.34), ("ANT_COM", [(2.2, 29.2), (2.2, 29.915)], 0.2),
    ("ANT_EXT_SW", [(1.85, 30.885), (1.85, 31.92)], 0.2),
    ("GNSS_EXT_RF", [(1.85, 32.88), (1.85, 72.4), (2.25, 72.8), (5.6, 72.8), (6.0, 73.2), (6.0, 74.6)], 0.34),
    ("GNSS_EXT_RF", [(1.85, 71.2), (2.415, 71.2)], 0.3), ("GNSS_EXT_RF", [(6.0, 72.8), (6.515, 72.8)], 0.3),
    ("ANT_INT_SW", [(2.55, 30.885), (2.55, 31.1), (2.9, 31.1)], 0.2), ("ANT_INT_SW", [(2.9, 31.1), (3.62, 31.1)], 0.34),
    ("ANT_INT", [(4.58, 31.1), (5.08, 31.6), (7.95, 31.6)], 0.34), ("ANT_INT", [(6.0, 31.6), (6.0, 32.115)], 0.25),
]
# Switch control and ground: control lines to vias (bypass caps and the logic sit on the back), the switch's ground
# strip out to a via on each side; GND vias right beside the NEO's RF_IN pad (pins 10 and 12).
TRACKS = [("ANT_SEL", [(1.85, 29.915), (1.4, 29.915), (1.0, 29.515), (1.0, 29.3)], "F", 0.15),
          ("ANT_SEL_N", [(2.55, 29.915), (3.0, 29.915), (3.4, 29.515), (3.4, 29.3)], "F", 0.15),
          ("GND", [(1.6, 30.4), (0.9, 30.4)], "F", 0.15), ("GND", [(2.8, 30.4), (3.6, 30.4)], "F", 0.15),
          ("GND", [(3.0, 23.4), (2.4, 23.4)], "F", 0.2), ("GND", [(3.9, 25.6), (4.0, 26.6)], "F", 0.2),
          # SHT40 supply straight across to its bypass cap C49 (the island has no pour; C49's GND via is a fanout)
          ("GND", [(6.3, 44.6), (8.6, 44.6)], "F", 0.2), ("+3V3", [(6.3, 45.4), (8.6, 45.4)], "F", 0.2),
          # buck EN (pin 13): out to a via in the 0.9 mm gap between the VCAP and VOS lines, EN parts on the back
          ("PWR_EN", [(42.938, 7.85), (42.15, 7.85), (41.85, 8.15), (41.85, 8.9)], "F", 0.127)]
HAND_VIAS = [("ANT_SEL", 1.0, 29.3), ("ANT_SEL_N", 3.4, 29.3), ("GND", 0.9, 30.4), ("GND", 3.6, 30.35),
             ("GND", 2.4, 23.4), ("GND", 4.0, 26.6), ("PWR_EN", 41.85, 8.9)]
# Hand fanouts, locked before autorouting: (ref, pad or net, dx, dy) -> via at pad + (dx, dy) mm. Crystal load caps get
# their GND via on the far side from the crystal; corner balls and boxed-in ground pins get theirs straight out.
RF_TRACKS = [(n, shift_rf(pts), w) for n, pts, w in RF_TRACKS]
TRACKS = [(n, shift_rf(pts), side, w) for n, pts, side, w in TRACKS]
HAND_VIAS = [(n, *shift_rf([(x, y)])[0]) for n, x, y in HAND_VIAS]
FANOUT = [("U9", "C3", 0.55, 0.55), ("C30", "GND", 0.0, -0.95), ("C31", "GND", 0.0, 0.95),
          ("U6", "6", 0.0, 0.9), ("U7", "9", 0.75, 0.0)]
FANOUT_INWARD = ["U5"]
FANOUT_AXIAL = [("U10", "24", -1)]
PREROUTE = [("U16", "1", "U16", "6", "F", 0.25)]   # LCD boost: VIN and EN tied straight across the package
PREROUTE_PATH = []

# 3D models that KiCad 7 doesn't ship or ships turned the wrong way, from kicad/3d/: ref -> (file, rotation about z).
# J50: KiCad 7's SMA-J-P-X footprint has the jack along its +y, but the only model for this part (KiCad 9's renamed
# SMA-J-P-H, kicad-packages3D) runs along its own +x, so it is turned +90 deg.
MODELS = {"J50": ("SMA_Samtec_SMA-J-P-H-ST-EM1_EdgeMount.step", 90)}

# ------------------------------------------------------------------------------------------------------- silkscreen
SILK_REF_PREFIXES = ("U", "J")          # ICs and connectors keep their reference on the silkscreen
LABELLED = {"J1", "J2", "J20", "J50", "J51", "J60", "J61", "J63", "J64"}   # ...unless a function label replaces it (LABELS)
REF_POS = {"U5": P["U5"][:2], "U10": P["U10"][:2]}  # references centred in big outlines

# Silkscreen labels: (text, x, y, rotation, size_mm, layer[, italic])
LABELS = [
    ("SK1", CX - 15, YS + 4.6, 0, 0.8, "F"), ("SK2", CX, YS + 4.6, 0, 0.8, "F"), ("SK3", CX + 15, YS + 4.6, 0, 0.8, "F"),
    ("UP", CX + 4.4, YC - ARM - 2.8, 0, 0.8, "F"), ("DOWN", CX + 5.0, YC + ARM + 2.8, 0, 0.8, "F"),
    ("LEFT", CX - ARM, YC + 7.2, 0, 0.8, "F"), ("RIGHT", CX + ARM, YC + 7.2, 0, 0.8, "F"), ("OK", CX + 4.4, YC + 2.8, 0, 0.8, "F"),
    ("POWER", W - 3.5, YC - 2.0, 0, 0.8, "F"),
    ("USB", USB_X - 7.6, H - 1.4, 0, 0.8, "F"), ("GNSS EXT", SMA_X + 7.6, H - 1.4, 0, 0.7, "F"), ("GNSS INT", 9.2, 28.4 - RF_UP, 0, 0.7, "F"),
    ("LCD", CX - 6.5, YE - 0.6, 0, 0.8, "F"), ("STATUS", 33.0, YS + 9.4, 0, 0.6, "F"), ("CHG", 36.8, YS + 4.6, 0, 0.6, "F"),
    ("BAT 1S", 13.6, 11.2 - EXT, 0, 0.8, "B"), ("SWD", 35.0, -1.3, 0, 0.8, "B"), ("microSD", CX, 59.0, 0, 0.8, "B"),
    ("I2C", 44.0, YC + 1.4, 0, 0.8, "B"), ("FRONT LIGHT", 8.0, YS - 5.4, 0, 0.7, "B"), ("DNP", 8.0, YS - 4.4, 0, 0.7, "B"),
    # Back, centre column (the front has no room left outside the display and the keys): logo, brand, motto
    ("UNICORNLINES®", CX, 47.9, 0, 1.0, "B"), ("Never Stop Dreaming", CX, 49.2, 0, 0.8, "B", True),
    ("INVENIAM VIAM AUT FACIAM", CX, 50.7, 0, 0.9, "B"), ("rev B  2026-11", CX, 52.1, 0, 0.9, "B"),
    ("PER PERFECTIONEM AD FELICITATEM", CX, 53.4, 0, 0.7, "B", True),
]
LOGO = ("Unicornlines_Logo", 6.0, 50.0, "B")  # 9.5 mm, back, left edge behind the environmental chamber
IMU_AXES = (17.0, 31.0)            # right of the IMU U6 (ICM-45686, pin 1 top-left: +X right, +Y up, +Z out of the top)


def tidy_refs(f, ref):
    """Small references on silk for ICs and connectors; everything else goes to the fab layer only."""
    t = f.Reference()
    t.SetTextSize(pcbnew.VECTOR2I(MM(0.8), MM(0.8))); t.SetTextThickness(MM(0.12))
    if ref in REF_POS:
        t.SetPosition(pcbnew.VECTOR2I(MM(OX + REF_POS[ref][0]), MM(OY + REF_POS[ref][1])))
        t.SetTextAngle(pcbnew.EDA_ANGLE(REF_POS[ref][2] if len(REF_POS[ref]) > 2 else 0, pcbnew.DEGREES_T))
        if ref == "U5":
            t.SetTextSize(pcbnew.VECTOR2I(MM(1.2), MM(1.2)))
    if not ref.startswith(SILK_REF_PREFIXES) or ref in LABELLED:
        t.SetLayer(pcbnew.F_Fab if f.GetLayer() == pcbnew.F_Cu else pcbnew.B_Fab)


def drawings(board):
    """Dwgs.User (for the case design): the display module, its active area, the FPC and its fold zone, the key caps,
    the power-key lever, the environmental chamber and the baro seal ring."""
    def seg(a, b):
        sh = pcbnew.PCB_SHAPE(board); sh.SetShape(pcbnew.SHAPE_T_SEGMENT); sh.SetLayer(pcbnew.Dwgs_User); sh.SetWidth(MM(0.1))
        sh.SetStart(pcbnew.VECTOR2I(MM(OX + a[0]), MM(OY + a[1]))); sh.SetEnd(pcbnew.VECTOR2I(MM(OX + b[0]), MM(OY + b[1])))
        board.Add(sh)
    def rect(x0, y0, x1, y1):
        for a, b in (((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))):
            seg(a, b)
    def circle(x, y, r):
        c = pcbnew.PCB_SHAPE(board); c.SetShape(pcbnew.SHAPE_T_CIRCLE); c.SetLayer(pcbnew.Dwgs_User); c.SetWidth(MM(0.1))
        c.SetCenter(pcbnew.VECTOR2I(MM(OX + x), MM(OY + y))); c.SetEnd(pcbnew.VECTOR2I(MM(OX + x + r), MM(OY + y)))
        board.Add(c)
    def note(s, x, y, size=1.0):
        t = pcbnew.PCB_TEXT(board); t.SetText(s); t.SetLayer(pcbnew.Dwgs_User)
        t.SetPosition(pcbnew.VECTOR2I(MM(OX + x), MM(OY + y))); t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size)))
        t.SetTextThickness(MM(size * 0.12)); board.Add(t)
    d = LCD
    rect(CX - d["w"] / 2, YE - d["h"], CX + d["w"] / 2, YE)                                   # glass 47.02 x 76
    aa_y = YE - d["aa_c"]
    rect(CX - d["aa_w"] / 2, aa_y - d["aa_h"] / 2, CX + d["aa_w"] / 2, aa_y + d["aa_h"] / 2)   # active area 42.672 x 68.072
    rect(CX - d["fpc_w"] / 2, YE, CX + d["fpc_w"] / 2, YE + 3.0)                             # FPC fold zone (above the board)
    rect(CX - d["fpc_w"] / 2, YE - 6.4, CX + d["fpc_w"] / 2, YE)                             # FPC back under the glass to J61
    note("LS032B7DD02 glass", CX, YE - 2.0 - 30.0, 1.2)
    note("FPC fold", CX, YE + 1.5, 0.8)
    for r in ("SW6", "SW7", "SW8"):                                                            # softkey caps 13 x 8
        x, y, _ = KEYS[r]
        rect(x - 6.5, y - 4.0, x + 6.5, y + 4.0)
    arm, half = 13.0, 4.5                                                                     # 26 mm cross, 9 mm arms
    pts = [(-half, -arm), (half, -arm), (half, -half), (arm, -half), (arm, half), (half, half), (half, arm),
           (-half, arm), (-half, half), (-arm, half), (-arm, -half), (-half, -half), (-half, -arm)]
    for a, b in zip(pts, pts[1:]):
        seg((CX + a[0], YC + a[1]), (CX + b[0], YC + b[1]))
    circle(CX, YC, 5.5)                                                                       # 11 mm centre cap (OK)
    rect(W - 0.0, YC - 9.5 - 4.0, W + 2.5, YC - 9.5 + 4.0)                                    # power-key button in the side wall
    note("POWER (side)", W + 1.2, YC - 9.5 - 5.0, 0.8)
    x0, y0, x1, y1 = CHAMBER
    rect(x0, y0, x1, y1)
    note("env. chamber", (x0 + x1) / 2, y0 - 0.8, 0.6)
    bx, by = BARO
    rect(bx - 3.05, by - 3.05, bx + 3.05, by + 3.05)                                          # baro hood seal ring (part-free)


def text(board, s, x, y, rot, size, layer, italic=False):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s); t.SetPosition(pcbnew.VECTOR2I(MM(OX + x), MM(OY + y)))
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size))); t.SetTextThickness(MM(size * 0.15))
    t.SetTextAngle(pcbnew.EDA_ANGLE(rot, pcbnew.DEGREES_T))
    t.SetLayer(pcbnew.F_SilkS if layer == "F" else pcbnew.B_SilkS)
    t.SetItalic(italic)
    if layer == "B":
        t.SetMirrored(True)
    board.Add(t)


def silk_line(board, x1, y1, x2, y2, w=0.15):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pcbnew.VECTOR2I(MM(OX + x1), MM(OY + y1))); s.SetEnd(pcbnew.VECTOR2I(MM(OX + x2), MM(OY + y2)))
    s.SetLayer(pcbnew.F_SilkS); s.SetWidth(MM(w))
    board.Add(s)


def axes(board, x, y, L=2.4, a=0.5):
    silk_line(board, x, y, x + L, y); silk_line(board, x + L, y, x + L - a, y - a / 2); silk_line(board, x + L, y, x + L - a, y + a / 2)
    silk_line(board, x, y, x, y - L); silk_line(board, x, y - L, x - a / 2, y - L + a); silk_line(board, x, y - L, x + a / 2, y - L + a)
    text(board, "X", x + L + 0.9, y, 0, 0.8, "F"); text(board, "Y", x, y - L - 0.9, 0, 0.8, "F")
    c = pcbnew.PCB_SHAPE(board); c.SetShape(pcbnew.SHAPE_T_CIRCLE); c.SetLayer(pcbnew.F_SilkS); c.SetWidth(MM(0.15))
    c.SetCenter(pcbnew.VECTOR2I(MM(OX + x), MM(OY + y))); c.SetEnd(pcbnew.VECTOR2I(MM(OX + x + 0.45), MM(OY + y)))
    board.Add(c)
    silk_line(board, x - 0.05, y, x + 0.05, y, 0.25)          # dot: Z points out of the board
    text(board, "Z", x, y + 1.3, 0, 0.8, "F")


def passive_gnd_vias(board, taken):
    """Every 2-pad R/C with a GND end gets its own via just beyond that pad, in line with the part
    (or to the side when that spot is taken). Done before autorouting, so ground never depends on the pour."""
    import math
    done = {(r, n) for r, n, *_ in taken}
    pads = [p for f in board.GetFootprints() for p in f.Pads()]
    vias = []
    out = []
    for f in board.GetFootprints():
        ref = f.GetReference()
        if not ref.startswith(("C", "R")) or len(f.Pads()) != 2:
            continue
        g = [p for p in f.Pads() if p.GetNetname() == "GND"]
        if len(g) != 1 or (ref, g[0].GetNumber()) in done or g[0].GetAttribute() != pcbnew.PAD_ATTRIB_SMD:
            continue
        gp = g[0]; other = next(p for p in f.Pads() if p is not gp)
        d = gp.GetPosition() - other.GetPosition()
        L = math.hypot(d.x, d.y); ux, uy = d.x / L, d.y / L
        along = (abs(ux) * gp.GetSize().x + abs(uy) * gp.GetSize().y) / 2e6 if f.GetOrientationDegrees() % 180 == 0 else \
                (abs(ux) * gp.GetSize().y + abs(uy) * gp.GetSize().x) / 2e6
        across = max(gp.GetSize().x, gp.GetSize().y) / 2e6
        for vx, vy in ((ux * (along + 0.45), uy * (along + 0.45)),
                       (-uy * (across + 0.45), ux * (across + 0.45)), (uy * (across + 0.45), -ux * (across + 0.45))):
            c = gp.GetPosition() + pcbnew.VECTOR2I(MM(vx), MM(vy))
            circ = pcbnew.SHAPE_CIRCLE(c, MM(0.25))
            if any(p.GetEffectiveShape(l).Collide(circ, MM(0.1) if p.GetNetname() == "GND" else MM(0.2))
                   for p in pads if p is not gp for l in (pcbnew.F_Cu, pcbnew.B_Cu) if p.IsOnLayer(l)):
                continue
            if any((c - v).EuclideanNorm() < MM(0.75) for v in vias):
                continue
            x, y = pcbnew.ToMM(c.x) - OX, pcbnew.ToMM(c.y) - OY
            if not (1.0 < x < W - 1.0 and TOP + 1.0 < y < H - 1.0):
                continue
            vias.append(c); out.append((ref, gp.GetNumber(), vx, vy)); break
    print("passive GND vias:", len(out))
    return out


def snap_to_pads(board, r=0.06):
    """Hand track ends meant for a pad centre land exactly on it (pad positions carry um offsets; a um gap gives
    Freerouting a degenerate polyline)."""
    cs = [p.GetPosition() for f in board.GetFootprints() for p in f.Pads()]
    for t in board.GetTracks():
        if t.GetClass() != "PCB_TRACK":
            continue
        for get, put in ((t.GetStart, t.SetStart), (t.GetEnd, t.SetEnd)):
            q = get()
            for c in cs:
                if 0 < (c - q).EuclideanNorm() < MM(r):
                    put(c); break

def rf_fence(board, pitch=2.0, off=0.85):
    """GND vias along both sides of every RF line (RF_TRACKS), skipped where they would touch other copper or a
    part's body."""
    pads = [p for f in board.GetFootprints() for p in f.Pads()]
    tracks = [t for t in board.GetTracks()]
    placed = []
    for n, pts, w in RF_TRACKS:
        if w < 0.34:
            continue
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            L = math.hypot(bx - ax, by - ay)
            if L < 0.9:
                continue
            ux, uy = (bx - ax) / L, (by - ay) / L
            k = 0.5
            while k < L - 0.3:
                for sgn in (1, -1):
                    x, y = ax + ux * k - uy * off * sgn, ay + uy * k + ux * off * sgn
                    if not (0.8 < x < W - 0.8 and TOP + 0.8 < y < H - 0.8):
                        continue
                    c = pcbnew.VECTOR2I(MM(OX + x), MM(OY + y))
                    circ = pcbnew.SHAPE_CIRCLE(c, MM(0.25))
                    if any(p.GetEffectiveShape(l).Collide(circ, MM(0.15) if p.GetNetname() == "GND" else MM(0.3))
                           for p in pads for l in (pcbnew.F_Cu, pcbnew.B_Cu) if p.IsOnLayer(l)):
                        continue
                    if any(t.GetEffectiveShape().Collide(circ, MM(0.2)) for t in tracks if t.GetNetname() != "GND"):
                        continue
                    if any((t.GetPosition() - c).EuclideanNorm() < MM(0.8) for t in tracks if t.GetClass() == "PCB_VIA"):
                        continue
                    if any(f.GetCourtyard(pcbnew.F_CrtYd).Collide(pcbnew.VECTOR2I(c.x, c.y), MM(0.25))
                           for f in board.GetFootprints() if f.GetReference() in ("J50", "J51", "U18")):
                        continue
                    if any(math.hypot(x - px, y - py) < 0.8 for px, py in placed):
                        continue
                    placed.append((x, y))
                    v = pcbnew.PCB_VIA(board); v.SetPosition(c); v.SetWidth(MM(0.5)); v.SetDrill(MM(0.25))
                    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(board.FindNet("GND")); v.SetLocked(True); board.Add(v)
                k += pitch
    print("RF fence vias:", len(placed))


def main():
    place_only = "--place-only" in sys.argv
    board = pcbnew.CreateEmptyBoard()
    board.SetCopperLayerCount(4)
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(MM(1.6))
    ds.m_TrackMinWidth = MM(SIG_CLR); ds.m_MinClearance = MM(SIG_CLR)
    ds.m_ViasMinSize = MM(0.45); ds.m_MinThroughDrill = MM(0.2)
    ds.m_HoleClearance = MM(0.15)
    nc = ds.m_NetSettings.m_DefaultNetClass
    # 0.127 mm (5 mil) signal tracks and clearance: well inside JLCPCB's standard 4-layer process (0.09 mm), and the
    # board does not route at 0.15 mm (the middle between the MCU and the bottom edge fills up)
    nc.SetTrackWidth(MM(SIG)); nc.SetClearance(MM(SIG_CLR)); nc.SetViaDiameter(MM(0.5)); nc.SetViaDrill(MM(0.25))
    board.SetLayerName(pcbnew.In1_Cu, "In1.GND"); board.SetLayerName(pcbnew.In2_Cu, "In2.3V3")

    nets = {}
    def net(name):
        if name not in nets:
            n = pcbnew.NETINFO_ITEM(board, name); board.Add(n); nets[name] = n
        return nets[name]

    missing = []
    for sh in design.SHEETS:
        for p in sh["parts"]:
            ref = p["ref"]
            if ref.startswith("#"):
                continue
            if ref not in P:
                missing.append(ref); continue
            f = load(p["fp"])
            f.SetReference(ref); f.SetValue(p["value"])
            if ref in MODELS:
                set_model(f, *MODELS[ref])
            board.Add(f)
            x, y, rot, side = P[ref]
            if side == "B":
                f.Flip(f.GetPosition(), False)
            f.SetOrientationDegrees(rot)
            f.SetPosition(pcbnew.VECTOR2I(MM(OX + x), MM(OY + y)))
            if p.get("dnp"):
                f.SetAttributes(f.GetAttributes() | getattr(pcbnew, "FP_DNP", 0) | pcbnew.FP_EXCLUDE_FROM_POS_FILES)
            for pad in f.Pads():
                num = pad.GetNumber()
                n = p["nets"].get(num) or EXTRA_PADS.get((ref, num))
                if n and n != "NC":
                    pad.SetNet(net(n))
            tidy_refs(f, ref)
    if missing:
        raise SystemExit(f"no placement for: {', '.join(missing)}")
    extra = set(P) - {p["ref"] for sh in design.SHEETS for p in sh["parts"]}
    if extra:
        raise SystemExit(f"placed but not in design.py: {', '.join(sorted(extra))}")

    for i, (x, y) in enumerate(HOLES):
        h = load("MountingHole:MountingHole_3.2mm_M3_Pad_Via")
        h.SetReference(f"H{i+1}"); h.SetValue("M3"); h.Reference().SetVisible(False)
        h.SetPosition(pcbnew.VECTOR2I(MM(OX + x), MM(OY + y)))
        board.Add(h)
        for pad in h.Pads():
            pad.SetNet(net("GND"))
        for pad in h.Pads():          # the grounded ring is the keep-out: the router and the via stitcher stay off it
            if pad.GetSize().x > MM(3):
                pad.SetSize(pcbnew.VECTOR2I(MM(HOLE_KEEPOUT), MM(HOLE_KEEPOUT)))

    if not place_only:
        for ra, pa, rb, pb, side, w in PREROUTE:
            a = next(p for p in board.FindFootprintByReference(ra).Pads() if p.GetNumber() == pa)
            b = next(p for p in board.FindFootprintByReference(rb).Pads() if p.GetNumber() == pb)
            t = pcbnew.PCB_TRACK(board); t.SetStart(a.GetPosition()); t.SetEnd(b.GetPosition()); t.SetWidth(MM(w))
            t.SetLayer(pcbnew.F_Cu if side == "F" else pcbnew.B_Cu); t.SetNet(a.GetNet()); t.SetLocked(True); board.Add(t)
        for ra, pa, pts, rb, pb, side, w in PREROUTE_PATH:
            a = next(p for p in board.FindFootprintByReference(ra).Pads() if p.GetNumber() == pa)
            path = [a.GetPosition()] + [pcbnew.VECTOR2I(MM(OX + x), MM(OY + y)) for x, y in pts]
            if rb:
                path.append(next(p for p in board.FindFootprintByReference(rb).Pads() if p.GetNumber() == pb).GetPosition())
            for s, e in zip(path, path[1:]):
                t = pcbnew.PCB_TRACK(board); t.SetStart(s); t.SetEnd(e); t.SetWidth(MM(w))
                t.SetLayer(pcbnew.F_Cu if side == "F" else pcbnew.B_Cu); t.SetNet(a.GetNet()); t.SetLocked(True); board.Add(t)
        for n, pts, side, w in TRACKS + [(n, pts, "F", w) for n, pts, w in RF_TRACKS]:
            pp = [pcbnew.VECTOR2I(MM(OX + x), MM(OY + y)) for x, y in pts]
            for s_, e_ in zip(pp, pp[1:]):
                t = pcbnew.PCB_TRACK(board); t.SetStart(s_); t.SetEnd(e_); t.SetWidth(MM(w))
                t.SetLayer({"F": pcbnew.F_Cu, "B": pcbnew.B_Cu, "In2": pcbnew.In2_Cu}[side]); t.SetNet(net(n)); t.SetLocked(True); board.Add(t)
        snap_to_pads(board)
        for n, x, y in HAND_VIAS:
            v = pcbnew.PCB_VIA(board); v.SetPosition(pcbnew.VECTOR2I(MM(OX + x), MM(OY + y))); v.SetWidth(MM(0.5)); v.SetDrill(MM(0.25))
            v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(net(n)); v.SetLocked(True); board.Add(v)
        fan = list(FANOUT)
        axial = [(r, None, -1) for r in FANOUT_INWARD] + FANOUT_AXIAL
        for ref, only, sign in axial:
            f = board.FindFootprintByReference(ref); fc = f.GetPosition()
            for pad in f.Pads():
                if pad.GetNetname() != "GND" or (only and pad.GetNumber() != only):
                    continue
                d = pad.GetPosition() - fc
                half = max(pad.GetSize().x, pad.GetSize().y) / 2e6
                bb = pad.GetBoundingBox()
                if bb.GetWidth() > bb.GetHeight():
                    fan.append((ref, pad.GetNumber(), sign * (half + 0.55) * (1 if d.x > 0 else -1), 0.0))
                else:
                    fan.append((ref, pad.GetNumber(), 0.0, sign * (half + 0.55) * (1 if d.y > 0 else -1)))
        fan += passive_gnd_vias(board, fan)
        for ref, num, dx, dy, *wide in fan:
            w, vd, vdr = wide or (0.15, 0.5, 0.25)
            num, _, k = num.partition("#")
            pad = [p for p in board.FindFootprintByReference(ref).Pads() if num in (p.GetNumber(), p.GetNetname())][int(k or 0)]
            a = pad.GetPosition(); c = pcbnew.VECTOR2I(a.x + MM(dx), a.y + MM(dy))
            t = pcbnew.PCB_TRACK(board); t.SetStart(a); t.SetEnd(c); t.SetWidth(MM(w))
            t.SetLayer(pcbnew.F_Cu if pad.IsOnLayer(pcbnew.F_Cu) else pcbnew.B_Cu)
            t.SetNet(pad.GetNet()); t.SetLocked(True); board.Add(t)
            v = pcbnew.PCB_VIA(board); v.SetPosition(c); v.SetWidth(MM(vd)); v.SetDrill(MM(vdr))
            v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(pad.GetNet()); v.SetLocked(True); board.Add(v)
    if LOGO:
        logo = load("logger:" + LOGO[0]); logo.SetReference("LOGO1"); logo.Reference().SetVisible(False)
        logo.SetPosition(pcbnew.VECTOR2I(MM(OX + LOGO[1]), MM(OY + LOGO[2]))); board.Add(logo)
        if LOGO[3] == "B":
            logo.Flip(logo.GetPosition(), True)     # left-right, so it reads from behind like the texts
    outline(board)
    island(board, *SHT_ISLAND)
    if not place_only:
        rf_fence(board)
    for lb in LABELS:
        text(board, lb[0], *lb[1:])
    axes(board, *IMU_AXES)
    drawings(board)
    zone(board, net("GND"), pcbnew.In1_Cu)
    zone(board, net("+3V3"), pcbnew.In2_Cu)
    zone(board, net("GND"), pcbnew.F_Cu).SetAssignedPriority(0)
    zone(board, net("GND"), pcbnew.B_Cu).SetAssignedPriority(0)

    out = os.path.join(KICAD, "logger.kicad_pcb")
    if "--drc" in sys.argv:
        board.Save(out)
        board = pcbnew.LoadBoard(out)
        rpt = "/tmp/logger-drc_place.rpt"
        pcbnew.WriteDRCReport(board, rpt, pcbnew.EDA_UNITS_MILLIMETRES, False)
        import re
        txt = open(rpt).read()
        skip = ("unconnected_items", "lib_footprint_issues", "lib_footprint_mismatch", "silk_over_copper", "silk_overlap",
                "silk_edge_clearance", "text_height", "text_thickness")
        for b in re.split(r"\n(?=\[)", txt):
            m = re.match(r"\[(\w+)\]", b)
            if m and m.group(1) not in skip:
                ls = [l.strip() for l in b.split("\n")[2:4]]
                print(m.group(1), "|", " || ".join(ls)[:220])
    board.Save(out)
    print("wrote", out, len(board.GetFootprints()), "footprints")


if __name__ == "__main__":
    main()
