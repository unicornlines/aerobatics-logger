"""Close the connections the autorouter left open: read the DRC's unconnected pairs, route each one with maze.py,
repeat while that makes progress, then print the DRC summary.

    python3 route.py ... && python3 finish.py [rounds]
    python3 finish.py --greedy [passes]      # then: one connection at a time with rip-up, kept only if it helps

Pads become REF:PAD, tracks the nearer end of the track on its layer, vias a free point on any layer. GND and +3V3
gaps to a pour are left to route.py's repair (fanout vias). Writes ../kicad/logger.kicad_pcb in place.
"""
import os, re, subprocess, sys
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
PCB = os.path.join(HERE, "..", "kicad", "logger.kicad_pcb")
if "--board" in sys.argv:                 # another board (DRC then runs without the project's custom rules)
    i = sys.argv.index("--board"); PCB = sys.argv[i + 1]; del sys.argv[i:i + 2]
LAYER = {"F.Cu": 0, "In2.3V3": 1, "B.Cu": 2}
ITEM = re.compile(r"@\(([\d.]+) mm, ([\d.]+) mm\): (Pad (\S+) \[([^\]]*)\] of (\S+) on (\S+)|"
                  r"Track \[([^\]]*)\] on (\S+), length|Via \[([^\]]*)\])")


def drc():
    rpt = os.path.splitext(PCB)[0] + "-finish-drc.rpt"
    pcbnew.WriteDRCReport(pcbnew.LoadBoard(PCB), rpt, pcbnew.EDA_UNITS_MILLIMETRES, True)
    txt = open(rpt).read()
    os.remove(rpt)
    return txt


def jobs(txt):
    board = pcbnew.LoadBoard(PCB)
    tracks = [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK"]
    out = []
    for block in re.split(r"\n(?=\[)", txt):
        if not block.startswith("[unconnected_items]"):
            continue
        ends = []
        for m in ITEM.finditer(block):
            x, y = float(m.group(1)), float(m.group(2))
            if m.group(4):                                   # pad
                ends.append((m.group(5), f"{m.group(6)}:{m.group(4)}"))
            elif m.group(8) is not None:                     # track: its nearer end
                net, L = m.group(8), m.group(9)
                q = pcbnew.VECTOR2I(pcbnew.FromMM(x), pcbnew.FromMM(y))
                t = min((t for t in tracks if t.GetNetname() == net and board.GetLayerName(t.GetLayer()) == L),
                        key=lambda t: pcbnew.SEG(t.GetStart(), t.GetEnd()).Distance(q), default=None)
                if t is None:
                    continue
                e = min((t.GetStart(), t.GetEnd()), key=lambda p: (p - q).EuclideanNorm())
                ends.append((net, f"{pcbnew.ToMM(e.x) - 100:.4f},{pcbnew.ToMM(e.y) - 100:.4f}@{LAYER.get(L, 0)}"))
            elif m.group(10) is not None:                    # via
                ends.append((m.group(10), f"{x - 100:.4f},{y - 100:.4f}"))
        # GND and +3V3 too where both ends are copper items (pads, tracks, vias): short local links such as the
        # SHT40 / mic island's supply; a pad that only misses its pour gets a fanout via from route.py instead
        if len(ends) == 2 and ends[0][0] == ends[1][0] and ends[0][0] != "":
            out += [ends[0][0], ends[0][1], ends[1][1]]
    return out


def summary(txt):
    kinds = re.findall(r"^\[(\w+)\]", txt, re.M)
    return {k: kinds.count(k) for k in sorted(set(kinds))}


def main():
    """Plain maze rounds while they help, then rip-up rounds (maze.py MAZE_RIPUP=1: a blocked connection may cross the
    autorouter's copper of other signal nets, which is taken up and routed again next round) until two in a row bring
    nothing or the round limit is reached."""
    rounds = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    txt = drc()
    last = best = summary(txt).get("unconnected_items", 0)
    print("start:", summary(txt), flush=True)
    ripup, stale = False, 0
    for r in range(rounds):
        j = jobs(txt)
        if not j:
            break
        print(f"round {r + 1}{' (rip-up)' if ripup else ''}: {len(j) // 3} connections to maze.py", flush=True)
        env = dict(os.environ, MAZE_RIPUP=os.environ.get("FINISH_RIPUP_MODE", "seg") if ripup else "0")
        subprocess.run([sys.executable, os.path.join(HERE, "maze.py"), PCB] + j, check=True, env=env)
        txt = drc()
        n = summary(txt).get("unconnected_items", 0)
        print(f"round {r + 1}:", summary(txt), flush=True)
        if n < best:
            best, stale = n, 0
        else:
            stale += 1
        if not ripup and n >= last:
            if os.environ.get("FINISH_RIPUP", "1") == "0":
                break
            ripup, stale = True, 0
        elif ripup and stale >= 2:
            break
        last = n
    nets = re.findall(r"\[unconnected_items\].*?\n(?:\s+Local.*\n)?.*?\[([^\]]+)\]", txt)
    print("unconnected by net:", {n: nets.count(n) for n in sorted(set(nets), key=nets.count, reverse=True)})


def greedy(passes=2):
    """One open connection at a time: route it with segment rip-up, then one plain round to close what that cut, and
    keep the result only if the board has fewer open connections than before."""
    import shutil
    keep = PCB + ".best"
    txt = drc()
    best = summary(txt).get("unconnected_items", 0)
    shutil.copy(PCB, keep)
    print("greedy start:", best, flush=True)
    for p in range(passes):
        improved = False
        j = jobs(txt)
        for k in range(0, len(j), 3):
            env = dict(os.environ, MAZE_RIPUP="seg")
            subprocess.run([sys.executable, os.path.join(HERE, "maze.py"), PCB] + j[k:k + 3], env=env,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            t2 = drc()
            j2 = jobs(t2)
            if j2:
                subprocess.run([sys.executable, os.path.join(HERE, "maze.py"), PCB] + j2, env=dict(os.environ, MAZE_RIPUP="0"),
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                t2 = drc()
            n = summary(t2).get("unconnected_items", 0)
            bad = {k_: v for k_, v in summary(t2).items() if k_ in ("clearance", "hole_clearance", "items_not_allowed", "shorting_items")}
            base = {k_: v for k_, v in summary(txt).items() if k_ in bad}
            if n < best and all(v <= base.get(k_, 0) for k_, v in bad.items()):
                best, txt, improved = n, t2, True
                shutil.copy(PCB, keep)
                print(f"  {j[k]}: kept, {n} open", flush=True)
            else:
                shutil.copy(keep, PCB)
                print(f"  {j[k]}: no gain ({n})", flush=True)
        if not improved:
            break
    os.remove(keep)
    print("greedy end:", summary(txt), flush=True)


if __name__ == "__main__":
    greedy(int(sys.argv[2]) if len(sys.argv) > 2 else 2) if sys.argv[1:2] == ["--greedy"] else main()
