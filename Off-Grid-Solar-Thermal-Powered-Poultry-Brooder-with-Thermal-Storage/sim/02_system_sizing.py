"""02 - Collector, store and PCM sizing with the coupled system model.

The store stands on a brick firebox at ground level; the collector loop is
pumped (P2) and firewood is the manual back-up for overcast spells.

Scenarios (21-day batch, dt = 120 s):
  typical : June, AR(1) daily clearness around the derated monthly mean
  stress  : June, two overcast days (KT = 0.20) on days 3-4 plus nights 3 K colder
  rainy   : January, three overcast days (KT = 0.20) on days 1-3

Sweeps (solar only, no firewood): number of evacuated tubes x tank volume;
PCM option. Then the selected design with and without the firewood back-up,
and a detailed time series of the stress case with firewood.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from dataclasses import replace
import numpy as np
from brooder.params import STORE, ELEC, CP_W
from brooder.climate import hourly_weather
from brooder.models import simulate, Options
from brooder.plotstyle import plt, save, record, C

DT = 120.0


def scenarios():
    rng = lambda: np.random.default_rng(7)
    return {
        "typical": hourly_weather(6, 21, DT, rng()),
        "stress": hourly_weather(6, 21, DT, rng(), overcast=(3, 2, 0.20), tmin_offset=-3),
        "rainy": hourly_weather(1, 21, DT, rng(), sd=0.12, overcast=(1, 3, 0.20)),
    }


def main():
    print("02 system sizing")
    W = scenarios()
    tubes = [6, 8, 10, 12, 15]
    tanks = [60, 100, 150]
    grid = {s: np.zeros((len(tanks), len(tubes))) for s in ("typical", "stress")}
    for i, v in enumerate(tanks):
        for j, n in enumerate(tubes):
            s = replace(STORE, n_tubes=n, tank_L=v)
            for sc in grid:
                r = simulate(W[sc], store=s, record=True)
                grid[sc][i, j] = r["hours_cold"]
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.4))
    for a, sc, title in zip(ax, ("typical", "stress"),
                            ("Typical June batch, solar only", "June + 2 overcast days + cold nights, solar only")):
        im = a.imshow(grid[sc], cmap="Reds", aspect="auto", vmin=0, vmax=max(40, grid[sc].max()))
        for i in range(len(tanks)):
            for j in range(len(tubes)):
                a.text(j, i, f"{grid[sc][i, j]:.0f}", ha="center", va="center", fontsize=8,
                       color="k" if grid[sc][i, j] < 25 else "w")
        a.set_xticks(range(len(tubes)), [f"{n}\n({n*0.08:.2f} m$^2$)" for n in tubes])
        a.set_yticks(range(len(tanks)), [f"{v} L" for v in tanks])
        a.set_xlabel("evacuated tubes (aperture)")
        a.set_ylabel("tank water volume")
        a.set_title(f"{title}\nhours with brooder < set-point - 2 K", fontsize=9)
        a.grid(False)
        sel = (tanks.index(STORE.tank_L), tubes.index(STORE.n_tubes))
        a.add_patch(plt.Rectangle((sel[1] - 0.5, sel[0] - 0.5), 1, 1, fill=False, ec=C["blue"], lw=2))
    fig.tight_layout()
    save(fig, "02a_tubes_vs_tank.png")

    # PCM options at the selected collector/tank
    opts = [("water only", dict(pcm_kg=0)),
            ("beeswax\n10 kg", dict(pcm_kg=10)),
            ("beeswax\n20 kg", dict(pcm_kg=20)),
            ("blend 20 kg\n(melts 44-50 C)", dict(pcm_kg=20, pcm_T_solidus=44, pcm_T_liquidus=50))]
    pcm_res = {}
    for name, kw in opts:
        s = replace(STORE, **kw)
        pcm_res[name] = {sc: simulate(W[sc], store=s) for sc in W}
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.2))
    names = list(pcm_res)
    x = np.arange(len(names))
    for k, (sc, col) in enumerate(zip(("typical", "stress", "rainy"), (C["green"], C["red"], C["blue"]))):
        ax[0].bar(x + (k - 1) * 0.27, [100 * pcm_res[n][sc]["frac_in_band"] for n in names], 0.27,
                  color=col, label=sc)
        ax[1].bar(x + (k - 1) * 0.27, [pcm_res[n][sc]["hours_cold"] for n in names], 0.27, color=col, label=sc)
    ax[0].set(ylim=(85, 100.5), ylabel="% of time in band", title="Time within the comfort band")
    ax[1].set(ylabel="hours", title="Hours more than 2 K below set-point")
    for a in ax:
        a.set_xticks(x, names, fontsize=8)
        a.legend(fontsize=7)
    fig.tight_layout()
    save(fig, "02b_pcm_options.png")

    # detailed run of the selected design under stress
    r = simulate(W["stress"], store=STORE, opt=Options(firewood=True))
    R = r["rec"]
    t = W["stress"][0] / 86400
    fig, ax = plt.subplots(4, 1, figsize=(10, 8.2), sharex=True)
    ax[0].fill_between(t, R["Tset"] - 1, R["Tset"] + 2, color=C["orange"], alpha=0.2, label="band")
    ax[0].plot(t, R["T_b"], color=C["red"], lw=0.8, label="brooder air")
    ax[0].plot(t, W["stress"][1], color=C["grey"], lw=0.6, label="outdoor")
    ax[0].set(ylabel="C", title="Selected design under the stress scenario with the firewood back-up "
              f"({STORE.n_tubes} tubes, {STORE.tank_L:.0f} L, {STORE.pcm_kg:.0f} kg beeswax)")
    ax[0].legend(fontsize=7, ncol=3, loc="lower right")
    ax[1].plot(t, R["T_c"], color=C["grey"], lw=0.6, label="collector loop")
    ax[1].plot(t, R["T_w"], color=C["blue"], lw=0.8, label="store water")
    ax[1].plot(t, R["T_pcm"], color=C["gold"], lw=0.8, label="beeswax")
    ax[1].axhspan(STORE.pcm_T_solidus, STORE.pcm_T_liquidus, color=C["gold"], alpha=0.12, label="melting range")
    ax[1].set(ylabel="C")
    ax[1].legend(fontsize=7, ncol=3, loc="upper right")
    ax[2].plot(t, W["stress"][2], color=C["orange"], lw=0.6, label="G on collector, W/m$^2$")
    qh = R["Q_hx"].reshape(-1, int(3600 / DT)).mean(1)
    ax[2].plot(np.arange(len(qh)) / 24, qh, color=C["red"], lw=0.8, label="heat to brooder (hourly mean), W")
    qf = R["Q_fire"].reshape(-1, int(3600 / DT)).mean(1)
    ax[2].fill_between(np.arange(len(qf)) / 24, 0, qf, color=C["gold"], alpha=0.5, label="firewood heat to store, W")
    ax[2].set(ylabel="W, W/m$^2$")
    ax[2].legend(fontsize=7, ncol=3, loc="upper right")
    ax[3].plot(t, 100 * R["soc"], color=C["green"], lw=0.8, label="battery SOC, %")
    ax[3].plot(t, 100 * R["melt"], color=C["gold"], lw=0.8, label="wax melt fraction, %")
    ax[3].set(ylabel="%", xlabel="day of batch", ylim=(0, 105))
    ax[3].legend(fontsize=7, ncol=2, loc="lower right")
    for a in ax:
        a.axvspan(3, 5, color=C["grey"], alpha=0.08)
    fig.tight_layout()
    save(fig, "02c_timeseries_stress.png")

    # firewood back-up on/off for the selected design
    fw = {sc: dict(solar_only=simulate(W[sc], store=STORE), with_firewood=simulate(W[sc], store=STORE, opt=Options(firewood=True)))
          for sc in W}
    out = dict(
        selected=dict(n_tubes=STORE.n_tubes, aperture_m2=round(STORE.aperture_m2, 2),
                      tank_L=STORE.tank_L, system_water_L=round(STORE.water_L, 1),
                      pcm_kg=STORE.pcm_kg, n_capsules=STORE.n_capsules,
                      UA_pcm_WK=round(STORE.UA_pcm, 1), UA_tank_WK=round(STORE.UA_loss, 2),
                      tank_id_mm=round(STORE.tank_id_mm)),
        grid_hours_cold=dict(tubes=tubes, tanks=tanks,
                             typical=grid["typical"].round(1).tolist(),
                             stress=grid["stress"].round(1).tolist()),
        pcm={n.replace("\n", " "): {sc: dict(band_pct=round(100 * v["frac_in_band"], 1),
                          hours_cold=round(v["hours_cold"], 1),
                          Tb_min=round(v["Tb_min"], 1), Tw_min=round(v["Tw_min"], 1),
                          Tw_max=round(v["Tw_max"], 1),
                          collected_kWh=round(v["E_coll"], 1), delivered_kWh=round(v["E_hx"], 1),
                          loop_kWh=round(v["E_loop"], 1))
                     for sc, v in d.items()} for n, d in pcm_res.items()},
        firewood={sc: {k: dict(band_pct=round(100 * v["frac_in_band"], 1), hours_cold=round(v["hours_cold"], 1),
                                 Tb_min=round(v["Tb_min"], 1), Tw_min=round(v["Tw_min"], 1),
                                 fires=v["fires"], wood_kg=round(v["wood_kg"], 1),
                                 fire_heat_kWh=round(v["E_fire"], 1))
                         for k, v in d.items()} for sc, d in fw.items()},
    )
    sel = out["pcm"]["beeswax 10 kg"]
    print("  selected:", out["selected"])
    for sc in sel:
        print("  ", sc, sel[sc])
    print("  firewood:", out["firewood"])
    record("02_system_sizing", out)


if __name__ == "__main__":
    main()
