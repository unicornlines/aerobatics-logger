// Unicornlines aerobatics logger, Rev B: portrait handheld case (IPX7), keys, display carrier and mount.
// Board geometry comes from board.scad (generated from KiCad by tools/extract_board.py), the rest from params.scad.
//
//   openscad -D 'part="front"' -o stl/front.stl case.scad
//
// Print parts: front, lid, carrier, keyplate, lever, membrane (TPU), cap_soft, cap_cross, cap_ok, plunger,
//              sma_cap (TPU), sd_plug (TPU), mount.   part = "all": assembly.

include <params.scad>
include <board.scad>

part = "all";
explode = 0;      // 0 = assembled; 1 = exploded view
show_board = true;
release = 0;      // 1 = the unit slid most of the way off its mount (render)
piece_name = "";  // with part = "piece": one assembly piece in place (used by tools/render)
$fn = 40;

// ---------------------------------------------------------------- board queries
function feats(role) = [for (f = board_features) if (f[1] == role) f];
function feat(role) = feats(role)[0];
function has(role) = len(feats(role)) > 0;
function fref(r) = [for (f = board_features) if (f[0] == r) f][0];
function fxy(f) = f[2];
function fbb(f) = f[5];
function fh(f) = f[6];
function in_list(x, l) = len([for (e = l) if (e == x) 1]) > 0;
function bbc(bb) = [(bb[0] + bb[2]) / 2, (bb[1] + bb[3]) / 2];
function bbs(bb) = [bb[2] - bb[0], bb[3] - bb[1]];

W = board_w; H = board_h;
keys = feats("key");
key_refs = [for (k = keys) k[0]];
function kxy(r) = fxy(fref(r));
// what each key does (board README): SW1-4 cross, SW5 OK, SW6-8 softkeys, SW9 power
cross_refs = ["SW1", "SW2", "SW3", "SW4"];
soft_refs  = ["SW6", "SW7", "SW8"];
ok_xy      = kxy("SW5");
cross_xy   = fxy(feat("crosscap"));
power_xy   = kxy("SW9");
softcaps   = feats("softcap");

// every front / back part as a box; keys as their body plus actuator, not the courtyard with the pads
key_body = [6.2, 3.4]; key_act = 3.6;
function sq(c, s) = [c.x - s / 2, c.y - s / 2, c.x + s / 2, c.y + s / 2];
pboxes = concat(
    [for (p = board_parts) if (!in_list(p[0], key_refs)) p],
    [for (k = keys) [str(k[0], ".body"), "F", sq(fxy(k), key_body.x), key_body.y]],
    [for (k = keys) [str(k[0], ".act"), "F", sq(fxy(k), key_act), key_h]]);
function overlap(a, b, m = 0) = a[0] < b[2] + m && a[2] > b[0] - m && a[1] < b[3] + m && a[3] > b[1] - m;
// parts on a side that reach above z0 (F: above F.Cu; B: below B.Cu) inside rectangle bb
function clash(bb, z0, side = "F", skip = []) = [for (p = pboxes) if (p[1] == side && p[3] > z0 && overlap(p[2], bb) && !in_list(p[0], skip)) p[0]];
// round things: distance from a circle to each box
function clash_c(c, r, z0, side = "F") = [for (p = pboxes) if (p[1] == side && p[3] > z0 &&
    norm([max(p[2][0] - c.x, 0, c.x - p[2][2]), max(p[2][1] - c.y, 0, c.y - p[2][3])]) < r) p[0]];
function check(name, l) = len(l) == 0 ? str("CHECK ok   ", name) : str("CHECK FAIL ", name, ": ", l);

// ---------------------------------------------------------------- levels (z, F.Cu = 0)
lcd_bb    = fbb(feat("lcd"));                          // glass outline
act_bb    = fbb(feat("lcd_active"));
z_glass0  = lcd_back_z;
z_glass1  = lcd_back_z + lcd_glass.z;
z_land    = z_glass1 + lcd_gasket;                     // face underside over the glass border
z_face    = 7.6;                                       // front surface
z_face_in = 6.0;                                       // face underside over the keys = membrane top
z_mem0    = key_h;                                     // membrane rests on the key actuators
z_plate1  = z_mem0;                                    // key plate under the membrane
z_plate0  = z_plate1 - plate_t;
z_pocket  = z_face - cover_t - cover_tape;             // cover pocket floor
z_carrier = z_glass0 - carrier_t;                      // carrier ledge under the glass
z_cell_top = -board_t - max([for (p = board_parts) if (p[1] == "B") p[3]]) - cell_clear;
z_floor_in = z_cell_top - cell[0] - cell_foam;
z_bot     = z_floor_in - floor_t;
z_cap_top = z_face + cap_above;
z_cap0    = z_face_in + 0.3;                           // cap underside; a 0.3 nub reaches the membrane
z_flange1 = z_cap0 + cap_flange.y;                     // flange top = recess ceiling in the face

// ---------------------------------------------------------------- plan
ant_y0 = lcd_bb[3] + 1.5;                              // antenna bay above the display
y_bot_in = -1.1;                                       // bottom wall inner face: USB-C front 1.5 past the edge sits in its counterbore
y_top_in = ant_y0 + ant.y + 1.0;
in0 = [-board_gap, y_bot_in];
in1 = [W + board_gap, y_top_in];
r_in = corner_r - wall;
module rrect(p0, p1, r) translate([p0.x + r, p0.y + r]) offset(r = r) square([p1.x - p0.x - 2 * r, p1.y - p0.y - 2 * r]);
module plan_inner() rrect(in0, in1, r_in);
module plan_outer() offset(r = wall) plan_inner();
module bb2d(bb, grow = 0) translate([bb[0] - grow, bb[1] - grow]) square([bb[2] - bb[0] + 2 * grow, bb[3] - bb[1] + 2 * grow]);
module ring2d(d0, d1) difference() { circle(d = d1); circle(d = d0); }
x_out0 = in0.x - wall; x_out1 = in1.x + wall; y_out0 = in0.y - wall; y_out1 = in1.y + wall;
wall_mid = [in0.x - wall / 2, in1.x + wall / 2, in0.y - wall / 2, in1.y + wall / 2];

// ---------------------------------------------------------------- keys: caps, membrane, plate
cross_arm = 9.0; cross_len = 26.0; cross_disk = 17.0; cross_flange_r = cross_disk / 2 + cap_flange.x;
nub_r = 10.0;
module cross_plan() { square([cross_len, cross_arm], center = true); square([cross_arm, cross_len], center = true); circle(d = cross_disk); }
module soft_plan(f) translate(bbc(fbb(f))) offset(r = 1.6) square(bbs(fbb(f)) - [3.2, 3.2], center = true);

