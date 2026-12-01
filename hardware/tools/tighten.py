"""Pull the router's tracks tight: every chain of track segments between fixed points (pads, vias, junctions, layer
changes) is replaced by as few straight 45 / 90 degree segments as keep the clearance to everything else. Shortens
detours, removes the staircases of grid routing, changes no connection.

    python3 tighten.py --board some/logger.kicad_pcb [NET ...]      # all unlocked signal nets if none given

Clearance: the default net class (0.1 mm) plus 0.01, 0.45 mm to the RF lines, 0.16 mm to drill holes, 0.5 mm to the
board edge, track keep-outs respected. Locked copper (pcb.py's hand copper) and the GND / +3V3 fanouts stay. Refills
the zones and saves; run the DRC after it (finish.py prints it).
"""
import math, os, sys
from collections import defaultdict
import pcbnew

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import finish

PCB = finish.PCB
SKIP = {"", "GND", "+3V3"}
RF = {"GNSS_RF_IN", "ANT_COM", "ANT_INT_SW", "ANT_INT", "ANT_EXT_SW", "GNSS_EXT_RF"}
CELL = pcbnew.FromMM(2.0)                 # spatial hash for the obstacle search
NEAR = pcbnew.FromMM(0.06)                # ends this close are one joint (grid routing leaves overlaps, not exact joints)


