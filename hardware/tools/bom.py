"""BOM and placement (CPL) files for assembly, from design.py and the routed board.

    python3 bom.py            # writes ../fab/

Files:
  logger-bom.csv          every part, grouped, with assembly and sourcing notes (hand-fitted and DNP parts marked)
  logger-bom-jlcpcb.csv   what JLCPCB assembles (Comment, Designator, Footprint, LCSC Part #)
  logger-cpl.csv          every placed part with its position, side and rotation, DNP marked
  logger-cpl-jlcpcb.csv   the placements JLCPCB assembles (Designator, Mid X, Mid Y, Layer, Rotation)

Positions are in mm from the board's bottom-left corner, y up (JLCPCB's convention). JLCPCB checks part
orientation in its DFM review; rotations are KiCad's (counter-clockwise, seen from the top for both sides).
"""
import csv, os
from collections import OrderedDict
import pcbnew
import design
import pcb as layout

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "fab")
BOARD = os.path.join(HERE, "..", "kicad", "logger.kicad_pcb")

# LCSC numbers checked in this design (stock seen 2026-11-30). The other lines carry value, MPN where it matters and
# footprint; JLCPCB's BOM step matches them to its basic parts (passives) and asks for a choice where it can't.
LCSC = {"SKY13351-378LF": "C129189", "KSC441G70SHLFS": "C221747", "U.FL-R-SMT-1(80)": "C88374", "BC857C,215": "C8666",
        "GD5F4GM8UEYIG": "C41420154", "MP34DT06JTR": "C503097", "BQ24074RGTR": "C54313", "NEO-F10N-00B": "C21709333"}
# Parts LCSC had no stock of, or doesn't list: JLCPCB global sourcing (or consigned parts).
GLOBAL = {"NEO-F10N-00B": "LCSC C21709333 out of stock", "SHT40-AD1F-R2": "not found at LCSC",
          "USB4730-GF-A-KIT": "not found at LCSC (GCT)", "ESP32-C6-MINI-1U-N4": "not found at LCSC (Espressif)"}
HAND_FIT = {"J50": "hand-fitted by the owner (edge SMA); on the board and in the BOM, not assembled"}
OPTION = {"R73", "R74", "R75", "Q70", "J64"}            # front-light option: DNP, fitted by hand when needed


def parts():
    for sh in design.SHEETS:
        for p in sh["parts"]:
            if not p["ref"].startswith("#"):
                yield p


def assembly(p):
    if p["ref"] in HAND_FIT:
        return "DNP - hand-fit"
    if p["ref"] in OPTION:
        return "DNP - front-light option"
    if p.get("dnp"):
        return "DNP"
    return "JLCPCB"


def main():
    os.makedirs(OUT, exist_ok=True)
    groups = OrderedDict()
    for p in parts():
        mpn = p.get("mpn", "")
        key = (p["value"], p["fp"], mpn, assembly(p))
        groups.setdefault(key, []).append(p["ref"])
    with open(os.path.join(OUT, "logger-bom.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Qty", "Footprint", "MPN", "LCSC Part #", "Assembly", "Sourcing"])
        for (value, fp, mpn, asm), refs in groups.items():
            src = GLOBAL.get(mpn, "")
            if asm.startswith("DNP") and refs[0] in HAND_FIT:
                src = HAND_FIT[refs[0]]
            w.writerow([value, ",".join(refs), len(refs), fp.split(":")[1], mpn, LCSC.get(mpn, ""), asm, src])
    with open(os.path.join(OUT, "logger-bom-jlcpcb.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Comment", "Designator", "Footprint", "LCSC Part #"])
        for (value, fp, mpn, asm), refs in groups.items():
            if asm == "JLCPCB":
                w.writerow([f"{value} {mpn}".strip(), ",".join(refs), fp.split(":")[1], LCSC.get(mpn, "")])

    board = pcbnew.LoadBoard(BOARD)
    info = {p["ref"]: p for p in parts()}
    rows = []
    for fp in board.GetFootprints():
        ref = fp.GetReference()
        if ref not in info:
            continue
        pos = fp.GetPosition()
        x = pcbnew.ToMM(pos.x) - layout.OX
        y = layout.H - (pcbnew.ToMM(pos.y) - layout.OY)
        side = "Top" if fp.GetLayer() == pcbnew.F_Cu else "Bottom"
        rows.append((ref, round(x, 3), round(y, 3), side, round(fp.GetOrientationDegrees() % 360, 1), assembly(info[ref])))
    rows.sort(key=lambda r: (r[0].rstrip("0123456789"), int("".join(c for c in r[0] if c.isdigit()) or 0)))
    with open(os.path.join(OUT, "logger-cpl.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation", "Assembly"])
        w.writerows(rows)
    with open(os.path.join(OUT, "logger-cpl-jlcpcb.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
        w.writerows((r[0], f"{r[1]}mm", f"{r[2]}mm", r[3], r[4]) for r in rows if r[5] == "JLCPCB")   # as JLCPCB's sample
    n_jlc = sum(1 for r in rows if r[5] == "JLCPCB")
    print(f"BOM: {len(groups)} lines; CPL: {len(rows)} parts, {n_jlc} assembled by JLCPCB, {len(rows) - n_jlc} DNP / hand-fit")


if __name__ == "__main__":
    main()