// membrane: one TPU sheet under all caps, clamped at its edge by a rib under the face
power_notch = [38.6, 32.4];   // membrane and plate stay left of x / below y here: barometer hood, H4 boss, power lever
mem0 = [in0.x + fit, 3.8]; mem1 = [in1.x - fit, 46.4];
h3 = fref("H3"); h4 = fref("H4"); h1 = fref("H1"); h2 = fref("H2");
module notch2d() translate([power_notch.x, -10]) offset(r = 1) offset(delta = -1) square([30, power_notch.y + 10]);
module mem_plan() difference() {
    rrect(mem0, mem1, 1.5);
    notch2d();
    translate(fxy(h3)) circle(d = boss_d + 0.8);
}
module rib_plan() {   // 0.8 wide, 0.4 in from the membrane edge, and round the H3 boss
    difference() { offset(delta = -0.4) mem_plan(); offset(delta = -0.4 - seal_rib.x) mem_plan(); }
}
key_flex = [key_act + 0.8, key_act + 2.8];   // thin ring in the membrane round each actuator
leds = feats("led");
module plate_holes() {
    for (k = keys) if (k[0] != "SW9") translate(fxy(k)) square(key_body.x + 0.4, center = true);
    translate(fxy(h3)) circle(d = boss_d + 0.8);
    bb2d(fbb(feat("tallcap")), 0.3);
    for (l = leds) translate(fxy(l)) square([2.4, 2.0], center = true);
}
// plate: membrane outline, a block in the notch carries the lever's pivot; stays clear of the display FPC fold
pivot = [power_notch.x + 0.7, z_plate1 + 0.7];        // lever pivot: x, z
module plate_plan() difference() {
    union() { mem_plan(); translate([power_notch.x - 1, 26.0]) square([2.4, power_notch.y - 26.0]); }
    translate([18.5, 44.6]) square([11, 10]);          // FPC fold, x 19.25-28.75
    plate_holes();
}
// posts from the plate to the board, on free spots near these targets
post_d = 2.4;
function hits(p, r) = [for (q = pboxes) if (q[1] == "F" && q[3] > 0.05 && overlap([p.x - r, p.y - r, p.x + r, p.y + r], q[2], 0.3)) 1];
function in_holes(p) = len([for (k = keys) if (abs(p.x - fxy(k).x) < 4.6 && abs(p.y - fxy(k).y) < 4.6) 1]) > 0 || norm(p - fxy(h3)) < 6;
function nearest_free(t, r, rad = 5) = let(c = [for (dx = [-rad : 0.5 : rad], dy = [-rad : 0.5 : rad]) let(p = t + [dx, dy])
        if (p.x > mem0.x + 1.6 && p.y > mem0.y + 1.6 && p.y < mem1.y - 1.6 && !in_holes(p) && len(hits(p, r)) == 0) p],
        d = [for (p = c) norm(p - t)]) len(c) == 0 ? undef : c[search(min(d), d)[0]];
post_targets = [[3, 6], [24, 4.8], [34, 5], [6.5, 20], [41.5, 30.5], [31, 30], [17, 30], [16.5, 39.5], [31.5, 39.5], [2, 45], [46, 45], [33, 45.4]];
plate_posts = [for (t = post_targets) let(p = nearest_free(t, post_d / 2 + 0.2)) if (p != undef) p];

// environmental chamber (SHT40 + mic) and the barometer hood: from the board's drawings
ch_bb = fbb(feat("chamber"));
hood_bb = fbb(feat("hood_ring"));
baro_xy = fxy(feat("baro"));
foam = 0.3;   // closed-cell foam under baffles and hood walls
baffle_t = 0.6;
module baffle_plan() difference() {
    bb2d([in0.x + 0.2, ch_bb[1] - baffle_t, ch_bb[2] + baffle_t, ch_bb[3] + baffle_t]);
    bb2d([in0.x - 1, ch_bb[1], ch_bb[2], ch_bb[3]]);
}
duct_y = hood_bb[1] + 1.05;   // barometer duct leaves the hood low, clear of the power key pod
duct_z = 2.2;
duct_floor = 1.25;   // the duct block clears the 1.0 caps beside the hood

// power key: side plunger in a pod on the right wall pushes a lever onto SW9
plunger_y = 25.2; plunger_zc = 1.8;
pod = [in1.x + wall, in1.x + wall + 2.0, 20.45, 29.95];
x_pocket = in1.x + 2.45;                                // head pocket floor
lever_arm = [[power_notch.x, 27.7], [W, 31.3]];         // plan of the arm over SW9
lever_ear = [[W - 1.4, 24.2], [W, 27.7]];
lever_leg = [[W - 0.6, 24.2], [W, 26.2]];
z_lever0 = z_plate1 + 0.05; z_lever1 = z_lever0 + 1.4;

// ---------------------------------------------------------------- display carrier
ledge_w = 1.8;
fold_x = [19.0, 29.0];
glass_bb = lcd_bb;
module carrier_plan() difference() {
    bb2d(glass_bb, 0.3 + 0.6);
    bb2d(glass_bb, -ledge_w);
    translate([fold_x[0], glass_bb[1] - 2]) square([fold_x[1] - fold_x[0], ledge_w + 2.01]);
}
module carrier_lip_plan() difference() { bb2d(glass_bb, 0.9); bb2d(glass_bb, 0.3); translate([fold_x[0], glass_bb[1] - 2]) square([fold_x[1] - fold_x[0], 3]); }
carrier_posts = [fxy(h1), fxy(h2)];
pusher_posts = [[glass_bb[0] + 0.6, 90], [glass_bb[2] - 0.6, 90], [glass_bb[0] + 0.6, 121.5], [glass_bb[2] - 0.6, 121.5], [24, glass_bb[3] - 0.6]];

// ---------------------------------------------------------------- fasteners
// four through the board (H3, H4 into front bosses; H1, H2 into the carrier posts), four in the walls
side_screw_y = 100;
perim_screws = [[in0.x + 1.95, side_screw_y], [in1.x - 1.95, side_screw_y], [7.5, in1.y - 2.8], [40.5, in1.y - 2.8]];
board_screws = [fxy(h1), fxy(h2), fxy(h3), fxy(h4)];
all_screws = concat(board_screws, perim_screws);

// ---------------------------------------------------------------- ports in the bottom wall
usb = feat("usb_c"); usb_x = fxy(usb).x; usb_z = 1.65;      // receptacle centre (height 3.3 is GCT's estimate)
sma = feat("sma");   sma_x = fxy(sma).x; sma_z = 0.45;      // jack axis: body from 1.2 below B.Cu to 3.7 above F.Cu
sma_body = 6.5; sma_thread = 6.35; sma_tip = -9.5; sma_body_end = -2.6;
sd = feat("microsd"); sd_x = bbc(fbb(sd)).x; sd_z = -board_t - 0.85;
sd_slot = [12.2, 1.8];
sd_bay = [sd_x - 9.0, sd_x + 9.0, y_out0 - 2.9];
module rslot(s, r) offset(r = r) square([s.x - 2 * r, s.y - 2 * r], center = true);

// ================================================================ FRONT SHELL
module shell_outer(z0, z1, ch = 1.0) hull() {
    translate([0, 0, z0]) linear_extrude(z1 - z0 - ch) plan_outer();
    translate([0, 0, z0]) linear_extrude(z1 - z0) offset(delta = -ch) plan_outer();
}
win_c = bbc(act_bb); win = bbs(act_bb) + [2, 2] * window_margin;
cover_s = win + [2, 2] * cover_border;
module cover_plan(g = 0) translate(win_c) offset(r = 1) square(cover_s + [2, 2] * g - [2, 2], center = true);

