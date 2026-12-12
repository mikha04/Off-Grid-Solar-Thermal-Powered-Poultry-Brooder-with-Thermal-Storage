"""03 - PV and battery sizing for the control and fan loads.

Builds the 24-hour electrical load profile on day 1 and day 21, checks the
energy balance month by month for the selected PV array, and works out what
storing heat in a battery would cost compared with storing it in water and wax
(the reason the design has no electric heating element).
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from brooder.params import ELEC, STORE, SITE, CP_W
from brooder.climate import hourly_weather
from brooder.models import light_on
from brooder.plotstyle import plt, save, record, C


def load_profile(day, heat_duty):
    """Hourly load (W) by component. heat_duty: fraction of each hour the
    pump and recirculation fan run (from the system model, night > day)."""
    h = np.arange(24)
    lamp = np.array([ELEC.led_W if light_on(day * 86400 + x * 3600 + 1800) else 0 for x in h])
    ctrl = np.full(24, ELEC.ctrl_W)
    hrv = np.full(24, 2 * ELEC.fan_hrv_W)
    duty = np.array([heat_duty * (1.6 if (x < 7 or x > 18) else 0.4) for x in h]).clip(0, 1)
    pump = ELEC.pump_W * duty
    rec = ELEC.fan_recirc_W * duty
    solar = np.array([ELEC.loop_pump_W if 9 <= x < 16 else 0 for x in h], float)
    return dict(controller=ctrl, HRV_fans=hrv, LED=lamp, pump=pump, recirc_fan=rec, solar_pump=solar)


def main():
    print("03 PV + battery")
    fig, ax = plt.subplots(1, 3, figsize=(11, 3.3))
    res = {}
    for a, day, duty, title in ((ax[0], 1, 0.45, "Day 1 load profile"),
                                (ax[1], 21, 0.05, "Day 21 load profile")):
        p = load_profile(day, duty)
        bottom = np.zeros(24)
        cols = [C["grey"], C["purple"], C["gold"], C["blue"], C["red"], C["orange"]]
        for (k, v), c in zip(p.items(), cols):
            a.bar(np.arange(24), v, bottom=bottom, color=c, label=k.replace("_", " "), width=0.85)
            bottom += v
        e = bottom.sum()
        res[f"day{day}_Wh"] = round(float(e), 0)
        night = bottom[np.r_[0:7, 18:24]].sum()
        res[f"day{day}_night_Wh"] = round(float(night), 0)
        a.set(title=f"{title} ({e:.0f} Wh/day)", xlabel="hour", ylabel="W", ylim=(0, 18))
    ax[0].legend(fontsize=7, ncol=2, loc="upper center")

    # monthly PV yield for the selected array vs the worst daily load
    yields = []
    for m in range(1, 13):
        t, Ta, Gt, Gh, kt = hourly_weather(m, 30, 3600, np.random.default_rng(m), tilt_deg=STORE.tilt_deg)
        yields.append(ELEC.pv_Wp * Gt.sum() / 1000 * ELEC.pv_derate / 30)
    months = "JFMAMJJASOND"
    a = ax[2]
    a.bar(range(12), yields, color=C["orange"], label=f"{ELEC.pv_Wp:.0f} Wp yield")
    a.axhline(res["day1_Wh"], color=C["red"], ls="--", lw=1, label="day-1 load")
    a.set_xticks(range(12), list(months))
    a.set(title="PV yield vs electrical load", ylabel="Wh/day")
    a.legend(fontsize=7, loc="lower left")
    fig.tight_layout()
    save(fig, "03_pv_battery.png")

    usable_Wh = ELEC.batt_Ah * ELEC.batt_V * ELEC.batt_dod
    res.update(pv_Wp=ELEC.pv_Wp, battery=f"{ELEC.batt_Ah:.0f} Ah {ELEC.batt_V:.0f} V AGM",
               battery_usable_Wh=usable_Wh,
               nights_autonomy=round(usable_Wh / res["day1_night_Wh"], 1),
               pv_june_Wh_day=round(yields[5]), pv_jan_Wh_day=round(yields[0]),
               surplus_june_Wh_day=round(yields[5] - res["day1_Wh"]))

    # battery-as-heater vs water/wax storage, $ per kWh of stored heat
    lead_acid_usd_per_kWh_usable = 75 / (0.6 * 0.5)       # ~US$75 per 12V 50Ah, 50 % DoD
    lfp_usd_per_kWh_usable = 220 / (1.28 * 0.8)           # ~US$220 per 12V 100Ah LFP
    water_kWh = 100 * CP_W * 35 / 3.6e6                   # 100 L over 75->40 C
    wax_kWh = 10 * (150 + 2.35 * 35) / 3600
    store_cost = 75 + 18 + 45 + 16                         # tank, insulation, wax, capsules
    res["heat_storage_cost"] = dict(
        lead_acid_usd_per_kWh=round(lead_acid_usd_per_kWh_usable),
        lifepo4_usd_per_kWh=round(lfp_usd_per_kWh_usable),
        water_plus_wax_kWh=round(water_kWh + wax_kWh, 2),
        water_plus_wax_usd_per_kWh=round(store_cost / (water_kWh + wax_kWh)))
    for k, v in res.items():
        print(f"  {k}: {v}")
    record("03_pv_battery", res)


if __name__ == "__main__":
    main()
