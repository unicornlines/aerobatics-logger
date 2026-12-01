"""Carry the routed copper of an earlier board over to a fresh pcb.py board with the same placement.

    python3 pcb.py && python3 transplant.py routed.kicad_pcb

Copies every track and via of routed.kicad_pcb that pcb.py does not draw itself (its hand copper: RF lines, TRACKS,
HAND_VIAS, fence and passive GND vias) into ../kicad/logger.kicad_pcb, unlocked, so finish.py may rip it up and route
it again; refills the zones. Refuses when a footprint moved, turned or changed sides (the copper would not fit).
Used when only silkscreen, texts or rules changed after routing, and to hand a board to finish.py --greedy.
"""
import os, sys
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, "..", "kicad", "logger.kicad_pcb")


def key(t):
    if t.GetClass() == "PCB_VIA":
        p = t.GetPosition()
        return ("V", t.GetNetname(), p.x, p.y)
    a, b = sorted([(t.GetStart().x, t.GetStart().y), (t.GetEnd().x, t.GetEnd().y)])
    return ("T", t.GetNetname(), t.GetLayer(), a, b, t.GetWidth())


def main():
    pro = os.path.splitext(PCB)[0] + ".kicad_pro"
    keep = open(pro).read()               # a second board in the process makes KiCad write its project file on save
    src = pcbnew.LoadBoard(sys.argv[1])
    dst = pcbnew.LoadBoard(PCB)
    old = {f.GetReference(): f for f in src.GetFootprints()}
    moved = []
    for f in dst.GetFootprints():
        o = old.get(f.GetReference())
        if f.GetReference().startswith("LOGO") or o is None:
            continue
        if (o.GetPosition() != f.GetPosition() or o.GetOrientationDegrees() != f.GetOrientationDegrees()
                or o.GetLayer() != f.GetLayer()):
            moved.append(f.GetReference())
    assert not moved, "placement differs: " + " ".join(moved)
    have = {key(t) for t in dst.GetTracks()}
    n = 0
    for t in list(src.GetTracks()):
        if key(t) in have:
            continue
        c = t.Duplicate()
        c.SetParent(dst)
        c.SetNet(dst.FindNet(t.GetNetname()))
        c.SetLocked(False)
        dst.Add(c)
        n += 1
    pcbnew.ZONE_FILLER(dst).Fill(dst.Zones())
    dst.Save(PCB)
    open(pro, "w").write(keep)
    print("copied", n, "tracks and vias; kept", len(have), "of pcb.py's own")


if __name__ == "__main__":
    main()
