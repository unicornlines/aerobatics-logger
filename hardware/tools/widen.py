"""Widen the router's tracks of the supply nets where the copper around them allows: each +3V3 (or other given net)
track gets the widest of 0.5 / 0.4 / 0.3 / 0.25 / 0.2 mm that keeps the clearance to every other net, the keep-outs
and the board edge. In2 also carries signals, so the +3V3 pour there is in pieces and the rail's copper is largely
these tracks; widening them lowers its resistance without moving anything.

    python3 widen.py --board some/logger.kicad_pcb [NET ...]

The board's folder needs logger.kicad_pro beside it (the clearance comes from its default net class).
"""
import os, sys
import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import finish

PCB = finish.PCB
WIDTHS = [0.5, 0.4, 0.3, 0.25, 0.2]
EDGE = 0.5                       # mm, copper to board edge (route.py's keep-out strip)


def main():
    nets = set(sys.argv[1:]) or {"+3V3"}
    board = pcbnew.LoadBoard(PCB)
    clr = board.GetDesignSettings().m_NetSettings.m_DefaultNetClass.GetClearance() + pcbnew.FromMM(0.01)
    tracks = list(board.GetTracks())
    pads = [p for f in board.GetFootprints() for p in f.Pads()]
    rules = [z for z in list(board.Zones()) + [z for f in board.GetFootprints() for z in f.Zones()]
             if z.GetIsRuleArea() and z.GetDoNotAllowTracks()]
    outline = pcbnew.SHAPE_POLY_SET(); board.GetBoardPolygonOutlines(outline)
    inner = {}                   # the board outline shrunk by the edge clearance and half of each width
    for w in WIDTHS:
        inner[pcbnew.FromMM(w)] = pcbnew.SHAPE_POLY_SET(outline); inner[pcbnew.FromMM(w)].Deflate(pcbnew.FromMM(EDGE + w / 2), 16)
    rf = {"GNSS_RF_IN", "ANT_COM", "ANT_INT_SW", "ANT_INT", "ANT_EXT_SW", "GNSS_EXT_RF"}
    others = {L: [] for L in (pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.B_Cu)}
    for it in tracks + pads:
        for L in others:
            if it.IsOnLayer(L):
                others[L].append(it)
    grown = 0
    for t in tracks:
        if t.GetClass() != "PCB_TRACK" or t.GetNetname() not in nets or t.IsLocked():
            continue
        L, w0 = t.GetLayer(), t.GetWidth()
        for w in WIDTHS:
            w = pcbnew.FromMM(w)
            if w <= w0:
                break
            t.SetWidth(w)
            sh = t.GetEffectiveShape(L)
            bb = t.GetBoundingBox(); bb.Inflate(pcbnew.FromMM(0.6))
            ok = all(inner[w].Contains(p) for p in (t.GetStart(), t.GetEnd()))
            for o in others[L] if ok else []:
                if o is t or o.GetNetname() == t.GetNetname() or not bb.Intersects(o.GetBoundingBox()):
                    continue
                c = max(clr, pcbnew.FromMM(0.45)) if o.GetNetname() in rf else clr
                if o.GetEffectiveShape(L).Collide(sh, c):
                    ok = False; break
                if o.GetClass() == "PAD" and o.GetDrillSize().x and o.GetEffectiveHoleShape().Collide(sh, pcbnew.FromMM(0.16)):
                    ok = False; break
            for z in rules if ok else []:
                if z.IsOnLayer(L) and z.Outline().Collide(sh, 0):
                    ok = False; break
            if ok:
                grown += 1
                break
            t.SetWidth(w0)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pro = os.path.splitext(PCB)[0] + ".kicad_pro"
    keep = open(pro).read()
    board.Save(PCB)
    open(pro, "w").write(keep)
    print("widened", grown, "tracks of", " ".join(sorted(nets)))


if __name__ == "__main__":
    main()
