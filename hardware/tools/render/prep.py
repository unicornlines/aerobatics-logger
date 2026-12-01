"""Scratch copy of the board for the STEP export: every 3D model path made absolute and pointed at a .step file,
models dropped for parts scene.py draws as stand-ins and for the DNP front-light option.

    python3 prep.py ../../kicad/logger.kicad_pcb out/board.kicad_pcb [extra model dir ...]
    python3 prep.py --case ../../kicad/logger.kicad_pcb out/case.kicad_pcb [extra model dir ...]   # for the case design

--case keeps every part (the DNP front-light option too) and hangs standins.py's boxes (out/standins/) on the parts
without a model, plus the display glass on J61, so the STEP export is a complete envelope of the board.

KiCad 7's --subst-models only swaps in a STEP file when the .wrl named in the footprint exists too, and the model
paths mix KICAD6_3DMODEL_DIR, KICAD7_3DMODEL_DIR and third-party variables, so the export would silently miss
models. Models are looked up by file name in KiCad's own 3D library, in kicad/3d/ and in the extra directories
(e.g. a download of kicad-packages3D's microSD and JST-SH models and Espressif's ESP32-C6-MINI-1U.STEP).
"""
import glob, os, sys
import pcbnew

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import scene
import bom

HERE = os.path.dirname(os.path.abspath(__file__))
LIBS = ["/usr/share/kicad/3dmodels", os.path.join(HERE, "..", "..", "kicad", "3d")]


def find(name, dirs):
    stem = os.path.splitext(os.path.basename(name))[0]
    for d in dirs:
        for ext in (".step", ".STEP", ".stp"):
            hits = glob.glob(os.path.join(d, "**", stem + ext), recursive=True)
            if hits:
                return os.path.abspath(hits[0])
    return None


def main():
    case = "--case" in sys.argv
    src, out, *extra = [a for a in sys.argv[1:] if a != "--case"]
    dirs = LIBS + extra
    board = pcbnew.LoadBoard(src)
    drop = set() if case else set(scene.STANDINS) | bom.OPTION
    boxes = os.path.join(os.path.dirname(os.path.abspath(out)), "standins")
    missing = []
    for f in board.GetFootprints():
        ref = f.GetReference()
        models = f.Models()
        keep = []
        for m in list(models):
            if ref in drop:
                continue
            p = find(m.m_Filename, dirs)
            if p:
                m.m_Filename = p
                keep.append(m)
            else:
                missing.append(f"{ref} {os.path.basename(m.m_Filename)}")
        if case and ref in scene.STANDINS:
            keep = []
            for name in [ref] + (["display"] if ref == "J61" else []):
                m = pcbnew.FP_3DMODEL(); m.m_Filename = os.path.join(boxes, name + ".step"); keep.append(m)
            missing = [x for x in missing if not x.startswith(ref + " ")]
        models.clear()
        for m in keep:
            models.push_back(m)
    board.Save(out)
    print("wrote", out, "| no STEP found for:", ", ".join(missing) or "none")


if __name__ == "__main__":
    main()