module front() {
    difference() {
        union() {
            shell_outer(z_split, z_face);
            power_pod();
            sd_bay_block();
        }
        // cavity: under the keys up to the membrane, under the display up to the glass land
        translate([0, 0, z_split - 1]) linear_extrude(z_face_in - z_split + 1) plan_inner();
        // display window (chamfered towards the eye) and the cover pocket
        hull() {
            translate([win_c.x, win_c.y, z_land - 0.5]) linear_extrude(0.01) square(win, center = true);
            translate([win_c.x, win_c.y, z_pocket]) linear_extrude(0.01) square(win + [0.8, 0.8], center = true);
        }
        translate([0, 0, z_pocket]) linear_extrude(5) cover_plan();
        // key openings and the flange recesses round them
        for (f = softcaps) {
            translate([0, 0, z_face_in - 1]) linear_extrude(5) offset(delta = cap_clear) soft_plan(f);
            translate([0, 0, z_face_in - 1]) linear_extrude(z_flange1 - z_face_in + 1) offset(delta = cap_clear + cap_flange.x) soft_plan(f);
        }
        translate(cross_xy) {
            translate([0, 0, z_face_in - 1]) linear_extrude(5) offset(delta = cap_clear) cross_plan();
            translate([0, 0, z_face_in - 1]) cylinder(r = cross_flange_r + cap_clear, h = z_flange1 - z_face_in + 1, $fn = 96);
        }
        // LEDs glow through the first-colour skin
        for (l = leds) translate([fxy(l).x, fxy(l).y, z_face_in - 1]) cylinder(d = 1.8, h = z_face - first_colour_t - z_face_in + 1, $fn = 24);
        // power lever pocket
        translate([0, 0, z_face_in - 1]) linear_extrude(z_lever1 + 0.1 - z_face_in + 1)
            translate([power_notch.x, lever_ear[0].y - 0.3]) square([in1.x - power_notch.x + 0.01, lever_arm[1].y - lever_ear[0].y + 0.6]);
        // ports
        usb_cut(); sma_cut(); sd_cut(); plunger_cut();
        chamber_vent(); baro_outlet(); pressure_vent(); lanyard_bores();
        // O-ring groove in the wall end face
        translate([0, 0, z_split - 0.01]) linear_extrude(groove.y + 0.01) difference() {
            offset(delta = groove.x / 2) offset(r = wall / 2) plan_inner();
            offset(delta = -groove.x / 2) offset(r = wall / 2) plan_inner();
        }
        face_marks();
        // radio antenna land (provisional: a flex antenna on the right wall, away from the GNSS foil)
        translate([in1.x - 0.3, 106, z_split + 1.0]) cube([0.31 + 0.3, 13, 6]);
    }
    // under the face
    difference() {
        union() {
            // land over the glass border
            translate([0, 0, z_land]) linear_extrude(z_face_in - z_land + 0.01) difference() { bb2d(glass_bb, 0.3); square_c(win_c, win); }
            // seal rib on the membrane edge, and a ring round H3
            translate([0, 0, z_face_in - seal_rib.y]) linear_extrude(seal_rib.y + 0.01) {
                rib_plan();
                translate(fxy(h3)) ring2d(boss_d + 0.8 + 0.8, boss_d + 0.8 + 2.4);
            }
            // bosses for the H3 / H4 screws, inserts from below
            for (h = [h3, h4]) translate([fxy(h).x, fxy(h).y, 0]) cylinder(d = boss_d, h = z_face_in + 0.01);
            // wall bosses for the perimeter screws (sides: under the carrier; top: full height)
            for (p = perim_screws) translate([p.x, p.y, z_split]) {
                top = p.y > H + 20 && p.y > in1.y - 10;
                hh = top ? z_face_in - z_split + 0.01 : z_carrier - 0.5 - z_split;
                cylinder(d = boss_d, h = hh);
                if (!top) translate([0, 0, hh]) hull() { cylinder(d = boss_d, h = 0.01); translate([p.x < W / 2 ? -boss_d / 2 : boss_d / 2, 0, 0]) cube([0.01, boss_d, 2 * boss_d / 2 + 0.01], center = true); }
            }
            hood_solid();
            lanyard_fill();
            locating_ribs();
        }
        translate([0, 0, z_land - 1]) linear_extrude(10) square_c(win_c, win);
        for (h = [h3, h4]) translate([fxy(h).x, fxy(h).y, -1]) cylinder(d = insert_d, h = insert_l + 1);
        for (p = perim_screws) translate([p.x, p.y, z_split - 1]) cylinder(d = insert_d, h = insert_l + 1);
        hood_cut(); usb_cut(); sma_cut(); plunger_cut(); lanyard_bores(); baro_outlet();
        translate([0, 0, z_face_in - 1]) linear_extrude(z_lever1 + 0.1 - z_face_in + 1)
            translate([power_notch.x, lever_ear[0].y - 0.3]) square([in1.x - power_notch.x + 0.01, lever_arm[1].y - lever_ear[0].y + 0.6]);
    }
}
module square_c(c, s) translate(c) square(s, center = true);

// small ribs on the side walls locate the carrier and the glass
module locating_ribs() for (y = [92, 108], s = [0, 1]) translate([s ? in1.x - 0.5 : in0.x, y, z_carrier]) cube([0.5, 3, z_land - z_carrier]);

// barometer hood: walls on the board's free ring, foam under them, duct to the right wall
module hood_solid() {
    translate([0, 0, foam]) linear_extrude(z_face_in - foam + 0.01) difference() { bb2d(hood_bb); bb2d(hood_bb, -1.05); }
    // duct block to the wall
    translate([hood_bb[2] - 0.5, duct_y - 1.5, duct_floor]) cube([in1.x - hood_bb[2] + 0.6, 3.0, z_face_in - duct_floor + 0.01]);
}
module hood_cut() {
    translate([0, 0, -1]) linear_extrude(z_face_in + 0.5) bb2d(hood_bb, -1.05);
    translate([hood_bb[2] - 1.2, duct_y, duct_z]) rotate([0, 90, 0]) cylinder(d = 1.4, h = 10, $fn = 16);
}
// static-port barb or open: Ø4.2 counterbore, an ePTFE disc on its floor
module baro_outlet() translate([in1.x + 0.8, duct_y, duct_z]) rotate([0, 90, 0]) {
    cylinder(d = 1.4, h = 5, $fn = 16);
    translate([0, 0, 0.0]) cylinder(d = 4.2, h = 5, $fn = 32);
}
// environmental chamber vent: four slots in the left wall, ePTFE sticker inside
module chamber_vent() {
    for (i = [0:3]) translate([in0.x - wall - 1, ch_bb[1] + 1.6 + i * 1.6, 0.8]) cube([wall + 1.2, 0.8, 2.4]);
    translate([in0.x - 0.3, ch_bb[1] + 0.8, 0.3]) cube([0.31, 6.8, 3.4]);   // sticker land
}
// pressure equalisation: top wall, ePTFE sticker inside
module pressure_vent() translate([34, in1.y - 0.3, 1.5]) rotate([-90, 0, 0]) {
    cylinder(d = 1.2, h = wall + 1, $fn = 16);
    cylinder(d = 6, h = 0.31, $fn = 40);
}
// lanyard: two bores meeting in a solid top-right corner
lan = [W - 2.7, in1.y - 3.2, 1.5];
module lanyard_fill() translate([0, 0, z_split]) linear_extrude(z_face_in - z_split + 0.01) intersection() {
    translate([lan.x - 3.6, lan.y - 3.0]) square([10, 10]);
    plan_inner();
}
module lanyard_bores() {
    translate(lan) rotate([0, 90, 0]) cylinder(d = 2.6, h = 10, $fn = 24);
    translate(lan) rotate([-90, 0, 0]) cylinder(d = 2.6, h = 10, $fn = 24);
    translate(lan) sphere(d = 2.6, $fn = 24);
}

