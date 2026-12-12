"""Generates the drawing set (A3, PDF + PNG + DXF per sheet, and one combined PDF).

    python cad/drawings.py

Every dimension comes from cad/geometry.py, which reads brooder/params.py.
"""
import os, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import geometry as g
import numpy as np
from draft import Sheet, FILLS, INK, PdfPages
from brooder.params import STORE, ELEC, AIR

OUT = os.path.join(HERE, "out")
os.makedirs(OUT, exist_ok=True)
N_SHEETS = 10


def notes(sh, x, y, items, title="NOTES", fs=5.4, dy=3.5):
    sh.text(x, y, title, fontsize=6.5, weight="bold")
    n = 0
    for i, s in enumerate(items):
        if s.startswith("   "):          # continuation of the previous note
            label = "    " + s.strip()
        else:
            n += 1
            label = f"{n}. {s}"
        sh.text(x, y - dy * (i + 1), label, fontsize=fs, va="center")


# ===================================================== brooder outlines ====
def brooder_front(v, legs=True, hidden=True):
    """Front elevation, looking north: x right, z up."""
    Le, He, T, Z0, SB = g.Le, g.He, g.T, g.Z0, g.SB
    v.rect(0, Z0, Le, He, fill=FILLS["hardboard"], alpha=0.35)
    v.rect(-SB, Z0, SB, He, fill=FILLS["hardboard"], alpha=0.25)
    v.line(0, Z0 + He - T, Le, Z0 + He - T, w="thin")                 # lid panel edge
    v.line(-SB, Z0 + He - T, 0, Z0 + He - T, w="thin")
    v.line(0, Z0 + T, Le, Z0 + T, w="thin")
    v.line(-SB, Z0 + T, 0, Z0 + T, w="thin")
    v.line(T, Z0 + T, T, Z0 + He - T, w="thin")
    v.line(Le - T, Z0 + T, Le - T, Z0 + He - T, w="thin")
    v.line(g.LID_HALF, Z0 + He - T, g.LID_HALF, Z0 + He, w="thin")
    if hidden:
        v.hidden(T, g.ZF, Le - T, g.ZF)
        v.hidden(T, g.ZF + g.Hi, Le - T, g.ZF + g.Hi)
    if legs:
        for x in (40, Le - 40 - g.LEG_SEC[0], -SB + 30):
            v.rect(x, 0, g.LEG_SEC[0], Z0, fill=FILLS["wood"])
        v.rect(40, 120, Le - 80, 25, w="thin", fill=FILLS["wood"])                # bottom rail
        bx = 420
        v.rect(bx, 145, g.BATTERY[0], g.BATTERY[2], fill="#555", alpha=0.85)     # battery on shelf
    # control box on service-module end
    cb = g.CONTROL_BOX
    v.rect(-SB - cb[2], Z0 + 330, cb[2], cb[1], fill=FILLS["plastic"])


def brooder_plan(v):
    Le, We, T, SB = g.Le, g.We, g.T, g.SB
    v.rect(0, 0, Le, We, fill=FILLS["hardboard"], alpha=0.35)
    v.rect(-SB, 0, SB, We, fill=FILLS["hardboard"], alpha=0.25)
    v.line(g.LID_HALF, 0, g.LID_HALF, We, w="thin")
    for cx in (g.LID_HALF / 2, g.LID_HALF * 1.5):
        v.rect(cx - g.WINDOW[0] / 2, We / 2 - g.WINDOW[1] / 2, g.WINDOW[0], g.WINDOW[1], w="thin",
               fill=FILLS["glass"])
    for x in (150, g.LID_HALF - 250, g.LID_HALF + 150, Le - 250):
        v.rect(x, We - 12, 100, 12, w="thin", fill="#999")                      # hinges
    for x in (g.LID_HALF / 2, g.LID_HALF * 1.5):
        v.rect(x - 40, -10, 80, 10, w="thin", fill="#999")                      # hasps
    # exhaust duct along the north wall top, back to the HRV chamber
    yd = We + 35
    v.line(Le - T - 60, yd - 25, -g.CH_R - 60, yd - 25, w="thin")
    v.line(Le - T - 60, yd + 25, -g.CH_R - 60, yd + 25, w="thin")
    v.line(Le - T - 60, yd - 25, Le - T - 60, yd + 25, w="thin")
    v.line(-g.CH_R - 60, yd - 25, -g.CH_R - 60, yd + 25, w="thin")
    cb = g.CONTROL_BOX
    v.rect(-SB - cb[2], We / 2 - cb[0] / 2, cb[2], cb[0], fill=FILLS["plastic"])


def brooder_end(v):
    """Right-side view from the east (far end): y right (north), z up."""
    We, He, T, Z0 = g.We, g.He, g.T, g.Z0
    v.rect(0, Z0, We, He, fill=FILLS["hardboard"], alpha=0.35)
    v.line(0, Z0 + He - T, We, Z0 + He - T, w="thin")
    v.line(0, Z0 + T, We, Z0 + T, w="thin")
    for y in (40, We - 40 - g.LEG_SEC[1]):
        v.rect(y, 0, g.LEG_SEC[1], Z0, fill=FILLS["wood"])
    v.circle(260, g.ZF + 400, g.BOOST_FAN / 2, fill="#ddd")
    v.text(260, g.ZF + 400, "F3", size=5)
    ex = g.EXH_GRILLE
    v.rect(We - T - 120 - ex["w"], g.ZF + ex["z0"], ex["w"], ex["z1"] - ex["z0"], w="thin", hatch="||||")
    v.circle(We + 35, Z0 + He - 40, 25, w="thin")                     # duct in section


def wall_section(v, x0, z0, length, horizontal=True):
    """Sandwich panel strip in section (used in section views)."""
    T, S = g.T, g.SKIN
    if horizontal:
        v.rect(x0, z0, length, S, w="thin", fill=FILLS["hardboard"])
        v.rect(x0, z0 + S, length, T - 2 * S, w="thin", fill=FILLS["eps"], hatch="....")
        v.rect(x0, z0 + T - S, length, S, w="thin", fill=FILLS["hardboard"])
    else:
        v.rect(x0, z0, S, length, w="thin", fill=FILLS["hardboard"])
        v.rect(x0 + S, z0, T - 2 * S, length, w="thin", fill=FILLS["eps"], hatch="....")
        v.rect(x0 + T - S, z0, S, length, w="thin", fill=FILLS["hardboard"])


# ================================================================ D-01 ====
def sheet_01(pdf):
    sh = Sheet("BRD-001", "General arrangement and site layout", "1:30", f"1/{N_SHEETS}")
    k = 1 / 30
    # PLAN
    p = sh.view(70, 70, k, "SITE PLAN  (1:30)", label_dy=-9)
    brooder_plan(p)
    sy = g.SHED_WALL_Y
    p.rect(-1700, sy, 5300, 115, w="thin", hatch="////", fill="#ddd")
    p.text(2300, sy + 230, "north wall of existing poultry shed, 115 mm brick", size=5)
    cy = g.COLLECTOR_Y
    p.rect(0, cy, g.STAND_W, g.TUBE_DY + 300, w="thin")                      # stand footprint
    for i in range(g.N_TUBES):
        x = 60 + g.PITCH / 2 + i * g.PITCH
        p.rect(x - g.TUBE_D / 2, cy + 200, g.TUBE_D, g.TUBE_DY, w="xthin", fill=FILLS["glass"])
    hx0 = (g.STAND_W - g.HEADER_L) / 2
    p.rect(hx0, cy + 20, g.HEADER_L, g.HEADER_OD, fill=FILLS["insul"])
    p.leader(g.STAND_W, cy + 110, 6, -6, "header")
    # store on firebox
    fb = g.FB_EXT
    sx, sy2 = g.STORE_X, g.STORE_Y
    p.rect(sx - fb["L"] / 2, sy2 - fb["W"] / 2, fb["L"], fb["W"], fill="#d9a07a", hatch="////", w="thin")
    p.rect(sx - g.TANK_OL / 2, sy2 - g.TANK_OD / 2, g.TANK_OL, g.TANK_OD, fill=FILLS["steel"])
    p.circle(sx + g.TANK_OL / 2 + 80, sy2, g.FLUE_D / 2, fill="#555")
    p.rect(sx - fb["L"] / 2 - 15, sy2 - g.DOOR[0] / 2, 15, g.DOOR[0], fill="#555", w="thin")
    p.text(sx, sy2, "store on firebox", size=5)
    p.leader(sx - fb["L"] / 2 - 10, sy2, -4, -14, "fire door (west)", ha="right")
    p.leader(sx + g.TANK_OL / 2 + 80, sy2, 8, 8, "flue 100 mm")
    pvx = g.PV_X
    p.rect(pvx, cy + 200, g.PV["L"], g.PV["W"] * math.cos(math.radians(g.TILT)), fill=FILLS["pv"], alpha=0.8)
    p.text(pvx + g.PV["L"] / 2, cy + 200 + 270, f"PV {g.PV['Wp']:.0f} W", size=5, color="w")
    # pipe runs: brooder loop (red) and solar loop (orange)
    p.line(-g.CH_R / 2, g.We, -g.CH_R / 2, sy2 - fb["W"] / 2, w=0.45, color="#c0392b")
    p.line(sx + g.TANK_OL / 2, sy2 + 120, hx0, sy2 + 120, w=0.45, color="#e07a1f")
    p.line(hx0, sy2 + 120, hx0, cy + 20, w=0.45, color="#e07a1f")
    p.leader(-g.CH_R / 2, (g.We + sy) / 2, 14, 3, "brooder loop, 15 mm PEX, ~3 m")
    p.leader(hx0 - 400, sy2 + 120, 0, 12, "solar loop, 15 mm PEX, ~4 m (pump P2)")
    ax, ay = -1300, 5600
    p.poly([(ax, ay), (ax - 90, ay - 300), (ax, ay - 220), (ax + 90, ay - 300)], fill=INK, w="thin")
    p.text(ax, ay + 110, "N", size=8, weight="bold")
    p.dim(-g.SB, 0, g.Le, 0, -6)
    p.dim(0, cy, g.STAND_W, cy, -4)
    p.dim(g.Le + 300, 0, g.Le + 300, g.We, 4, orient="v")
    p.dim(g.Le + 300, sy + 115, g.Le + 300, sy2 - fb["W"] / 2, 4, orient="v")
    p.dim(g.Le + 300, sy2 - fb["W"] / 2, g.Le + 300, cy, 4, orient="v")
    p.leader(g.Le / 2, g.We / 2, 22, -4, "chick brooder\n(inside shed)")
    p.leader(-g.SB / 2, g.We / 2 - 300, -10, -16, "service module", ha="right")
    # FRONT ELEVATION of the brooder (looking north)
    f = sh.view(262, 236, k, "BROODER - FRONT ELEVATION (1:30)", label_dy=-4)
    brooder_front(f, hidden=False)
    f.dim(-g.SB, g.Z0 + g.He, g.Le, g.Z0 + g.He, 5)
    f.dim(g.Le, 0, g.Le, g.Z0 + g.He, 5, orient="v")
    f.dim(g.Le, 0, g.Le, g.Z0, 12, orient="v")
    f.line(-g.SB - 200, 0, g.Le + 200, 0, w="thin")
    # SIDE ELEVATION: store on firebox and collector (looking east)
    s = sh.view(292, 148, k, "STORE AND COLLECTOR - SIDE ELEVATION, looking east (1:30)", label_dy=-9)
    collector_side(s, dims=False)
    off = g.STORE_Y - (g.COLLECTOR_Y + g.HEADER_OD / 2)
    st = sh.view(292 + off * k, 148, k)
    cz = store_side(st)
    s.dim(-1500 + 300, 0, -1500 + 300, g.HEADER_CZ, -4, orient="v")
    s.line(off - 600, 0, g.TUBE_DY + 700, 0, w="thin")
    st.dim(0, 0, 0, cz, -14, orient="v") if False else None
    notes(sh, 236, 128, [
        "Collector and PV face true north, tilt 35 deg, unshaded 08:00-16:00 in June.",
        "Store on a brick firebox at ground level; pump P2 drives the solar loop.",
        "Firebox 1.4 m clear of the shed wall; flue cap with spark arrestor above eaves.",
        "Store is open-vented (non-pressurised); vent pipe above the store top.",
        "Keep pipe runs short; insulate with 13 mm closed-cell foam.",
        "Dimensions in mm. Do not scale; work to figured dimensions.",
    ])
    return sh.save(OUT, pdf)


