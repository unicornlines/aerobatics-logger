// Case parameters for Rev B (portrait handheld, IPX7). Board geometry is NOT here: it comes from board.scad.
// mm. Frame: board lower-left corner at the origin, x right, y up (towards the display), z = 0 on F.Cu.

/* [Print] */
fit        = 0.25;   // clearance between printed parts that slide or nest
board_gap  = 0.35;   // board edge to inner side wall
wall       = 3.0;    // walls: room for the O-ring groove in their end face
corner_r   = 6.0;    // outer corner radius in plan
face_t     = 1.6;    // face thickness
floor_t    = 2.0;    // lid floor
first_colour_t = 0.6; // the face is printed face down; the first 0.6 mm is colour 1, inlays show it

/* [Seal] */
oring_cord = 1.0;            // silicone O-ring cord between front shell and lid
groove     = [1.4, 0.75];    // groove in the front shell's wall end face: width, depth (25 % squeeze)
z_split    = -4.6;           // front shell meets lid here, below every port in the bottom wall

/* [Display: Sharp LS032B7DD02] */
lcd_glass     = [47.02, 76.0, 0.705];
lcd_back_z    = 3.5;         // glass back above F.Cu (board README)
lcd_gasket    = 0.3;         // foam between the glass and the face
window_margin = 0.6;         // visible border round the active area
cover_t       = 1.5;         // clear PC cover, laser cut, bonded into a pocket in the face
cover_tape    = 0.5;         // 3M VHB 4905 frame under it
cover_border  = 2.0;
carrier_t     = 1.0;         // ledge under the glass border

/* [Keys: C&K KSC441G, TPU membrane] */
key_h         = 5.2;         // actuator top above F.Cu
key_travel    = 0.75;
membrane_t    = 0.8;         // TPU 95A sheet, clamped at its edge
plate_t       = 1.2;         // key plate under the membrane
cap_flange    = [1.0, 0.6];  // flange round each cap under the face: width, thickness
cap_above     = 2.2;         // cap top above the key deck
cap_clear     = 0.3;         // cap to its opening
ok_d          = 10.0;        // centre OK cap
seal_rib      = [0.8, 0.25]; // rib under the face that presses the membrane edge onto the plate

/* [Power key: side plunger] */
plunger_z     = 2.5;
plunger_d     = 3.5;         // shaft, 2 x 1 O-ring in a groove
plunger_head  = [7.5, 4.2];  // pill in a recessed pocket (y, z)
plunger_recess = 0.6;        // head below the wall surface: no accidental presses

/* [Cell] */
cell          = [8, 45, 60]; // 1S pouch 804560, about 2500 mAh, with 10k NTC
cell_foam     = 0.6;
cell_at       = [24, 45.5];  // centre, board frame: clear of the battery and front-light sockets in y
cell_clear    = 0.4;         // under the tallest back part (JST PH 4.85)

/* [GNSS antenna: Abracon APARC2511X-SG3L5] */
ant           = [25, 25, 11.6];
ant_gnd       = [46, 62];    // copper foil ground plane on the lid floor under it (tuned on 70 x 70; verify)

/* [Fasteners] */
insert_d      = 4.0;         // M3 x 5.7 heat-set insert
insert_l      = 5.0;
screw_d       = 3.4;
head_cb       = [6.2, 3.2];  // M3 socket head counterbore in the lid; a 3 x 1 O-ring seals each screw
boss_d        = 6.6;

/* [Mount] */
rail_w        = 10.0;        // one central rail, narrow at the lid
rail_h        = 2.8;
rail_angle    = 30;
rail_x        = 24;          // between the H3 and H4 screw heads
rail_y        = [16, 140];
mount_t       = 4.6;         // the mount plate carries the female channels
strap_w       = 26;
strap_slot    = 3.6;
wing          = 14;
amps          = [30, 38];
quarter_inch_nut = 11.2;

/* [Text] */
font_bold     = "Inter:style=Bold";
font_reg      = "Inter:style=Medium";