// USB-C: GCT USB4730 panel cut-out (opening, counterbore inside), plug pocket outside
module usb_cut() translate([usb_x, 0, usb_z]) rotate([90, 0, 0]) {
    translate([0, 0, -y_bot_in - 0.01]) linear_extrude(10) rslot([9.14, 3.36], 1.43);
    translate([0, 0, -y_bot_in - 0.01 - 2]) linear_extrude(0.9 + 2) rslot([10.90, 5.25], 1.60);
    translate([0, 0, -y_bot_in + 1.8]) linear_extrude(5) rslot([12.8, 7.0], 3.2);
}
// SMA: body pocket, O-ring face gland, thread hole
module sma_cut() translate([sma_x, 0, sma_z]) rotate([90, 0, 0]) {
    translate([0, 0, -y_bot_in - 0.01 - 1]) linear_extrude(-sma_body_end + y_bot_in + 1) square(sma_body + 0.5, center = true);
    translate([0, 0, -sma_body_end - 0.01]) linear_extrude(0.75) ring2d(sma_thread + 0.2, sma_thread + 2.2);
    cylinder(d = sma_thread + 0.4, h = 20, $fn = 40);
}
// microSD: slot through the wall and an outside bay; the TPU plug fills it
module sd_bay_block() translate([0, 0, z_split]) linear_extrude(sd_z + 1.9 - z_split) hull() {
    for (x = [sd_bay[0] + 2, sd_bay[1] - 2]) translate([x, sd_bay[2] + 2]) circle(r = 2);
    translate([sd_bay[0], y_out0 + 1]) square([sd_bay[1] - sd_bay[0], 0.01]);
}
module sd_cut() {
    translate([sd_x, 1, sd_z]) rotate([90, 0, 0]) linear_extrude(20) rslot(sd_slot, 0.4);
    translate([sd_x, sd_bay[2] + 1.6, sd_z]) rotate([90, 0, 0]) linear_extrude(5) rslot(sd_slot + [1.6, 1.0], 0.8);   // plug seat
    translate([sd_bay[1] - 2.6, sd_bay[2] + 3.0, z_split - 1]) cylinder(d = 2.0, h = 4, $fn = 16);                 // tether anchor
}
// power: plunger bore with the O-ring, head pocket in the pod
module power_pod() translate([0, 0, z_split]) linear_extrude(z_face - 1.0 - z_split) hull() {
    translate([pod[0] - 1, pod[2]]) square([1, pod[3] - pod[2]]);
    for (y = [pod[2] + 2, pod[3] - 2]) translate([pod[1] - 2, y]) circle(r = 2);
}
module plunger_cut() translate([0, plunger_y, plunger_zc]) {
    translate([in1.x - 1, 0, 0]) rotate([0, 90, 0]) cylinder(d = plunger_d + 0.3, h = 10, $fn = 32);
    translate([x_pocket, 0, 0]) rotate([0, 90, 0]) linear_extrude(10) rotate(90) rslot(plunger_head + [0.6, 0.6], plunger_head.y / 2 + 0.29);
}

// face marks: brand over the antenna, dark through the first-colour skin
include <art/logo.scad>
module logo(h) scale(h / logo_size.y) logo_art();
module label(t, size, font = font_bold, halign = "center", valign = "center", spacing = 1)
    text(t, size = size, font = font, halign = halign, valign = valign, spacing = spacing);
module star(r = 1.6) polygon([for (i = [0:9]) let(a = 90 + i * 36, rr = i % 2 ? r * 0.45 : r) [rr * cos(a), rr * sin(a)]]);
module cassiopeia(s = 1) {
    st = [[-6, 2.2], [-3, -1.4], [0, 0.6], [3, -2.2], [6, 1.4]] * s;
    for (q = st) translate(q) star(1.3 * s);
    for (i = [0:3]) hull() { translate(st[i]) circle(d = 0.35, $fn = 8); translate(st[i + 1]) circle(d = 0.35, $fn = 8); }
}
brand_c = [24, (cover_s.y / 2 + win_c.y + y_out1) / 2];
module face_marks() translate([0, 0, z_face - 1.0]) linear_extrude(2) {
    translate(brand_c + [0, 3.2]) logo(15);
    translate(brand_c + [0, -8.6]) label("UNICORNLINES®", 2.3);
    // over the GNSS patch it is plastic only: a constellation to look up at
    translate([brand_c.x + 15.5, brand_c.y + 6.5]) cassiopeia(0.55);
}

// ================================================================ LID
module lid() {
    difference() {
        union() {
            difference() {
                hull() {
                    translate([0, 0, z_bot]) linear_extrude(z_split - z_bot) offset(delta = -1.0) plan_outer();
                    translate([0, 0, z_bot + 1.0]) linear_extrude(z_split - z_bot - 1.0) plan_outer();
                }
                translate([0, 0, z_floor_in]) linear_extrude(20) plan_inner();
            }
            // inner lip on the sides and top: locates the front shell
            translate([0, 0, z_split - 0.01]) linear_extrude(1.5) difference() {
                offset(delta = -fit) plan_inner();
                offset(delta = -fit - 0.8) plan_inner();
                translate([-50, -50]) square([200, 50 + 8]);
            }
            // columns: board holes up to B.Cu, perimeter screws up to the bosses
            for (p = board_screws) translate([p.x, p.y, z_floor_in - 0.01]) cylinder(d = boss_d, h = -board_t - z_floor_in);
            for (p = perim_screws) translate([p.x, p.y, z_floor_in - 0.01]) cylinder(d = boss_d, h = z_split - z_floor_in);
            // pushers under the display carrier beyond the board
            for (p = pusher_posts) translate([p.x, p.y, z_floor_in - 0.01]) cylinder(d = 3.2, h = z_carrier - z_floor_in);
            // cell bay: end ribs (the side walls hold it in x)
            for (y = [cell_at.y - cell[2] / 2 - 1.1, cell_at.y + cell[2] / 2 + 0.5]) translate([cell_at.x - 12, y, z_floor_in - 0.01]) cube([24, 0.6, 5]);
            // antenna cradle: four corner angles on the foil
            for (sx = [-1, 1], sy = [-1, 1]) translate([24 + sx * (ant.x / 2 + 0.3), ant_c().y + sy * (ant.y / 2 + 0.3), z_floor_in - 0.01])
                linear_extrude(4) scale([sx, sy]) difference() { translate([-5, -5]) square([6.2, 6.2]); translate([-5.1, -5.1]) square([5.1, 5.1]); }
            rail();
        }
        // screws from the back: clearance, socket-head counterbore, O-ring seat under the head
        for (p = all_screws) translate([p.x, p.y, 0]) {
            translate([0, 0, z_bot - rail_h - 1]) cylinder(d = screw_d, h = 40);
            translate([0, 0, z_bot - rail_h - 1]) cylinder(d = head_cb.x, h = head_cb.y + rail_h + 1);
            translate([0, 0, z_bot + head_cb.y - 0.01]) cylinder(d1 = 5.2, d2 = screw_d, h = 0.9);
        }
        latch_notch();
        // inside, under the cell: where only the one who opens it reads
        translate([24, cell_at.y, z_floor_in - 0.4]) linear_extrude(1) rotate(90) {
            label("PER PERFECTIONEM AD FELICITATEM", 2.4, font_reg);
            translate([0, -5]) label("built for the box · never stop dreaming", 1.8, font_reg);
        }
    }
}
function ant_c() = [24, ant_y0 + ant.y / 2];

