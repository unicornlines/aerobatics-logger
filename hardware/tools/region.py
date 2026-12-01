"""Re-route a region: take up the router's (unlocked) copper of every signal net that has copper in a box, route those
nets again with maze.py, the open connections first, and keep the result only if fewer connections stay open.

    python3 region.py --board some/logger.kicad_pcb x0 y0 x1 y1 [trials]

Box in board mm (pcb.py's coordinates: origin at the board's top-left corner before the 6 mm extension, so the top
edge is at y -6). Each trial shuffles the order of the remaining connections (the open ones always go first). The
board's folder needs logger.kicad_pro and logger.kicad_dru beside it for the DRC rules.
"""
import os, random, re, shutil, subprocess, sys
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import finish
import pcb as layout

PCB = finish.PCB
MAZE = [sys.executable, os.path.join(HERE, "maze.py"), PCB]
# nets left alone: planes, the power class (maze.py would route it 0.127 mm wide) and the hand-routed RF
KEEP = {"", "GND", "+3V3", "VBUS", "VSYS", "BUCK_SW", "VBAT", "BAT_CONN", "BAT_CELL", "BAT_NEG", "PROT_MID",
        "GNSS_RF_IN", "ANT_COM", "ANT_INT_SW", "ANT_INT", "ANT_EXT_SW", "GNSS_EXT_RF"}


def take_up(box):
    """In its own process (KiCad 7's SWIG breaks after board.Remove())."""
    r = subprocess.run([sys.executable, __file__, "--board", PCB, "--take-up", *map(str, box)], capture_output=True, text=True)
    print(r.stdout.strip(), r.stderr.strip()[-300:] if r.returncode else "", flush=True)


def take_up_here(box):
    x0, y0, x1, y1 = box
    ox, oy = pcbnew.FromMM(layout.OX), pcbnew.FromMM(layout.OY)
    lo = pcbnew.VECTOR2I(pcbnew.FromMM(x0) + ox, pcbnew.FromMM(y0) + oy)
    hi = pcbnew.VECTOR2I(pcbnew.FromMM(x1) + ox, pcbnew.FromMM(y1) + oy)
    inside = lambda p: lo.x <= p.x <= hi.x and lo.y <= p.y <= hi.y
    board = pcbnew.LoadBoard(PCB)
    tracks = list(board.GetTracks())
    nets = set()
    for t in tracks:
        if t.IsLocked() or t.GetNetname() in KEEP:
            continue
        if t.GetClass() == "PCB_VIA":
            hit = inside(t.GetPosition())
        else:
            a, b = t.GetStart(), t.GetEnd()
            hit = inside(a) or inside(b) or inside(pcbnew.VECTOR2I((a.x + b.x) // 2, (a.y + b.y) // 2))
        if hit:
            nets.add(t.GetNetname())
    gone = [t for t in tracks if not t.IsLocked() and t.GetNetname() in nets]
    for t in gone:
        board.Remove(t)
    pro = os.path.splitext(PCB)[0] + ".kicad_pro"
    keep = open(pro).read()
    board.Save(PCB)
    open(pro, "w").write(keep)
    print(f"took up {len(gone)} tracks / vias of {len(nets)} nets:", " ".join(sorted(nets)))


def main():
    box = list(map(float, sys.argv[1:5]))
    trials = int(sys.argv[5]) if len(sys.argv) > 5 else 3
    keep = PCB + ".region"
    txt = finish.drc()
    before = finish.summary(txt)
    best = before.get("unconnected_items", 0)
    first = set(finish.jobs(txt)[0::3])                 # nets open before: route these first
    print("region start:", best, "open", flush=True)
    shutil.copy(PCB, keep)
    won = None
    for k in range(trials):
        shutil.copy(keep, PCB)
        take_up(box)
        j = finish.jobs(finish.drc())
        js = [j[i:i + 3] for i in range(0, len(j), 3)]
        random.seed(k)
        hard = [x for x in js if x[0] in first]
        rest = [x for x in js if x[0] not in first]
        random.shuffle(rest)
        hard.sort(key=lambda x: x[0])
        subprocess.run(MAZE + [a for x in hard + rest for a in x], env=dict(os.environ, MAZE_RIPUP="0"),
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for r in range(2):                              # plain repair rounds for what the order left open
            j2 = finish.jobs(finish.drc())
            if not j2:
                break
            subprocess.run(MAZE + j2, env=dict(os.environ, MAZE_RIPUP="0"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        s = finish.summary(finish.drc())
        n = s.get("unconnected_items", 0)
        ok = all(v <= before.get(x, 0) for x, v in s.items() if x in finish.BAD)
        print(f"trial {k + 1}: {n} open{'' if ok else ' (new clearance errors)'}", flush=True)
        if ok and n < best:
            best, won = n, k
            shutil.copy(PCB, PCB + ".won")
    if won is None:
        shutil.copy(keep, PCB)
    else:
        shutil.copy(PCB + ".won", PCB)
        os.remove(PCB + ".won")
    os.remove(keep)
    print("region end:", best, "open", "(kept trial %d)" % (won + 1) if won is not None else "(board unchanged)", flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--take-up"]:
        take_up_here(list(map(float, sys.argv[2:6])))
    else:
        main()
