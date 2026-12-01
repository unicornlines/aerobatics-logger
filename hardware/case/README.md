# Board envelope for the case design

`logger-board-envelope.step.zip` holds `logger-board-envelope.step`: the Rev B board (48 x 84 x 1.6 mm) with every
part, the display glass in its place and boxes for the parts KiCad has no 3D model of. It is the envelope to design
the case round, not a part library.

![Envelope with the display glass](../renders/case-envelope.png)

- **Coordinates:** mm, origin at the board's top-left corner seen from the front; x to the right, y up (so the board
  runs from y 0 to y −84), z up from the board's back (B.Cu at z 0, F.Cu at z 1.6). The mechanical table in
  [`hardware/README.md`](../README.md#mechanical-data-for-the-case) uses the same corner with y down: a table y of 54
  is y −54 here.
- **Display:** Sharp LS032B7DD02 glass, 47.02 x 76.00 x 0.705 mm (spec LD-29205C p. 13), back face 3.5 mm above F.Cu
  (z 5.1 to 5.805), from y +40 to y −36. Its FPC (9.47 mm wide, folded 180° under the glass into J61) is not modelled.
- **Parts with KiCad 3D models** as KiCad ships them (the microSD, JST SH and ESP32-C6-MINI-1U models from
  kicad-packages3D and Espressif's library, the SMA from `kicad/3d/`).
- **Boxes** for the rest, sized from their data sheets where those give the size: the nine C&K KSC441G keys (6.2 x
  6.2 x 3.4 mm body, 3.6 mm square actuator to 5.2 mm overall), the NEO-F10N (12.2 x 16.0 x 2.4), the GCT USB4730
  (8.34 wide, front 1.5 mm past the board edge; its height of 3.3 mm is an estimate: check GCT's drawing), the JST PH
  battery and front-light sockets (4.8 mm high), the FPC socket, Bosch / ST / Sensirion / Skyworks packages, the
  flash, inductor and crystal.
- **Not included:** key caps and the cross's rocker (their outlines are on the board's Dwgs.User layer), the cell,
  the GNSS and 2.4 GHz antennas and their cables, the front light.

The board is routed (DRC clean, 2026-12-01). Changes since the first envelope, all small: on the front the MCU's
caps C22 / C26 / C27 / C23 moved into the corners of the MCU; on the back D23, D24, R10-R12 and U4 moved up to 0.8 mm
right and the SWD Tag-Connect J20 moved from the middle (under the display socket) to the top edge above the MCU,
next to the battery socket (flat pads and three guide holes, nothing standing).
Rebuild (from `hardware/tools/render`, with the downloaded models in a folder):

```sh
python3 standins.py out/standins
python3 prep.py --case ../../kicad/logger.kicad_pcb out/case.kicad_pcb /path/to/models
kicad-cli pcb export step -f --user-origin 100x100mm -o out/case.step out/case.kicad_pcb
```

The render (`renders/case-envelope.png`) uses an export without `--user-origin` (render.html expects KiCad's page
origin): `kicad-cli pcb export step -f -o out_case/case_render.step out_case/case.kicad_pcb`, then `step2glb.py`,
`textures.py` and `VIEWS=hero node shoot.js` as for the board renders.
