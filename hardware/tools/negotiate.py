"""Negotiated routing (PathFinder) of a few nets in a window, for knots that maze.py's one-connection-at-a-time
routing cannot untie: every open connection of the nets is routed at once on a 0.05 mm grid, overlaps between nets
are allowed but cost more each round (present and history cost), until no two nets share copper room.

    python3 negotiate.py --board some/logger.kicad_pcb x0 y0 x1 y1 [rounds] NET [NET ...]

Window in pcb.py's board mm. The nets' router copper (unlocked) inside the window is taken up first; their copper
outside it and everything else stay and are obstacles. Tracks 0.1 mm (MAZE_W), clearance 0.1 mm (MAZE_CLR), vias
0.5 / 0.25 mm, F.Cu / In2 / B.Cu. The board's folder needs logger.kicad_pro and logger.kicad_dru beside it.
Keeps the result only if fewer connections stay open and no clearance error appears.
"""
import heapq, math, os, shutil, subprocess, sys
import numpy as np, cv2, pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import finish
import pcb as layout

PCB = finish.PCB
RES = float(os.environ.get("NEG_RES", "0.025"))   # mm per cell
MM = pcbnew.FromMM
W_TR = float(os.environ.get("MAZE_W", "0.1"))
CLR = float(os.environ.get("MAZE_CLR", "0.1"))
V_D, V_DRILL = 0.5, 0.25
MARGIN = float(os.environ.get("NEG_MARGIN", "0.015"))   # grid rounding allowance on every clearance
LAYERS = [pcbnew.F_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]
RF = {"GNSS_RF_IN", "ANT_COM", "ANT_INT_SW", "ANT_INT", "ANT_EXT_SW", "GNSS_EXT_RF"}
VIA_COST, IN2_COST = 60.0, 0.3     # in cells (RES)


def take_up(box, nets):
    """In its own process: remove the nets' unlocked tracks and vias that touch the window."""
    pro = os.path.splitext(PCB)[0] + ".kicad_pro"
    keep = open(pro).read()
    board = pcbnew.LoadBoard(PCB)
    x0, y0, x1, y1 = box
    ins = lambda v: x0 <= pcbnew.ToMM(v.x) - layout.OX <= x1 and y0 <= pcbnew.ToMM(v.y) - layout.OY <= y1
    gone = [t for t in list(board.GetTracks()) if t.GetNetname() in nets and not t.IsLocked() and
            any(ins(q) for q in ([t.GetPosition()] if t.GetClass() == "PCB_VIA" else
                                 [t.GetStart(), t.GetEnd(), (t.GetStart() + t.GetEnd()) / 2]))]
    for t in gone:
        board.Remove(t)
    board.Save(PCB)
    open(pro, "w").write(keep)
    print("took up", len(gone))


class Grid:
    def __init__(self, board, x0, y0, x1, y1):
        self.board = board
        self.X0, self.Y0 = MM(x0), MM(y0)                 # page nm of cell (0, 0)
        self.NX, self.NY = int((x1 - x0) / RES) + 1, int((y1 - y0) / RES) + 1

    def cell(self, p):
        return int(round((p.x - self.X0) / MM(RES))), int(round((p.y - self.Y0) / MM(RES)))

    def pt(self, x, y):
        return pcbnew.VECTOR2I(int(self.X0 + x * MM(RES)), int(self.Y0 + y * MM(RES)))

    def raster(self, m, poly, val=1):
        for i in range(poly.OutlineCount()):
            ol = poly.Outline(i)
            pts = np.array([[(ol.CPoint(j).x - self.X0) / MM(RES), (ol.CPoint(j).y - self.Y0) / MM(RES)]
                            for j in range(ol.PointCount())], np.int32)
            cv2.fillPoly(m, [pts], val)


