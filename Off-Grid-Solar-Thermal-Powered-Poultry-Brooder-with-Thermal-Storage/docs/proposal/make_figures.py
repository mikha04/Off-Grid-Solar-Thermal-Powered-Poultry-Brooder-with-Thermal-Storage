"""Figures used only in the proposal: system concept diagram and Gantt chart."""
import os, sys, datetime as dt
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
from brooder.plotstyle import plt, C
from brooder.params import STORE, ELEC
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import matplotlib.dates as mdates

FIG = os.path.join(HERE, "figs")
os.makedirs(FIG, exist_ok=True)


def concept():
    fig, ax = plt.subplots(figsize=(9, 4.8))
    ax.set_xlim(0, 100); ax.set_ylim(-4, 52); ax.axis("off")

    def box(x, y, w, h, t, fc):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.6", fc=fc, ec="#333", lw=0.8))
        ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=8)

    def arr(a, b, col, txt=None, rad=0.0, off=(0, 1.2)):
        ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=11, color=col, lw=1.4,
                                     connectionstyle=f"arc3,rad={rad}"))
        if txt:
            ax.text((a[0] + b[0]) / 2 + off[0], (a[1] + b[1]) / 2 + off[1], txt, fontsize=7, ha="center", color=col)

    box(2, 40, 16, 8, "Sun", "#fff3c4")
    box(2, 24, 16, 9, f"Evacuated-tube\ncollector + header\n{STORE.n_tubes} tubes, {STORE.aperture_m2:.2f} m²", "#e3f1f4")
    box(28, 22, 22, 13, f"Thermal store at\nground level\n{STORE.tank_L:.0f} L water\n+ {STORE.pcm_kg:.0f} kg beeswax PCM", "#d4e8f7")
    box(28, 6, 22, 9, "Brick firebox\n(firewood back-up,\nmanual)", "#e7b99a")
    box(2, -3, 16, 10, f"PV module\n{ELEC.pv_Wp:.0f} W", "#c9d3ea")
    box(56, -3, 22, 10, "Charge controller\n+ 12 V 40 Ah battery\n+ ESP32 controller", "#eef3f7")
    box(60, 22, 15, 13, "Heater core\n+ recirculation\nfan (90 m³/h)", "#f7c6b3")
    box(82, 18, 16, 21, "Insulated\nbrooder\n1.4 × 1.0 × 0.5 m\n50 chicks\n36 → 26 °C", "#fbf3e4")
    box(60, 42, 15, 8, "HRV core\n50-80 %", "#e6e6e6")
    arr((10, 40), (10, 33.6), C["orange"], "irradiance", off=(5.5, 0))
    arr((18.6, 30.5), (27.4, 30.5), C["red"], "hot water", off=(0, 1.3))
    arr((27.4, 25.5), (18.6, 25.5), C["blue"], "pump P2", off=(0, -2.8))
    arr((39, 15.6), (39, 21.4), C["red"], "heat", off=(3, 0))
    arr((50.6, 30), (59.4, 30), C["red"], "pump P1", off=(0, 1.3))
    arr((59.4, 25), (50.6, 25), C["blue"], "return", off=(0, -2.6))
    arr((75.6, 30), (81.4, 30), C["red"], "warm air", off=(0, 1.3))
    arr((81.4, 23), (75.6, 23), C["blue"], "", off=(0, 0))
    arr((18.6, 2), (55.4, 2), C["gold"], "DC", off=(-12, -2.8))
    arr((78.6, 3), (88, 17.4), C["gold"], "fans, pumps,\nLED, sensors", rad=0.2, off=(7, -3))
    arr((89, 39.6), (75.6, 46.5), C["purple"], "stale air", rad=0.2, off=(5, 2))
    arr((60, 46), (52, 46), C["purple"], "exhaust", off=(0, -2.6))
    arr((52, 48.5), (59.4, 48.5), C["green"], "", off=(0, 0))
    ax.text(48, 50.5, "fresh air", fontsize=7, color=C["green"])
    arr((67.5, 41.4), (67.5, 35.6), C["green"], "pre-warmed\nfresh air", off=(4.5, -1))
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "concept.png"), dpi=220, bbox_inches="tight")
    plt.close(fig)


# (task, start, end inclusive, phase). Project span: September 2026 to May 2027.
PHASES = [("A", "Research and design"), ("B", "Approval and build"), ("C", "Testing and analysis"),
          ("D", "Thesis writing")]