// one central dovetail on the back: narrow at the lid, wide at its face
module dovetail2d(grow = 0) let(w0 = rail_w + 2 * grow, w1 = w0 + 2 * (rail_h + grow) * tan(rail_angle))
    polygon([[-w0 / 2, 0.01], [w0 / 2, 0.01], [w1 / 2, -rail_h - grow], [-w1 / 2, -rail_h - grow]]);
module rail(grow = 0, y0 = rail_y[0], y1 = rail_y[1]) translate([rail_x, y0, z_bot]) rotate([-90, 0, 0]) rotate([0, 0, 0])
    mirror([0, 1, 0]) rotate([0, 0, 180]) mirror([1, 0, 0]) linear_extrude(y1 - y0) rotate(180) dovetail2d(grow);
latch_y = [rail_y[0] + 2.5, rail_y[0] + 5.5];
module latch_notch() translate([rail_x - 3, latch_y[0], z_bot - rail_h - 1]) cube([6, latch_y[1] - latch_y[0], 2.0]);

// ================================================================ DISPLAY CARRIER
module carrier() difference() {
    union() {
        translate([0, 0, z_carrier]) linear_extrude(carrier_t) carrier_plan();
        translate([0, 0, z_carrier]) linear_extrude(z_glass1 - z_carrier) carrier_lip_plan();
        for (p = carrier_posts) translate([p.x, p.y, 0]) cylinder(d = boss_d, h = z_carrier + 0.01);
        // the posts join the ledge
        for (p = carrier_posts) translate([0, 0, z_carrier]) linear_extrude(carrier_t) hull() { translate(p) circle(d = boss_d); translate([p.x < W / 2 ? glass_bb[0] : glass_bb[2], p.y]) square([0.1, boss_d], center = true); }
    }
    for (p = carrier_posts) translate([p.x, p.y, -1]) cylinder(d = insert_d, h = 3 + 1);   // M3 x 3 insert
    for (p = carrier_posts) translate([p.x, p.y, 3]) cylinder(d = 2.0, h = 10);
}

// ================================================================ KEY PLATE, LEVER, MEMBRANE
module keyplate() {
    difference() {
        union() {
            translate([0, 0, z_plate0]) linear_extrude(plate_t) plate_plan();
            for (p = plate_posts) translate([p.x, p.y, 0]) cylinder(d = post_d, h = z_plate0 + 0.01);
            translate([0, 0, foam]) linear_extrude(z_plate0 - foam + 0.01) baffle_plan();
        }
    }
}
// the lever rocks on a round pivot caught between the plate, the face and the pocket end
module lever() {
    hull() {
        translate([pivot.x, lever_arm[0].y, pivot.y]) rotate([-90, 0, 0]) cylinder(r = 0.7, h = lever_arm[1].y - lever_arm[0].y, $fn = 24);
        translate([pivot.x, lever_arm[0].y, z_lever1 - 0.01]) cube([0.01, lever_arm[1].y - lever_arm[0].y, 0.01]);
        translate([lever_arm[1].x - 0.3, lever_arm[0].y, z_lever0]) cube([0.3, lever_arm[1].y - lever_arm[0].y, z_lever1 - z_lever0]);
    }
    translate([pivot.x + 0.7, lever_arm[0].y, z_lever0]) cube([lever_arm[1].x - pivot.x - 0.7, lever_arm[1].y - lever_arm[0].y, z_lever1 - z_lever0]);
    translate([lever_ear[0].x, lever_ear[0].y, z_lever0]) cube([lever_ear[1].x - lever_ear[0].x, lever_ear[1].y - lever_ear[0].y + 0.01, z_lever1 - z_lever0]);
    translate([lever_leg[0].x, lever_leg[0].y, 1.0]) cube([lever_leg[1].x - lever_leg[0].x, lever_leg[1].y - lever_leg[0].y, z_lever1 - 1.0]);
    // a nub over the actuator
    translate([power_xy.x, power_xy.y, z_lever0 - 0.0]) cube([2.4, 2.4, 0.01], center = true);
}
module membrane() difference() {
    translate([0, 0, z_mem0]) linear_extrude(membrane_t) mem_plan();
    // flex ring round each actuator under a cap
    for (k = keys) if (k[0] != "SW9") translate([fxy(k).x, fxy(k).y, z_face_in - 0.45]) linear_extrude(1) difference() { square(key_flex[1], center = true); square(key_flex[0], center = true); }
    // C34 stands 0.2 into the membrane
    translate([0, 0, z_mem0 - 0.01]) linear_extrude(0.41) bb2d(fbb(feat("tallcap")), 0.3);
}

// ================================================================ CAPS (PETG, face down; legend dark through the skin)
module cap_body(z_top) {
    // body with a small top chamfer, flange under the face
    translate([0, 0, z_flange1]) linear_extrude(z_top - 0.35 - z_flange1) children(0);
    translate([0, 0, z_top - 0.35]) linear_extrude(0.2) offset(delta = -0.15) children(0);
    translate([0, 0, z_top - 0.15]) linear_extrude(0.15) offset(delta = -0.35) children(0);
    translate([0, 0, z_cap0]) linear_extrude(cap_flange.y + 0.01) children(1);
}
module cap_soft(f) translate([0, 0, 0]) difference() {
    union() {
        cap_body(z_cap_top) { soft_plan(f); offset(delta = cap_flange.x) soft_plan(f); }
        translate([fxy(f).x, fxy(f).y, z_face_in]) cylinder(d = 3.0, h = z_cap0 - z_face_in + 0.01);
    }
    translate([fxy(f).x, fxy(f).y, z_cap_top - 0.6]) linear_extrude(1) square([4.4, 0.9], center = true);
}
module cap_cross() translate([cross_xy.x, cross_xy.y, 0]) difference() {
    union() {
        cap_body(z_cap_top) { cross_plan(); circle(r = cross_flange_r, $fn = 96); }
        for (a = [0:90:270]) rotate(a) translate([nub_r, 0, z_face_in]) cylinder(d = 3.0, h = z_cap0 - z_face_in + 0.01);
    }
    // arms rise beyond the nubs so the tips clear the membrane when the cap rocks
    for (a = [0:90:270]) rotate(a) translate([nub_r + 1.6, -cross_arm, z_cap0 - 1]) cube([10, 2 * cross_arm, 1 + 0.6]);
    // OK hole and the recess its flange lives in
    translate([0, 0, z_cap0 - 1]) cylinder(d = ok_d + 0.8, h = 10, $fn = 64);
    translate([0, 0, z_cap0 - 1]) cylinder(d = ok_d + 2.4 + 0.6, h = 1 + cap_flange.y + 0.4, $fn = 64);
    // arrows
    for (a = [0:90:270]) rotate(a) translate([9.6, 0, z_cap_top - 0.6]) linear_extrude(1) polygon([[1.6, 0], [-0.8, 1.6], [-0.8, -1.6]]);
}
ok_top = z_cap_top - 0.4;
module cap_ok() translate([ok_xy.x, ok_xy.y, 0]) difference() {
    union() {
        translate([0, 0, z_face_in]) cylinder(d = 3.2, h = z_cap0 - z_face_in + 0.01);
        translate([0, 0, z_cap0]) cylinder(d = ok_d + 2.4, h = cap_flange.y, $fn = 64);
        translate([0, 0, z_cap0]) cylinder(d = ok_d, h = ok_top - 0.3 - z_cap0, $fn = 64);
        translate([0, 0, ok_top - 0.3]) cylinder(d1 = ok_d, d2 = ok_d - 0.6, h = 0.3, $fn = 64);
    }
    translate([0, 0, ok_top - 0.6]) linear_extrude(1) ring2d(4.2, 5.4);
}

