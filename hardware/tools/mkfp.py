"""Write the project footprints that KiCad 7 doesn't ship into ../kicad/logger.pretty.

Every dimension comes from the manufacturer's drawing named in the SOURCE line. Run after editing:

    python3 mkfp.py

Older project footprints in logger.pretty (BMP390, BMM350, MP34DT06J, AYF531035, ESP32-C6, logo) are kept as they are.
"""
import os

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "kicad", "logger.pretty")


def f(v):
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


class FP:
    def __init__(self, name, descr, tags, attr="smd"):
        self.name, self.items = name, []
        self.head = (f'(footprint "{name}" (version 20221018) (generator logger-mkfp)\n'
                     f'  (layer "F.Cu")\n  (descr "{descr}")\n  (tags "{tags}")\n  (attr {attr})\n')

    def text(self, kind, s, x, y, layer, size=1.0, hide=False):
        h = " hide" if hide else ""
        self.items.append(f'  (fp_text {kind} "{s}" (at {f(x)} {f(y)}) (layer "{layer}"){h}\n'
                          f'    (effects (font (size {f(size)} {f(size)}) (thickness {f(size * 0.15)}))))')

    def line(self, x1, y1, x2, y2, layer, w):
        self.items.append(f'  (fp_line (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)}) (stroke (width {f(w)}) (type solid)) (layer "{layer}"))')

    def rect(self, x1, y1, x2, y2, layer, w):
        for a, b in (((x1, y1), (x2, y1)), ((x2, y1), (x2, y2)), ((x2, y2), (x1, y2)), ((x1, y2), (x1, y1))):
            self.line(*a, *b, layer, w)

    def circle(self, x, y, r, layer, w):
        self.items.append(f'  (fp_circle (center {f(x)} {f(y)}) (end {f(x + r)} {f(y)}) (stroke (width {f(w)}) (type solid)) (fill none) (layer "{layer}"))')

    def smd(self, num, x, y, w, h, shape="rect", paste=True, rr=None):
        layers = '"F.Cu" "F.Paste" "F.Mask"' if paste else '"F.Cu" "F.Mask"'
        extra = f" (roundrect_rratio {f(rr)})" if rr else ""
        self.items.append(f'  (pad "{num}" smd {shape} (at {f(x)} {f(y)}) (size {f(w)} {f(h)}) (layers {layers}){extra})')

    def slot(self, num, x, y, w, h, dw, dh, paste=True):
        p = ' "F.Paste"' if paste else ""
        self.items.append(f'  (pad "{num}" thru_hole oval (at {f(x)} {f(y)}) (size {f(w)} {f(h)}) (drill oval {f(dw)} {f(dh)}) (layers "*.Cu" "*.Mask"{p}))')

    def npth(self, x, y, d):
        self.items.append(f'  (pad "" np_thru_hole circle (at {f(x)} {f(y)}) (size {f(d)} {f(d)}) (drill {f(d)}) (layers "F&B.Cu" "*.Mask"))')

    def write(self):
        with open(os.path.join(OUT, self.name + ".kicad_mod"), "w") as fh:
            fh.write(self.head + "\n".join(self.items) + "\n)\n")
        print("wrote", self.name)


def usb4730():
    """SOURCE: GCT USB4730 drawing, rev A3 (31/03/26), sheet 1, 'Recommended PCB Layout'.
    Origin: centre between the two rear shell slots; +y toward the board edge (the plug side), as KiCad's GCT USB4105.
      12 signal lands 1.55 long; 8 x 0.30 wide at 0.50 pitch (+-0.25 ... +-1.75), 4 x 0.60 wide at +-2.45 / +-3.25
      (the drawing's 2x 0.80); land row from 2.75 to 1.20 in front of the rear slot centres.
      4 shell slots: drill 0.50 x 1.20, land 1.10 x 1.80, at x +-4.895 (9.79 apart), y 0 and 3.00.
      2 locating holes 1.02 mm (not plated), 6.50 apart, 2.90 behind the front slots (y 0.10).
    The board edge is not dimensioned on the drawing; scaled from it, the edge lies 1.50 in front of the front slots
    (y 4.50), and the receptacle front stands 1.50 past the edge. Open item: confirm with GCT before ordering."""
    fp = FP("GCT_USB4730-GF-A_USB-C_16P_TopMnt_Horizontal",
            "GCT USB4730 USB 2.0 Type-C receptacle, 16 pins, top mount, horizontal, IP67 with USBTJ-04 gasket; drawing rev A3 (2026-03-31)",
            "USB C Type-C receptacle USB2.0 IP67 GCT USB4730", attr="smd")
    yc, h = -2.75 + 1.55 / 2, 1.55
    narrow = [("B8", -1.75), ("A5", -1.25), ("B7", -0.75), ("A6", -0.25), ("A7", 0.25), ("B6", 0.75), ("A8", 1.25), ("B5", 1.75)]
    wide = [(("A1", "B12"), -3.25), (("A4", "B9"), -2.45), (("B4", "A9"), 2.45), (("B1", "A12"), 3.25)]
    for n, x in narrow:
        fp.smd(n, x, yc, 0.30, h, "roundrect", rr=0.25)
    for ns, x in wide:
        for n in ns:                        # two contacts share one land (KiCad's USB4105 does the same)
            fp.smd(n, x, yc, 0.60, h, "roundrect", rr=0.25)
    for x in (-4.895, 4.895):
        for y in (0.0, 3.0):
            fp.slot("S1", x, y, 1.10, 1.80, 0.50, 1.20)
        fp.npth(x / 4.895 * 3.25, 0.10, 1.02)
    edge = 4.50
    body = (-4.17, -1.75, 4.17, edge + 1.50)      # 8.34 wide receptacle (front view), outline as drawn
    fp.rect(*body, "F.Fab", 0.1)
    fp.line(-5.6, edge, 5.6, edge, "Dwgs.User", 0.1)
    fp.text("user", "PCB edge", 0, edge - 0.5, "Dwgs.User", 0.6)
    fp.rect(-5.7, -3.05, 5.7, edge + 1.75, "F.CrtYd", 0.05)
    for x in (-4.3, 4.3):                         # silk on the body sides, clear of the lands
        fp.line(x, -1.0, x, -0.7, "F.SilkS", 0.12)
        fp.line(x, 0.7, x, 2.3, "F.SilkS", 0.12)
    fp.text("reference", "REF**", 0, -3.8, "F.SilkS")
    fp.text("value", "USB4730-GF-A", 0, edge + 2.4, "F.Fab")
    fp.write()