TASKS = [
    ("Literature review and matrix", "2026-09-14", "2027-02-26", "A"),
    ("Heat-load modelling and concept design", "2026-10-05", "2026-12-04", "A"),
    ("Weather data and beeswax T-history test", "2027-01-05", "2027-01-29", "A"),
    ("Year-round sizing and detailed drawings", "2027-01-18", "2027-02-05", "A"),
    ("Ethics approval (animal use)", "2027-01-11", "2027-03-12", "B"),
    ("Quotations and procurement", "2027-02-01", "2027-02-26", "B"),
    ("Fabrication and assembly", "2027-02-22", "2027-03-26", "B"),
    ("Commissioning and empty-box tests", "2027-03-29", "2027-04-16", "C"),
    ("21-day trial with 50 chicks", "2027-04-19", "2027-05-09", "C"),
    ("Data analysis and model calibration", "2027-05-03", "2027-05-21", "C"),
    ("Ch. 1-2: Introduction, literature review", "2027-01-11", "2027-02-26", "D"),
    ("Ch. 3: Methodology and system design", "2027-02-15", "2027-04-09", "D"),
    ("Ch. 4: Results and discussion", "2027-05-03", "2027-05-21", "D"),
    ("Ch. 5, abstract, final edit", "2027-05-17", "2027-05-28", "D"),
]
MEETINGS = ["2026-10-02", "2026-11-06", "2026-12-04", "2027-01-15", "2027-02-05", "2027-03-05",
            "2027-04-02", "2027-04-30", "2027-05-14"]
MILESTONES = []
STATUS = dt.datetime(2026, 12, 12)


def gantt():
    cols = dict(A="#2f6b9a", B="#c77d2e", C="#b2433a", D="#3f8a5c")
    d = lambda s_: dt.datetime.strptime(s_, "%Y-%m-%d")
    one = dt.timedelta(days=1)
    # rows: phase header, its tasks; then supervisor meetings
    rows = []
    for code, name in PHASES:
        rows.append(("phase", name, code))
        rows += [("task", t, c) for t in TASKS if t[3] == code for c in [code]]
    rows.append(("meet", "Supervisor consultations", None))
    n = len(rows)
    fig, ax = plt.subplots(figsize=(10, 0.30 * n + 1.0))
    x0, x1 = d("2026-09-01"), d("2027-06-01")
    labels, ys = [], []
    for k, (kind, item, code) in enumerate(rows):
        y = n - k
        ys.append(y)
        if kind == "phase":
            labels.append(item.upper())
            tasks = [t for t in TASKS if t[3] == code]
            A = min(d(t[1]) for t in tasks); B = max(d(t[2]) for t in tasks) + one
            ax.barh(y, (B - A).days, left=A, height=0.22, color=cols[code])
            ax.axhspan(y - 0.5, y + 0.5, color=cols[code], alpha=0.07, lw=0)
        elif kind == "task":
            labels.append("   " + item[0])
            A, B = d(item[1]), d(item[2]) + one
            ax.barh(y, (B - A).days, left=A, height=0.6, color=cols[code], alpha=0.88)
            if A < STATUS:          # completed part, hatched
                ax.barh(y, (min(B, STATUS) - A).days, left=A, height=0.6, color="none",
                        edgecolor="white", hatch="////", lw=0)
        else:
            labels.append(item.upper())
            for m in MEETINGS:
                ax.plot(d(m), y, marker="D", color="#333", ms=5)
    ax.axvline(STATUS, color="#444", lw=0.8, ls=(0, (4, 3)))
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(facecolor="#888", edgecolor="white", hatch="////", label="completed"),
                       Patch(facecolor="#888", label="in progress or planned"),
                       plt.Line2D([], [], color="#444", lw=0.8, ls=(0, (4, 3)), label="status at 12 Dec 2026")],
              loc="lower left", fontsize=7, frameon=False, ncol=3, bbox_to_anchor=(0, -0.09))
    ax.set_yticks(ys, labels, fontsize=8)
    for t, (kind, _, _) in zip(ax.get_yticklabels(), rows):
        if kind != "task":
            t.set_fontweight("bold")
    ax.tick_params(axis="y", length=0)
    ax.set_ylim(0.4, n + 0.6)
    ax.set_xlim(x0, x1)
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(plt.NullFormatter())
    mth = d("2026-09-01")
    while mth < x1:
        ax.text(mth + dt.timedelta(days=14), n + 0.75, f"{mth:%b}\n{mth:%Y}", ha="center", va="bottom", fontsize=7.5)
        mth = (mth + dt.timedelta(days=32)).replace(day=1)
    ax.xaxis.set_minor_locator(mdates.WeekdayLocator(byweekday=mdates.MO))
    ax.xaxis.tick_top()
    ax.tick_params(axis="x", labelsize=8)
    ax.grid(axis="x", which="minor", color="#e6e6e6", lw=0.5)
    ax.grid(axis="x", which="major", color="#9a9a9a", lw=0.8)
    ax.grid(axis="y", visible=False)
    ax.set_axisbelow(True)
    for sp in ("left", "right", "bottom"):
        ax.spines[sp].set_visible(False)
    fig.tight_layout()
    fig.savefig(os.path.join(FIG, "gantt.png"), dpi=220, bbox_inches="tight")
    plt.close(fig)


def iso_crop():
    from PIL import Image
    im = Image.open(os.path.join(ROOT, "cad", "out", "BRD-010.png"))
    k = im.width / 420.0
    box = (int(28 * k), int((297 - 235) * k), int(226 * k), int((297 - 72) * k))
    im.crop(box).save(os.path.join(FIG, "iso.png"))


if __name__ == "__main__":
    concept(); gantt(); iso_crop(); print("figures written to", FIG)