def main():
    box = list(map(float, sys.argv[1:5]))
    rest = sys.argv[5:]
    rounds = int(rest[0]) if rest and rest[0].isdigit() else 12
    nets = set(rest[1:] if rest and rest[0].isdigit() else rest)
    keep = PCB + ".neg"
    shutil.copy(PCB, keep)
    s0 = finish.summary(finish.drc())
    print("negotiate start:", s0.get("unconnected_items", 0), "open", flush=True)
    subprocess.run([sys.executable, __file__, "--board", PCB, "--take-up", *map(str, box), *nets], check=True,
                   capture_output=True)
    jobs = finish.jobs(finish.drc())
    conns = [jobs[i:i + 3] for i in range(0, len(jobs), 3) if jobs[i] in nets]
    print(len(conns), "connections of", len(nets), "nets", flush=True)
    r = subprocess.run([sys.executable, __file__, "--board", PCB, "--route", *map(str, box), str(rounds)] +
                       [a for c in conns for a in c], capture_output=True, text=True)
    print(r.stdout.strip()[-2000:], r.stderr.strip()[-1500:] if r.returncode else "", flush=True)
    s = finish.summary(finish.drc())
    n = s.get("unconnected_items", 0)
    ok = all(v <= s0.get(k, 0) for k, v in s.items() if k in finish.BAD)
    if os.environ.get("NEG_KEEP") == "1":
        print("negotiate end:", n, "open, kept as it is (NEG_KEEP)", {k: v for k, v in s.items() if k in finish.BAD}, flush=True)
    elif ok and n < s0.get("unconnected_items", 0):
        print("negotiate end:", n, "open (kept)", flush=True)
    else:
        shutil.copy(keep, PCB)
        print("negotiate end:", n, "open" + ("" if ok else " with clearance errors " +
              str({k: v for k, v in s.items() if k in finish.BAD})), "(undone)", flush=True)
    os.remove(keep)


