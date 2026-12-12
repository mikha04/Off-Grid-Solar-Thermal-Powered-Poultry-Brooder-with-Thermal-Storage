// Off-Grid Solar Thermal Powered Poultry Brooder - parametric OpenSCAD model
// Values mirror brooder/params.py and cad/geometry.py (mm). Open in OpenSCAD
// (free) and press F5; change a parameter and the model updates.

// ---- enclosure
Li = 1400; Wi = 1000; Hi = 500;      // chick space, internal
T  = 56;                             // 3.2 hardboard + 50 EPS + 3.2 hardboard
leg = 400;                           // leg height
SB = 360;                            // service module length (external)
Le = Li + 2*T; We = Wi + 2*T; He = Hi + 2*T;
lid_open = 70;                       // degrees, one lid half shown open

// ---- collector (header on top) and store on a brick firebox at ground level
n_tubes = 12; tube_d = 58; tube_l = 1800; pitch = 75;
tilt = 35;
header_od = 180; header_cz = 1382;   // cad/geometry.py
tank_id = 380; tank_l = 1000; insul = 100;
tank_od = tank_id + 2*(3 + insul + 0.5);
fb = [1160, 480, 370];               // firebox external L x W x H
store_cz = 520;                      // store axis height
collector_y = 1824 + 2400;           // south edge of the collector stand
store_x = -250; store_y = 1824 + 1500;
stand_w = n_tubes*pitch + 120;

module legs() {
    color("BurlyWood")
    for (x = [40, Le-90], y = [40, We-116]) translate([x, y, 0]) cube([50, 76, leg]);
}

module brooder() {
    color("Peru") {
        translate([-SB, 0, leg]) cube([Le+SB, We, T]);                 // floor
        translate([0, 0, leg+T]) cube([Le, T, Hi]);                     // south wall
        translate([0, We-T, leg+T]) cube([Le, T, Hi]);                  // north wall
        translate([0, T, leg+T]) cube([T, Wi, Hi]);                     // shared end wall
        translate([Le-T, T, leg+T]) cube([T, Wi, Hi]);                  // far end wall
        translate([0, 0, leg+He-T]) cube([Le/2, We, T]);                // lid half (closed)
        translate([Le/2, We, leg+He]) rotate([lid_open, 0, 0])          // lid half (open)
            translate([0, -We, 0]) cube([Le/2, We, T]);
    }
    color("Tan") {                                                      // service module
        translate([-SB, 0, leg+T]) cube([SB, T, Hi]);
        translate([-SB, We-T, leg+T]) cube([SB, T, Hi]);
        translate([-SB, T, leg+T]) cube([T, Wi, Hi]);
        translate([-SB, 0, leg+He-T]) cube([SB, We, T]);
    }
    legs();
}

module collector() {
    xc = stand_w/2; yc = collector_y + header_od/2;
    color("Khaki")
        translate([xc - (n_tubes*pitch + 60)/2, yc, header_cz]) rotate([0, 90, 0])
            cylinder(d = header_od, h = n_tubes*pitch + 60, $fn = 32);
    for (i = [0:n_tubes-1])
        color("LightBlue", 0.8)
        translate([xc + (i - (n_tubes-1)/2)*pitch, yc, header_cz])
            rotate([-(90 + tilt), 0, 0]) cylinder(d = tube_d, h = tube_l - 70, $fn = 20);
}

module store() {
    color("Sienna") translate([store_x - fb[0]/2, store_y - fb[1]/2, 0]) cube(fb);
    color("LightSteelBlue")
        translate([store_x - tank_l/2 - insul, store_y, store_cz]) rotate([0, 90, 0])
            cylinder(d = tank_od, h = tank_l + 2*insul, $fn = 48);
    color("DimGray") translate([store_x + tank_l/2 + insul + 80, store_y, 150])
        cylinder(d = 100, h = 1350, $fn = 16);                          // flue
}

brooder();
collector();
store();
