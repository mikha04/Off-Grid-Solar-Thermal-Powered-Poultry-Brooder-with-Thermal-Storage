"""06 - Simple economics: cost per batch of the usual brooding methods versus
the solar-thermal brooder, and the payback period of the prototype.

All prices are December 2026 Zimbabwe values where a source exists (ZERA LPG
and petrol prices) and stated assumptions otherwise. The point is the order of
magnitude, not a business plan: every input is a parameter below.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import csv
import numpy as np
from brooder.plotstyle import plt, save, record, C, ROOT

# brooding hours for a 250 W infrared lamp per 50 chicks: full on in week 1,
# 75 % in week 2, 50 % in week 3 (typical smallholder practice)
LAMP_kW = 0.25
LAMP_HOURS = 7 * 24 * (1.0 + 0.75 + 0.50)
HEAT_kWh = LAMP_kW * LAMP_HOURS                  # ~95 kWh of heat per batch

def _capex():
    import csv
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "bom", "bom.csv")
    rows = list(csv.reader(open(path)))
    tot = [r for r in rows if r[1] == "TOTAL"][0]
    return round(float(tot[6]) * 1.05, 2)


P = dict(
    grid_usd_per_kWh=0.12,       # assumption: ZESA blended domestic rate
    lpg_usd_per_kg=1.76,         # ZERA maximum retail price, Oct 2026
    lpg_kWh_per_kg=12.8,         # lower heating value
    lpg_heater_eff=0.85,
    petrol_usd_per_L=2.05,       # ZERA, Oct 2026
    genset_L_per_h=0.45,         # 1 kVA petrol set at light load
    outage_h_per_day=10,         # load-shedding hours a farmer covers with a genset
    batches_per_year=6,
    bird_value_usd=5.0,          # live broiler at 5-6 weeks (assumption)
    birds_saved_per_batch=2,     # cold-stress mortality avoided (assumption, 4 % of 50)
    capex_usd=_capex(),         # full market value of the BOM + 5 % (bom/bom.csv), as a farmer would pay
    wood_kg_per_batch=7.0,       # firewood back-up, stress case (sim 02)
    wood_usd_per_kg=0.10,        # assumption: bought firewood; zero if gathered
    om_usd_per_year=25.0,        # filters, a broken tube, fan; battery every ~4 yr
)


def main():
    print("06 economics")
    per_batch = {
        "Grid lamp (no outages)": HEAT_kWh * P["grid_usd_per_kWh"],
        "LPG gas brooder": HEAT_kWh / (P["lpg_kWh_per_kg"] * P["lpg_heater_eff"]) * P["lpg_usd_per_kg"],
        "Grid lamp + petrol genset in outages": (HEAT_kWh * P["grid_usd_per_kWh"]
                                                 * (1 - P["outage_h_per_day"] / 24)
                                                 + 21 * P["outage_h_per_day"] * 0.75
                                                 * P["genset_L_per_h"] * P["petrol_usd_per_L"]),
    }
    mort = P["birds_saved_per_batch"] * P["bird_value_usd"]
    years = np.arange(0, 6.01, 0.5)
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.4))
    names = list(per_batch)
    ax[0].barh(names, [per_batch[n] for n in names], color=[C["blue"], C["orange"], C["red"]])
    for i, n in enumerate(names):
        ax[0].text(per_batch[n] + 2, i, f"US${per_batch[n]:.0f}", va="center", fontsize=8)
    ax[0].set(xlabel="US$ per 21-day batch of 50 chicks", title="Heating cost of the usual methods",
              xlim=(0, max(per_batch.values()) * 1.25))
    payback = {}
    for n, col in zip(names, (C["blue"], C["orange"], C["red"])):
        for with_m, ls in ((False, "--"), (True, "-")):
            wood = P["wood_kg_per_batch"] * P["wood_usd_per_kg"]
            yearly = (per_batch[n] - wood + (mort if with_m else 0)) * P["batches_per_year"] - P["om_usd_per_year"]
            cash = -P["capex_usd"] + yearly * years
            ax[1].plot(years, cash, color=col, ls=ls, lw=1.2,
                       label=f"{n.split(' (')[0]}{' + mortality' if with_m else ''}")
            payback[f"{n}{' + mortality' if with_m else ''}"] = round(P["capex_usd"] / yearly, 1) if yearly > 0 else None
    ax[1].axhline(0, color="k", lw=0.6)
    ax[1].set(xlabel="years", ylabel="US$", title="Cumulative saving vs the prototype cost",
              ylim=(-500, 1500))
    ax[1].legend(fontsize=6.5, ncol=1, loc="upper left")
    fig.tight_layout()
    save(fig, "06_economics.png")
    out = dict(assumptions=P, heat_kWh_per_batch=round(HEAT_kWh, 1),
               cost_per_batch_usd={k: round(v, 2) for k, v in per_batch.items()},
               mortality_value_per_batch_usd=mort, payback_years=payback)
    for k, v in out.items():
        print(f"  {k}: {v}")
    record("06_economics", out)


if __name__ == "__main__":
    main()
