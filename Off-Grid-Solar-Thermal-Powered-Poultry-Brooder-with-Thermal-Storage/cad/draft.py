"""Minimal 2D drafting library: ISO A3 sheets with title block, scaled views,
dimensions, hatching, and a parallel DXF (R12) export of every view at 1:1.

Drawing conventions: ISO 128 line types, ISO 129 dimensioning (mm), third-angle
projection, ISO 7200-style title block.
"""
import os
import math
import datetime as _dt
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Circle, Arc, Rectangle, FancyBboxPatch
from matplotlib.backends.backend_pdf import PdfPages

A3 = (420.0, 297.0)
LW = dict(thick=0.6, thin=0.25, xthin=0.18)
INK = "#111111"
FILLS = dict(eps="#f3efe0", wood="#e9d3a9", hardboard="#b98b5a", steel="#cfd6dc",
             water="#d4e8f7", wax="#f2d675", glass="#e3f1f4", insul="#f6e7b6",
             pv="#2c3e66", plastic="#e6e6e6", air="#ffffff", hot="#f7c6b3", cold="#c9def5")
PROJECT = "Off-Grid Solar Thermal Powered Poultry Brooder with Thermal Storage"


class DXF:
    """Very small R12 ASCII DXF writer (LINE, CIRCLE, ARC, TEXT, LWPOLY as lines)."""
    LAYERS = {"OUTLINE": 7, "THIN": 8, "HIDDEN": 4, "CENTER": 1, "DIM": 3, "TEXT": 7, "HATCH": 9}

    def __init__(self):
        self.ents = []

    def line(self, x1, y1, x2, y2, layer="OUTLINE"):
        self.ents.append(("LINE", layer, (x1, y1, x2, y2)))

    def circle(self, x, y, r, layer="OUTLINE"):
        self.ents.append(("CIRCLE", layer, (x, y, r)))

    def arc(self, x, y, r, a0, a1, layer="OUTLINE"):
        self.ents.append(("ARC", layer, (x, y, r, a0, a1)))

    def text(self, x, y, h, s, layer="TEXT"):
        self.ents.append(("TEXT", layer, (x, y, h, s)))

    def save(self, path):
        L = []
        a = L.append
        a("0\nSECTION\n2\nHEADER\n9\n$ACADVER\n1\nAC1009\n9\n$INSBASE\n10\n0.0\n20\n0.0\n30\n0.0\n0\nENDSEC")
        a("0\nSECTION\n2\nTABLES")
        a("0\nTABLE\n2\nLTYPE\n70\n3")
        a("0\nLTYPE\n2\nCONTINUOUS\n70\n0\n3\nSolid line\n72\n65\n73\n0\n40\n0.0")
        a("0\nLTYPE\n2\nDASHED\n70\n0\n3\n__ __ __\n72\n65\n73\n2\n40\n9.0\n49\n6.0\n49\n-3.0")
        a("0\nLTYPE\n2\nCENTER\n70\n0\n3\n____ _ ____\n72\n65\n73\n4\n40\n30.0\n49\n20.0\n49\n-4.0\n49\n2.0\n49\n-4.0")
        a("0\nENDTAB")
        a(f"0\nTABLE\n2\nLAYER\n70\n{len(self.LAYERS)}")
        for name, col in self.LAYERS.items():
            lt = "DASHED" if name == "HIDDEN" else ("CENTER" if name == "CENTER" else "CONTINUOUS")
            a(f"0\nLAYER\n2\n{name}\n70\n0\n62\n{col}\n6\n{lt}")
        a("0\nENDTAB\n0\nENDSEC")
        a("0\nSECTION\n2\nENTITIES")
        for kind, layer, p in self.ents:
            if kind == "LINE":
                a(f"0\nLINE\n8\n{layer}\n10\n{p[0]:.3f}\n20\n{p[1]:.3f}\n30\n0.0\n11\n{p[2]:.3f}\n21\n{p[3]:.3f}\n31\n0.0")
            elif kind == "CIRCLE":
                a(f"0\nCIRCLE\n8\n{layer}\n10\n{p[0]:.3f}\n20\n{p[1]:.3f}\n30\n0.0\n40\n{p[2]:.3f}")
            elif kind == "ARC":
                a(f"0\nARC\n8\n{layer}\n10\n{p[0]:.3f}\n20\n{p[1]:.3f}\n30\n0.0\n40\n{p[2]:.3f}\n50\n{p[3]:.3f}\n51\n{p[4]:.3f}")
            elif kind == "TEXT":
                s = str(p[3]).replace("\n", " ").encode("ascii", "replace").decode()
                a(f"0\nTEXT\n8\n{layer}\n10\n{p[0]:.3f}\n20\n{p[1]:.3f}\n30\n0.0\n40\n{p[2]:.3f}\n1\n{s}")
        a("0\nENDSEC\n0\nEOF")
        with open(path, "w") as f:
            f.write("\n".join(L) + "\n")


