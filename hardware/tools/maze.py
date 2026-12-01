"""Grid maze router for a few leftover connections on a routed board (KiCad 7).

    python3 maze.py board.kicad_pcb [REF:PAD=NET ...] NET  REF:PAD|x,y[@L]  REF:PAD|x,y[@L]  [NET ...]

x,y are board mm; @L pins a free point to a layer (0 F.Cu, 1 In2, 2 B.Cu). REF:PAD=NET (or =-) moves a pad to
another net first, for a pin swap that the schematic (design.py) must then repeat.
Used after route.py when Freerouting leaves a few links open. Paths are string-pulled into 45-degree segments.
Refill zones and run DRC with the board inside hardware/kicad afterwards (the DRU rules only load there).

Each job: route NET from the first item to the second on F.Cu / In2 / B.Cu, 0.127 mm tracks, 0.5/0.25 vias,
0.127 mm clearance (0.45 to RF nets), keep-outs respected; MAZE_W / MAZE_CLR change track width and clearance. Writes the
board back; the new copper is unlocked (MAZE_LOCK=1 locks it, as pcb.py's hand copper is)."""
import heapq, os, sys, math
import numpy as np, cv2, pcbnew

RES = float(os.environ.get("MAZE_RES", "0.05"))     # mm per cell
MM = pcbnew.FromMM
import os
W_TR = float(os.environ.get("MAZE_W", "0.127"))    # track width
CLR = float(os.environ.get("MAZE_CLR", "0.127"))   # clearance
V_D = 0.5
GRID_MARGIN = float(os.environ.get("MAZE_MARGIN", "0.03"))   # the grid rounds positions: keep this much extra so DRC never sees CLR - RES / 2
# Rip-up (MAZE_RIPUP=1): the autorouter's unlocked copper of ordinary signal nets is soft. A path may cross it at a
# cost; the nets it crosses lose all their unlocked copper and are routed again in finish.py's next round.
RIPUP = os.environ.get("MAZE_RIPUP", "0") in ("1", "seg")
RIP_SEGMENTS = os.environ.get("MAZE_RIPUP") == "seg"     # take up only the crossed segments / vias, not whole nets
PENALTY = float(os.environ.get("MAZE_PENALTY", "12"))     # per grid cell of soft copper crossed
IN2_COST = float(os.environ.get("MAZE_IN2", "0.3"))       # extra per cell on In2 (it is the +3V3 plane too; more keeps the pour whole)
HARD_NETS = {"", "GND", "+3V3", "VBUS", "VSYS", "BUCK_SW", "VBAT", "BAT_CONN", "BAT_CELL", "BAT_NEG", "PROT_MID"}
HARD_NETS |= set(os.environ.get("MAZE_PROTECT", "").split())   # nets a rip-up must leave alone this time
# Locked copper is pcb.py's hand copper and never ripped up. The router's own copper stays unlocked (MAZE_LOCK=1 locks it).
LOCK = os.environ.get("MAZE_LOCK", "0") == "1"
RF = {"GNSS_RF_IN", "ANT_COM", "ANT_INT_SW", "ANT_INT", "ANT_EXT_SW", "GNSS_EXT_RF"}
LAYERS = [pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]

board = pcbnew.LoadBoard(sys.argv[1])
# KiCad 7's SWIG hands back unwrapped objects from board.GetFootprints() / GetTracks() / Zones() once items have been
# removed, so the lists are taken once here and kept up to date by hand.
FPS = list(board.GetFootprints())
ZONE_VEC = board.Zones()         # the board's own zone vector, for the filler
ZONES = list(ZONE_VEC) + [z for f in FPS for z in f.Zones()]
TRACKS = list(board.GetTracks())
PADS = [p for f in FPS for p in f.Pads()]
GRAVE = []                       # ripped-up copper, removed from the board just before saving
PADS_OF = {}
for p_ in PADS:
    PADS_OF.setdefault(p_.GetParent().GetReference(), []).append(p_)
bb = board.GetBoardEdgesBoundingBox()
X0, Y0 = bb.GetX(), bb.GetY()
NX, NY = int(bb.GetWidth() / MM(RES)) + 1, int(bb.GetHeight() / MM(RES)) + 1


def cell(p):
    return int(round((p.x - X0) / MM(RES))), int(round((p.y - Y0) / MM(RES)))