def route(box, rounds, conns):
    board = pcbnew.LoadBoard(PCB)
    tracks = list(board.GetTracks())
    pads = [p for f in board.GetFootprints() for p in f.Pads()]
    zones = [z for z in list(board.Zones()) + [z for f in board.GetFootprints() for z in f.Zones()] if z.GetIsRuleArea()]
    nets = sorted({c[0] for c in conns})
    # search area: the window plus every endpoint, 1 mm round
    def endpoint(spec):
        if ":" in spec:
            ref, num = spec.split(":")
            return next(p for p in pads if p.GetParent().GetReference() == ref and p.GetNumber() == num), None
        L = None
        if "@" in spec:
            spec, L = spec.split("@"); L = int(L)
        x, y = map(float, spec.split(","))
        return pcbnew.VECTOR2I(MM(100 + x), MM(100 + y)), L
    pts = []
    for c in conns:
        for e in c[1:]:
            it, _ = endpoint(e)
            q = it.GetPosition() if isinstance(it, pcbnew.PAD) else it
            pts.append((pcbnew.ToMM(q.x), pcbnew.ToMM(q.y)))
    x0 = min([box[0] + layout.OX] + [p[0] for p in pts]) - 1.0
    y0 = min([box[1] + layout.OY] + [p[1] for p in pts]) - 1.0
    x1 = max([box[2] + layout.OX] + [p[0] for p in pts]) + 1.0
    y1 = max([box[3] + layout.OY] + [p[1] for p in pts]) + 1.0
    g = Grid(board, x0, y0, x1, y1)
    NX, NY = g.NX, g.NY
    area = pcbnew.BOX2I(pcbnew.VECTOR2I(MM(x0 - 1), MM(y0 - 1)), pcbnew.VECTOR2I(MM(x1 - x0 + 2), MM(y1 - y0 + 2)))

    def obstacles(skip_net, extra):
        """Hard map per layer: copper of other nets (pads of every net but skip_net, tracks of nets outside the set
        and the set's own leftover copper outside the window), keep-outs, the board edge."""
        maps = [np.zeros((NY, NX), np.uint8) for _ in LAYERS]
        for it in pads + tracks:
            n = it.GetNetname()
            if n and n == skip_net:
                if extra >= V_D / 2 and it.GetClass() == "PCB_VIA" and area.Intersects(it.GetBoundingBox()):
                    x, y = g.cell(it.GetPosition())       # own vias: hole spacing (centres 0.5 mm apart)
                    for m in maps:
                        cv2.circle(m, (x, y), int(math.ceil((it.GetWidth() / 2 + MM(MARGIN) + MM(extra)) / MM(RES))), 1, -1)
                continue
            if not area.Intersects(it.GetBoundingBox()):
                continue
            c = (0.45 if n in RF else CLR) + MARGIN + extra
            for li, L in enumerate(LAYERS):
                if not it.IsOnLayer(L):
                    continue
                if it.GetClass() == "PCB_VIA":
                    q = it.GetPosition(); x, y = g.cell(q)
                    cv2.circle(maps[li], (x, y), int(math.ceil((it.GetWidth() / 2 + MM(c)) / MM(RES))), 1, -1)
                elif it.GetClass() == "PCB_TRACK":
                    a, b = g.cell(it.GetStart()), g.cell(it.GetEnd())
                    cv2.line(maps[li], a, b, 1, 2 * int(math.ceil((it.GetWidth() / 2 + MM(c)) / MM(RES))) + 1)
                else:
                    buf = pcbnew.SHAPE_POLY_SET(); it.TransformShapeToPolygon(buf, L, MM(c), MM(0.005)); g.raster(maps[li], buf)
            if it.GetClass() == "PAD" and it.GetDrillSize().x:
                q = it.GetPosition(); x, y = g.cell(q)
                r = (max(it.GetDrillSize().x, it.GetDrillSize().y) / 2 + MM(0.15 + MARGIN + extra)) / MM(RES)
                for m in maps:
                    cv2.circle(m, (x, y), int(math.ceil(r)), 1, -1)
        for z in zones:
            if not (z.GetDoNotAllowTracks() or (extra >= V_D / 2 and z.GetDoNotAllowVias())):
                continue
            for li, L in enumerate(LAYERS):
                if z.IsOnLayer(L) or not z.GetDoNotAllowTracks():
                    buf = pcbnew.SHAPE_POLY_SET(z.Outline()); buf.Inflate(MM(extra), 8); g.raster(maps[li], buf)
        edge = np.ones((NY, NX), np.uint8)
        inside = pcbnew.SHAPE_POLY_SET(); board.GetBoardPolygonOutlines(inside); inside.Deflate(MM(0.5 + extra), 8)
        tmp = np.zeros((NY, NX), np.uint8); g.raster(tmp, inside); edge[tmp == 1] = 0
        return [m | edge for m in maps]

    hard = {}
    for n in nets:
        tr = obstacles(n, W_TR / 2)
        vi = obstacles(n, V_D / 2)
        hard[n] = (tr, (vi[0] | vi[1] | vi[2]) == 0)

    def cells_of(spec):
        it, L = endpoint(spec)
        if isinstance(it, pcbnew.PAD):
            Ls = [i for i, L_ in enumerate(LAYERS) if it.IsOnLayer(L_)]
            m = np.zeros((NY, NX), np.uint8)
            buf = pcbnew.SHAPE_POLY_SET()
            it.TransformShapeToPolygon(buf, pcbnew.F_Cu if 0 in Ls else pcbnew.B_Cu, 0, MM(0.005)); g.raster(m, buf)
            ys, xs = np.nonzero(m)
            return {(l, x, y) for l in Ls for x, y in zip(xs, ys)}, it.GetPosition()
        x, y = g.cell(it)
        return {(l, x, y) for l in (range(3) if L is None else [L])}, it

    ends = []
    for c in conns:
        S, sp = cells_of(c[1]); T, tp = cells_of(c[2])
        ends.append((S, sp, T, tp))
    # occupancy: a net's centre cells (tracks) and via centres; other nets keep their centre lines this far off
    r_tr = int(math.ceil((W_TR + CLR + MARGIN) / RES))                  # track centre to track centre
    r_vi = int(math.ceil((V_D / 2 + W_TR / 2 + CLR + MARGIN) / RES))    # via centre to track centre
    k_tr = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r_tr + 1, 2 * r_tr + 1))
    paths = [None] * len(conns)
    hist = [np.zeros((NY, NX), np.float32) for _ in LAYERS]
    steps = [(1, 0, 1.0), (-1, 0, 1.0), (0, 1, 1.0), (0, -1, 1.0), (1, 1, 1.414), (1, -1, 1.414), (-1, 1, 1.414), (-1, -1, 1.414)]

    def centre(path):
        ms = [np.zeros((NY, NX), np.uint8) for _ in LAYERS]
        vias = []
        for a, b in zip(path, path[1:]):
            if a[0] != b[0]:
                vias.append((a[1], a[2]))
        for l, x, y in path:
            ms[l][y, x] = 1
        for x, y in vias:
            for m in ms:
                m[y, x] = 1
        return ms, vias

    def keepout(path):
        ms, vias = centre(path)
        ks = [cv2.dilate(m, k_tr) for m in ms]
        for x, y in vias:
            for k in ks:
                cv2.circle(k, (x, y), r_vi, 1, -1)
        return ks

    def net_keep(net, skip=None):
        ks = [np.zeros((NY, NX), np.uint8) for _ in LAYERS]
        for j, c in enumerate(conns):
            if c[0] == net and paths[j] is not None and j != skip:
                for l, k in enumerate(keepout(paths[j])):
                    ks[l] |= k
        return ks

    r_vv = int(math.ceil((V_D + CLR + MARGIN) / RES))       # via centre to another net's via centre
    r_hh = int(math.ceil((V_D + 0.0 + MARGIN) / RES))       # to a via of the same net (hole spacing)

    def via_block(i, net):
        m = np.zeros((NY, NX), np.uint8)
        for j, c in enumerate(conns):
            if j == i or paths[j] is None:
                continue
            _, vs = centre(paths[j])
            for x, y in vs:
                cv2.circle(m, (x, y), r_hh if c[0] == net else r_vv, 1, -1)
        return m

    def astar(i, net, pf):
        S, sp, T, tp = ends[i]
        tr, via_ok0 = hard[net]
        via_ok = via_ok0 & (via_block(i, net) == 0)
        others = [np.zeros((NY, NX), np.float32) for _ in LAYERS]
        for n in nets:
            if n != net:
                for l, k in enumerate(net_keep(n)):
                    others[l] += k
        cost = [1.0 + IN2_COST * (l == 1) + pf * others[l] * 4 + hist[l] for l in range(3)]
        free = [tr[l] == 0 for l in range(3)]
        for l, x, y in S | T:
            free[l][y, x] = True
        tx, ty = g.cell(tp)
        gsc, prev, pq = {}, {}, []
        for s in S:
            gsc[s] = 0.0
            heapq.heappush(pq, (math.hypot(s[1] - tx, s[2] - ty), 0.0, s))
        end = None
        # a via also needs its disc clear of the others' tracks: probe its rim
        rim = [(int(round(r_vi * 0.7 * math.cos(a))), int(round(r_vi * 0.7 * math.sin(a)))) for a in np.linspace(0, 2 * math.pi, 9)[:-1]]
        while pq:
            f, gc, u = heapq.heappop(pq)
            if gc > gsc.get(u, 1e18):
                continue
            if u in T:
                end = u; break
            l, x, y = u
            for dx, dy, c in steps:
                nx, ny = x + dx, y + dy
                if 0 <= nx < NX and 0 <= ny < NY and free[l][ny, nx]:
                    v = (l, nx, ny); ng = gc + c * cost[l][ny, nx]
                    if ng < gsc.get(v, 1e18):
                        gsc[v] = ng; prev[v] = u; heapq.heappush(pq, (ng + math.hypot(nx - tx, ny - ty), ng, v))
            if via_ok[y, x]:
                sh = 0.0
                for k in range(3):
                    sh += float(others[k][y, x])
                    for dx, dy in rim:
                        if 0 <= x + dx < NX and 0 <= y + dy < NY:
                            sh += float(others[k][y + dy, x + dx])
                vc = VIA_COST + pf * sh * 4 + float(hist[0][y, x] + hist[1][y, x] + hist[2][y, x])
                for l2 in range(3):
                    if l2 != l and free[l2][y, x]:
                        v = (l2, x, y); ng = gc + vc
                        if ng < gsc.get(v, 1e18):
                            gsc[v] = ng; prev[v] = u; heapq.heappush(pq, (ng + math.hypot(x - tx, y - ty), ng, v))
        if end is None:
            return None
        path = [end]
        while path[-1] in prev:
            path.append(prev[path[-1]])
        return path[::-1]

    def conflicts(i):
        """Centre cells of connection i inside another net's keep-out."""
        if paths[i] is None:
            return [np.zeros((NY, NX), bool) for _ in LAYERS]
        ms, _ = centre(paths[i])
        others = [np.zeros((NY, NX), np.uint8) for _ in LAYERS]
        for n in nets:
            if n != conns[i][0]:
                for l, k in enumerate(net_keep(n)):
                    others[l] |= k
        return [(ms[l] > 0) & (others[l] > 0) for l in range(3)]

    pf = 0.5
    nover = 0
    for rnd in range(rounds):
        for i, c in enumerate(conns):
            paths[i] = None
            paths[i] = astar(i, c[0], pf)
        over = [np.zeros((NY, NX), bool) for _ in LAYERS]
        for i in range(len(conns)):
            for l, m in enumerate(conflicts(i)):
                over[l] |= m
        nover = int(sum(o.sum() for o in over))
        failed = sum(p is None for p in paths)
        print(f"round {rnd + 1}: {nover} cells in another net's way, {failed} unrouted"
              + (" (" + ", ".join(f"{c[0]} {c[1]}-{c[2]}" for c, p in zip(conns, paths) if p is None) + ")" if failed else ""), flush=True)
        if nover == 0:
            break
        for l in range(3):
            hist[l] += cv2.dilate(over[l].astype(np.uint8), k_tr).astype(np.float32) * 2.0
        pf *= 1.3
    if nover:
        print("still in each other's way after", rounds, "rounds; writing the connections that are clear", flush=True)
        for i, c in enumerate(conns):
            if paths[i] is None:
                continue
            ms, _ = centre(paths[i])
            for n in nets:
                if n == c[0]:
                    continue
                ks = net_keep(n)
                for l in range(3):
                    hit = (ms[l] > 0) & (ks[l] > 0)
                    if hit.any():
                        ys, xs = np.nonzero(hit)
                        q = g.pt(int(xs.mean()), int(ys.mean()))
                        print(f"  {c[0]} meets {n} on {['F', 'In2', 'B'][l]} at ({pcbnew.ToMM(q.x) - layout.OX:.2f}, "
                              f"{pcbnew.ToMM(q.y) - layout.OY:.2f}), {int(hit.sum())} cells", flush=True)
    # write: segments at direction / layer changes, vias at layer changes
    written = 0
    for i, (c, p) in enumerate(zip(conns, paths)):
        if p is None:
            continue
        net = c[0]
        if nover and any(m.any() for m in conflicts(i)):
            continue
        S, sp, T, tp = ends[i]
        nn = board.FindNet(net)
        runs, cur = [], [p[0]]
        for a in p[1:]:
            if a[0] != cur[-1][0]:
                runs.append(cur); cur = [a]
            else:
                cur.append(a)
        runs.append(cur)
        for k, run in enumerate(runs):
            L = LAYERS[run[0][0]]
            pts = [run[0]]
            for j in range(1, len(run) - 1):
                d1 = (run[j][1] - run[j - 1][1], run[j][2] - run[j - 1][2])
                d2 = (run[j + 1][1] - run[j][1], run[j + 1][2] - run[j][2])
                if d1 != d2:
                    pts.append(run[j])
            if len(run) > 1:
                pts.append(run[-1])
            xy = [g.pt(q[1], q[2]) for q in pts]
            if k == 0 and isinstance(sp, pcbnew.VECTOR2I) is False:
                pass
            if k == 0 and ":" in c[1]:
                xy = [sp] + xy
            if k == len(runs) - 1 and ":" in c[2]:
                xy = xy + [tp]
            for a, b in zip(xy, xy[1:]):
                if a == b:
                    continue
                t = pcbnew.PCB_TRACK(board); t.SetStart(a); t.SetEnd(b); t.SetWidth(MM(W_TR)); t.SetLayer(L); t.SetNet(nn)
                board.Add(t)
            if k < len(runs) - 1:
                q = run[-1]
                v = pcbnew.PCB_VIA(board); v.SetPosition(g.pt(q[1], q[2])); v.SetWidth(MM(V_D)); v.SetDrill(MM(V_DRILL))
                v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(nn); board.Add(v)
        written += 1
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    pro = os.path.splitext(PCB)[0] + ".kicad_pro"
    keep = open(pro).read()
    board.Save(PCB)
    open(pro, "w").write(keep)
    print("wrote", written, "of", len(conns), "connections")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--take-up"]:
        take_up(list(map(float, sys.argv[2:6])), set(sys.argv[6:]))
    elif sys.argv[1:2] == ["--route"]:
        a = sys.argv[2:]
        route(list(map(float, a[:4])), int(a[4]), [a[i:i + 3] for i in range(5, len(a), 3)])
    else:
        main()
