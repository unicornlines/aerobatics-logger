#!/usr/bin/env python3
"""Build everything for the case from the board:

    python3 case/tools/build.py            # print STLs + renders
    python3 case/tools/build.py --extract  # first re-read the board from KiCad
    python3 case/tools/build.py --no-render

Writes case/stl/*.stl (print orientation), case/renders/*.png and prints a mass estimate.
Needs openscad (2021.01 or newer), xvfb not needed; node + playwright for the renders.
"""
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

CASE = Path(__file__).resolve().parents[1]
SCAD = CASE / "case.scad"
STL = CASE / "stl"
RENDER = CASE / "tools" / "render"
SCENE = RENDER / "scene"

PRINT_PARTS = ["front", "lid", "carrier", "keyplate", "lever", "membrane", "cap_soft", "cap_cross", "cap_ok",
               "plunger", "sma_cap", "sd_plug", "mount"]
TPU_PARTS = ["membrane", "sma_cap", "sd_plug"]

# Assembly pieces and how they look. Names must match piece() in case.scad.
PIECES = [
    {"name": "mount", "colour": "#3b3f46", "roughness": 0.7},
    {"name": "lid", "colour": "#26282d", "roughness": 0.6},
    {"name": "foil", "colour": "#c87533", "roughness": 0.3, "metal": 0.8, "edges": False},
    {"name": "antenna", "colour": "#d9d4c4", "roughness": 0.5},
    {"name": "antenna_top", "colour": "#c9cdd2", "roughness": 0.25, "metal": 0.9, "edges": False},
    {"name": "cell", "colour": "#4f7fb5", "roughness": 0.35, "edges": False},
    {"name": "pcb", "colour": "#1f4a32", "roughness": 0.45},
    {"name": "parts", "colour": "#1e1f22", "roughness": 0.5, "edges": False},
    {"name": "metal", "colour": "#c9cdd2", "roughness": 0.25, "metal": 0.9, "edges": False},
    {"name": "led", "colour": "#ffb300", "roughness": 0.3, "edges": False},
    {"name": "switch", "colour": "#2b2d31", "roughness": 0.5},
    {"name": "stem", "colour": "#8b5a2b", "roughness": 0.5},
    {"name": "carrier", "colour": "#4a4d55", "roughness": 0.6},
    {"name": "lcd", "colour": "#cdd0d4", "roughness": 0.3, "edges": False},
    {"name": "lcd_active", "colour": "#aab6a2", "roughness": 0.2, "clearcoat": 1, "edges": False},
    {"name": "keyplate", "colour": "#4a4d55", "roughness": 0.6},
    {"name": "lever", "colour": "#c2185b", "roughness": 0.45},
    {"name": "membrane", "colour": "#dfe6e8", "roughness": 0.4, "alpha": 0.75},
    {"name": "caps_body", "colour": "#c2185b", "roughness": 0.45},
    {"name": "caps_first", "colour": "#ece9e2", "roughness": 0.55},
    {"name": "plunger", "colour": "#c2185b", "roughness": 0.45},
    {"name": "tpu", "colour": "#2b2b2b", "roughness": 0.8},
    {"name": "front_body", "colour": "#26282d", "roughness": 0.6},
    {"name": "front_first", "colour": "#ece9e2", "roughness": 0.6},
    {"name": "cover", "colour": "#e8f4ff", "roughness": 0.05, "alpha": 0.28, "clearcoat": 1, "edges": False},
]
VIEWS = {
    "hero":      {"set": "assembled", "dir": [-0.6, -0.95, 1.0], "dist": 2.3, "fov": 20},
    "hero-boot": {"set": "assembled", "dir": [-0.25, -0.35, 1.0], "dist": 2.0, "fov": 20, "screen": "screen-boot.png"},
    "front":     {"set": "assembled", "dir": [0.0, -0.06, 1.0], "dist": 2.1, "fov": 20},
    "exploded":  {"set": "exploded", "dir": [-1.0, -0.75, 0.6], "dist": 2.3, "fov": 22, "gap": 4},
    "back":      {"set": "assembled", "dir": [0.45, 0.35, -1.0], "dist": 2.3, "fov": 20, "gap": 60, "under": True},
    "right":     {"set": "assembled", "dir": [1.0, -0.45, 0.35], "dist": 2.3, "fov": 20},
    "left":      {"set": "assembled", "dir": [-1.0, -0.45, 0.35], "dist": 2.3, "fov": 20},
    # the bottom end: SMA with its cap, microSD door, USB-C
    "ports":     {"set": "assembled", "dir": [0.35, -1.0, 0.45], "dist": 1.0, "fov": 20, "shift": [0, -68, 0]},
    # sections (clip keeps normal . p + d >= 0)
    "section-long":  {"set": "assembled", "dir": [1.0, -0.25, 0.2], "dist": 2.1, "fov": 20, "clip": [-1, 0, 0, 24.0]},
    "section-keys":  {"set": "assembled", "dir": [1.0, -0.15, 0.2], "dist": 0.9, "fov": 20, "clip": [-1, 0, 0, 24.0], "shift": [0, -52, 0]},
    "section-power": {"set": "assembled", "dir": [0.12, -1.0, 0.15], "dist": 0.75, "fov": 20, "clip": [0, 1, 0, -25.2], "shift": [22, 0, 0]},
    "section-baro":  {"set": "assembled", "dir": [0.12, -1.0, 0.15], "dist": 0.75, "fov": 20, "clip": [0, 1, 0, -17.4], "shift": [22, 0, 0]},
    "section-sd":    {"set": "assembled", "dir": [1.0, -0.2, 0.15], "dist": 0.8, "fov": 20, "clip": [-1, 0, 0, 25.2], "shift": [0, -72, 0]},
    "section-chamber": {"set": "assembled", "dir": [0.25, -0.35, 1.0], "dist": 0.7, "fov": 20, "clip": [0, 0, -1, 3.0], "shift": [-14, -45, 0]},
    "released":  {"set": "released", "dir": [-0.7, -1.0, 0.5], "dist": 2.4, "fov": 20},
}