def raster(m, poly):
    for i in range(poly.OutlineCount()):
        ol = poly.Outline(i)
        pts = np.array([[(ol.CPoint(j).x - X0) / MM(RES), (ol.CPoint(j).y - Y0) / MM(RES)] for j in range(ol.PointCount())], np.int32)
        cv2.fillPoly(m, [pts], 1)


def soft(it, n):
    return RIPUP and it.GetClass() in ("PCB_TRACK", "PCB_VIA") and not it.IsLocked() and n not in HARD_NETS and n not in RF


def obstacles(net, extra):
    """extra = half width of what we place (track or via) beyond the clearance. Returns the hard maps (0/1) and, for
    rip-up, the soft maps (net code + 1 of the unlocked signal copper there, 0 = none)."""
    maps = {L: np.zeros((NY, NX), np.uint8) for L in LAYERS}
    softs = {L: np.zeros((NY, NX), np.int32) for L in LAYERS}
    items = [(p, p.GetNetname()) for p in PADS]
    items += [(t, t.GetNetname()) for t in TRACKS]
    for it, n in items:
        if n == net and n:
            continue
        c = (0.45 if n in RF else CLR) + GRID_MARGIN + extra
        target, val = (softs, it.GetNetCode() + 1) if soft(it, n) else (maps, 1)
        for L in LAYERS:
            if not it.IsOnLayer(L):
                continue
            if it.GetClass() == "PCB_VIA":
                q = it.GetPosition()
                r = (it.GetWidth() / 2 + MM(c)) / MM(RES)
                cv2.circle(target[L], (round((q.x - X0) / MM(RES)), round((q.y - Y0) / MM(RES))), int(math.ceil(r)), val, -1)
                continue
            if it.GetClass() == "PCB_TRACK":
                a_, b_ = it.GetStart(), it.GetEnd()
                th = 2 * int(math.ceil((it.GetWidth() / 2 + MM(c)) / MM(RES))) + 1
                cv2.line(target[L], (round((a_.x - X0) / MM(RES)), round((a_.y - Y0) / MM(RES))),
                         (round((b_.x - X0) / MM(RES)), round((b_.y - Y0) / MM(RES))), val, th)
                continue
            buf = pcbnew.SHAPE_POLY_SET()
            it.TransformShapeToPolygon(buf, L, MM(c), MM(0.005))
            raster(maps[L], buf)
        if it.GetClass() == "PAD" and it.GetDrillSize().x:       # holes block every layer
            for L in LAYERS:
                buf = pcbnew.SHAPE_POLY_SET()
                it.TransformShapeToPolygon(buf, pcbnew.F_Cu, MM(c), MM(0.005))
                raster(maps[L], buf)
            # the drill itself with the board's 0.15 mm hole clearance (an NPTH pad may have no copper shape at all)
            q = it.GetPosition()
            r = (max(it.GetDrillSize().x, it.GetDrillSize().y) / 2 + MM(0.15 + GRID_MARGIN + extra)) / MM(RES)
            for L in LAYERS:
                cv2.circle(maps[L], (round((q.x - X0) / MM(RES)), round((q.y - Y0) / MM(RES))), int(math.ceil(r)), 1, -1)
    zones = ZONES
    for z in zones:
        if not z.GetIsRuleArea():
            continue
        # tracks keep out of track keep-outs; a via (extra = its radius) also of via keep-outs, on every layer
        if not (z.GetDoNotAllowTracks() or (extra >= V_D / 2 and z.GetDoNotAllowVias())):
            continue
        for L in LAYERS:
            if z.IsOnLayer(L) or not z.GetDoNotAllowTracks():
                buf = pcbnew.SHAPE_POLY_SET(z.Outline()); buf.Inflate(MM(extra), 8)
                raster(maps[L], buf)
    edge = np.ones((NY, NX), np.uint8)
    inside = pcbnew.SHAPE_POLY_SET(); board.GetBoardPolygonOutlines(inside); inside.Deflate(MM(0.5 + extra), 8)
    tmp = np.zeros((NY, NX), np.uint8); raster(tmp, inside); edge[tmp == 1] = 0
    for L in LAYERS:
        maps[L] |= edge
    return maps, softs


ONLY = {}


def endpoint(spec):
    if ":" in spec:
        ref, pad = spec.split(":")
        p = next(q for q in PADS_OF[ref] if q.GetNumber() == pad)
        return p
    L = None
    if "@" in spec:
        spec, L = spec.split("@"); L = int(L)
    x, y = map(float, spec.split(","))
    v = pcbnew.VECTOR2I(MM(100 + x), MM(100 + y)); ONLY[(v.x, v.y)] = L
    return v