def collector_side(v, dims=True, detail=False):
    """Side elevation looking east: horizontal = north (y), vertical = z.
    y = 0 at the header axis; tubes run north-down at the tilt angle."""
    th = math.radians(g.TILT)
    cz = g.HEADER_CZ
    r_o, r_i = g.HEADER_OD / 2, g.HEADER_ID / 2
    ux, uz = math.cos(th), -math.sin(th)
    nx, nz = math.sin(th), math.cos(th)
    a = (r_i * 0.2 * ux, cz + r_i * 0.2 * uz)
    b = (a[0] + g.TUBE_FREE * ux, a[1] + g.TUBE_FREE * uz)
    hw = g.TUBE_D / 2
    v.poly([(a[0] + hw * nx, a[1] + hw * nz), (b[0] + hw * nx, b[1] + hw * nz),
            (b[0] - hw * nx, b[1] - hw * nz), (a[0] - hw * nx, a[1] - hw * nz)],
           fill=FILLS["glass"], w="thin")
    v.circle(0, cz, r_o, fill=FILLS["insul"])
    v.circle(0, cz, r_i + 4, fill=FILLS["steel"], w="thin")
    v.circle(0, cz, r_i, w="thin", fill=FILLS["water"])
    A = g.ANGLE[0]
    off = hw + 25
    r0 = (-r_o * 0.3, cz - r_o - 10)                         # rail top, under the header
    r1 = (b[0] - off * nx, b[1] - off * nz)                  # rail foot, under the tube cups
    v.line(r0[0], r0[1], r1[0], r1[1], w="thick")
    v.line(r0[0] - A * nx, r0[1] - A * nz, r1[0] - A * nx, r1[1] - A * nz, w="thin")
    v.rect(r0[0] - A / 2, 0, A, r0[1], fill=FILLS["steel"], w="thin")         # rear post
    v.rect(r1[0] - A / 2, 0, A, r1[1] - A, fill=FILLS["steel"], w="thin")     # front post
    v.line(r0[0], A, (r0[0] + r1[0]) / 2, (r0[1] + r1[1]) / 2 - A, w="thin")  # brace
    v.rect(r0[0] - 150, 0, r1[0] - r0[0] + 300, A, fill=FILLS["steel"], w="thin")
    v.poly([(b[0] - 45 * ux + 40 * nx, b[1] - 45 * uz + 40 * nz), (b[0] + 25 * ux + 40 * nx, b[1] + 25 * uz + 40 * nz),
            (b[0] + 25 * ux - 40 * nx, b[1] + 25 * uz - 40 * nz), (b[0] - 45 * ux - 40 * nx, b[1] - 45 * uz - 40 * nz)],
           fill="#999", w="thin")                                                # tube cup
    foot_y, post_y = r1[0], r0[0]
    v.line(0, cz + r_o, 0, cz + r_o + 200, w=0.5)                              # air vent
    v.text(40, cz + r_o + 170, "auto air vent", size=4.5, ha="left")
    if dims:
        v.dim(post_y, 0, foot_y, 0, -6)
        v.dim(foot_y + 200, 0, foot_y + 200, cz, 6, orient="v")
        v.arc(b[0], b[1], 350, 180 - g.TILT, 180, w="thin")
        v.text(b[0] - 520, b[1] + 120, f"{g.TILT:.0f} deg", size=5)
        v.leader(0, cz, -8, 12, f"header, 76 mm steel, {g.N_TUBES} sockets", ha="right")
    return a, b


def store_side(v, dims=True):
    """Store on its brick firebox, end elevation (y horizontal, z up), y = 0 at axis."""
    fb, fi = g.FB_EXT, g.FB_IN
    cz, ri, ro = g.STORE_CZ, g.TANK_ID / 2, g.TANK_OD / 2
    v.rect(-fb["W"] / 2, 0, fb["W"], fb["H"], fill="#d9a07a", hatch="////", w="thin")
    v.rect(-fi["W"] / 2, 60, fi["W"], fi["H"] - 60, fill="#3a3a3a", w="thin")
    v.arc(0, cz, ro, -20, 200, w="thick")
    v.circle(0, cz, ri + g.SHELL_T, w="thick")
    v.circle(0, cz, ri, fill=FILLS["water"], w="thin")
    v.line(0, cz + ro, 0, cz + ro + 300, w=0.5)
    v.text(40, cz + ro + 260, "open vent", size=4.5, ha="left")
    return cz