// ================================================================ PLUNGER (PETG, printed on its side)
plunger_len = x_pocket - (W + 0.05);
module plunger() translate([W + 0.05, plunger_y, plunger_zc]) rotate([0, 90, 0]) difference() {
    union() {
        cylinder(d = plunger_d, h = plunger_len + 0.75, $fn = 32);
        // snap lip inside the wall
        cylinder(d = plunger_d + 0.6, h = 0.3, $fn = 32);
        // head: a pill under the pod surface
        translate([0, 0, plunger_len + 0.75]) linear_extrude(1.2) rotate(90) rslot(plunger_head, plunger_head.y / 2 - 0.01);
    }
    translate([0, 0, 1.8]) linear_extrude(1.3) ring2d(2.1, 10);   // O-ring groove (2 x 1)
    translate([-0.4, -5, -1]) cube([0.8, 10, 1.6]);              // slot: the lip snaps through the bore
}

// ================================================================ TPU: SMA cap, microSD plug
module sma_cap() {
    id = sma_thread + 0.1; od = id + 2.4; h = 6.0;
    translate([sma_x, sma_body_end + (y_out0 - 0.6 - sma_body_end), sma_z]) rotate([90, 0, 0]) difference() {
        union() {
            translate([0, 0, 0]) cylinder(d = od, h = h, $fn = 48);
            // tether ring over the thread, against the wall
            translate([0, 0, -0.01]) cylinder(d = od, h = 0.6, $fn = 48);
        }
        translate([0, 0, -1]) cylinder(d = id, h = h, $fn = 48);
    }
}
module sd_plug() {
    translate([sd_x, sd_bay[2], sd_z]) rotate([90, 0, 0]) {
        translate([0, 0, -1.5]) linear_extrude(1.51) rslot(sd_slot + [1.6 - 0.1, 1.0 - 0.05], 0.8);   // seal plug, 0.05 squeeze
        linear_extrude(1.0) rslot([sd_bay[1] - sd_bay[0] - 1.0, sd_z + 1.9 - z_split - 0.6], 1.2);   // cover
        translate([0, 0.0, 0.99]) linear_extrude(1.4) square([6, 1.2], center = true);                 // pull tab
    }
}

// ================================================================ MOUNT PLATE (female channel, latch, straps, screws)
m_y = [rail_y[0] - 2 - 22, rail_y[1] + 3.5];   // the latch tongue runs out past the unit's bottom end
m_x = [x_out0 - wing, x_out1 + wing];
z_m1 = z_bot - fit;                               // plate top
z_m0 = z_m1 - mount_t;
tongue = [8.0, 1.6];
module mount() difference() {
    union() {
        translate([0, 0, z_m0]) linear_extrude(mount_t) rrect([m_x[0], m_y[0] + 18], [m_x[1], m_y[1]], 5);
        translate([0, 0, z_m0]) linear_extrude(mount_t) rrect([rail_x - 9, m_y[0]], [rail_x + 9, m_y[0] + 30], 3);
        // 1/4"-20 boss for ball mounts
        translate([24, 77, z_m0 - 4.5]) cylinder(d = 17, h = 4.51, $fn = 64);
    }
    // channel, closed at the top end
    translate([0, 0, 0]) rail(fit, m_y[0] - 1, rail_y[1] + fit);
    // latch tongue: free on three sides, thinner, hook near its root
    translate([rail_x - tongue.x / 2 - 1, m_y[0] - 1, z_m0 - 1]) difference() {
        cube([tongue.x + 2, latch_y[1] + 8 - m_y[0], mount_t + 2]);
        translate([1, -1, -1]) cube([tongue.x, latch_y[1] + 8 - m_y[0], mount_t + 4]);
    }
    translate([rail_x - tongue.x / 2, m_y[0] - 1, z_m0 - 0.01]) cube([tongue.x, latch_y[1] + 8 - m_y[0], mount_t - tongue.y]);
    // strap slots and screw holes in the wings
    for (x = [m_x[0] + wing / 2, m_x[1] - wing / 2]) {
        translate([x, (rail_y[0] + rail_y[1]) / 2, z_m0 - 1]) linear_extrude(mount_t + 2) rotate(90) rslot([strap_w + strap_slot, strap_slot], strap_slot / 2 - 0.01);
        for (y = [m_y[0] + 26, m_y[1] - 8]) translate([x, y, 0]) csk();
    }
    // AMPS (30 x 38) and the 1/4"-20 nut
    for (sx = [-1, 1], sy = [-1, 1]) translate([24 + sx * amps.x / 2, 77 + sy * amps.y / 2, 0]) csk();
    translate([24, 77, z_m0 - 5]) cylinder(d = 6.6, h = 10);
    translate([24, 77, z_m0 - 5]) cylinder(d = quarter_inch_nut, h = 5.5 + 0.01, $fn = 6);
    // easter egg in the channel floor: only seen with the unit off
    translate([rail_x, 80, z_m1 - rail_h - fit - 0.4]) linear_extrude(1) rotate(90) label("YOU FOUND IT. NOW FLY IT.", 2.4, font_reg);
}
module mount_hook() translate([rail_x, 0, 0]) {
    // ramp faces the unit coming in from below, square face holds it
    translate([-tongue.x / 2 + 1, latch_y[0] + fit, z_m1 - rail_h - fit - 0.01]) rotate([90, 0, 90]) linear_extrude(tongue.x - 2)
        polygon([[latch_y[1] - latch_y[0] - 2 * fit, 0], [0, 0], [0, 1.2], [latch_y[1] - latch_y[0] - 2 * fit - 1.2, 1.2]]);
    // grip ribs on the tab
    for (dy = [0 : 1.6 : 4.8]) translate([-tongue.x / 2 + 1, m_y[0] + 1.5 + dy, z_m1 - rail_h - fit]) cube([tongue.x - 2, 0.8, 1.0]);
}
module mount_all() { mount(); mount_hook(); }
module csk() { translate([0, 0, z_m0 - 1]) cylinder(d = 4.4, h = mount_t + 2); translate([0, 0, z_m1 - 2.2]) cylinder(d1 = 4.4, d2 = 8.8, h = 2.21); }