def scad(out, **defs):
    args = ["openscad", "-o", str(out)]
    for k, v in defs.items():
        args += ["-D", f'{k}={json.dumps(v) if isinstance(v, str) else v}']
    r = subprocess.run(args + [str(SCAD)], capture_output=True, text=True)
    log = r.stdout + r.stderr
    if r.returncode or "ERROR" in log:
        raise SystemExit(f"openscad failed for {out.name}:\n{log[-2000:]}")
    return log


def main():
    if "--extract" in sys.argv:
        subprocess.run([sys.executable, str(CASE / "tools" / "extract_board.py")], check=True)
    STL.mkdir(exist_ok=True)
    jobs = [(STL / f"{p}.stl", {"part": p}) for p in PRINT_PARTS]
    render = "--no-render" not in sys.argv
    if render:
        # assembled, exploded, and "released": the unit slid half off its plate
        for set_, e in (("assembled", 0), ("exploded", 1)):
            (SCENE / set_).mkdir(parents=True, exist_ok=True)
            jobs += [(SCENE / set_ / f"{p['name']}.stl", {"part": "piece", "piece_name": p["name"], "explode": e}) for p in PIECES]
        (SCENE / "released").mkdir(parents=True, exist_ok=True)
        jobs += [(SCENE / "released" / f"{p['name']}.stl", {"part": "piece", "piece_name": p["name"], "explode": 0, "release": 1}) for p in PIECES]
    with ThreadPoolExecutor(os.cpu_count() or 4) as ex:
        logs = list(ex.map(lambda j: scad(j[0], **j[1]), jobs))
    for line in logs[0].splitlines():
        if "ECHO" in line:
            print(line.replace('ECHO: "', "").rstrip('"'))
    subprocess.run([sys.executable, str(CASE / "tools" / "mass.py"), str(STL)], check=True)
    if render:
        (RENDER / "scene.json").write_text(json.dumps({"pieces": [{"alpha": 1, **p} for p in PIECES], "views": VIEWS}, indent=1))
        env = dict(os.environ, NODE_PATH=subprocess.run(["npm", "root", "-g"], capture_output=True, text=True).stdout.strip())
        subprocess.run(["node", str(RENDER / "shoot.js"), str(CASE / "renders")], check=True, env=env)


if __name__ == "__main__":
    main()