# ================================================================ D-02 ====
def sheet_02(pdf):
    sh = Sheet("BRD-002", "Brooder enclosure - general arrangement", "1:20, 1:10, 1:2", f"2/{N_SHEETS}")
    k = 1 / 20
    # third angle: plan above front, right view to the right
    p = sh.view(55, 224, k, "PLAN (1:20)", label_dy=-4)
    brooder_plan(p)
    p.dim(0, g.We, g.Le, g.We, 4.5)
    p.dim(-g.SB, g.We, 0, g.We, 4.5)
    p.dim(g.Le, 0, g.Le, g.We, 5, orient="v")
    p.leader(g.LID_HALF / 2, g.We / 2, -10, 10, "twin-wall PC window 250x250", ha="right")
    p.leader(g.Le - 200, g.We + 35, 10, -12, "50 mm PVC exhaust duct")
    f = sh.view(55, 145, k, "FRONT ELEVATION (1:20)", label_dy=-11)
    brooder_front(f)
    f.dim(0, 0, g.Le, 0, -7)
    f.dim(g.Le, 0, g.Le, g.Z0, 5, orient="v")
    f.dim(g.Le, g.Z0, g.Le, g.Z0 + g.He, 5, orient="v")
    f.dim(g.Le, 0, g.Le, g.Z0 + g.He, 11, orient="v")
    f.section_mark(-g.SB - 300, g.Z0 + g.He / 2, g.Le + 350, g.Z0 + g.He / 2, "A")
    f.leader(-g.SB - 40, g.Z0 + 400, -6, 8, "control box\nIP54", ha="right")
    f.leader(520, 230, 0, -14, "12 V 40 Ah AGM battery on shelf")
    r = sh.view(170, 145, k, "RIGHT VIEW - far end (1:20)", label_dy=-11)
    brooder_end(r)
    r.dim(0, 0, g.We, 0, -7)
    r.leader(260, g.ZF + 400, 10, 10, "F3 boost fan 120 mm\nwith gravity shutter")
    r.leader(g.We - g.T - 195, g.ZF + 435, 8, 14, "exhaust grille 150x70")
    # SECTION A-A at 1:10 (internal, through the centre line)
    sa = sh.view(66, 21, 1 / 10, "SECTION A-A (1:10)", label_dy=37)
    Z0, T, Le, He = g.Z0, g.T, g.Le, g.He
    wall_section(sa, -g.SB, Z0, g.SB + Le)                                  # floor
    wall_section(sa, -g.SB, Z0 + He - T, g.SB + Le)                         # lid
    wall_section(sa, -g.SB, Z0 + T, He - 2 * T, horizontal=False)           # outer service end
    wall_section(sa, 0, Z0 + T, He - 2 * T, horizontal=False)               # shared end wall
    wall_section(sa, Le - T, Z0 + T, He - 2 * T, horizontal=False)          # far end
    # openings in the shared wall: show as gaps
    for o, c in ((g.SUPPLY, FILLS["hot"]), (g.RETURN, FILLS["cold"])):
        sa.rect(0, g.ZF + o["z0"], T, o["z1"] - o["z0"], w="thin", fill=c)
    sa.rect(T, g.ZF, Le - 2 * T, 50, w="thin", fill=FILLS["wood"], hatch="xx")       # litter
    sa.text(Le / 2, g.ZF + 25, "wood-shavings litter 50 mm", size=4.8)
    # chick-space air arrows
    sa.line(T + 20, g.ZF + 425, 700, g.ZF + 425, w=0.5, color="#c0392b")
    sa.text(720, g.ZF + 425, "warm supply jet", size=4.6, ha="left", color="#c0392b")
    sa.line(500, g.ZF + 60, T + 10, g.ZF + 60, w=0.5, color="#2a6f97")
    sa.text(520, g.ZF + 60, "return to heater", size=4.6, ha="left", color="#2a6f97")
    # service module internals (simplified, see BRD-004)
    sa.rect(-g.CH_R - 6, Z0 + T, 6, He - 2 * T, w="thin", fill=FILLS["wood"])
    sa.rect(-g.CH_R + 10, g.ZF + 230, g.HEATER_CORE[1], g.HEATER_CORE[2], w="thin", fill=FILLS["hot"])
    sa.rect(-g.CH_R + 30, g.ZF + 140, 120, 25, w="thin", fill="#bbb")
    sa.rect(-g.SB + T + 2, g.ZF + 150, g.HRV_CORE[2], g.HRV_CORE[1], w="thin", hatch="----", fill=FILLS["plastic"])
    sa.leader(-g.CH_R + 90, g.ZF + 250, 22, 14, "heater core")
    sa.leader(-g.SB + 110, g.ZF + 330, 30, 13, "HRV core (see BRD-004/005)")
    sa.dim(T, g.ZF, T, g.ZF + g.Hi, -3.5, orient="v")
    sa.dim(T, g.Z0 + He, Le - T, g.Z0 + He, 4, text="1400 (internal)")
    # detail: wall build-up at 1:2
    d = sh.view(318, 150, 1 / 2, "DETAIL B - corner (1:2)", label_dy=72)
    S, E = g.SKIN, g.EPS
    d.rect(0, 0, 120, S, w="thin", fill=FILLS["hardboard"])
    d.rect(0, S, 120, E, w="thin", fill=FILLS["eps"], hatch="....")
    d.rect(0, T - S, 120, S, w="thin", fill=FILLS["hardboard"])
    d.rect(0, S, 38, E, w="thin", fill=FILLS["wood"], hatch="///")
    d.rect(0, T, S, 70, w="thin", fill=FILLS["hardboard"])
    d.rect(S, T, E, 70, w="thin", fill=FILLS["eps"], hatch="....")
    d.rect(S, T, E, 38, w="thin", fill=FILLS["wood"], hatch="///")
    d.rect(T - S, T, S, 70, w="thin", fill=FILLS["hardboard"])
    d.leader(60, S / 2, 6, -8, f"{g.SKIN:.0f} mm PVC ceiling panel (outer)")
    d.leader(80, T / 2, 10, -2, "50 mm EPS SD15, k = 0.036")
    d.leader(20, T / 2, -8, 10, "38x50 SA pine rail", ha="right")
    d.leader(90, T - S / 2, 8, 6, f"{g.SKIN:.0f} mm PVC ceiling panel, white,\nwashable (inner)")
    d.leader(T / 2, T + 20, -6, 14, "PU glue + 30 mm screws\n@150, sealed with silicone", ha="right")
    d.dim(0, 0, 0, T, -5, orient="v")
    notes(sh, 236, 140, [
        f"Sandwich panel U = {__import__('brooder.params', fromlist=['ENCL']).ENCL.U:.2f} W/m2K; envelope UA = {__import__('brooder.params', fromlist=['ENCL']).ENCL.UA:.1f} W/K incl. 15 % bridging.",
        "Chick space 1400 x 1000 x 500 = 1.4 m2 floor: 50 birds to day 21 (~34 kg/m2).",
        "Lid in two hinged halves; foam gasket strip on all lid edges.",
        "Supply slot 800 x 50 high on end wall, return slot 800 x 80 low,",
        "   both behind 12 mm welded mesh (airflow layout B, sim 05).",
        "PVC inner face is washable as supplied; seal all joints with silicone.",
        "Legs 50 x 76 pine; battery shelf 400 mm long between front legs.",
    ])
    return sh.save(OUT, pdf)


