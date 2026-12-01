"""Shorten detours one net at a time: take up the net's router copper, route its connections again with maze.py (the
rest of the board as it is), pull the new copper tight, and keep it only if length plus 2 mm per via fell by 5 %,
nothing opened and no error appeared.

    MAZE_RES=0.025 MAZE_MARGIN=0.02 MAZE_W=0.1 MAZE_CLR=0.1 python3 shorten.py --board some/logger.kicad_pcb [NET ...]
    ... python3 shorten.py --board some/logger.kicad_pcb --group SD_CLK,SD_CMD,SD_D0 [USB_DP,USB_DM ...]   # a bus at once

Without nets: every unlocked signal net whose routed length is over 1.3 times the straight-line spanning tree of its
pads and over 12 mm, worst first. Power nets (maze.py's HARD_NETS: their width comes from the router's power class)
and the RF lines stay. The board's folder needs logger.kicad_pro and logger.kicad_dru beside it.
"""
import math, os, shutil, subprocess, sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import finish
import pcbnew

PCB = finish.PCB
KEEP = {"", "GND", "+3V3", "VBUS", "VSYS", "BUCK_SW", "VBAT", "BAT_CONN", "BAT_CELL", "BAT_NEG", "PROT_MID",
        "GNSS_RF_IN", "ANT_COM", "ANT_INT_SW", "ANT_INT", "ANT_EXT_SW", "GNSS_EXT_RF", "+5V_LCD", "+1V8_MAG",
        "VCAP_CORE", "PWR_EN"}
VIA_MM = 2.0                # a via is worth this much track in the comparison


def stats():
    """In its own process: per net routed length, via count, spanning-tree length of its pads."""
    r = subprocess.run([sys.executable, __file__, "--board", PCB, "--stats"], capture_output=True, text=True)
    out = {}
    for line in r.stdout.splitlines():
        if line.startswith("S "):
            _, n, L, v, m, locked = line.split()
            out[n] = (float(L), int(v), float(m), locked == "1")
    return out


def stats_here():
    b = pcbnew.LoadBoard(PCB)
    L, V, locked = defaultdict(float), defaultdict(int), defaultdict(bool)
    for t in b.GetTracks():
        n = t.GetNetname()
        if t.IsLocked():
            locked[n] = True
        if t.GetClass() == "PCB_TRACK":
            L[n] += pcbnew.ToMM(t.GetLength())
        else:
            V[n] += 1
    pads = defaultdict(list)
    for f in b.GetFootprints():
        for p in f.Pads():
            if p.GetNetname():
                pads[p.GetNetname()].append((pcbnew.ToMM(p.GetPosition().x), pcbnew.ToMM(p.GetPosition().y)))
    for n, ps in pads.items():
        mst, inT, rest = 0.0, [ps[0]], ps[1:]
        while rest:
            d, i = min((min(math.dist(r, q) for q in inT), i) for i, r in enumerate(rest))
            mst += d; inT.append(rest.pop(i))
        print("S", n, f"{L[n]:.3f}", V[n], f"{mst:.3f}", int(locked[n]))


def take_up(net):
    """In its own process (KiCad 7's SWIG and board.Remove()): the net's unlocked tracks and vias go."""
    pro = os.path.splitext(PCB)[0] + ".kicad_pro"
    keep = open(pro).read()
    b = pcbnew.LoadBoard(PCB)
    gone = [t for t in list(b.GetTracks()) if t.GetNetname() == net and not t.IsLocked()]
    for t in gone:
        b.Remove(t)
    b.Save(PCB)
    open(pro, "w").write(keep)


