"""STEP files for the stand-in boxes of scene.py (parts without a KiCad 3D model) and for the display glass, so that
prep.py --case can hang them on the footprints and KiCad's own STEP export places, turns and flips them.

    python3 standins.py out/standins

Boxes are in footprint coordinates as KiCad's 3D models use them: mm, x right, y up (the footprint's y flipped),
z up from the board surface on the part's side. The display is a 47.02 x 76.00 x 0.705 mm glass plate (LD-29205C
p. 13) whose back sits 3.5 mm above F.Cu, hung on the FPC socket J61; positions from pcb.py (YE, LCD).
"""
import os, sys, math
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox
from OCP.gp import gp_Pnt
from OCP.TopoDS import TopoDS_Compound
from OCP.BRep import BRep_Builder
from OCP.STEPControl import STEPControl_Writer, STEPControl_AsIs
from OCP.IFSelect import IFSelect_RetDone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import scene
import pcb as layout

GLASS_GAP = 3.5          # glass back above F.Cu (pcb.py: UNDER_LCD_MAX 2.9 plus margin)


def write(path, boxes):
    """boxes: (cx, cy, z0, w, l, h) in model coordinates (y up)."""
    comp, b = TopoDS_Compound(), BRep_Builder()
    b.MakeCompound(comp)
    for cx, cy, z0, w, l, h in boxes:
        b.Add(comp, BRepPrimAPI_MakeBox(gp_Pnt(cx - w / 2, cy - l / 2, z0), w, l, h).Shape())
    wr = STEPControl_Writer()
    wr.Transfer(comp, STEPControl_AsIs)
    assert wr.Write(path) == IFSelect_RetDone, path


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    for ref, spec in scene.STANDINS.items():
        boxes = spec if isinstance(spec, list) else [spec + (0.0, 0.0, 0.0)]
        write(os.path.join(out, ref + ".step"), [(dx, -dy, dz, w, l, h) for w, l, h, _c, _lab, dx, dy, dz in boxes])
    # display glass, relative to J61 (placed at (CX, YE - 4.0), turned 180 deg): glass centre at (CX, YE - LCD h / 2)
    x, y, rot, _side = layout.P["J61"]
    gx, gy = layout.CX - x, (layout.YE - layout.LCD["h"] / 2) - y          # board offset, y down
    a = math.radians(-rot)                                                   # into footprint coordinates (KiCad: CCW)
    lx = gx * math.cos(a) + gy * math.sin(a)
    ly = -gx * math.sin(a) + gy * math.cos(a)
    write(os.path.join(out, "display.step"), [(lx, -ly, GLASS_GAP, layout.LCD["w"], layout.LCD["h"], 0.705)])
    print("wrote", len(scene.STANDINS) + 1, "STEP files to", out)


if __name__ == "__main__":
    main()