def sky13351():
    """SOURCE: Skyworks SKY13351-378LF data sheet 201132I (Sept 8, 2017), fig. 12 'PCB Layout Footprint' (p. 7) and
    fig. 14 'Package Dimensions' (p. 8). 1 x 1 mm, 6 pins at 0.35 mm pitch, counter-clockwise from pin 1 top-left.
      Lands 0.33 x 0.15, outer edges 0.65 from the centre (land centres +-0.485). Exposed soldering area: a strip
      0.15 wide and 1.29 long on the centre line, widened to -0.10 / +0.13 over the middle 0.5 mm, and joined to the
      pin-2 land by a neck from 0.21 left of centre. Fillets (R0.075) are left out; the copper is all GND (pin 2)."""
    fp = FP("Skyworks_DFN-6_1x1mm_SKY13351-378LF",
            "Skyworks 378LF DFN-6 1x1 mm, SKY13351-378LF / SKY13323-378LF; data sheet 201132I fig. 12",
            "Skyworks DFN-6 SPDT RF switch")
    p = 0.35
    for n, x, y in (("1", -0.485, -p), ("3", -0.485, p), ("4", 0.485, p), ("5", 0.485, 0), ("6", 0.485, -p)):
        fp.smd(n, x, y, 0.33, 0.15)
    fp.smd("2", -0.485, 0, 0.33, 0.15)
    fp.smd("2", -0.1975, 0, 0.245, 0.15, paste=False)          # neck from the pin-2 land into the strip
    fp.smd("2", 0, 0, 0.15, 1.29, paste=True)                  # exposed pad strip
    fp.smd("2", 0.015, 0, 0.23, 0.50, paste=False)             # widened middle (-0.10 ... +0.13)
    fp.rect(-0.5, -0.5, 0.5, 0.5, "F.Fab", 0.05)
    fp.line(-0.5, -0.3, -0.3, -0.5, "F.Fab", 0.05)
    fp.rect(-0.95, -0.9, 0.95, 0.9, "F.CrtYd", 0.05)
    fp.circle(-0.85, -0.62, 0.05, "F.SilkS", 0.1)
    fp.text("reference", "REF**", 0, -1.3, "F.SilkS", 0.6)
    fp.text("value", "SKY13351-378LF", 0, 1.3, "F.Fab", 0.4)
    fp.write()


def ksc4g():
    """SOURCE: C&K KSC series catalogue (LCSC copy of C&K's KSC datasheet, 2018 edition), termination page
    'G GULLWING / PAD LAYOUT' and KSC4 page B-54. Body 6.2 x 6.2 (+0.3), terminals 10 across, 0.7 wide, 4.0 apart.
    Pad layout: lands 1.0 high, rows 4.0 apart, 5.8 max between the lands of a row, 12 min across: lands 3.1 x 1.0
    with centres at +-4.45. The two lands of a row are one contact (1 = top row, 2 = bottom row), as KiCad's KSC7xxJ.
    Actuator 2.7 mm diameter, 5.2 mm high above the board."""
    fp = FP("SW_CK_KSC4xxG_6.2x6.2mm_Gullwing",
            "C&K KSC4 sealed tactile switch (IP67), 6.2 x 6.2 mm, gull-wing terminals; KSC catalogue pad layout",
            "C&K KSC4 KSC441G tact switch sealed IP67")
    for n, y in (("1", -2.0), ("2", 2.0)):
        for x in (-4.45, 4.45):
            fp.smd(n, x, y, 3.1, 1.0)
    fp.rect(-3.1, -3.1, 3.1, 3.1, "F.Fab", 0.1)
    fp.circle(0, 0, 1.35, "F.Fab", 0.1)
    for y in (-3.2, 3.2):
        fp.line(-2.75, y, 2.75, y, "F.SilkS", 0.12)
    for x in (-3.2, 3.2):
        fp.line(x, -1.35, x, 1.35, "F.SilkS", 0.12)
    fp.rect(-6.25, -3.45, 6.25, 3.45, "F.CrtYd", 0.05)
    fp.text("reference", "REF**", 0, -4.2, "F.SilkS")
    fp.text("value", "KSC441G70SHLFS", 0, 4.2, "F.Fab")
    fp.write()


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    usb4730()
    sky13351()
    ksc4g()