def main():
    only = set(sys.argv[1:])
    board = pcbnew.LoadBoard(PCB)
    clr = board.GetDesignSettings().m_NetSettings.m_DefaultNetClass.GetClearance() + pcbnew.FromMM(0.01)
    rf_clr = pcbnew.FromMM(0.46)
    hole_clr = pcbnew.FromMM(0.16)
    tracks = list(board.GetTracks())
    pads = [p for f in board.GetFootprints() for p in f.Pads()]
    rules = [z for z in list(board.Zones()) + [z for f in board.GetFootprints() for z in f.Zones()]
             if z.GetIsRuleArea() and z.GetDoNotAllowTracks()]
    outline = pcbnew.SHAPE_POLY_SET(); board.GetBoardPolygonOutlines(outline)
    inner = {}

    def inside(p, w):
        if w not in inner:
            inner[w] = pcbnew.SHAPE_POLY_SET(outline); inner[w].Deflate(pcbnew.FromMM(0.5) + w // 2, 16)
        return inner[w].Contains(p)

    # obstacle index per layer: (item, net)
    LAYERS = (pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.B_Cu)
    grid = {L: defaultdict(list) for L in LAYERS}
    holes = defaultdict(list)

    def add(it):
        bb = it.GetBoundingBox()
        for L in LAYERS:
            if it.IsOnLayer(L):
                for gx in range(bb.GetLeft() // CELL, bb.GetRight() // CELL + 1):
                    for gy in range(bb.GetTop() // CELL, bb.GetBottom() // CELL + 1):
                        grid[L][(gx, gy)].append(it)
        if it.GetClass() == "PAD" and it.GetDrillSize().x:
            for gx in range(bb.GetLeft() // CELL, bb.GetRight() // CELL + 1):
                for gy in range(bb.GetTop() // CELL, bb.GetBottom() // CELL + 1):
                    holes[(gx, gy)].append(it)

    def remove(it):
        for L in LAYERS:
            for lst in grid[L].values():
                if it in lst:
                    lst.remove(it)

    for it in tracks + pads:
        add(it)

    def clear(a, b, L, w, net, own):
        """Segment a-b on layer L, width w, of net: does it keep the clearance?"""
        if not (inside(a, w) and inside(b, w)):
            return False
        t = pcbnew.PCB_TRACK(board); t.SetStart(a); t.SetEnd(b); t.SetWidth(w); t.SetLayer(L)
        sh = t.GetEffectiveShape(L)
        bb = t.GetBoundingBox(); bb.Inflate(rf_clr)
        seen = set()
        for gx in range(bb.GetLeft() // CELL, bb.GetRight() // CELL + 1):
            for gy in range(bb.GetTop() // CELL, bb.GetBottom() // CELL + 1):
                for o in grid[L].get((gx, gy), ()):
                    if id(o) in seen or o.GetNetname() == net or id(o) in own:
                        continue
                    seen.add(id(o))
                    if not bb.Intersects(o.GetBoundingBox()):
                        continue
                    c = rf_clr if o.GetNetname() in RF else clr
                    if o.GetEffectiveShape(L).Collide(sh, c):
                        return False
                for o in holes.get((gx, gy), ()):
                    if o.GetEffectiveHoleShape().Collide(sh, hole_clr):
                        return False
        for z in rules:
            if z.IsOnLayer(L) and z.Outline().Collide(sh, 0):
                return False
        return True

    # chains per net and layer
    by_net = defaultdict(list)
    for t in tracks:
        if t.GetClass() == "PCB_TRACK" and not t.IsLocked() and t.GetNetname() not in SKIP and (not only or t.GetNetname() in only):
            by_net[t.GetNetname()].append(t)
    fixed_pts = defaultdict(set)          # (net) -> via centres
    via_r = {}
    layer_ends = defaultdict(set)         # (net, layer) -> track end points
    pads_of = defaultdict(list)
    for t in tracks:
        if t.GetClass() == "PCB_VIA":
            fixed_pts[t.GetNetname()].add((t.GetPosition().x, t.GetPosition().y))
            via_r[(t.GetPosition().x, t.GetPosition().y)] = t.GetWidth() // 2
        else:
            for q in (t.GetStart(), t.GetEnd()):
                layer_ends[(t.GetNetname(), t.GetLayer())].add((q.x, q.y))
    for pd in pads:
        pads_of[pd.GetNetname()].append(pd)
    grave = []                            # removed at the end: KiCad 7's SWIG breaks after board.Remove()
    removed = added = 0
    saved = 0.0
    for net, ts in by_net.items():
        for L in LAYERS:
            seg = [t for t in ts if t.GetLayer() == L]
            if len(seg) < 2:
                continue
            ends = defaultdict(list)
            for t in seg:
                ends[(t.GetStart().x, t.GetStart().y)].append(t)
                ends[(t.GetEnd().x, t.GetEnd().y)].append(t)
            # pieces joined end to end exactly; ends of different pieces that touch are overlap joints
            par = {p: p for p in ends}
            def root(p):
                while par[p] != p:
                    par[p] = par[par[p]]; p = par[p]
                return p
            for t in seg:
                par[root((t.GetStart().x, t.GetStart().y))] = root((t.GetEnd().x, t.GetEnd().y))
            comp = {p: root(p) for p in ends}
            # a point is fixed if it is not exactly two segments of equal width, or a via, a pad, another track's T
            def fixed(p):
                if len(ends[p]) != 2 or ends[p][0].GetWidth() != ends[p][1].GetWidth():
                    return True
                if any(math.hypot(p[0] - v[0], p[1] - v[1]) <= via_r[v] for v in fixed_pts[net]):
                    return True            # on or in a via
                if any(comp[q] != comp[p] and math.hypot(p[0] - q[0], p[1] - q[1]) < NEAR for q in ends):
                    return True            # another end of the net next to it: joined by overlap, not end to end
                q = pcbnew.VECTOR2I(*p)
                for pd in pads_of[net]:
                    if pd.IsOnLayer(L) and pd.HitTest(q):
                        return True
                return any(p in layer_ends[(net, L2)] for L2 in LAYERS if L2 != L)
            # T-junctions: a track end on the inside of another track of the net -> both stay
            stay = set()
            for t in seg:
                s = pcbnew.SEG(t.GetStart(), t.GetEnd())
                ct = comp[(t.GetStart().x, t.GetStart().y)]
                for p in ends:
                    if comp[p] != ct and s.Distance(pcbnew.VECTOR2I(*p)) <= t.GetWidth() // 2 + NEAR:
                        stay.add(id(t))
                        for o in ends[p]:
                            stay.add(id(o))
            used = set()
            for start in list(ends):
                if not fixed(start):
                    continue
                for first in ends[start]:
                    if id(first) in used or id(first) in stay:
                        continue
                    # walk the chain
                    chain, pts, p, t = [], [start], start, first
                    while True:
                        chain.append(t); used.add(id(t))
                        q = (t.GetEnd().x, t.GetEnd().y) if (t.GetStart().x, t.GetStart().y) == p else (t.GetStart().x, t.GetStart().y)
                        pts.append(q)
                        if fixed(q):
                            break
                        nxt = [o for o in ends[q] if o is not t]
                        if not nxt or id(nxt[0]) in used or id(nxt[0]) in stay:
                            break
                        p, t = q, nxt[0]
                    if len(chain) < 2 or not fixed(pts[-1]) or any(id(c) in stay for c in chain):
                        continue
                    w = chain[0].GetWidth()
                    own = {id(c) for c in chain}
                    V = [pcbnew.VECTOR2I(*q) for q in pts]
                    out, i = [V[0]], 0
                    while i < len(V) - 1:
                        best = None
                        for j in range(len(V) - 1, i, -1):
                            a, b = V[i], V[j]
                            dx, dy = b.x - a.x, b.y - a.y
                            if (dx == 0 or dy == 0 or abs(dx) == abs(dy)) and clear(a, b, L, w, net, own):
                                best = ([b], j); break
                            d = min(abs(dx), abs(dy)); sx = (dx > 0) - (dx < 0); sy = (dy > 0) - (dy < 0)
                            for m in (pcbnew.VECTOR2I(a.x + sx * d, a.y + sy * d), pcbnew.VECTOR2I(b.x - sx * d, b.y - sy * d)):
                                if m != a and m != b and clear(a, m, L, w, net, own) and clear(m, b, L, w, net, own):
                                    best = ([m, b], j); break
                            if best:
                                break
                        if best is None:
                            best = ([V[i + 1]], i + 1)
                        out += best[0]; i = best[1]
                    old_len = sum(c.GetLength() for c in chain)
                    new_len = sum((b - a).EuclideanNorm() for a, b in zip(out, out[1:]))
                    if len(out) - 1 >= len(chain) or new_len > old_len + 1000:
                        continue
                    for c in chain:
                        remove(c); grave.append(c); removed += 1
                    for a, b in zip(out, out[1:]):
                        if a == b:
                            continue
                        n = pcbnew.PCB_TRACK(board); n.SetStart(a); n.SetEnd(b); n.SetWidth(w); n.SetLayer(L)
                        n.SetNet(chain[0].GetNet()); board.Add(n); add(n); added += 1
                    saved += (old_len - new_len) / 1e6
    zones = board.Zones()
    for c in grave:
        board.Remove(c)
    pcbnew.ZONE_FILLER(board).Fill(zones)
    pro = os.path.splitext(PCB)[0] + ".kicad_pro"
    keep = open(pro).read()
    board.Save(PCB)
    open(pro, "w").write(keep)
    print(f"tightened: {removed} segments -> {added}, {saved:.0f} mm shorter")


if __name__ == "__main__":
    main()