// ================================================================ MODELS for renders
module board_model(sel = "") {
    module g(n) if (sel == "" || sel == n) children();
    g("pcb") translate([0, 0, -board_t]) linear_extrude(board_t) difference() { polygon(board_outline); for (h = feats("hole")) translate(fxy(h)) circle(d = 3.2); }
    g("parts") for (p = board_parts) if (p[3] > 0 && !in_list(p[0], concat(key_refs, [usb[0], sma[0], sd[0]])) && !in_list(p[0], [for (l = leds) l[0]]))
        translate([0, 0, p[1] == "F" ? 0 : -board_t - p[3]]) linear_extrude(p[3]) bb2d(p[2], -0.2);
    g("switch") for (k = keys) translate([fxy(k).x, fxy(k).y, 0]) linear_extrude(key_body.y) square(key_body.x, center = true);
    g("stem") for (k = keys) translate([fxy(k).x, fxy(k).y, key_body.y]) linear_extrude(key_h - key_body.y) square(key_act, center = true);
    g("metal") {
        translate([usb_x, (fbb(usb)[1] + 0.25 + 7.3) / 2, usb_z]) rotate([90, 0, 0]) linear_extrude(7.3 - fbb(usb)[1] - 0.25 - 0.5, center = true) rslot([8.34, 3.26], 1.3);
        translate([0, 0, -board_t - fh(sd)]) linear_extrude(fh(sd)) bb2d(fbb(sd), -0.6);
        translate([sma_x, 0, sma_z]) rotate([90, 0, 0]) {
            translate([0, 0, sma_body_end - 0.0]) linear_extrude(-sma_body_end + 2.5) square(sma_body, center = true);
            translate([0, 0, -sma_body_end]) cylinder(d = sma_thread - 0.3, h = -sma_tip + sma_body_end, $fn = 36);
        }
    }
    g("led") for (l = leds) linear_extrude(0.8) bb2d(fbb(l), -0.3);
}
module lcd_model(sel) {
    if (sel == "lcd") translate([0, 0, z_glass0]) linear_extrude(lcd_glass.z) bb2d(glass_bb);
    if (sel == "lcd_active") translate([0, 0, z_glass1]) linear_extrude(0.02) bb2d(act_bb);
}
module cell_model() translate([cell_at.x - cell[1] / 2, cell_at.y - cell[2] / 2, z_cell_top - cell[0]]) cube([cell[1], cell[2], cell[0]]);
module antenna_model() translate([ant_c().x, ant_c().y, z_floor_in + 0.1]) { translate([-ant.x / 2, -ant.y / 2, 0]) cube([ant.x, ant.y, ant.z - 0.5]); }
module antenna_top() translate([ant_c().x, ant_c().y, z_floor_in + 0.1 + ant.z - 0.5]) translate([-ant.x / 2 + 3, -ant.y / 2 + 3, 0]) cube([ant.x - 6, ant.y - 6, 0.5]);
module foil() translate([0, 0, z_floor_in]) linear_extrude(0.1) difference() {
    translate([24 - ant_gnd.x / 2, in1.y - 0.5 - ant_gnd.y]) square(ant_gnd);
    for (p = concat(pusher_posts, perim_screws)) translate(p) circle(d = boss_d + 0.6);
}
module cover_model() translate([0, 0, z_pocket + cover_tape]) linear_extrude(cover_t) cover_plan(-0.15);

// ---------------------------------------------------------------- splits for the first colour
module first_split(first, z_top) intersection() { children(); translate([-100, -100, first ? z_top - first_colour_t : -100]) cube([300, 400, first ? 20 : 100 + z_top - first_colour_t]); }
module caps_all() { for (f = softcaps) cap_soft(f); cap_cross(); cap_ok(); }

// ---------------------------------------------------------------- assembly
board_pieces = ["pcb", "parts", "metal", "led", "switch", "stem"];
module piece(n, e = explode) {
    function dz(k) = k * 12 * e;
    if (n == "mount") translate([0, -95 * release, dz(-3.0)]) mount_all();
    if (n == "lid") translate([0, 0, dz(-2.0)]) lid();
    if (n == "foil") translate([0, 0, dz(-1.9)]) foil();
    if (n == "antenna") translate([0, 0, dz(-1.5)]) antenna_model();
    if (n == "antenna_top") translate([0, 0, dz(-1.5)]) antenna_top();
    if (n == "cell") translate([0, 0, dz(-1.0)]) cell_model();
    if (in_list(n, board_pieces)) translate([0, 0, dz(0)]) board_model(n);
    if (n == "carrier") translate([0, 0, dz(0.8)]) carrier();
    if (n == "lcd" || n == "lcd_active") translate([0, 0, dz(1.4)]) lcd_model(n);
    if (n == "keyplate") translate([0, 0, dz(1.0)]) keyplate();
    if (n == "lever") translate([0, 0, dz(1.6)]) lever();
    if (n == "membrane") translate([0, 0, dz(2.2)]) membrane();
    if (n == "caps_body" || n == "caps_first") translate([0, 0, dz(6.0)]) first_split(n == "caps_first", z_cap_top) caps_all();
    if (n == "plunger") translate([dz(1.0), 0, 0]) plunger();
    if (n == "tpu") translate([0, -dz(1.0), 0]) { sma_cap(); sd_plug(); }
    if (n == "front_body" || n == "front_first") translate([0, 0, dz(4.2)]) first_split(n == "front_first", z_face) front();
    if (n == "cover") translate([0, 0, dz(5.2)]) cover_model();
}
pieces = [
    ["mount", "#3b3f46", 1], ["lid", "#24262b", 1], ["foil", "#c87533", 1], ["antenna", "#d9d4c4", 1], ["antenna_top", "#c9cdd2", 1],
    ["cell", "#3a6ea5", 1], ["pcb", "#1d3d2a", 1], ["parts", "#2a2a2a", 1], ["metal", "#b8bcc2", 1], ["led", "#ffb300", 1],
    ["switch", "#303236", 1], ["stem", "#8b5a2b", 1], ["carrier", "#4a4d55", 1], ["lcd", "#c9ccd0", 1], ["lcd_active", "#a9b5a0", 1],
    ["keyplate", "#4a4d55", 1], ["lever", "#c2185b", 1], ["membrane", "#dfe6e8", 0.7], ["caps_body", "#c2185b", 1], ["caps_first", "#e9e6df", 1],
    ["plunger", "#c2185b", 1], ["tpu", "#2b2b2b", 1], ["front_body", "#24262b", 1], ["front_first", "#e9e6df", 1], ["cover", "#d6ecff", 0.3],
];
module assembly(e = explode) for (p = pieces) if (show_board || !in_list(p[0], concat(board_pieces, ["lcd", "lcd_active"])))
    color(p[1], p[2]) piece(p[0], e);