def route(net, a_spec, b_spec):
    tr, trs = obstacles(net, W_TR / 2)
    vi, vis = obstacles(net, V_D / 2)
    via_ok = (vi[LAYERS[0]] | vi[LAYERS[1]] | vi[LAYERS[2]]) == 0
    via_soft = (vis[LAYERS[0]] | vis[LAYERS[1]] | vis[LAYERS[2]]) != 0
    a, b = endpoint(a_spec), endpoint(b_spec)
    def cells_of(e):
        if isinstance(e, pcbnew.PAD):
            m = np.zeros((NY, NX), np.uint8)
            Ls = [i for i, L in enumerate(LAYERS) if e.IsOnLayer(L)]
            buf = pcbnew.SHAPE_POLY_SET(); e.TransformShapeToPolygon(buf, pcbnew.F_Cu if 0 in Ls else pcbnew.B_Cu, 0, MM(0.005))
            raster(m, buf)
            ys, xs = np.nonzero(m)
            return {(l, x, y) for l in Ls for x, y in zip(xs, ys)}, e.GetPosition()
        x, y = cell(e)
        L = ONLY.get((e.x, e.y))
        return {(l, x, y) for l in (range(3) if L is None else [L])}, e
    before = set(id(t) for t in TRACKS)
    S, sp = cells_of(a); T, tp = cells_of(b)
    for l, x, y in S | T:          # own pads are free
        tr[LAYERS[l]][y, x] = 0
    tx, ty = cell(tp)
    start = [(0.0, s) for s in S]
    g = {s: 0.0 for s in S}
    prev = {}
    pq = [(math.hypot(s[1] - tx, s[2] - ty), 0.0, s) for s in S]
    heapq.heapify(pq)
    VIA = 40.0
    steps = [(1, 0, 1), (-1, 0, 1), (0, 1, 1), (0, -1, 1), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)]
    end = None
    while pq:
        f, gc, u = heapq.heappop(pq)
        if gc > g.get(u, 1e18):
            continue
        if u in T:
            end = u; break
        l, x, y = u
        nb = []
        for dx, dy, c in steps:
            nx, ny = x + dx, y + dy
            if 0 <= nx < NX and 0 <= ny < NY and not tr[LAYERS[l]][ny, nx]:
                nb.append(((l, nx, ny), c + (IN2_COST if l == 1 else 0) + (PENALTY if trs[LAYERS[l]][ny, nx] else 0)))
        if via_ok[y, x]:
            for l2 in range(3):
                if l2 != l and not tr[LAYERS[l2]][y, x]:
                    nb.append(((l2, x, y), VIA + (8 * PENALTY if via_soft[y, x] else 0)))
        for v, c in nb:
            ng = gc + c
            if ng < g.get(v, 1e18):
                g[v] = ng; prev[v] = u
                heapq.heappush(pq, (ng + math.hypot(v[1] - tx, v[2] - ty), ng, v))
    if not end:
        print(net, "NO PATH", a_spec, b_spec, "explored", len(g), "cells"); return False
    path = [end]
    while path[-1] in prev:
        path.append(prev[path[-1]])
    path.reverse()
    # segments: break on layer change or direction change
    nets = board.FindNet(net)
    def pt(c):
        return pcbnew.VECTOR2I(int(X0 + c[1] * MM(RES)), int(Y0 + c[2] * MM(RES)))
    segs, vias = [], []
    run = [path[0]]
    for c in path[1:]:
        if c[0] != run[-1][0]:
            segs.append(run); vias.append(c); run = [c]; continue
        run.append(c)
    segs.append(run)
    crossed = {int(trs[LAYERS[c[0]]][c[2], c[1]]) for c in path} | {int(vis[L][c[2], c[1]]) for c in vias for L in LAYERS}
    crossed.discard(0)
    def free(l, p, q):
        n = int(max(abs(q[1] - p[1]), abs(q[2] - p[2])) * 2) + 1
        m, ms = tr[LAYERS[l]], trs[LAYERS[l]]
        for k in range(n + 1):
            x = round(p[1] + (q[1] - p[1]) * k / n); y = round(p[2] + (q[2] - p[2]) * k / n)
            if (m[y, x] or (ms[y, x] and int(ms[y, x]) not in crossed)) and (l, x, y) not in S and (l, x, y) not in T:
                return False
        return True
    def ok45(p, q):
        dx, dy = q[1] - p[1], q[2] - p[2]
        return dx == 0 or dy == 0 or abs(dx) == abs(dy)
    def bends(p, q):
        dx, dy = q[1] - p[1], q[2] - p[2]
        dx, dy = int(dx), int(dy)
        d = min(abs(dx), abs(dy)); sx = (dx > 0) - (dx < 0); sy = (dy > 0) - (dy < 0)
        a1 = (p[0], p[1] + sx * d, p[2] + sy * d)          # diagonal first
        a2 = (p[0], q[1] - sx * d, q[2] - sy * d)          # straight first
        return [a1, a2]
    smooth = []
    for r in segs:
        out = [r[0]]; i = 0
        while i < len(r) - 1:
            best = None
            for j in range(len(r) - 1, i, -1):
                if ok45(r[i], r[j]) and free(r[i][0], r[i], r[j]):
                    best = [r[j]]; break
                for m in bends(r[i], r[j]):
                    if free(r[i][0], r[i], m) and free(r[i][0], m, r[j]):
                        best = [m, r[j]]; break
                if best:
                    break
            out += best; i = r.index(best[-1])
        smooth.append([c for k, c in enumerate(out) if k == 0 or c != out[k - 1]])
    segs = []
    for out in smooth:
        segs += [[a_, b_] for a_, b_ in zip(out, out[1:])] if len(out) > 1 else [out]
    # join the ends to the pad centres with a stub of their own: the path's end cell lies on the pad, so a stub from
    # there to the centre stays on the pad (moving the last segment's end instead could swing it past a neighbour)
    n = 0
    def add(s_, e_, L):
        nonlocal n
        if s_ == e_:
            return
        t = pcbnew.PCB_TRACK(board); t.SetStart(s_); t.SetEnd(e_); t.SetWidth(MM(W_TR))
        t.SetLayer(L); t.SetNet(nets); t.SetLocked(LOCK); board.Add(t); TRACKS.append(t); n += 1
    for k, r in enumerate(segs):
        if len(r) < 2:
            continue
        L = LAYERS[r[0][0]]
        add(pt(r[0]), pt(r[-1]), L)
        if k == 0 and isinstance(a, pcbnew.PAD):
            add(sp, pt(r[0]), L)
        if k == len(segs) - 1 and isinstance(b, pcbnew.PAD):
            add(pt(r[-1]), tp, L)
    own_vias = [t.GetPosition() for t in TRACKS if t.GetClass() == "PCB_VIA" and t.GetNetname() == net]
    for c in vias:
        if any((pt(c) - q).EuclideanNorm() < MM(0.3) for q in own_vias):
            continue                       # the path changes layer at a via of its own net: no second via there
        v = pcbnew.PCB_VIA(board); v.SetPosition(pt(c)); v.SetWidth(MM(V_D)); v.SetDrill(MM(0.25))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(nets); v.SetLocked(LOCK); board.Add(v); TRACKS.append(v)
    if RIPUP:
        new = [t for t in TRACKS if id(t) not in before]
        others = [t for t in TRACKS if t.GetNetname() != net and soft(t, t.GetNetname())]
        hit, hit_items = set(), []
        for t in new:
            for L in LAYERS:
                if not t.IsOnLayer(L):
                    continue
                sh = t.GetEffectiveShape(L)
                for o in others:
                    if o.IsOnLayer(L) and o not in hit_items and o.GetEffectiveShape(L).Collide(sh, MM(CLR)):
                        hit.add(o.GetNetname()); hit_items.append(o)
        gone = hit_items if RIP_SEGMENTS else [t for t in TRACKS if t.GetNetname() in hit and soft(t, t.GetNetname())]
        for t in gone:
            TRACKS.remove(t); GRAVE.append(t)     # taken off the board only at the end: an early Remove upsets SWIG
        if hit:
            print(net, "ripped up:", " ".join(sorted(hit)))
    print(net, "routed:", n, "segments,", len(vias), "vias, length %.1f mm" % (g[end] * RES))
    return True


args = []
for a_ in sys.argv[2:]:
    if "=" in a_:
        rp, n_ = a_.split("="); ref, pad = rp.split(":")
        for q in PADS_OF[ref]:
            if q.GetNumber() == pad:
                q.SetNet(board.FindNet(n_) if n_ != "-" else board.FindNet(""))
        print("pad", rp, "->", n_)
    else:
        args.append(a_)
for i in range(0, len(args), 3):
    route(*args[i:i + 3])
for t in GRAVE:
    board.Remove(t)
pcbnew.ZONE_FILLER(board).Fill(ZONE_VEC)
board.Save(sys.argv[1])
