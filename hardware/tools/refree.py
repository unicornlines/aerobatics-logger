"""Hand part of a routed board back to Freerouting: the open nets plus every signal net with router copper in a box
lose that copper, everything else is passed as fixed (locked) wiring, Freerouting routes the rest with its rip-up,
and its new copper comes back unlocked. Kept only if fewer connections stay open.

    python3 refree.py --board some/logger.kicad_pcb x0 y0 x1 y1 [minutes]

Box in pcb.py's board mm. Needs FREEROUTING (path of the 2.x jar); the board's folder needs logger.kicad_pro and
logger.kicad_dru beside it. Work files go to ROUTE_WORK (default /tmp/logger-refree).
"""
import json, os, shutil, subprocess, sys
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import finish
import region

PCB = finish.PCB
WORK = os.environ.get("ROUTE_WORK", "/tmp/logger-refree")
SUB = os.path.join(WORK, "logger.kicad_pcb")


def key(t):
    if t.GetClass() == "PCB_VIA":
        p = t.GetPosition()
        return ["V", t.GetNetname(), p.x, p.y]
    a, b = sorted([(t.GetStart().x, t.GetStart().y), (t.GetEnd().x, t.GetEnd().y)])
    return ["T", t.GetNetname(), t.GetLayer(), list(a), list(b)]


def save(board, path):
    pro = os.path.splitext(path)[0] + ".kicad_pro"
    keep = open(pro).read()
    board.Save(path)
    open(pro, "w").write(keep)


def prep(box):
    """Sub-board: chosen nets without their router copper, all other copper locked; remember what was unlocked."""
    open_nets = set(finish.jobs(finish.drc())[0::3])
    board = pcbnew.LoadBoard(SUB)
    lo = pcbnew.VECTOR2I(pcbnew.FromMM(box[0] + region.layout.OX), pcbnew.FromMM(box[1] + region.layout.OY))
    hi = pcbnew.VECTOR2I(pcbnew.FromMM(box[2] + region.layout.OX), pcbnew.FromMM(box[3] + region.layout.OY))
    inside = lambda p: lo.x <= p.x <= hi.x and lo.y <= p.y <= hi.y
    tracks = list(board.GetTracks())
    nets = set(n for n in open_nets if n not in region.KEEP)
    for t in tracks:
        if t.IsLocked() or t.GetNetname() in region.KEEP:
            continue
        pts = [t.GetPosition()] if t.GetClass() == "PCB_VIA" else [t.GetStart(), t.GetEnd()]
        if any(inside(p) for p in pts):
            nets.add(t.GetNetname())
    unlocked = [key(t) for t in tracks if not t.IsLocked() and t.GetNetname() not in nets]
    json.dump(unlocked, open(os.path.join(WORK, "unlocked.json"), "w"))
    gone = [t for t in tracks if not t.IsLocked() and t.GetNetname() in nets]
    for t in tracks:
        if not t.IsLocked() and t.GetNetname() not in nets:
            t.SetLocked(True)
    for t in gone:
        board.Remove(t)
    save(board, SUB)
    print(f"handed {len(nets)} nets to Freerouting ({len(gone)} tracks / vias taken up):", " ".join(sorted(nets)))


def export():
    import route
    board = pcbnew.LoadBoard(SUB)
    route.export_dsn(board, os.path.join(WORK, "logger.dsn"))


def back():
    """Freerouting's SES onto the sub-board: drop what duplicates the fixed copper, unlock the new copper and what was
    unlocked before."""
    import route
    board = pcbnew.LoadBoard(SUB)
    old = {json.dumps(key(t)) for t in board.GetTracks()}
    tracks, vias = route.read_ses(board, os.path.join(WORK, "logger.ses"))
    dup = [t for t in tracks + vias if json.dumps(key(t)) in old]
    for t in dup:
        board.Remove(t)
    was = {json.dumps(k) for k in json.load(open(os.path.join(WORK, "unlocked.json")))}
    n = 0
    for t in tracks + vias:
        if t not in dup:
            t.SetLocked(False); n += 1
    for t in list(board.GetTracks()):
        if t.IsLocked() and json.dumps(key(t)) in was:
            t.SetLocked(False)
    pcbnew.ZONE_FILLER(board).Fill(board.Zones())
    save(board, SUB)
    print(f"took back {n} new tracks / vias ({len(dup)} duplicates of fixed copper dropped)")


def main():
    box = list(map(float, sys.argv[1:5]))
    minutes = int(sys.argv[5]) if len(sys.argv) > 5 else 15
    os.makedirs(WORK, exist_ok=True)
    base = os.path.splitext(PCB)[0]
    for ext in (".kicad_pro", ".kicad_dru"):
        shutil.copy(base + ext, os.path.join(WORK, "logger" + ext))
    shutil.copy(PCB, SUB)
    before = finish.summary(finish.drc())
    print("refree start:", before.get("unconnected_items", 0), "open", flush=True)
    me = [sys.executable, os.path.abspath(__file__), "--board", SUB]
    subprocess.run(me + ["--prep", *map(str, box)], check=True)
    subprocess.run(me + ["--export"], check=True)
    ses = os.path.join(WORK, "logger.ses")
    if os.path.exists(ses):
        os.remove(ses)
    jar = os.environ["FREEROUTING"]
    with open(os.path.join(WORK, "fr.log"), "w") as log:
        subprocess.run(["java", "-Xmx6g", "-jar", jar, "-de", os.path.join(WORK, "logger.dsn"), "-do", ses,
                        "--gui.enabled=false", "--router.max_passes=100", "--router.fanout.enabled=false",
                        "--router.optimizer.max_passes=10", f"--router.job_timeout=00:{minutes:02d}:00",
                        "--profile.allow_telemetry=false", "--usage_and_diagnostic_data.disable_analytics=true"],
                       stdout=log, stderr=subprocess.STDOUT)
    if not os.path.exists(ses):
        raise SystemExit("Freerouting wrote no SES (see fr.log)")
    subprocess.run(me + ["--back"], check=True)
    finish.PCB = SUB
    after = finish.summary(finish.drc())
    n = after.get("unconnected_items", 0)
    ok = all(v <= before.get(k, 0) for k, v in after.items() if k in finish.BAD)
    print(f"refree end: {n} open{'' if ok else ' (new clearance errors: ' + str({k: v for k, v in after.items() if k in finish.BAD}) + ')'}", flush=True)
    if ok and n < before.get("unconnected_items", 0):
        shutil.copy(SUB, PCB)
        print("kept", flush=True)
    else:
        print("board unchanged; the attempt is in", SUB, flush=True)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--prep"]:
        prep(list(map(float, sys.argv[2:6])))
    elif sys.argv[1:2] == ["--export"]:
        export()
    elif sys.argv[1:2] == ["--back"]:
        back()
    else:
        main()
