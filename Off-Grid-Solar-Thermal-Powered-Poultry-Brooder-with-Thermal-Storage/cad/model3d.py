"""3D assembly model of the prototype: exports STL (whole assembly and one file
per sub-assembly) and provides an isometric projector used by drawing BRD-010.

    python cad/model3d.py
"""
import os, sys, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))
import geometry as g
from draft import FILLS

OUT = os.path.join(HERE, "out")


class Part:
    def __init__(self, name, group, color, faces, item=None):
        self.name, self.group, self.color, self.faces, self.item = name, group, color, faces, item


def box(x0, y0, z0, dx, dy, dz):
    v = np.array([[x0, y0, z0], [x0 + dx, y0, z0], [x0 + dx, y0 + dy, z0], [x0, y0 + dy, z0],
                  [x0, y0, z0 + dz], [x0 + dx, y0, z0 + dz], [x0 + dx, y0 + dy, z0 + dz], [x0, y0 + dy, z0 + dz]], float)
    idx = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7)]
    return [v[list(f)] for f in idx]


def prism(p0, p1, r, n=20, square=False):
    """Cylinder (or square bar if square=True) from p0 to p1 with radius/half-width r."""
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    a = p1 - p0
    a /= np.linalg.norm(a)
    t = np.array([0, 0, 1.0]) if abs(a[2]) < 0.9 else np.array([1.0, 0, 0])
    u = np.cross(a, t); u /= np.linalg.norm(u)
    w = np.cross(a, u)
    if square:
        n = 4
        angs = [math.pi / 4 + k * math.pi / 2 for k in range(4)]
        r = r * math.sqrt(2)
    else:
        angs = [2 * math.pi * k / n for k in range(n)]
    ring = [r * (math.cos(t_) * u + math.sin(t_) * w) for t_ in angs]
    b = [p0 + q for q in ring]
    c = [p1 + q for q in ring]
    faces = [np.array([b[k], b[(k + 1) % n], c[(k + 1) % n], c[k]]) for k in range(n)]
    faces.append(np.array(b[::-1]))
    faces.append(np.array(c))
    return faces


def slab(origin, e1, e2, thick):
    o = np.asarray(origin, float); e1 = np.asarray(e1, float); e2 = np.asarray(e2, float)
    nrm = np.cross(e1, e2); nrm = nrm / np.linalg.norm(nrm) * thick
    p = [o, o + e1, o + e1 + e2, o + e2]
    q = [x + nrm for x in p]
    faces = [np.array(p[::-1]), np.array(q)]
    for k in range(4):
        faces.append(np.array([p[k], p[(k + 1) % 4], q[(k + 1) % 4], q[k]]))
    return faces


