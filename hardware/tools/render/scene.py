"""Write scene.json for render.html: board outline, mounting holes, and stand-in bodies for parts
whose 3D model KiCad 7 doesn't ship (custom Bosch, ST, Skyworks, GCT and C&K packages, the NEO module, the JST-PH
side-entry headers, 2012 crystal, SHT40). prep.py drops their KiCad models so nothing sits on top of the boxes.

    python3 scene.py ../../kicad/logger.kicad_pcb out/scene.json
"""
import json, os, sys
import pcbnew

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import pcb as layout   # board size, origin and holes
import bom             # the DNP front-light option is left out of the renders

# ref: (width, length, height, colour, label) in mm, before footprint rotation; or a list of boxes
# (w, l, h, colour, label, dx, dy, dz) relative to the footprint origin.
KEY = [(6.2, 6.2, 3.4, "#2a2a2c", "", 0.0, 0.0, 0.0),            # C&K KSC4: sealed 6.2 x 6.2 body ...
       (3.6, 3.6, 1.8, "#4a4a4e", "", 0.0, 0.0, 3.4)]            # ... and the soft actuator, 5.2 mm overall
STANDINS = {
    "U10": (12.2, 16.0, 2.4, "#c9ccd0", "u-blox NEO-F10N"),   # shielded module, NEO-F10N DS R05 sec. 4.1
    "U3": (3.0, 3.0, 0.9, "#1b1b1d", "TPS62130"),
    "U7": (2.0, 2.0, 0.75, "#d7d9dc", "BMP390"),               # metal lid with vent hole
    "U9": (1.28, 1.28, 0.6, "#1b1b1d", "BMM350"),
    "Y2": (2.0, 1.2, 0.6, "#cfd2d6", "32.768 kHz"),
    "U12": (8.0, 6.0, 0.75, "#1b1b1d", "GD5F4GM8"),                # log flash, WSON-8 8x6
    "L60": (4.0, 4.0, 2.0, "#2a2a2c", "4R7"),                     # LCD boost inductor, FNR4020S
    "J61": [(7.0, 3.2, 1.0, "#e8e2cf", "", 0.0, 1.9, 0.0)],       # Panasonic AYF531035 FPC socket
    "U16": (2.0, 1.25, 0.9, "#1b1b1d", ""),                       # TPS61222 LCD boost, SC-70-6
    "U13": (3.0, 3.0, 0.9, "#1b1b1d", "BQ24074"),                 # charger, VQFN-16 3x3
    "J2": [(9.9, 6.0, 4.8, "#ece6d4", "", 0.0, 1.4, 0.0)],        # JST-PH 3-pin side entry (battery)
    "J64": [(7.9, 6.0, 4.8, "#ece6d4", "", 0.0, 1.4, 0.0)],       # JST-PH 2-pin side entry (front light, DNP: case model only)
    "U15": (1.5, 1.5, 0.75, "#1b1b1d", ""),                       # cell protector, WSON-6 1.5x1.5
    "F2": (3.2, 1.6, 0.6, "#ece6d4", "3A"),                       # battery fuse, 1206
    "F1": (1.6, 0.8, 0.5, "#ece6d4", ""),                         # expansion PTC, 0603
    "D24": (2.0, 1.25, 0.9, "#1b1b1d", ""),                       # BAT54W, SOT-323
    "D50": (1.0, 0.5, 0.35, "#1b1b1d", ""),                       # SMA ESD diode, 0402
    "U17": (1.5, 1.5, 0.5, "#3a3a3d", ""),                        # SHT40 humidity / temperature, DFN-4 1.5x1.5
    "MK1": (3.0, 4.0, 1.0, "#cfd2d6", ""),                        # MP34DT06J PDM mic, metal lid, top port
    "U18": (1.0, 1.0, 0.45, "#1b1b1d", ""),                       # SKY13351-378LF antenna switch, DFN-6 1x1
    # GCT USB4730 top-mount receptacle (drawing rev A3): 8.34 wide, front 1.5 mm past the edge; height approximate
    "J1": [(8.34, 7.75, 3.3, "#c9ccd0", "", 0.0, 2.125, 0.0)],
    **{f"SW{i}": KEY for i in range(1, 10)},
}


def main():
    src, out = sys.argv[1], sys.argv[2]
    board = pcbnew.LoadBoard(src)
    parts = []
    for f in board.GetFootprints():
        ref = f.GetReference()
        p = f.GetPosition()
        if ref not in STANDINS or ref in bom.OPTION:
            continue
        boxes = STANDINS[ref] if isinstance(STANDINS[ref], list) else [STANDINS[ref] + (0.0, 0.0, 0.0)]
        p = f.GetPosition()
        for w, l, h, col, label, dx, dy, dz in boxes:
            parts.append(dict(ref=ref, x=pcbnew.ToMM(p.x) - layout.OX, y=pcbnew.ToMM(p.y) - layout.OY - layout.TOP,
                              rot=f.GetOrientationDegrees(), w=w, l=l, h=h, color=col, label=label,
                              dx=dx, dy=dy, dz=dz, bottom=f.GetLayer() == pcbnew.B_Cu))
    scene = dict(width=layout.W, height=layout.H - layout.TOP, thickness=1.6, corner=2.0,   # from the top-left corner
                 holes=[dict(x=x, y=y - layout.TOP, d=3.2) for x, y in layout.HOLES], standins=parts)
    with open(out, "w") as fh:
        json.dump(scene, fh, indent=1)
    print("wrote", out, len(parts), "stand-ins")


if __name__ == "__main__":
    main()
