"""Fabrication files for JLCPCB: Gerbers, drill files, a zip of both, plus the BOM and CPL (bom.py).

    python3 fab.py            # writes ../fab/

4 layers, 1.6 mm (JLC04161H-7628 or similar: In1 is the GND reference for the 50 ohm GCPWG on F.Cu).
"""
import os, subprocess, zipfile
import bom

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "fab")
BOARD = os.path.join(HERE, "..", "kicad", "logger.kicad_pcb")
LAYERS = "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts"


def main():
    gerb = os.path.join(OUT, "gerbers")
    os.makedirs(gerb, exist_ok=True)
    for f in os.listdir(gerb):
        os.remove(os.path.join(gerb, f))
    subprocess.run(["kicad-cli", "pcb", "export", "gerbers", "--layers", LAYERS, "--subtract-soldermask",
                    "--no-x2", "-o", gerb + "/", BOARD], check=True, stdout=subprocess.DEVNULL)
    subprocess.run(["kicad-cli", "pcb", "export", "drill", "--format", "excellon", "--excellon-separate-th",
                    "--generate-map", "--map-format", "gerberx2", "-o", gerb + "/", BOARD], check=True, stdout=subprocess.DEVNULL)
    z = os.path.join(OUT, "logger-gerbers.zip")
    with zipfile.ZipFile(z, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in sorted(os.listdir(gerb)):
            zf.write(os.path.join(gerb, f), f)
    print("wrote", z, len(os.listdir(gerb)), "files")
    bom.main()


if __name__ == "__main__":
    main()