// ---------------------------------------------------------------- checks (echoed by tools/build.py)
if (part == "all" || part == "front") {
    // under the key plate: everything but the actuators (holes), C34 (hole) and parts under its holes
    plate_rects = [[mem0.x, mem0.y, power_notch.x, mem1.y], [power_notch.x, power_notch.y, mem1.x, mem1.y]];
    hole_parts = concat([for (k = keys) str(k[0], ".act")], [for (k = keys) str(k[0], ".body")], [feat("tallcap")[0]], [for (l = leds) l[0]]);
    echo(check(str("key plate underside z ", z_plate0, ": parts taller than ", z_plate0 - 0.2),
        [for (r = plate_rects) each clash(r, z_plate0 - 0.2, "F", hole_parts)]));
    echo(check("key bodies under the plate (0.6 below)", [for (k = keys) if (key_body.y > z_plate0 - 0.3) k[0]]));
    echo(check(str("C34 into the membrane: ", fh(feat("tallcap")) - z_mem0, " of 0.4 recess"), fh(feat("tallcap")) - z_mem0 > 0.35 ? ["C34"] : []));
    echo(check(str("plate posts: ", len(plate_posts), " of ", len(post_targets)), len(plate_posts) < len(post_targets) - 2 ? post_targets : []));
    // display carrier ledge and posts
    ledge_rects = [[glass_bb[0] - 0.9, glass_bb[1], glass_bb[0] + ledge_w, glass_bb[3]], [glass_bb[2] - ledge_w, glass_bb[1], glass_bb[2] + 0.9, glass_bb[3]],
                   [glass_bb[0], glass_bb[1] - 0.9, fold_x[0], glass_bb[1] + ledge_w], [fold_x[1], glass_bb[1] - 0.9, glass_bb[2], glass_bb[1] + ledge_w]];
    echo(check(str("parts under the carrier ledge (z ", z_carrier, ")"), [for (r = ledge_rects) each clash(r, z_carrier - 0.2)]));
    echo(check("carrier posts H1 / H2 on free board", [for (p = carrier_posts) each clash_c(p, boss_d / 2, 0.05)]));
    // walls that come down to the board: baffles, hood, bosses, lever leg
    baffle_rects = [[in0.x + 0.2, ch_bb[1] - baffle_t, ch_bb[2] + baffle_t, ch_bb[1]], [in0.x + 0.2, ch_bb[3], ch_bb[2] + baffle_t, ch_bb[3] + baffle_t], [ch_bb[2], ch_bb[1], ch_bb[2] + baffle_t, ch_bb[3]]];
    echo(check("chamber baffles on free board", [for (r = baffle_rects) each clash(r, foam - 0.05)]));
    hood_rects = [[hood_bb[0], hood_bb[1], hood_bb[2], hood_bb[1] + 1.05], [hood_bb[0], hood_bb[3] - 1.05, hood_bb[2], hood_bb[3]],
                  [hood_bb[0], hood_bb[1], hood_bb[0] + 1.05, hood_bb[3]], [hood_bb[2] - 1.05, hood_bb[1], hood_bb[2], hood_bb[3]],
                  ];
    echo(check("barometer hood on free board", [for (r = hood_rects) each clash(r, foam - 0.05)]));
    echo(check("barometer duct block", clash([hood_bb[2], duct_y - 1.5, in1.x, duct_y + 1.5], duct_floor - 0.1)));
    echo(check("H3 / H4 bosses on free board", [for (h = [h3, h4]) each clash_c(fxy(h), boss_d / 2, 0.05)]));
    echo(check("plate posts on free board", [for (p = plate_posts) each clash_c(p, post_d / 2, 0.05)]));
    echo(check("lever leg and its travel", clash([lever_leg[0].x - 0.8, lever_leg[0].y, lever_leg[1].x, lever_leg[1].y], 1.0 - 0.1)));
    echo(check("lever arm over the board", clash([pivot.x + 0.7, lever_ear[0].y, W, lever_arm[1].y], z_lever0 - 0.01)));
    echo(check("plunger clears the board edge", plunger_zc - plunger_d / 2 < 0 ? ["plunger below F.Cu"] : []));
    echo(check("membrane rib under solid face (SK recess)", power_notch.y + 0.4 + seal_rib.x > min([for (f = softcaps) fbb(f)[1]]) - cap_clear - cap_flange.x ? ["rib"] : []));
    // ports against the O-ring groove (groove top at z_split + groove depth)
    zg = z_split + groove.y;
    echo(check(str("ports above the O-ring groove (z ", zg, ")"), [
        if (sd_z - sd_slot.y / 2 < zg + 0.3) "microSD slot", if (sma_z - (sma_body + 0.5) / 2 < zg + 0.3) "SMA pocket",
        if (usb_z - 5.25 / 2 < zg + 0.3) "USB counterbore", if (plunger_zc - plunger_head.y / 2 - 0.3 < zg + 0.3) "plunger head pocket"]));
    echo(check("back parts above the cell", z_cell_top + cell_clear > -board_t - max([for (p = board_parts) if (p[1] == "B") p[3]]) + 0.01 ? ["cell"] : []));
    echo(check("antenna under the face", z_floor_in + 0.1 + ant.z > z_face_in ? ["antenna"] : []));
    echo(check("screw heads clear of the rail", [for (p = all_screws) if (abs(p.x - rail_x) < head_cb.x / 2 + rail_w / 2 + rail_h * tan(rail_angle) + 0.4) p]));
    echo(str("SIZE ", x_out1 - x_out0, " x ", y_out1 - y_out0, " x ", z_face - z_bot, " mm (+", cap_above, " caps, +", rail_h, " rail)"));
    echo(str("LEVELS face ", z_face, " membrane ", z_mem0, "-", z_face_in, " plate ", z_plate0, "-", z_plate1, " glass ", z_glass0, "-", z_glass1,
             " carrier ", z_carrier, " split ", z_split, " cell top ", z_cell_top, " floor ", z_floor_in, " back ", z_bot));
}

// ---------------------------------------------------------------- part selector (print orientation)
if (part == "all") assembly();
else if (part == "piece") piece(piece_name);
else if (part == "front") translate([0, 0, z_face]) rotate([0, 180, 0]) front();                 // face down
else if (part == "lid") translate([0, 0, -z_bot]) lid();                                         // back down? no: rail up
else if (part == "carrier") translate([0, 0, -z_carrier]) carrier();
else if (part == "keyplate") translate([0, 0, z_plate1]) rotate([0, 180, 0]) keyplate();        // membrane side down
else if (part == "lever") rotate([90, 0, 0]) translate([0, -lever_arm[0].y, 0]) lever();
else if (part == "membrane") translate([0, 0, -z_mem0]) membrane();
else if (part == "cap_soft") translate([0, 0, z_cap_top]) rotate([0, 180, 0]) translate(-fxy(softcaps[0])) cap_soft(softcaps[0]);
else if (part == "cap_cross") translate([0, 0, z_cap_top]) rotate([0, 180, 0]) translate(-cross_xy) cap_cross();
else if (part == "cap_ok") translate([0, 0, ok_top]) rotate([0, 180, 0]) translate(-ok_xy) cap_ok();
else if (part == "plunger") rotate([90, 0, 0]) plunger();
else if (part == "sma_cap") sma_cap();
else if (part == "sd_plug") sd_plug();
else if (part == "mount") translate([0, 0, -z_m0]) mount_all();