def build():
    P = []
    T, Le, We, He, Z0, SB = g.T, g.Le, g.We, g.He, g.Z0, g.SB
    hb, wd = FILLS["hardboard"], FILLS["wood"]
    # brooder
    for x in (40, Le - 90):
        for y in (40, We - 116):
            P.append(Part("leg", "brooder", wd, box(x, y, 0, 50, 76, Z0)))
    for y in (40, We - 116):
        P.append(Part("leg", "brooder", wd, box(-SB + 30, y, 0, 50, 76, Z0)))
    P.append(Part("bottom rail", "brooder", wd, box(40, 40, 120, Le - 80, 76, 25)))
    P.append(Part("battery shelf", "brooder", wd, box(400, 40, 145, 400, We - 80, 12)))
    P.append(Part("battery", "electrical", "#4a4a4a", box(420, 300, 157, *g.BATTERY), item=11))
    P.append(Part("floor", "brooder", hb, box(-SB, 0, Z0, Le + SB, We, T), item=1))
    P.append(Part("south wall", "brooder", hb, box(0, 0, Z0 + T, Le, T, g.Hi), item=1))
    P.append(Part("north wall", "brooder", hb, box(0, We - T, Z0 + T, Le, T, g.Hi), item=1))
    P.append(Part("end wall", "brooder", hb, box(0, T, Z0 + T, T, g.Wi, g.Hi), item=1))
    P.append(Part("far end wall", "brooder", hb, box(Le - T, T, Z0 + T, T, g.Wi, g.Hi), item=1))
    # one lid half closed, one open at 70 deg about the north hinge line
    P.append(Part("lid", "brooder", hb, box(0, 0, Z0 + He - T, Le / 2, We, T), item=2))
    a = math.radians(70)
    e1 = np.array([Le / 2, 0, 0])
    e2 = np.array([0, -We * math.cos(a), We * math.sin(a)])
    P.append(Part("lid (open)", "brooder", hb, slab([Le / 2, We, Z0 + He], e1, e2, T), item=2))
    P.append(Part("window", "brooder", FILLS["glass"], box(Le / 4 - 125, We / 2 - 125, Z0 + He, 250, 250, 2)))
    P.append(Part("litter", "brooder", "#d8c08a", box(T, T, Z0 + T, g.Li, g.Wi, 50)))
    # service module
    sm = "#cfb89a"
    P.append(Part("svc south", "service", sm, box(-SB, 0, Z0 + T, SB, T, g.Hi), item=3))
    P.append(Part("svc north", "service", sm, box(-SB, We - T, Z0 + T, SB, T, g.Hi), item=3))
    P.append(Part("svc end", "service", sm, box(-SB, T, Z0 + T, T, g.Wi, g.Hi), item=3))
    P.append(Part("svc top", "service", sm, box(-SB, 0, Z0 + He - T, SB, We, T), item=3))
    P.append(Part("F4 fan", "service", "#bbbbbb", prism([-SB + T + 59, We / 2, Z0 + He], [-SB + T + 59, We / 2, Z0 + He + 25], 40), item=4))
    cb = g.CONTROL_BOX
    P.append(Part("control box", "electrical", "#e8e8e8", box(-SB - cb[2], We / 2 - cb[0] / 2, Z0 + 330, cb[2], cb[0], cb[1]), item=10))
    P.append(Part("exhaust duct", "service", "#f2f2f2", prism([Le - 120, We + 35, Z0 + He - 40], [-g.CH_R - 60, We + 35, Z0 + He - 40], 25), item=5))
    P.append(Part("boost fan", "service", "#bbbbbb", prism([Le, 260, g.ZF + 400], [Le + 25, 260, g.ZF + 400], 60), item=6))
    # collector with header (site position, north of the brooder)
    cy = g.COLLECTOR_Y
    r_o = g.HEADER_OD / 2
    yc = cy + r_o
    xc = g.STAND_W / 2
    P.append(Part("header", "collector", FILLS["insul"], prism([xc - g.HEADER_L / 2, yc, g.HEADER_CZ], [xc + g.HEADER_L / 2, yc, g.HEADER_CZ], r_o, 20), item=7))
    th = math.radians(g.TILT)
    ux, uz = math.cos(th), -math.sin(th)
    for i in range(g.N_TUBES):
        x = xc + (i - (g.N_TUBES - 1) / 2) * g.PITCH
        y0, z0 = yc, g.HEADER_CZ
        P.append(Part("tube", "collector", "#b9dce6", prism([x, y0, z0], [x, y0 + g.TUBE_FREE * ux, z0 + g.TUBE_FREE * uz], g.TUBE_D / 2, 12), item=8))
    A = g.ANGLE[0] / 2
    tip_y = yc + g.TUBE_FREE * ux
    tip_z = g.HEADER_CZ + g.TUBE_FREE * uz
    st = "#8d99a6"
    for x in (0, g.STAND_W):
        r0 = [x, yc - r_o * 0.3, g.HEADER_CZ - r_o - 10]
        r1 = [x, tip_y + 30, tip_z - 60]
        P.append(Part("rail", "stand", st, prism(r0, r1, A, square=True), item=9))
        P.append(Part("rear post", "stand", st, prism([x, r0[1], 0], r0, A, square=True), item=9))
        P.append(Part("front post", "stand", st, prism([x, r1[1], 0], r1, A, square=True), item=9))
        P.append(Part("ground rail", "stand", st, prism([x, r0[1] - 150, A], [x, r1[1] + 150, A], A, square=True), item=9))
    P.append(Part("cup rail", "stand", st, prism([0, tip_y + 10, tip_z - 40], [g.STAND_W, tip_y + 10, tip_z - 40], A, square=True), item=9))
    # thermal store on its brick firebox, at ground level
    fb = g.FB_EXT
    sx, sy = g.STORE_X, g.STORE_Y
    P.append(Part("firebox", "store", "#c9825a", box(sx - fb["L"] / 2, sy - fb["W"] / 2, 0, fb["L"], fb["W"], fb["H"]), item=14))
    P.append(Part("fire door", "store", "#444", box(sx - fb["L"] / 2 - 8, sy - g.DOOR[0] / 2, 70, 8, g.DOOR[0], g.DOOR[1]), item=14))
    P.append(Part("store", "store", FILLS["steel"], prism([sx - g.TANK_OL / 2, sy, g.STORE_CZ], [sx + g.TANK_OL / 2, sy, g.STORE_CZ], g.TANK_OD / 2, 28), item=15))
    fxp = sx + g.TANK_OL / 2 + 80
    P.append(Part("flue", "store", "#666", prism([fxp, sy, 150], [fxp, sy, 1500], g.FLUE_D / 2, 12), item=14))
    P.append(Part("vent", "store", "#bbb", prism([sx, sy, g.STORE_CZ + g.TANK_OD / 2], [sx, sy, g.STORE_CZ + g.TANK_OD / 2 + 300], 11, 8)))
    # PV module on its own A-frame
    px = g.PV_X
    e1 = [g.PV["L"], 0, 0]
    e2 = [0, g.PV["W"] * math.cos(th), -g.PV["W"] * math.sin(th)]
    o = [px, cy + 200, 400 + g.PV["W"] * math.sin(th)]
    P.append(Part("PV module", "electrical", FILLS["pv"], slab(o, e1, e2, 35), item=12))
    for x in (px + 100, px + g.PV["L"] - 100):
        P.append(Part("pv leg", "stand", st, prism([x, cy + 200, 0], [x, cy + 200, o[2]], A, square=True)))
        P.append(Part("pv leg", "stand", st, prism([x, cy + 200 + e2[1], 0], [x, cy + 200 + e2[1], 400], A, square=True)))
    # brooder loop (service module <-> store) and solar loop (store <-> header)
    xs = -g.CH_R / 2
    for dx, col in ((-20, "#c0392b"), (20, "#2a6f97")):
        pts = [[xs + dx, We / 2, Z0], [xs + dx, We / 2, 150], [xs + dx, sy - 60, 150],
               [sx - g.TANK_OL / 2 - 60, sy - 60 + dx, 150], [sx - g.TANK_OL / 2 - 60, sy - 60 + dx, g.STORE_CZ + dx * 4]]
        for a_, b_ in zip(pts[:-1], pts[1:]):
            P.append(Part("pipe", "pipework", col, prism(a_, b_, 16, 10), item=13))
    for dx, col in ((-25, "#e07a1f"), (25, "#e07a1f")):
        x_end = xc - g.HEADER_L / 2 - 40 if dx < 0 else xc + g.HEADER_L / 2 + 40
        pts = [[sx + g.TANK_OL / 2 + 30, sy + dx, g.STORE_CZ + dx * 4], [sx + g.TANK_OL / 2 + 220, sy + dx, g.STORE_CZ + dx * 4],
               [sx + g.TANK_OL / 2 + 220, sy + dx, 150], [x_end, sy + dx, 150], [x_end, yc, 150], [x_end, yc, g.HEADER_CZ]]
        for a_, b_ in zip(pts[:-1], pts[1:]):
            P.append(Part("solar pipe", "pipework", col, prism(a_, b_, 16, 10), item=16))
    return P