def group(nets):
    """A bus at once: take up every net of it, route them in the given order, tighten; keep if the bus got shorter."""
    st = stats()
    base = finish.summary(finish.drc())
    L0 = sum(st.get(n, (0,))[0] for n in nets); v0 = sum(st.get(n, (0, 0))[1] for n in nets)
    shutil.copy(PCB, PCB + ".short")
    me = [sys.executable, __file__, "--board", PCB]
    for n in nets:
        subprocess.run(me + ["--take-up", n], capture_output=True)
    j = finish.jobs(finish.drc())
    js = [a for n in nets for i in range(0, len(j), 3) if j[i] == n for a in j[i:i + 3]]
    subprocess.run([sys.executable, os.path.join(HERE, "maze.py"), PCB] + js, capture_output=True, env=os.environ)
    for r in range(2):                    # what the order left open, once more
        j = finish.jobs(finish.drc())
        js = [a for i in range(0, len(j), 3) if j[i] in nets for a in j[i:i + 3]]
        if not js:
            break
        subprocess.run([sys.executable, os.path.join(HERE, "maze.py"), PCB] + js, capture_output=True, env=os.environ)
    subprocess.run([sys.executable, os.path.join(HERE, "tighten.py"), "--board", PCB] + nets, capture_output=True)
    s = finish.summary(finish.drc())
    new = stats()
    L1 = sum(new.get(n, (1e9,))[0] for n in nets); v1 = sum(new.get(n, (0, 0))[1] for n in nets)
    ok = (s.get("unconnected_items", 0) <= base.get("unconnected_items", 0)
          and all(v <= base.get(k, 0) for k, v in s.items() if k in finish.BAD))
    if ok and L1 + VIA_MM * v1 < (L0 + VIA_MM * v0) * 0.95:
        print(f"group {','.join(nets)}: {L0:.0f} mm / {v0} vias -> {L1:.0f} mm / {v1} vias", flush=True)
        for n in nets:
            print(f"  {n}: {st.get(n, (0,))[0]:.1f} -> {new.get(n, (0,))[0]:.1f} mm", flush=True)
    else:
        shutil.copy(PCB + ".short", PCB)
        print(f"group {','.join(nets)}: kept ({L0:.0f} mm; " + ("opens or errors " + str(s) if not ok else f"{L1:.0f} mm, no gain") + ")", flush=True)
    os.remove(PCB + ".short")


def main():
    nets = sys.argv[1:]
    st = stats()
    if not nets:
        cand = [(L / max(m, 1), n) for n, (L, v, m, lk) in st.items()
                if n not in KEEP and L > 12 and L > 1.3 * m]
        nets = [n for _, n in sorted(cand, reverse=True)]
    base = finish.summary(finish.drc())
    print("shorten start:", len(nets), "nets,", base.get("unconnected_items", 0), "open", flush=True)
    me = [sys.executable, __file__, "--board", PCB]
    gained = 0.0
    for net in nets:
        L0, v0, m, _ = st.get(net, (0, 0, 0, False))
        shutil.copy(PCB, PCB + ".short")
        subprocess.run(me + ["--take-up", net], capture_output=True)
        j = finish.jobs(finish.drc())
        js = [a for i in range(0, len(j), 3) if j[i] == net for a in j[i:i + 3]]
        subprocess.run([sys.executable, os.path.join(HERE, "maze.py"), PCB] + js, capture_output=True, env=os.environ)
        subprocess.run([sys.executable, os.path.join(HERE, "tighten.py"), "--board", PCB, net], capture_output=True)
        s = finish.summary(finish.drc())
        new = stats().get(net, (1e9, 99, m, False))
        ok = (s.get("unconnected_items", 0) <= base.get("unconnected_items", 0)
              and all(v <= base.get(k, 0) for k, v in s.items() if k in finish.BAD))
        better = new[0] + VIA_MM * new[1] < (L0 + VIA_MM * v0) * 0.95 - 0.5    # a via counts as VIA_MM of track
        if ok and better:
            gained += L0 - new[0]
            st[net] = new
            print(f"  {net}: {L0:.1f} mm / {v0} vias -> {new[0]:.1f} mm / {new[1]} vias", flush=True)
        else:
            shutil.copy(PCB + ".short", PCB)
            why = "opens or errors" if not ok else f"{new[0]:.1f} mm / {new[1]} vias, no gain"
            print(f"  {net}: kept ({L0:.1f} mm; {why})", flush=True)
    os.remove(PCB + ".short")
    print(f"shorten end: {gained:.0f} mm shorter in all", flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--stats"]:
        stats_here()
    elif sys.argv[1:2] == ["--take-up"]:
        take_up(sys.argv[2])
    elif sys.argv[1:2] == ["--group"]:
        for g in sys.argv[2:]:
            group(g.split(","))
    else:
        main()