class Sheet:
    def __init__(self, number, title, scale_txt, sheet_of, drawn="M. Mino", checked="Supervisor",
                 notes=None, date=None):
        self.fig = plt.figure(figsize=(A3[0] / 25.4, A3[1] / 25.4))
        self.ax = self.fig.add_axes([0, 0, 1, 1])
        self.ax.set_xlim(0, A3[0]); self.ax.set_ylim(0, A3[1])
        self.ax.set_aspect("equal"); self.ax.axis("off")
        self.number, self.title = number, title
        self.dxf = DXF()
        self._dxf_x = 0.0
        self.date = date or _dt.date(2026, 12, 12).strftime("%d.%m.%Y")
        self._frame(scale_txt, sheet_of, drawn, checked, notes)

    # ------------------------------------------------------------ frame --
    def _frame(self, scale_txt, sheet_of, drawn, checked, notes):
        ax = self.ax
        ax.add_patch(Rectangle((0.3, 0.3), A3[0] - 0.6, A3[1] - 0.6, fill=False, lw=0.2, ec="#999"))
        ax.add_patch(Rectangle((20, 10), A3[0] - 30, A3[1] - 20, fill=False, lw=0.9, ec=INK))
        # zone marks
        # title block 180 x 52 at bottom right
        x0, y0, w, h = A3[0] - 10 - 180, 10, 180, 52
        ax.add_patch(Rectangle((x0, y0), w, h, fill=False, lw=0.9, ec=INK))
        rows = [(y0 + 40, 12), (y0 + 28, 12), (y0 + 16, 12), (y0, 16)]
        for yy, _ in rows[:-1]:
            ax.plot([x0, x0 + w], [yy, yy], lw=0.4, color=INK)
        ax.plot([x0 + 120, x0 + 120], [y0, y0 + 28], lw=0.4, color=INK)
        ax.plot([x0 + 60, x0 + 60], [y0, y0 + 16], lw=0.4, color=INK)
        ax.plot([x0 + 150, x0 + 150], [y0, y0 + 16], lw=0.4, color=INK)
        t = lambda x, y, s, **k: ax.text(x, y, s, **{"fontsize": 6, "va": "center", **k})
        t(x0 + 2, y0 + 49, "UNIVERSITY OF ZIMBABWE  |  Faculty of Engineering and the Built Environment", fontsize=6.2, weight="bold")
        t(x0 + 2, y0 + 44, "BSc (Hons) Energy and Power Systems Engineering  |  Final-year project", fontsize=5.5)
        t(x0 + 2, y0 + 36.5, "PROJECT", fontsize=4.5, color="#555")
        t(x0 + 2, y0 + 32, PROJECT, fontsize=6.3, weight="bold")
        t(x0 + 2, y0 + 24.5, "DRAWING TITLE", fontsize=4.5, color="#555")
        t(x0 + 2, y0 + 20, self.title, fontsize=8, weight="bold")
        t(x0 + 122, y0 + 24.5, "DRAWING No.", fontsize=4.5, color="#555")
        t(x0 + 122, y0 + 20, self.number, fontsize=9, weight="bold")
        t(x0 + 2, y0 + 12.5, "DRAWN", fontsize=4.5, color="#555")
        t(x0 + 2, y0 + 7, f"{drawn}  (R235627K)", fontsize=6)
        t(x0 + 2, y0 + 2.5, f"Date {self.date}", fontsize=5)
        t(x0 + 62, y0 + 12.5, "CHECKED / APPROVED", fontsize=4.5, color="#555")
        t(x0 + 62, y0 + 7, checked, fontsize=6)
        t(x0 + 122, y0 + 12.5, "SCALE (A3)", fontsize=4.5, color="#555")
        t(x0 + 122, y0 + 7, scale_txt, fontsize=7, weight="bold")
        t(x0 + 152, y0 + 12.5, "SHEET  /  REV", fontsize=4.5, color="#555")
        t(x0 + 152, y0 + 7, f"{sheet_of}   /  C", fontsize=7, weight="bold")
        # projection symbol + units
        self._third_angle(x0 + 160, y0 + 2.5)
        ax.text(x0 + 122, y0 + 2.5, "All dimensions in mm", fontsize=4.6, va="center")
        if notes:
            nx, ny = 24, 62
            ax.text(nx, ny + 4 + 3.4 * len(notes), "NOTES", fontsize=6.5, weight="bold")
            for i, n in enumerate(notes):
                ax.text(nx, ny + 3.4 * (len(notes) - i), f"{i+1}. {n}", fontsize=5.4, va="center")

    def _third_angle(self, x, y):
        ax = self.ax
        ax.add_patch(Polygon([(x, y - 1.4), (x + 5, y - 2.4), (x + 5, y + 2.4), (x, y + 1.4)],
                             closed=True, fill=False, lw=0.4))
        ax.add_patch(Circle((x + 9.5, y), 2.4, fill=False, lw=0.4))
        ax.add_patch(Circle((x + 9.5, y), 1.0, fill=False, lw=0.4))
        ax.plot([x - 1, x + 13], [y, y], lw=0.2, ls="-.", color=INK)

    def view(self, ox, oy, scale, label=None, label_dy=-8):
        v = View(self, ox, oy, scale)
        if label:
            self.ax.text(ox, oy + label_dy, label, fontsize=7, weight="bold", ha="left", va="top")
        return v

    def text(self, x, y, s, **k):
        self.ax.text(x, y, s, **{"fontsize": 6, **k})

    def table(self, x, y, colw, rows, rowh=4.2, header=True, fs=5.3):
        ax = self.ax
        W = sum(colw)
        for r, row in enumerate(rows):
            yy = y - r * rowh
            if r == 0 and header:
                ax.add_patch(Rectangle((x, yy - rowh), W, rowh, fc="#e8edf1", ec=INK, lw=0.4))
            else:
                ax.add_patch(Rectangle((x, yy - rowh), W, rowh, fill=False, ec=INK, lw=0.3))
            cx = x
            for c, w in zip(row, colw):
                ax.text(cx + 1, yy - rowh / 2, str(c), fontsize=fs, va="center",
                        weight="bold" if (r == 0 and header) else "normal")
                cx += w
            # column lines
            cx = x
            for w in colw[:-1]:
                cx += w
                ax.plot([cx, cx], [yy - rowh, yy], lw=0.3, color=INK)

    def save(self, outdir, pdf=None):
        name = self.number.replace("/", "-")
        png = os.path.join(outdir, f"{name}.png")
        self.fig.savefig(png, dpi=170)
        self.fig.savefig(os.path.join(outdir, f"{name}.pdf"))
        if pdf is not None:
            pdf.savefig(self.fig)
        if self.dxf.ents:
            self.dxf.save(os.path.join(outdir, f"{name}.dxf"))
        plt.close(self.fig)
        return png