# ================================================================ D-03 ====
def panel_list():
    """Sandwich panels: (name, length, width, qty)."""
    Le, We, Hi, Wi, SB = g.Le, g.We, g.Hi, g.Wi, g.SB
    # the floor runs under the service module as one panel (1872 long)
    return [("Floor", Le + SB, We, 1), ("Lid half", Le // 2, We, 2), ("Long wall", Le, Hi, 2),
            ("End wall", Wi, Hi, 2), ("Svc top", SB, We, 1), ("Svc side", SB, Hi, 2),
            ("Svc outer end", Wi, Hi, 1)]


def nest(parts, SW, SH, kerf=4):
    """Guillotine packing, best-short-side-fit, parts may rotate. Returns a list
    of sheets, each a list of (name, x, y, w, h)."""
    items = []
    for name, a, b, q in parts:
        items += [(name, max(a, b), min(a, b))] * q
    items.sort(key=lambda t: -t[1] * t[2])
    sheets = []                                     # each: dict(free=[...], parts=[...])
    for name, L, W in items:
        best = None
        for si, sh in enumerate(sheets + [dict(free=[(0, 0, SW, SH)], parts=[])]):
            for fi, (fx, fy, fw, fh) in enumerate(sh["free"]):
                for (w, h) in ((L, W), (W, L)):
                    if w <= fw and h <= fh:
                        score = (si, min(fw - w, fh - h))
                        if best is None or score < best[0]:
                            best = (score, si, fi, w, h)
        _, si, fi, w, h = best
        if si == len(sheets):
            sheets.append(dict(free=[(0, 0, SW, SH)], parts=[]))
        sh = sheets[si]
        fx, fy, fw, fh = sh["free"].pop(fi)
        sh["parts"].append((name, fx, fy, w, h))
        rw, rh = fw - w - kerf, fh - h - kerf
        # split along the shorter leftover axis
        if rw * fh > fw * rh:
            if rw > 0: sh["free"].append((fx + w + kerf, fy, rw, fh))
            if rh > 0: sh["free"].append((fx, fy + h + kerf, w, rh))
        else:
            if rh > 0: sh["free"].append((fx, fy + h + kerf, fw, rh))
            if rw > 0: sh["free"].append((fx + w + kerf, fy, rw, h))
    return [s_["parts"] for s_ in sheets]


def pvc_strips(panels, stock=None, width=None, kerf=4):
    """PVC ceiling-panel skins. Each skin is made of strips laid along its long
    side; strips are packed first-fit-decreasing into stock lengths.
    Returns a list of stock lengths, each a list of (name, length)."""
    from brooder.params import ENCL
    stock = stock or ENCL.pvc_panel_len_mm
    width = width or ENCL.pvc_panel_w_mm
    pieces = []
    for n, a, b, q in panels:
        L, W = max(a, b), min(a, b)
        pieces += [(n, L)] * (math.ceil(W / width) * q)
    pieces.sort(key=lambda t: -t[1])
    bins = []
    for n, L in pieces:
        for bn in bins:
            if sum(x for _, x in bn) + kerf * len(bn) + L <= stock:
                bn.append((n, L))
                break
        else:
            bins.append([(n, L)])
    return bins


def cutting_data():
    panels = panel_list()
    skins = [(n, a, b, 2 * q) for n, a, b, q in panels]
    cores = [(n, a - 76, b - 76, q) for n, a, b, q in panels]
    pvc = pvc_strips(skins)
    eps = nest(cores, 2400, 1200)
    pine_m = sum(2 * (a + b) * q for _, a, b, q in panels) / 1000 * 1.1
    return panels, pvc, eps, pine_m


def sheet_03(pdf):
    from brooder.params import ENCL
    sh = Sheet("BRD-003", "Panel cutting layout and cutting list", "1:50 / 1:40", f"3/{N_SHEETS}")
    panels, pvc, eps, pine_m = cutting_data()
    cols = {"Floor": "#f4d6a4", "Lid half": "#cfe3c4", "Long wall": "#c8dcef", "End wall": "#e9c9df",
            "Svc top": "#f1e3a8", "Svc side": "#d9d2ef", "Svc outer end": "#f2c4bb"}
    x0, y0 = 30, 270
    k = 1 / 50
    sh.text(x0, y0 + 4, f"PVC CEILING-PANEL STRIPS ({ENCL.pvc_panel_w_mm} x {ENCL.skin_out_mm:.0f} mm, "
            f"{ENCL.pvc_panel_len_mm} mm lengths, 1:50)", fontsize=7, weight="bold")
    pitch = min(7.0, 118.0 / max(1, len(pvc)))
    for i, strips in enumerate(pvc):
        oy = y0 - 6 - i * pitch
        v = sh.view(x0 + 14, oy, k)
        v.rect(0, 0, ENCL.pvc_panel_len_mm, ENCL.pvc_panel_w_mm, w="thin", fill="#fafafa")
        x = 0
        for name, L in strips:
            v.rect(x, 0, L, ENCL.pvc_panel_w_mm, w=0.3, fill=cols[name])
            if L > 700:
                v.text(x + L / 2, 125, f"{name} {L}", size=3.6, dxf=False)
            x += L + 4
        sh.text(x0, oy + 1.2, f"P{i+1:02d}", fontsize=5)
    yb = y0 - 6 - len(pvc) * pitch - 8
    k = 1 / 40
    sh.text(x0, yb + 2, "EPS CORES (50 mm, SD15, 1:40)", fontsize=7, weight="bold")
    for i, parts in enumerate(eps):
        ox = x0 + i * 67
        oy = yb - 34
        v = sh.view(ox, oy, k)
        v.rect(0, 0, 2400, 1200, w="thin", fill="#fffdf4")
        for name, x, y, w, h in parts:
            v.rect(x, y, w, h, w=0.3, fill=cols[name])
            if w > 300 and h > 300:
                v.text(x + w / 2, y + h / 2, f"{name}\n{w}x{h}", size=4.2, dxf=False)
        sh.text(ox, oy - 3.5, f"EPS board {i+1}: 2400 x 1200 x 50", fontsize=5)
    rows = [["Panel", "L x W (mm)", "Qty", "Skins", "EPS core", "Pine rail (m)"]]
    for n, a, b, q in panels:
        rows.append([n, f"{a} x {b}", q, 2 * q, f"{a-76} x {b-76}", f"{2*(a+b)*q/1000:.1f}"])
    rows.append(["Totals", "", sum(p[3] for p in panels), sum(2 * p[3] for p in panels), "",
                 f"{pine_m:.1f} incl. 10 %"])
    sh.table(236, 282, [36, 26, 10, 12, 26, 26], rows)
    used_pvc = sum(L for bn in pvc for _, L in bn) * ENCL.pvc_panel_w_mm / 1e6
    stock_m2 = len(pvc) * ENCL.pvc_panel_len_mm * ENCL.pvc_panel_w_mm / 1e6
    used_eps = sum(w * h for s in eps for _, _, _, w, h in s) / 1e6
    notes(sh, 236, 230, [
        f"PVC panels: {len(pvc)} lengths, {used_pvc:.1f} m2 used of {stock_m2:.1f} m2 ({100*used_pvc/stock_m2:.0f} %).",
        f"EPS 50 mm: {len(eps)} boards, {used_eps:.1f} m2 used of {len(eps)*2.88:.1f} m2.",
        f"SA pine 38 x 50: {pine_m:.0f} m incl. 10 % waste; legs 4 x 50 x 76 x 400.",
        "Strips run along the long side of each skin, tongue-and-groove joints",
        "   glued; inner and outer strip joints staggered by half a width.",
        "Cut EPS 76 mm smaller than the skin: 38 mm pine rail on every edge.",
        "Keep PVC >= 100 mm from the heater core; 6 mm plywood lines that bay.",
        "Offcuts: battery shelf, mesh guards, HRV duct collars.",
        "Kerf 4 mm. PVC strips packed first-fit; EPS by guillotine nesting (cad/drawings.py).",
    ])
    return sh.save(OUT, pdf)


# ================================================================ D-04 ====
def sheet_04(pdf):
    sh = Sheet("BRD-004", "Service module - air handling", "1:5, 1:10", f"4/{N_SHEETS}")
    T, Z0, ZF, He, SB = g.T, g.Z0, g.ZF, g.He, g.SB
    # SECTION C-C: x-z through the module centre line, 1:5
    v = sh.view(110, -42, 1 / 5, "SECTION C-C through module centre (1:5)", label_dy=Z0 / 5 + 136)
    x_out = -SB
    wall_section(v, x_out, Z0, SB + 220)                                  # floor
    wall_section(v, x_out, Z0 + He - T, SB + 220)                         # top
    wall_section(v, x_out, Z0 + T, He - 2 * T, horizontal=False)          # outer end
    wall_section(v, 0, Z0 + T, He - 2 * T, horizontal=False)              # shared wall
    # partition
    xp = -g.CH_R - 6
    v.rect(xp, ZF, 6, g.Hi, w="thin", fill=FILLS["wood"], hatch="///")
    # openings in the shared wall
    sup, ret = g.SUPPLY, g.RETURN
    v.rect(0, ZF + sup["z0"], T, sup["z1"] - sup["z0"], w="thin", fill=FILLS["hot"])
    v.rect(0, ZF + ret["z0"], T, ret["z1"] - ret["z0"], w="thin", fill=FILLS["cold"])
    v.line(T, ZF + ret["z0"], T, ZF + ret["z1"], w=0.6, ls=(0, (1, 1)))        # mesh guard
    # chamber R: filter (horizontal), fan (blowing up), heater core, top plenum
    xr0, xr1 = -g.CH_R, 0
    zf = ZF + 130
    v.rect(xr0 + 5, zf, g.CH_R - 10, g.FILTER[2], w="thin", fill="#eee", hatch="xxxx")
    v.rect(xr0 + 5, zf + 20, g.CH_R - 10, 8, w="thin", fill="#bbb")
    zfan = ZF + 190
    v.rect(xr0 + (g.CH_R - 120) / 2, zfan, 120, 25, w="thin", fill="#cfcfcf")
    v.text((xr0 + xr1) / 2, zfan + 12, "F1 120 mm", size=4.6)
    zhx = ZF + 270
    hx = g.HEATER_CORE
    v.rect(xr0 + (g.CH_R - hx[1]) / 2, zhx, hx[1], hx[2], w="thin", fill=FILLS["hot"], hatch="||||")
    v.text((xr0 + xr1) / 2, zhx + hx[2] + 12, "HX1 heater core 200x160x40", size=4.6)
    v.circle(xr0 + 20, zhx + 20, 8, w="thin", fill="#c0392b")
    v.circle(xr1 - 20, zhx + 20, 8, w="thin", fill="#2a6f97")
    # air path arrows (chamber R)
    def arrow(pts, col):
        for a, b in zip(pts[:-1], pts[1:]):
            v.line(a[0], a[1], b[0], b[1], w=0.55, color=col)
        a, b = pts[-2], pts[-1]
        ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
        P = v.P(*b)
        v._arrow(P, ang)
    arrow([(T + 60, ZF + 55), (-60, ZF + 55), (-60, zf - 5)], "#2a6f97")
    arrow([(-90, zhx + 60), (-90, ZF + sup["z0"] + 20), (T + 80, ZF + sup["z0"] + 25)], "#c0392b")
    # chamber S: HRV core with fresh air downward, stale air across (into page)
    xs0 = -SB + T
    core = g.HRV_CORE
    zc = ZF + 160
    v.rect(xs0 + (g.CH_S - core[2]) / 2, zc, core[2], core[1], w="thin", fill=FILLS["plastic"], hatch="----")
    v.text(xs0 + g.CH_S / 2, zc + core[1] / 2, "HRV\ncore", size=4.6)
    v.circle(xs0 + g.CH_S / 2, Z0 + He + 50, 40, w="thin", fill="#ddd")          # F4 fresh fan on top
    v.text(xs0 + g.CH_S / 2, Z0 + He + 50, "F4", size=4.6)
    arrow([(xs0 + g.CH_S / 2, Z0 + He + 5), (xs0 + g.CH_S / 2, zc + core[1] + 5)], "#3a8f5c")
    arrow([(xs0 + g.CH_S / 2, zc - 5), (xs0 + g.CH_S / 2, ZF + 40), (-g.CH_R + 30, ZF + 40), (-g.CH_R + 30, zf - 5)], "#3a8f5c")
    v.rect(xp, ZF + 10, 6, 60, w="thin", fill="white")                            # transfer opening
    # control box on the outer end
    cb = g.CONTROL_BOX
    v.rect(-SB - cb[2], Z0 + 330, cb[2], cb[1], fill=FILLS["plastic"])
    v.text(-SB - cb[2] / 2, Z0 + 405, "CB", size=5)
    # pump below the module, inside the leg frame
    v.rect(60, Z0 - 110, g.PUMP[0], g.PUMP[2], w="thin", fill="#9db7c9")
    v.text(115, Z0 - 65, "P1 pump (below floor)", size=4.6)
    v.leader(-60, zf + 10, 30, -4, "G3 pad filter 20 mm, slides out")
    v.leader(-g.CH_R / 2, ZF + 55, 22, -10, "return air from chick zone")
    v.leader(T + 40, ZF + sup["z0"] + 25, 14, 10, "supply slot 800 x 50 to brooder")
    v.leader(xs0 + 30, ZF + 40, -12, -6, "fresh air via transfer opening", ha="right")
    v.leader(xp + 3, ZF + 300, -14, 16, "6 mm ply partition", ha="right")
    v.dim(-SB, Z0 + He, 0, Z0 + He, 24)
    v.dim(xr0, Z0, xr1, Z0, -9, text=f"{g.CH_R}")
    v.dim(xs0, Z0, xp, Z0, -9, text=f"{g.CH_S}")
    v.dim(T + 100, ZF + sup["z0"], T + 100, ZF + sup["z1"], 4, orient="v")
    v.dim(T + 100, ZF + ret["z0"], T + 100, ZF + ret["z1"], 4, orient="v")
    v.dim(T + 100, ZF, T + 100, ZF + ret["z0"], 4, orient="v")
    # legend
    lx, ly = 236, 262
    sh.text(lx, ly + 5, "AIR STREAMS", fontsize=6.5, weight="bold")
    for i, (c, s_) in enumerate((("#2a6f97", "recirculation return (brooder -> filter -> F1)"),
                                  ("#c0392b", "heated supply (HX1 -> supply slot)"),
                                  ("#3a8f5c", "fresh air (F4 -> HRV -> chamber R)"),
                                  ("#7b5ea7", "stale exhaust (far-end grille -> duct -> HRV -> F5)"))):
        sh.ax.plot([lx, lx + 8], [ly - 4 * i, ly - 4 * i], color=c, lw=1.2)
        sh.text(lx + 10, ly - 4 * i, s_, fontsize=5.4, va="center")
    rows = [["Tag", "Item", "Specification"],
            ["F1", "Recirculation fan", "120 mm 12 V DC, PWM, ~90 m3/h free air"],
            ["F3", "Boost exhaust fan", "120 mm 12 V DC on far end wall, gravity shutter"],
            ["F4/F5", "HRV fans", "2 x 80 mm 12 V DC, PWM, 4-45 m3/h"],
            ["HX1", "Heater core", "used car heater matrix ~200x160x40, 16 mm spigots"],
            ["HRV", "Heat recovery core", "200x200x115 fluted PP, 16+16 layers (BRD-005)"],
            ["FLT", "Filter", "G3 polyester pad 160 x 170 x 20, washable"],
            ["P1", "Circulation pump", "12 V brushless DC, 5-8 W, hot-water rated"],
            ["CB", "Control box", "IP54 200x150x80: ESP32, MOSFET board, fuses"]]
    sh.table(236, 238, [14, 34, 110], rows)
    notes(sh, 236, 190, [
        "Air path layout B (sim 05): warm supply high, return low on the same end wall.",
        "Stale air leaves from the far end (top) so it sweeps the whole chick space.",
        "F4 and F5 run continuously at the CO2 minimum rate; F3 only opens for cooling.",
        "Partition and all internal joints sealed with silicone; module lid screwed.",
        "Heater-core hoses pass through the module floor in rubber grommets.",
        "Fans on 12 V DC from the control box; all wiring in conduit inside module.",
    ])
    # PLAN SECTION D-D at 1:10
    pv = sh.view(200, 168, 1 / 10, "SECTION D-D, plan at supply level (1:10)", label_dy=-5)
    pv.rect(-SB, 0, SB + 250, g.We, w="thin", fill=FILLS["eps"], alpha=0.4)
    pv.rect(-SB + T, T, SB - T, g.Wi, w="thin", fill="white")
    pv.rect(0, T, T, g.Wi, w="thin", fill=FILLS["eps"])
    pv.rect(0, (g.We - sup["w"]) / 2, T, sup["w"], w="thin", fill=FILLS["hot"])
    pv.rect(xp, T, 6, g.Wi, w="thin", fill=FILLS["wood"])
    pv.rect(xs0 + (g.CH_S - core[2]) / 2, g.We - T - 80 - core[0], core[2], core[0], w="thin", hatch="----")
    pv.circle(-SB + T + 60, g.We - T - 30, 25, w="thin")                         # duct in
    pv.text(-SB + T + 130, g.We - T - 30, "duct", size=4.5, ha="left")
    pv.circle(xs0 + g.CH_S / 2, T + 60, 40, w="thin", fill="#ddd")
    pv.text(xs0 + g.CH_S / 2, T + 60, "F5", size=4.5)
    pv.dim(0, (g.We - sup["w"]) / 2, 0, (g.We + sup["w"]) / 2, 8, orient="v")
    pv.dim(-SB, 0, 0, 0, -5)
    pv.section_mark(-SB / 2, -60, -SB / 2, g.We + 40, "C")
    return sh.save(OUT, pdf)


# ================================================================ D-05 ====
def sheet_05(pdf):
    sh = Sheet("BRD-005", "Heat recovery ventilator core - detail", "1:2", f"5/{N_SHEETS}")
    import json
    res = json.load(open(os.path.join(os.path.dirname(HERE), "sim", "results", "summary.json")))["04_hrv"]
    L, H = g.HRV_CORE[0], g.HRV_CORE[2]
    n = res["sheets_total"]
    p = sh.view(45, 150, 1 / 2, "PLAN - top layer (1:2)", label_dy=-6)
    p.rect(0, 0, L, L, fill=FILLS["plastic"])
    for i in range(0, L, 8):
        p.line(i, 0, i, L, w="xthin")
    p.dim(0, L, L, L, 5)
    p.dim(L, 0, L, L, 5, orient="v")
    p.text(L / 2, -12, "flutes of odd layers run N-S (fresh air)", size=5)
    e = sh.view(175, 150, 1 / 2, "ELEVATION - layer stack (1:2)", label_dy=-6)
    t = H / n
    for i in range(n):
        z = i * t
        if i % 2 == 0:
            e.rect(0, z, L, t, w="xthin", fill="#cfe3c4")
            for x in range(0, L, 8):
                e.line(x, z, x, z + t, w="xthin")
        else:
            e.rect(0, z, L, t, w="xthin", fill="#e9c9df")
    e.rect(-6, -6, L + 12, 6, fill="#888", w="thin")
    e.rect(-6, H, L + 12, 6, fill="#888", w="thin")
    e.dim(0, H + 6, L, H + 6, 5)
    e.dim(L + 6, -6, L + 6, H + 6, 6, orient="v")
    e.leader(L / 2, H + 3, 10, 14, "6 mm ply end plates, 4 x M5 threaded rod")
    e.leader(20, t * 2.5, -12, 0, "fresh-air layer (flutes visible)", ha="right")
    e.leader(20, t * 3.5, -12, -8, "stale-air layer (flutes into page)", ha="right")
    # schematic of the cross flow
    c = sh.view(70, 45, 1 / 4, None)
    sh.text(45, 112, "CROSS-FLOW PRINCIPLE (not to scale)", fontsize=6.5, weight="bold")
    c.poly([(0, 0), (L, 0), (L, L), (0, L)], fill="#f4f4f4", w="thin")
    for y in (40, 100, 160):
        c.line(-60, y, L + 60, y, w=0.6, color="#7b5ea7")
        c._arrow(c.P(L + 60, y), 0)
    for x in (40, 100, 160):
        c.line(x, L + 60, x, -60, w=0.6, color="#3a8f5c")
        c._arrow(c.P(x, -60), 270)
    c.text(-70, L + 20, "stale air in, ~32 C", size=5, ha="left", color="#7b5ea7")
    c.text(L + 60, -40, "fresh air out, pre-warmed", size=5, ha="left", color="#3a8f5c")
    perf = [["Flow", "Effectiveness", "Pressure drop", "Re"]]
    for k_, v_ in res.items():
        if k_.startswith("at_"):
            perf.append([k_[3:].replace("m3h", " m3/h"), f"{v_['eff_pct']:.0f} %", f"{v_['dp_Pa']:.1f} Pa", f"{v_['Re']}"])
    sh.table(236, 120, [30, 34, 34, 20], perf)
    notes(sh, 236, 95, [
        f"Core: {n} sheets of 4 mm fluted polypropylene (Correx), {L} x {L} mm, alternate",
        "   sheets turned 90 deg; heat transfer area ~%.2f m2." % res["area_m2"],
        "Bond sheets at the edges only with hot-melt; seal the four corners with silicone.",
        "Polypropylene resists ammonia and washing; remove core monthly and rinse.",
        "Condensate may form on the fresh side in cold weather: 1 % fall to drain hole.",
        "Performance from sim 04 (epsilon-NTU, cross-flow, both streams unmixed).",
    ])
    return sh.save(OUT, pdf)


# ================================================================ D-06 ====
def sheet_06(pdf):
    sh = Sheet("BRD-006", "Thermal store on firebox, with beeswax PCM", "1:10, 1:4", f"6/{N_SHEETS}")
    ID, L, OD, OL = g.TANK_ID, g.TANK_L, g.TANK_OD, g.TANK_OL
    ins, fb, fi = g.INS, g.FB_EXT, g.FB_IN
    cz = g.STORE_CZ
    # LONGITUDINAL SECTION E-E (x along the store, z up), 1:10, origin at ground / store centre
    v = sh.view(100, 150, 1 / 10, "LONGITUDINAL SECTION E-E (1:10)", label_dy=-15)
    v.rect(-fb["L"] / 2, 0, fb["L"], fb["H"], fill="#d9a07a", hatch="////", w="thin")       # brickwork
    v.rect(-fi["L"] / 2, 60, fi["L"], fi["H"] - 60, fill="#4a4a4a", w="thin")               # fire chamber
    for x in range(int(-fi["L"] / 2) + 40, int(fi["L"] / 2) - 40, 60):
        v.rect(x, 110, 20, 20, fill="#999", w="xthin")                                       # firebars
    v.rect(-fb["L"] / 2 - 8, 70, 8, g.DOOR[1], fill="#666", w="thin")                         # door
    fx = OL / 2 + 30                                                                         # flue clear of the store
    v.rect(fi["L"] / 2, 200, fx + g.FLUE_D - fi["L"] / 2, g.FLUE_D, fill="#777", w="thin")    # flue stub through end wall
    v.rect(fx, 200, g.FLUE_D, 1100, fill="#777", w="thin")                                    # flue riser (cut)
    v.line(fx, 450, fx + g.FLUE_D, 500, w="thick")                                            # damper
    # store: insulation above the springing line, bare shell over the firebox
    v.rect(-OL / 2, cz, OL, OD / 2, fill=FILLS["insul"], hatch="////", w="thin")
    v.rect(-OL / 2, cz - ID / 2 + 40, ins, ID / 2 - 40, fill=FILLS["insul"], hatch="////", w="thin")
    v.rect(OL / 2 - ins, cz - ID / 2 + 40, ins, ID / 2 - 40, fill=FILLS["insul"], hatch="////", w="thin")
    v.rect(-L / 2 - 3, cz - ID / 2 - 3, L + 6, ID + 6, fill=FILLS["steel"], w="thick")
    v.rect(-L / 2, cz - ID / 2, L, ID, fill=FILLS["water"], w="thin")
    for (y, z) in g.capsule_positions():
        if abs(y) < 30:
            v.rect(-g.CAP_L / 2, cz + z - g.CAP_D / 2, g.CAP_L, g.CAP_D, fill=FILLS["wax"], w="thin")
    v.rect(-g.CAP_L / 2 - 20, cz + 30, 10, 140, w="thin", fill="#999")
    v.rect(g.CAP_L / 2 + 10, cz + 30, 10, 140, w="thin", fill="#999")
    ports = [("P1", -L / 2, cz + 150, "flow to brooder HX1, 15 mm"),
             ("P2", L / 2, cz - 120, "return from brooder HX1, 15 mm"),
             ("P3", L / 2, cz + 150, "solar flow in from header, 15 mm"),
             ("P4", 0, cz + ID / 2, "open vent / fill, 22 mm"),
             ("P5", -L / 2, cz, "TT1 sensor pocket"),
             ("P6", -L / 2, cz - 120, "solar return to collector (P2 pump), 15 mm"),
             ("P7", L / 2, cz - 170, "drain, 15 mm")]
    for tag, x, z, _ in ports:
        if tag == "P4":
            v.rect(-11, cz + ID / 2, 22, OD / 2 - ID / 2 + 300, w="thin", fill=FILLS["steel"])
            v.leader(0, cz + OD / 2 + 250, 8, 4, tag, balloon=True)
            continue
        sgn = 1 if x > 0 else -1
        v.rect(x if sgn > 0 else x - (OL - L) / 2 - 60, z - 10, (OL - L) / 2 + 60, 20, w="thin", fill=FILLS["steel"])
        v.leader(x + sgn * ((OL - L) / 2 + 60), z, sgn * 7, 0, tag, balloon=True)
    v.line(-fb["L"] / 2 - 300, 0, fb["L"] / 2 + 300, 0, w="thin")
    v.dim(-L / 2, cz + OD / 2, L / 2, cz + OD / 2, 38)
    v.dim(-fb["L"] / 2, 0, fb["L"] / 2, 0, -8)
    v.dim(fb["L"] / 2, 0, fb["L"] / 2, cz, 22, orient="v")
    v.dim(fb["L"] / 2, 0, fb["L"] / 2, fb["H"], 12, orient="v")
    v.leader(-200, cz + 125, -14, 22, f"{g.N_CAPS} PCM capsules (beeswax)", ha="right")
    v.leader(-fb["L"] / 2 - 4, 170, -8, -8, "fire door 220x200", ha="right")
    v.leader(0, 120, 0, -12, "cast-iron firebars on bricks")
    v.leader(fx + g.FLUE_D, 475, 10, 4, "damper; 100 mm flue to 1.5 m\nwith spark arrestor")
    v.leader(-300, cz - ID / 2, -16, -16, f"{STORE.shell_mm:.0f} mm mild-steel shell, bare over the fire", ha="right")
    v.section_mark(250, -60, 250, cz + OD / 2 + 160, "F")
    # CROSS SECTION F-F, 1:5
    c = sh.view(300, 150, 1 / 10, "CROSS SECTION F-F (1:10)", label_dy=-15)
    c.rect(-fb["W"] / 2, 0, fb["W"], fb["H"], fill="#d9a07a", hatch="////", w="thin")
    c.rect(-fi["W"] / 2, 60, fi["W"], fi["H"] - 60, fill="#4a4a4a", w="thin")
    c.rect(-fi["W"] / 2, 110, fi["W"], 20, fill="#999", w="xthin")
    import numpy as _np
    ang = _np.linspace(-15, 195, 60)
    ring_o = [(OD / 2 * math.cos(math.radians(t)), cz + OD / 2 * math.sin(math.radians(t))) for t in ang]
    ring_i = [((ID / 2 + 3) * math.cos(math.radians(t)), cz + (ID / 2 + 3) * math.sin(math.radians(t))) for t in ang[::-1]]
    c.poly(ring_o + ring_i, fill=FILLS["insul"], hatch="////", w="thin")
    c.circle(0, cz, ID / 2 + 3, fill=FILLS["steel"])
    c.circle(0, cz, ID / 2, fill=FILLS["water"], w="thin")
    for (y, z) in g.capsule_positions():
        c.circle(y, cz + z, g.CAP_D / 2, fill=FILLS["wax"], w="thin")
    # removable insulation plug shown dashed (in place when not firing)
    c.rect(-fi["W"] / 2 + 10, 140, fi["W"] - 20, cz - ID / 2 - 150, w="thin", ls="--")
    c.dim(-fb["W"] / 2, 0, fb["W"] / 2, 0, -6)
    c.dim(-OD / 2, cz + OD / 2, OD / 2, cz + OD / 2, 6)
    c.leader(0, cz + ID / 2 + ins / 2, 10, 16, f"{ins} mm glass wool + Al cladding")
    c.leader(0, 200, 16, -6, "mineral-wool plug (dashed),\nin place when not firing")
    c.leader(-fb["W"] / 2 + 50, 300, -10, -10, "half-brick walls", ha="right")
    # capsule detail 1:2 (broken)
    d = sh.view(130, 44, 1 / 4, "PCM CAPSULE DETAIL (1:4, broken view)", label_dy=-12)
    od, wt = g.CAP_D, STORE.capsule_wall_mm
    for x0, ln in ((0, 120), (180, 120)):
        d.rect(x0, -od / 2, ln, od, fill=FILLS["steel"], w="thin")
        d.rect(x0, -od / 2 + wt, ln, od - 2 * wt, fill=FILLS["wax"], w="thin")
    d.rect(0, od / 2 - wt - 6, 300, 6, fill="white", w="xthin")
    d.rect(-10, -od / 2 - 2, 10, od + 4, fill="#888", w="thin")
    d.rect(300, -od / 2 - 2, 10, od + 4, fill="#888", w="thin")
    d.line(140, -od / 2 - 8, 160, od / 2 + 8, w="thin")
    d.line(148, -od / 2 - 8, 168, od / 2 + 8, w="thin")
    d.leader(60, 0, -6, -10, f"beeswax {STORE.pcm_kg/g.N_CAPS:.1f} kg per capsule, cast molten", ha="right")
    d.leader(250, od / 2 - wt - 3, 6, 8, "10 % air gap for expansion")
    d.dim(-10, od / 2 + 2, 310, od / 2 + 2, 10, text=f"{g.CAP_L:.0f}")
    rows = [["Port", "Duty"]] + [[t, s_] for t, _, _, s_ in ports]
    sh.table(236, 124, [14, 100], rows)
    notes(sh, 24, 120, [
        f"Water {STORE.tank_L:.0f} L; PCM {STORE.pcm_kg:.0f} kg beeswax in {g.N_CAPS} sealed PP-R capsules in the upper half.",
        f"Shell {STORE.shell_mm:.0f} mm black mild steel, welded. Do NOT use galvanised steel over a fire",
        "   (zinc fumes). Inside: no coating; fill with rain or soft water + inhibitor.",
        "Open-vented, non-pressurised: never fit a stop valve on P4.",
        "Firing: open plug and damper, small dry-wood fire, stop when TT1 reaches 75 C.",
        "   Typical use 3-4 kg of wood per firing (sim 02). Keep capsules above the",
        "   fire-side water; PP-R is rated to 95 C, the open vent limits water to 100 C.",
        "Not firing: damper shut, door shut, mineral-wool plug in the chamber.",
        f"Store heat-loss coefficient ~{STORE.UA_loss:.1f} W/K (plug in place).",
        "No electric element: PV runs controls, fans and pumps only.",
    ])
    return sh.save(OUT, pdf)


# ================================================================ D-07 ====
def sheet_07(pdf):
    sh = Sheet("BRD-007", "Collector, header and stand", "1:20", f"7/{N_SHEETS}")
    k = 1 / 20
    s = sh.view(60, 120, k, "SIDE ELEVATION, looking east (1:20)", label_dy=-10)
    collector_side(s, dims=True)
    s.line(-700, 0, g.TUBE_DY + 600, 0, w="thin")
    f = sh.view(205, 120, k, "FRONT ELEVATION, looking south (1:20)", label_dy=-10)
    W = g.STAND_W
    th = math.radians(g.TILT)
    zt = g.HEADER_CZ
    f.rect(-g.HEADER_L / 2, zt - g.HEADER_OD / 2, g.HEADER_L, g.HEADER_OD, fill=FILLS["insul"])
    z_bot = zt - g.HEADER_OD / 2 - g.TUBE_FREE * math.sin(th) * 0.95
    for i in range(g.N_TUBES):
        x = (i - (g.N_TUBES - 1) / 2) * g.PITCH
        f.rect(x - g.TUBE_D / 2, z_bot, g.TUBE_D, zt - g.HEADER_OD / 2 - z_bot, w="thin", fill=FILLS["glass"])
    for x in (-W / 2, W / 2 - g.ANGLE[0]):
        f.rect(x, 0, g.ANGLE[0], zt - g.HEADER_OD / 2, fill=FILLS["steel"], w="thin")
    f.rect(-W / 2, z_bot - 50, W, 40, fill="#999", w="thin")
    f.rect(-W / 2 - 100, 0, W + 200, g.ANGLE[0], fill=FILLS["steel"], w="thin")
    f.line(-W / 2, 50, W / 2, z_bot - 60, w="thin")
    f.line(-900, 0, 900, 0, w="thin")
    for x, lab in ((-g.HEADER_L / 2, "solar return in (P2)"), (g.HEADER_L / 2, "solar flow out")):
        f.rect(x - (60 if x < 0 else 0), zt - 8, 60, 16, fill=FILLS["steel"], w="thin")
    f.leader(-g.HEADER_L / 2 - 60, zt, -6, 10, "return from store\n(pumped, low end)", ha="right")
    f.leader(g.HEADER_L / 2 + 60, zt, 6, 10, "flow to store\n(high end)")
    f.dim(-W / 2, 0, W / 2, 0, -7)
    f.dim(-g.HEADER_L / 2, zt + g.HEADER_OD / 2, g.HEADER_L / 2, zt + g.HEADER_OD / 2, 5)
    f.dim(W / 2, 0, W / 2, zt, 14, orient="v")
    rows = [["Mark", "Member", "Section", "Length", "Qty"],
            ["S1", "Rear post", "25x25x3 angle", f"{g.HEADER_CZ - g.HEADER_OD / 2 - 10:.0f}", 2],
            ["S2", "Inclined rail", "25x25x3 angle", f"{g.TUBE_L - 60:.0f}", 2],
            ["S3", "Front post", "25x25x3 angle", "300", 2],
            ["S4", "Ground rail", "25x25x3 angle", f"{g.TUBE_DY + 450:.0f}", 2],
            ["S5", "Cross ties (x3)", "25x25x3 angle", f"{W:.0f}", 3],
            ["S6", "Diagonal brace", "25x25x3 angle", "1000", 2],
            ["S7", "Header saddles", "25x25x3 angle", "200", 2],
            ["S8", "Tube cup rail", "25x25x3 + 12 PP cups", f"{W:.0f}", 1]]
    tot = sum(float(r[3]) * r[4] for r in rows[1:]) / 1000
    rows.append(["", "Total angle", "", f"{tot:.1f} m", ""])
    sh.table(236, 282, [12, 36, 42, 20, 10], rows)
    notes(sh, 236, 150, [
        f"Tilt {g.TILT:.0f} deg, facing true north. The store is on the ground (BRD-006), so",
        "   the collector loop is circulated by the 12 V pump P2.",
        f"Header: 76 mm steel pipe, {STORE.n_tubes} x 58 mm sockets with silicone seals, 50 mm",
        "   insulation, auto air vent at the high end; fall 1:50 to the flow outlet.",
        "P2 runs when header TT5 is 6 K above store TT1, stops at 2 K (controller).",
        "Welded mild-steel angle, red oxide + two coats enamel; 4 concrete pads.",
        "Tube lower ends sit in PP cups; no load on the glass at the seals.",
        "Keep the stand free of shade 08:00-16:00 (check June sun path on site).",
    ])
    return sh.save(OUT, pdf)


# ================================================================ D-08 ====
def sheet_08(pdf):
    sh = Sheet("BRD-008", "Hydraulic and air flow schematic (P&ID)", "NTS", f"8/{N_SHEETS}")
    ax = sh.ax
    from matplotlib.patches import Rectangle as R, Circle as Ci, FancyBboxPatch as FB
    def box(x, y, w, h, label, fc="#fff", fs=6, hatch=None):
        ax.add_patch(FB((x, y), w, h, boxstyle="round,pad=0.6", fc=fc, ec=INK, lw=0.6, hatch=hatch))
        if label:
            ax.text(x + w / 2, y + h / 2, label, ha="center", va="center", fontsize=fs)
    def pipe(pts, col="#c0392b", lw=1.2, arrow=True):
        xs, ys = zip(*pts)
        ax.plot(xs, ys, color=col, lw=lw, solid_capstyle="round")
        if arrow:
            (x1, y1), (x2, y2) = pts[-2], pts[-1]
            ax.annotate("", xy=((x1 + x2) / 2 + (x2 - x1) * 0.05, (y1 + y2) / 2 + (y2 - y1) * 0.05),
                        xytext=((x1 + x2) / 2, (y1 + y2) / 2), arrowprops=dict(arrowstyle="-|>", color=col, lw=lw))
    def inst(x, y, tag):
        ax.add_patch(Ci((x, y), 4, fc="white", ec=INK, lw=0.6))
        ax.text(x, y, tag, ha="center", va="center", fontsize=4.6)
    def pump(x, y, tag):
        ax.add_patch(Ci((x, y), 5, fc="white", ec=INK, lw=0.7))
        ax.plot([x - 3, x + 4], [y - 3, y], color=INK, lw=0.6); ax.plot([x - 3, x + 4], [y + 3, y], color=INK, lw=0.6)
        ax.text(x + 7, y, tag, fontsize=5, va="center")
    # collector and header (top left)
    box(30, 272, 44, 5, "", FILLS["insul"])
    for i in range(7):
        ax.add_patch(R((32 + i * 6, 232), 4, 38, fc=FILLS["glass"], ec=INK, lw=0.4))
    ax.text(52, 228, f"SC1 collector, {g.N_TUBES} x 58/1800 tubes, {STORE.aperture_m2:.2f} m2,\nheader on top, auto air vent", ha="center", va="top", fontsize=5.2)
    inst(80, 281, "TT5")
    # store on firebox
    box(30, 178, 60, 28, f"TK1 thermal store\n{STORE.tank_L:.0f} L water + {STORE.pcm_kg:.0f} kg beeswax\nopen-vented, at ground level", FILLS["water"])
    for i in range(4):
        ax.add_patch(R((36 + i * 12, 199), 9, 4, fc=FILLS["wax"], ec=INK, lw=0.3))
    box(38, 160, 44, 12, "FB1 brick firebox (firewood back-up)\ndoor, damper, removable plug", "#e7b99a", fs=4.8)
    ax.plot([70, 70], [207, 222], color=INK, lw=0.8)
    ax.text(72, 219, "P4 open vent / fill", fontsize=5)
    inst(25, 192, "TT1")
    # solar loop (orange): store low -> P2 -> header; header -> store top
    pipe([(30, 182), (16, 182), (16, 274.5), (29.4, 274.5)], col="#e07a1f")
    pump(16, 215, "P2 12 V")
    ax.plot([12, 20], [240, 240], color=INK, lw=0.8); ax.text(22, 240, "NRV2", fontsize=4.6, va="center")
    pipe([(74.6, 274.5), (82, 274.5), (82, 206.6)], col="#e07a1f")
    ax.text(84, 250, "solar flow\n(~4 m)", fontsize=5)
    # brooder loop (red/blue)
    pipe([(90.6, 200), (175, 200)])
    ax.text(130, 203, "flow, 15 mm PEX insulated", fontsize=5, ha="center")
    inst(160, 205, "TT2")
    ax.plot([140, 140], [197, 203], color=INK, lw=0.6); ax.text(140, 193, "V1", fontsize=4.6, ha="center")
    box(175, 185, 40, 30, "HX1 heater core\nwater -> air", FILLS["hot"])
    pipe([(215, 192), (235, 192), (235, 150), (110, 150), (110, 183), (90.6, 183)], col="#2a6f97")
    pump(180, 150, "P1 12 V")
    ax.plot([150, 150], [146, 154], color=INK, lw=0.8); ax.text(150, 141, "NRV1", fontsize=4.6, ha="center")
    ax.plot([120, 120], [146, 154], color=INK, lw=0.6); ax.text(120, 141, "V2", fontsize=4.6, ha="center")
    # air side
    box(265, 175, 60, 55, "BROODER\n1.4 x 1.0 x 0.5 m\n50 chicks", "#fbf3e4", fs=6.5)
    inst(318, 222, "TT3"); inst(318, 211, "MT1"); inst(318, 200, "AT1")
    pipe([(215, 210), (265, 210)], col="#c0392b")
    ax.text(240, 213, "supply air (F1)", fontsize=5, ha="center")
    pipe([(265, 182), (226, 182), (226, 188)], col="#2a6f97")
    ax.text(246, 178, "return air + filter", fontsize=5, ha="center")
    box(265, 110, 60, 30, "HRV core\n50-80 % effective", FILLS["plastic"])
    pipe([(325, 200), (345, 200), (345, 125), (325, 125)], col="#7b5ea7")
    ax.text(347, 160, "stale air\n(far-end grille,\n50 mm duct)", fontsize=4.8)
    pipe([(265, 125), (240, 125)], col="#7b5ea7")
    ax.text(236, 125, "F5 -> outside", fontsize=5, ha="right", va="center")
    pipe([(295, 90), (295, 110)], col="#3a8f5c")
    ax.text(295, 86, "F4 <- outside air", fontsize=5, ha="center", va="top")
    pipe([(295, 140), (295, 160), (231, 160), (231, 182)], col="#3a8f5c")
    ax.text(262, 163, "pre-warmed fresh air -> return", fontsize=4.8, ha="center")
    pipe([(325, 215), (360, 215)], col="#7b5ea7")
    ax.text(362, 215, "F3 boost exhaust", fontsize=5, va="center")
    legend = [["Tag", "Description"], ["TT1", "DS18B20, store mid-height"], ["TT2", "DS18B20, flow to HX1"],
              ["TT5", "DS18B20, collector header"], ["TT3 / MT1", "SHT31, chick-level air T and RH"],
              ["AT1", "MQ-137 NH3 (indicative)"], ["V1, V2", "15 mm isolating ball valves"],
              ["NRV1, NRV2", "non-return valves (stop reverse thermosiphon at night)"],
              ["P1", "12 V pump, brooder loop, on with heat call"],
              ["P2", "12 V pump, solar loop, header - store > 6 K"]]
    sh.table(30, 128, [24, 80], legend)
    notes(sh, 236, 96, [
        "No electric heating element. Heat comes from the collector and, when needed, firewood.",
        "NRV2 stops the cold store water rising into the header at night.",
        "Store is open-vented to atmosphere: water cannot exceed 100 C.",
        "Air colours as BRD-004. Tags follow ISA 5.1 style (TT temperature, MT moisture).",
    ])
    return sh.save(OUT, pdf)


# ================================================================ D-09 ====
def sheet_09(pdf):
    sh = Sheet("BRD-009", "Electrical single-line and control I/O", "NTS", f"9/{N_SHEETS}")
    ax = sh.ax
    from matplotlib.patches import FancyBboxPatch as FB
    def box(x, y, w, h, label, fc="#fff", fs=5.8):
        ax.add_patch(FB((x, y), w, h, boxstyle="round,pad=0.5", fc=fc, ec=INK, lw=0.6))
        ax.text(x + w / 2, y + h / 2, label, ha="center", va="center", fontsize=fs)
    def wire(pts, col=INK, lw=0.9, ls="-"):
        xs, ys = zip(*pts)
        ax.plot(xs, ys, color=col, lw=lw, ls=ls)
    def fuse(x, y, label, vert=False):
        if vert:
            ax.add_patch(plt_rect(x - 1.5, y - 3, 3, 6))
        else:
            ax.add_patch(plt_rect(x - 3, y - 1.5, 6, 3))
        ax.text(x, y + (0 if vert else 3.3), label, fontsize=4.6, ha="center", va="bottom" if not vert else "center")
    from matplotlib.patches import Rectangle
    plt_rect = lambda x, y, w, h: Rectangle((x, y), w, h, fc="white", ec=INK, lw=0.6)
    box(28, 240, 40, 20, f"PV1\n{ELEC.pv_Wp:.0f} W mono\n12 V class", FILLS["pv"])
    ax.texts[-1].set_color("white")
    wire([(68, 250), (95, 250)], "#c0392b", 1.2); fuse(80, 250, "Q1 16 A DC MCB")
    box(95, 238, 44, 24, "CC1 charge controller\n20 A PWM\nPV | BAT | LOAD", "#eef3f7")
    wire([(117, 238), (117, 215)], "#c0392b", 1.2); fuse(117, 226, "F0 30 A", vert=True)
    box(97, 195, 40, 20, f"BT1 battery\n12 V {ELEC.batt_Ah:.0f} Ah AGM", "#666")
    ax.texts[-1].set_color("white")
    wire([(139, 250), (175, 250)], "#c0392b", 1.2)
    ax.text(157, 252.5, "LOAD (12 V bus)", fontsize=5, ha="center")
    wire([(175, 270), (175, 120)], "#c0392b", 1.6)
    loads = [("F1", "1 A", "ESP32 + buck 5 V/3.3 V, sensors"),
             ("F2", "3 A", "fans F1, F3, F4, F5 via MOSFET PWM"),
             ("F3", "2 A", "pump P1 (brooder loop) via MOSFET"),
             ("F4", "2 A", "pump P2 (solar loop) via MOSFET"),
             ("F5", "1 A", "LED lamp 3 W via MOSFET (RTC schedule)")]
    for i, (f_, a_, s_) in enumerate(loads):
        y = 262 - i * 22
        wire([(175, y), (200, y)], "#c0392b")
        fuse(188, y, f"{f_} {a_}")
        box(200, y - 7, 70, 14, s_, fs=5.2)
    # ESP32 I/O
    box(290, 150, 60, 115, "", "#f7f7f7")
    ax.text(320, 260, "ESP32 controller (CB)", fontsize=6.3, weight="bold", ha="center")
    io = [("GPIO4", "1-Wire: TT1, TT2, TT4, TT5 (DS18B20)"), ("I2C 21/22", "SHT31 TT3/MT1, DS3231 RTC, INA219"),
          ("ADC34", "MQ-137 NH3 (AT1)"), ("ADC35", "battery voltage divider"),
          ("PWM 25", "F1 recirculation fan"), ("PWM 26", "F4/F5 HRV fans"), ("PWM 27", "F3 boost fan"),
          ("GPIO16", "P1 pump MOSFET"), ("GPIO17", "LED MOSFET"), ("GPIO18", "P2 solar pump MOSFET"),
          ("GPIO19", "buzzer / alarm LED"), ("Wi-Fi", "data log + alerts (optional)")]
    for i, (pin, s_) in enumerate(io):
        y = 252 - i * 8.2
        ax.text(294, y, pin, fontsize=5, weight="bold", va="center")
        ax.text(313, y, s_, fontsize=4.9, va="center")
    wire([(270, 254), (290, 254)])
    ax.text(30, 160, "CONTROL LOGIC (summary)", fontsize=6.5, weight="bold")
    logic = [
        "Heat call: T(chick) < Tset(day) - 0.5 K -> P1 + F1 on; off at Tset + 0.3 K.",
        "Tset(day): 36 C day 0, -1 C/day to 30 C day 6, 28 C day 14, 26 C day 21.",
        "Ventilation: F4/F5 at CO2-minimum rate for bird age; ramp to 120 m3/h",
        "   and open F3 between Tset + 0.5 K and Tset + 2 K (cooling).",
        "Solar loop: P2 on when TT5 - TT1 > 6 K, off below 2 K; off if TT1 > 90 C.",
        "Light: 23L:1D days 0-3, ramp to 20L:4D by day 7, 18L:6D from day 8 (RTC).",
        "Alarms: T(chick) < Tset - 2 K, TT1 < 45 C at 17:00 or 05:00 (light the fire),",
        "   NH3 high, battery < 11.8 V.",
    ]
    for i, s_ in enumerate(logic):
        ax.text(30, 154 - i * 4.6, s_, fontsize=5.3)
    rows = [["Load", "W", "h/day (day 1)", "Wh/day"],
            ["Controller + sensors", f"{ELEC.ctrl_W}", "24", f"{ELEC.ctrl_W*24:.0f}"],
            ["HRV fans F4+F5", f"{2*ELEC.fan_hrv_W}", "24", f"{2*ELEC.fan_hrv_W*24:.0f}"],
            ["Pump P1 + fan F1", f"{ELEC.pump_W + ELEC.fan_recirc_W}", "~11", f"{(ELEC.pump_W + ELEC.fan_recirc_W)*11:.0f}"],
            ["Solar pump P2", f"{ELEC.loop_pump_W}", "~7", f"{ELEC.loop_pump_W*7:.0f}"],
            ["LED lamp", f"{ELEC.led_W}", "23", f"{ELEC.led_W*23:.0f}"]]
    tot = sum(float(r[3]) for r in rows[1:])
    rows.append(["Total", "", "", f"{tot:.0f}"])
    sh.table(30, 112, [40, 12, 24, 16], rows)
    notes(sh, 236, 120, [
        "12 V DC system throughout; no inverter. Cable 2.5 mm2 to battery, 1.0 mm2 to loads.",
        "Fuse every circuit at the bus; battery fuse F0 within 150 mm of the terminal.",
        "PV array and stand bonded to an earth rod; surge arrester on PV input (SPD).",
        "No electric heating element; the PV supplies only controls, fans, pumps and the LED.",
        f"Battery usable ~{ELEC.batt_Ah*12*ELEC.batt_dod:.0f} Wh at 50 % DoD: about 1.5 nights of controls (sim 03).",
    ])
    return sh.save(OUT, pdf)


# ================================================================ D-10 ====
def sheet_10(pdf):
    import model3d as m3
    sh = Sheet("BRD-010", "Isometric assembly and parts list", "NTS", f"10/{N_SHEETS}")
    parts = m3.build()
    iso = m3.Iso()
    pts = np.array([iso.p(v) for p_ in parts for f in p_.faces for v in f])
    lo, hi = pts.min(0), pts.max(0)
    bx0, by0, bx1, by1 = 26, 22, 228, 282
    k = min((bx1 - bx0) / (hi[0] - lo[0]), (by1 - by0) / (hi[1] - lo[1])) * 0.92
    ox = (bx0 + bx1) / 2 - k * (lo[0] + hi[0]) / 2
    oy = (by0 + by1) / 2 - k * (lo[1] + hi[1]) / 2
    iso.render(sh.ax, parts, ox, oy, k)
    items = {}
    for p in parts:
        if p.item and p.item not in items and p.item != 6:   # F3 is on the hidden east face
            c = np.mean([f.mean(0) for f in p.faces], axis=0)
            items[p.item] = c
    offs = {1: (-14, -16), 2: (-10, 16), 3: (14, 12), 4: (8, 16), 5: (-16, 12), 6: (-16, -6),
            7: (-16, 14), 8: (16, 8), 9: (-14, -12), 10: (16, -6), 11: (12, -16), 12: (14, 14), 13: (14, -14),
            14: (-18, -10), 15: (-16, 14), 16: (14, 12)}
    for it, c in sorted(items.items()):
        q = iso.p(c)
        P0 = (ox + k * q[0], oy + k * q[1])
        dx, dy = offs.get(it, (20, 20))
        P1 = (P0[0] + dx, P0[1] + dy)
        sh.ax.plot([P0[0], P1[0]], [P0[1], P1[1]], lw=0.3, color=INK)
        sh.ax.add_patch(__import__("matplotlib.patches", fromlist=["Circle"]).Circle(P0, 0.6, fc=INK))
        sh.ax.add_patch(__import__("matplotlib.patches", fromlist=["Circle"]).Circle(P1, 3.2, fc="white", ec=INK, lw=0.5, zorder=9))
        sh.ax.text(P1[0], P1[1], str(it), ha="center", va="center", fontsize=6.5, weight="bold", zorder=10)
    rows = [["Item", "Description", "Drawing"],
            [1, "Brooder sandwich panels (floor, walls)", "BRD-002/003"],
            [2, "Lid halves with PC windows (one shown open)", "BRD-002"],
            [3, "Service module: fan, heater core, HRV", "BRD-004/005"],
            [4, "F4 fresh-air fan (HRV supply)", "BRD-004"],
            [5, "50 mm PVC exhaust duct to HRV", "BRD-002"],
            [6, "F3 boost exhaust fan, far end", "BRD-002"],
            [7, "Collector header, 76 mm steel, insulated", "BRD-007"],
            [8, f"{g.N_TUBES} evacuated tubes 58/1800", "BRD-007"],
            [9, "Collector stand, 25x25x3 angle", "BRD-007"],
            [10, "Control box (ESP32, MOSFETs, fuses)", "BRD-009"],
            [11, f"Battery 12 V {ELEC.batt_Ah:.0f} Ah AGM on shelf", "BRD-009"],
            [12, f"PV module {ELEC.pv_Wp:.0f} W on A-frame", "BRD-001/009"],
            [13, "Brooder loop, 15 mm PEX, insulated (P1)", "BRD-008"],
            [14, "Brick firebox, door and flue (firewood back-up)", "BRD-006"],
            [15, f"Thermal store {STORE.tank_L:.0f} L + {STORE.pcm_kg:.0f} kg beeswax, at ground level", "BRD-006"],
            [16, "Solar loop, 15 mm PEX, insulated (pump P2)", "BRD-008"]]
    sh.table(236, 282, [12, 104, 30], rows)
    notes(sh, 236, 200, [
        "Brooder, store and collector are shown at their site positions (BRD-001);",
        "   the shed wall between them is omitted for clarity.",
        "3D model: cad/out/brooder_assembly.stl (one STL per sub-assembly too),",
        "   parametric source cad/model3d.py and cad/brooder.scad (OpenSCAD).",
        "View from the north-west, above. Not to scale.",
    ])
    return sh.save(OUT, pdf)


def main():
    pdf_path = os.path.join(OUT, "BRD_drawing_set.pdf")
    with PdfPages(pdf_path) as pdf:
        for f in (sheet_01, sheet_02, sheet_03, sheet_04, sheet_05, sheet_06, sheet_07, sheet_08,
                  sheet_09, sheet_10):
            print("  ", os.path.basename(f(pdf)))
    print("wrote", pdf_path)


if __name__ == "__main__":
    main()