def write_stl(parts, path):
    with open(path, "w") as f:
        f.write("solid brooder\n")
        for p in parts:
            for face in p.faces:
                for k in range(1, len(face) - 1):
                    tri = (face[0], face[k], face[k + 1])
                    n = np.cross(tri[1] - tri[0], tri[2] - tri[0])
                    ln = np.linalg.norm(n)
                    n = n / ln if ln > 0 else n
                    f.write(f" facet normal {n[0]:.4f} {n[1]:.4f} {n[2]:.4f}\n  outer loop\n")
                    for v in tri:
                        f.write(f"   vertex {v[0]:.2f} {v[1]:.2f} {v[2]:.2f}\n")
                    f.write("  endloop\n endfacet\n")
        f.write("endsolid brooder\n")


class Iso:
    """Axonometric projector with painter's-algorithm rendering."""

    def __init__(self, eye=(-1.0, 1.5, 0.95)):
        d = np.asarray(eye, float); d /= np.linalg.norm(d)
        self.d = d
        up = np.array([0, 0, 1.0])
        self.r = np.cross(up, d); self.r /= np.linalg.norm(self.r)
        self.u = np.cross(d, self.r)
        self.light = np.array([-0.4, 0.6, 1.0]); self.light /= np.linalg.norm(self.light)

    def p(self, X):
        X = np.asarray(X, float)
        return np.array([X @ self.r, X @ self.u])

    def render(self, ax, parts, ox, oy, k, lw=0.15):
        from matplotlib.patches import Polygon
        from matplotlib.colors import to_rgb
        polys = []
        for p in parts:
            for f in p.faces:
                n = np.cross(f[1] - f[0], f[2] - f[0])
                if np.linalg.norm(n) == 0:
                    continue
                n /= np.linalg.norm(n)
                if n @ self.d <= 0:
                    continue
                depth = (f.mean(0)) @ self.d
                shade = 0.55 + 0.45 * max(0, n @ self.light)
                col = np.clip(np.array(to_rgb(p.color)) * shade, 0, 1)
                pts = [(ox + k * q[0], oy + k * q[1]) for q in (self.p(v) for v in f)]
                polys.append((depth, pts, col))
        polys.sort(key=lambda t: t[0])
        for _, pts, col in polys:
            ax.add_patch(Polygon(pts, closed=True, fc=col, ec="#222", lw=lw))


def main():
    os.makedirs(OUT, exist_ok=True)
    P = build()
    write_stl(P, os.path.join(OUT, "brooder_assembly.stl"))
    for grp in sorted({p.group for p in P}):
        write_stl([p for p in P if p.group == grp], os.path.join(OUT, f"brooder_{grp}.stl"))
    print("parts:", len(P), "faces:", sum(len(p.faces) for p in P))


if __name__ == "__main__":
    main()