class View:
    """A scaled view placed on the sheet. Model coordinates in mm."""

    def __init__(self, sheet, ox, oy, scale):
        self.s, self.ox, self.oy, self.k = sheet, ox, oy, scale
        self.ax = sheet.ax
        self.dx = ox / scale            # place views apart in DXF model space
        self.dy = oy / scale

    def P(self, x, y):
        return self.ox + x * self.k, self.oy + y * self.k

    def _d(self, x, y):
        return x + self.dx, y + self.dy

    # primitives -------------------------------------------------------
    def line(self, x1, y1, x2, y2, w="thick", ls="-", layer=None, color=INK):
        a, b = self.P(x1, y1), self.P(x2, y2)
        self.ax.plot([a[0], b[0]], [a[1], b[1]], lw=LW.get(w, w), ls=ls, color=color,
                     solid_capstyle="butt", dash_capstyle="butt")
        layer = layer or {"-": "OUTLINE" if w == "thick" else "THIN", "--": "HIDDEN", "-.": "CENTER"}.get(ls, "THIN")
        self.s.dxf.line(*self._d(x1, y1), *self._d(x2, y2), layer)

    def poly(self, pts, close=True, w="thick", ls="-", fill=None, hatch=None, layer=None, z=1, alpha=1):
        P = [self.P(*p) for p in pts]
        if fill or hatch:
            self.ax.add_patch(Polygon(P, closed=close, fc=fill or "none", ec="none", hatch=hatch,
                                      lw=0, zorder=z - 0.5, alpha=alpha))
        if w:
            seq = pts + ([pts[0]] if close else [])
            for a, b in zip(seq[:-1], seq[1:]):
                self.line(a[0], a[1], b[0], b[1], w=w, ls=ls, layer=layer)

    def rect(self, x, y, wd, ht, **k):
        self.poly([(x, y), (x + wd, y), (x + wd, y + ht), (x, y + ht)], **k)

    def circle(self, x, y, r, w="thick", ls="-", fill=None, hatch=None):
        c = self.P(x, y)
        self.ax.add_patch(Circle(c, r * self.k, fill=bool(fill or hatch), fc=fill or "none", hatch=hatch,
                                 ec=INK, lw=LW.get(w, w), ls=ls))
        self.s.dxf.circle(*self._d(x, y), r, "OUTLINE" if ls == "-" else "HIDDEN")

    def arc(self, x, y, r, a0, a1, w="thin"):
        c = self.P(x, y)
        self.ax.add_patch(Arc(c, 2 * r * self.k, 2 * r * self.k, theta1=a0, theta2=a1, lw=LW.get(w, w), color=INK))
        self.s.dxf.arc(*self._d(x, y), r, a0, a1, "THIN")

    def centerline(self, x1, y1, x2, y2):
        self.line(x1, y1, x2, y2, w="xthin", ls=(0, (8, 2, 1.5, 2)), layer="CENTER", color="#333")

    def hidden(self, x1, y1, x2, y2):
        self.line(x1, y1, x2, y2, w="thin", ls=(0, (3, 1.5)), layer="HIDDEN")

    def text(self, x, y, s, size=5.5, ha="center", va="center", rot=0, color=INK, weight="normal", dxf=True):
        p = self.P(x, y)
        self.ax.text(p[0], p[1], s, fontsize=size, ha=ha, va=va, rotation=rot, color=color, weight=weight)
        if dxf:
            self.s.dxf.text(*self._d(x, y), size * 0.35 / self.k, s)

    # dimensions --------------------------------------------------------
    def _arrow(self, p, ang):
        L, Wd = 2.4, 0.7
        a = math.radians(ang)
        tip = p
        b1 = (p[0] - L * math.cos(a) + Wd * math.sin(a), p[1] - L * math.sin(a) - Wd * math.cos(a))
        b2 = (p[0] - L * math.cos(a) - Wd * math.sin(a), p[1] - L * math.sin(a) + Wd * math.cos(a))
        self.ax.add_patch(Polygon([tip, b1, b2], closed=True, fc=INK, ec=INK, lw=0.1))

    def dim(self, x1, y1, x2, y2, off, text=None, orient="h", size=5.2):
        """Linear dimension between two model points. orient 'h' measures dx with
        the dimension line offset 'off' (paper mm) in +y; 'v' measures dy, offset in +x."""
        p1, p2 = self.P(x1, y1), self.P(x2, y2)
        if orient == "h":
            yl = max(p1[1], p2[1]) + off if off > 0 else min(p1[1], p2[1]) + off
            e1, e2 = (p1[0], yl), (p2[0], yl)
            gap = 1.0 if off > 0 else -1.0
            self.ax.plot([p1[0], p1[0]], [p1[1] + gap, yl + (1.5 if off > 0 else -1.5)], lw=0.18, color=INK)
            self.ax.plot([p2[0], p2[0]], [p2[1] + gap, yl + (1.5 if off > 0 else -1.5)], lw=0.18, color=INK)
            val = abs(x2 - x1)
            ang = 0
        else:
            xl = max(p1[0], p2[0]) + off if off > 0 else min(p1[0], p2[0]) + off
            e1, e2 = (xl, p1[1]), (xl, p2[1])
            gap = 1.0 if off > 0 else -1.0
            self.ax.plot([p1[0] + gap, xl + (1.5 if off > 0 else -1.5)], [p1[1], p1[1]], lw=0.18, color=INK)
            self.ax.plot([p2[0] + gap, xl + (1.5 if off > 0 else -1.5)], [p2[1], p2[1]], lw=0.18, color=INK)
            val = abs(y2 - y1)
            ang = 90
        self.ax.plot([e1[0], e2[0]], [e1[1], e2[1]], lw=0.2, color=INK)
        if orient == "h":
            l, r = (e1, e2) if e1[0] < e2[0] else (e2, e1)
            self._arrow(l, 180); self._arrow(r, 0)
        else:
            b, t = (e1, e2) if e1[1] < e2[1] else (e2, e1)
            self._arrow(b, 270); self._arrow(t, 90)
        s = text if text is not None else f"{val:.0f}"
        mx, my = (e1[0] + e2[0]) / 2, (e1[1] + e2[1]) / 2
        if orient == "h":
            self.ax.text(mx, my + 0.9, s, fontsize=size, ha="center", va="bottom")
        else:
            self.ax.text(mx - 0.9, my, s, fontsize=size, ha="right", va="center", rotation=90)
        # DXF
        dl = lambda a, b: self.s.dxf.line(*self._d(*self._inv(a)), *self._d(*self._inv(b)), "DIM")
        dl(e1, e2)
        self.s.dxf.text(*self._d(*self._inv((mx, my + 1))), size * 0.35 / self.k, s, "DIM")

    def _inv(self, p):
        return (p[0] - self.ox) / self.k, (p[1] - self.oy) / self.k

    def leader(self, x, y, tx, ty, s, size=5.2, ha="left", balloon=False):
        """Leader from model point (x,y) to paper offset (tx,ty) relative to that point."""
        p = self.P(x, y)
        q = (p[0] + tx, p[1] + ty)
        self.ax.plot([p[0], q[0]], [p[1], q[1]], lw=0.2, color=INK)
        self.ax.add_patch(Circle(p, 0.5, fc=INK, ec=INK))
        if balloon:
            self.ax.add_patch(Circle(q, 2.6, fc="white", ec=INK, lw=0.35, zorder=5))
            self.ax.text(q[0], q[1], s, fontsize=size, ha="center", va="center", zorder=6, weight="bold")
        else:
            self.ax.plot([q[0], q[0] + (8 if ha == "left" else -8)], [q[1], q[1]], lw=0.2, color=INK)
            self.ax.text(q[0] + (9 if ha == "left" else -9), q[1], s, fontsize=size, ha=ha, va="center")
        self.s.dxf.line(*self._d(x, y), *self._d(*self._inv(q)), "DIM")
        self.s.dxf.text(*self._d(*self._inv(q)), size * 0.35 / self.k, s, "TEXT")

    def section_mark(self, x1, y1, x2, y2, letter):
        for (x, y), (xo, yo) in (((x1, y1), (x2, y2)), ((x2, y2), (x1, y1))):
            p = self.P(x, y)
            self.ax.text(p[0], p[1], letter, fontsize=8, weight="bold", ha="center", va="center",
                         bbox=dict(boxstyle="circle,pad=0.15", fc="white", ec=INK, lw=0.4))
        self.line(x1, y1, x2, y2, w="xthin", ls=(0, (10, 2, 2, 2)), layer="CENTER")
