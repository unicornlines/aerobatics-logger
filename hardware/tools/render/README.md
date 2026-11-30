# Board renders

Studio renders of the board for review. Run from this folder, with KiCad 7, `cadquery-ocp`,
`cairosvg`, Pillow, Node and Playwright's Chromium installed:

```sh
mkdir -p out
python3 prep.py ../../kicad/logger.kicad_pcb out/board.kicad_pcb /path/to/extra/models   # absolute STEP paths
kicad-cli pcb export step -f -o out/board.step out/board.kicad_pcb
python3 step2glb.py out/board.step out/board.glb          # parts with their KiCad colours
python3 textures.py ../../kicad/logger.kicad_pcb out      # top/bottom textures from the plotted layers
python3 scene.py ../../kicad/logger.kicad_pcb out/scene.json
npm install && cp render.html out/ && ln -sfn ../node_modules out/node_modules
VIEWS=hero node shoot.js out ../../renders                          # board-hero.png
VIEWS=top,bottom RW=1600 RH=2400 node shoot.js out ../../renders    # board-top.png, board-bottom.png (portrait)
```

The board body is drawn by `render.html` itself (matte black mask, ENIG pads, white silk), so the
copper and silkscreen in the renders are the real ones. Parts without a KiCad 3D model get a plain
box from `scene.py`; the DNP front-light option is left out.

KiCad 7's `--subst-models` only swaps in a STEP file when the `.wrl` named in the footprint exists too, and the
board's model paths mix `KICAD6_3DMODEL_DIR`, `KICAD7_3DMODEL_DIR` and Espressif's third-party variable. `prep.py`
makes a scratch copy with every model path absolute and pointed at a `.step` file, found by name in KiCad's 3D library,
`kicad/3d/` and the extra directories given, and drops the models of parts that `scene.py` draws as boxes. KiCad 7
has no model for the microSD socket (Hirose DM3AT), the JST SH socket, the ESP32-C6-MINI-1U or the edge SMA (J50):
the SMA's is kept in `kicad/3d/` (set by `pcb.py`, `MODELS`); for the other three, download
`Connector_Card.3dshapes/microSD_HC_Hirose_DM3AT-SF-PEJM5.step` and
`Connector_JST.3dshapes/JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal.step` from
[kicad-packages3D](https://gitlab.com/kicad/libraries/kicad-packages3D) and `ESP32-C6-MINI-1U.STEP` from
[espressif/kicad-libraries](https://github.com/espressif/kicad-libraries/tree/main/3dmodels/espressif.3dshapes) into
one folder and pass it to `prep.py`.

Software rendering (SwiftShader) takes several minutes per view; give it the CPU (no router running alongside).
