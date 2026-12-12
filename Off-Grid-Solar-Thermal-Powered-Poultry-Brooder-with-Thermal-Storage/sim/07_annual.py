"""07 - Whole-year performance: one 21-day batch started in each month.

For every month the selected design is run twice with the firewood back-up
enabled (dt = 120 s):
  typical : AR(1) daily clearness around the derated monthly mean
  stress  : the same month with two overcast days (KT = 0.20) on days 3-4
            and nights 3 K colder than the monthly mean
Reported per batch: share of time in the comfort band, hours more than 2 K
below set-point, heat delivered to the chicks, solar heat into the store,
firewood heat and mass, number of fires, solar share of the store's heat
input, and the battery minimum state of charge.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from brooder.params import STORE
from brooder.climate import hourly_weather
from brooder.models import simulate, Options
from brooder.plotstyle import plt, save, record, C

DT = 120.0
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def run(month, stress):
    rng = np.random.default_rng(7)
    kw = dict(overcast=(3, 2, 0.20), tmin_offset=-3) if stress else {}
    W = hourly_weather(month, 21, DT, rng, **kw)
    r = simulate(W, store=STORE, opt=Options(firewood=True))
    solar = r["E_loop"]
    R = r["rec"]
    hot = float(np.sum(R["T_b"] > R["Tset"] + 2.0) * DT / 3600)
    return dict(hours_hot=round(hot, 1), Tb_max=round(float(R["T_b"].max()), 1), band_pct=round(100 * r["frac_in_band"], 1), hours_cold=round(r["hours_cold"], 1),
                Tb_min=round(r["Tb_min"], 1), heat_to_chicks_kWh=round(r["E_hx"], 1),
                solar_to_store_kWh=round(solar, 1), fire_kWh=round(r["E_fire"], 1),
                wood_kg=round(r["wood_kg"], 1), fires=r["fires"],
                solar_share_pct=round(100 * solar / max(solar + r["E_fire"], 1e-9), 0),
                soc_min_pct=round(100 * r["soc_min"], 0), pv_shortfall_kWh=round(r["E_shed"], 2))


def main():
    print("07 annual")
    res = {sc: [run(m, sc == "stress") for m in range(1, 13)] for sc in ("typical", "stress")}
    x = np.arange(12)
    fig, ax = plt.subplots(3, 1, figsize=(10, 7.4), sharex=True)
    for k, (sc, col) in enumerate((("typical", C["blue"]), ("stress", C["red"]))):
        ax[0].bar(x + (k - 0.5) * 0.38, [r["solar_to_store_kWh"] for r in res[sc]], 0.38, color=col,
                  alpha=0.85, label=f"solar heat to store ({sc})")
        ax[0].bar(x + (k - 0.5) * 0.38, [r["fire_kWh"] for r in res[sc]], 0.38,
                  bottom=[r["solar_to_store_kWh"] for r in res[sc]], color=C["gold"],
                  alpha=0.9, label="firewood heat to store" if k == 0 else None, hatch="//" if k else None)
        ax[1].bar(x + (k - 0.5) * 0.38, [r["wood_kg"] for r in res[sc]], 0.38, color=col, label=sc)
        ax[2].bar(x + (k - 0.5) * 0.38, [r["hours_hot"] for r in res[sc]], 0.38, color=col, label=f"{sc}")
    ax[0].set(ylabel="kWh per batch", title=f"Heat into the store per 21-day batch ({STORE.n_tubes} tubes, "
              f"{STORE.tank_L:.0f} L store, firewood back-up)")
    ax[0].set_ylim(0, 52)
    ax[0].legend(fontsize=7, ncol=3, loc="upper left")
    ax[1].set(ylabel="kg per batch", title="Firewood used per batch")
    ax[1].legend(fontsize=7)
    for i, r in enumerate(res["stress"]):
        ax[1].text(i + 0.19, r["wood_kg"] + 0.3, f'{r["fires"]}', ha="center", fontsize=6, color=C["red"])
    ax[2].set(ylabel="hours per batch", title="Hours more than 2 °C above set-point (hours more than 2 °C below: 0 in every run)")
    ax[2].legend(fontsize=7, loc="upper left")
    ax[2].set_xticks(x, MONTHS)
    ax[2].set_xlabel("month in which the batch starts (numbers on the stress bars = fires lit)")
    fig.tight_layout()
    save(fig, "07_annual.png")
    for sc in res:
        print(" ", sc)
        for m, r in zip(MONTHS, res[sc]):
            print(f"    {m}: {r}")
    summ = {sc: dict(
        mean_solar_share_pct=round(float(np.mean([r["solar_share_pct"] for r in res[sc]])), 0),
        min_band_pct=min(r["band_pct"] for r in res[sc]),
        max_hours_cold=max(r["hours_cold"] for r in res[sc]),
        max_hours_hot=max(r["hours_hot"] for r in res[sc]),
        max_wood_kg=max(r["wood_kg"] for r in res[sc]),
        min_soc_pct=min(r["soc_min_pct"] for r in res[sc])) for sc in res}
    record("07_annual", dict(months=MONTHS, typical=res["typical"], stress=res["stress"], summary=summ))
    print(summ)


if __name__ == "__main__":
    main()
