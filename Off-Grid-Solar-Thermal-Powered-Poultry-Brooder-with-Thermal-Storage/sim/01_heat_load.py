"""01 - Brooder heat load over a 21-day batch.

Holds the brooder exactly at the set-point schedule and computes, hour by hour,
the envelope loss, the ventilation loss (with and without the heat recovery
ventilator) and the sensible heat given off by the chicks. The difference is
the heat the thermal store must deliver. Also plots the minimum ventilation
rate (CO2 limit) and the photoperiod, which drive the fan and LED loads.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from brooder.params import ENCL, FLOCK, AIR, RHO_AIR, CP_AIR, SITE
from brooder.models import (bird_weight, setpoint, bird_heat_total, sensible_fraction,
                            vent_min_m3h, light_hours)
from brooder.climate import hourly_weather
from brooder.plotstyle import plt, save, record, C


def load_profile(month, tmin_offset=0.0, hrv=True, seed=1):
    t, Ta, Gt, Gh, kt = hourly_weather(month, 21, 3600, np.random.default_rng(seed),
                                       tmin_offset=tmin_offset)
    days = t / 86400
    env = np.array([ENCL.UA * (setpoint(d) - ta) for d, ta in zip(days, Ta)])
    V = np.array([vent_min_m3h(d) for d in days])
    eps = AIR["hrv_eff_design"] if hrv else 0.0
    vent = RHO_AIR * CP_AIR * V / 3600 * (1 - eps) * (np.array([setpoint(d) for d in days]) - Ta)
    birds = np.array([FLOCK["n_birds"] * bird_heat_total(bird_weight(d), setpoint(d))
                      * sensible_fraction(setpoint(d)) for d in days])
    need = np.maximum(0, env + vent - birds)
    return days, Ta, env, vent, birds, need, V


def main():
    print("01 heat load")
    out = {}
    fig, ax = plt.subplots(2, 2, figsize=(10, 6.4))
    # design month June, with HRV
    d, Ta, env, vent, birds, need, V = load_profile(6)
    _, _, _, vent0, _, need0, _ = load_profile(6, hrv=False)
    _, _, _, _, _, need_cold, _ = load_profile(6, tmin_offset=-4)
    _, _, _, _, _, need_jan, _ = load_profile(1)
    daily = lambda x: x.reshape(21, 24).sum(1) / 1000      # kWh/day
    a = ax[0, 0]
    a.plot(d, env, color=C["blue"], lw=0.9, label="envelope loss")
    a.plot(d, vent, color=C["purple"], lw=0.9, label="ventilation loss (HRV 60 %)")
    a.plot(d, -birds, color=C["green"], lw=0.9, label="chick sensible heat (negative)")
    a.plot(d, need, color=C["red"], lw=1.4, label="heat the store must supply")
    a.axhline(0, color="k", lw=0.5)
    a.set(xlabel="day of batch", ylabel="W", title="Hourly heat balance, June design month")
    a.legend(fontsize=7, loc="lower left", ncol=2)
    a.set_ylim(-280, 150)
    a = ax[0, 1]
    x = np.arange(21) + 0.5
    a.bar(x - 0.3, daily(need0), 0.3, color=C["grey"], label="June, no HRV")
    a.bar(x, daily(need), 0.3, color=C["red"], label="June, HRV 60 %")
    a.bar(x + 0.3, daily(need_jan), 0.3, color=C["blue"], label="January (rainy season)")
    a.plot(x, daily(need_cold), "k_", ms=7, label="June cold snap (nights 4 °C colder)")
    a.set(xlabel="day of batch", ylabel="kWh/day", title="Daily heat demand")
    a.legend(fontsize=7)
    a = ax[1, 0]
    a.plot(d, V, color=C["purple"])
    a.set(xlabel="day of batch", ylabel="m$^3$/h", title="Minimum ventilation (CO$_2$ < 2,500 ppm)")
    a2 = a.twinx()
    a2.plot(d, [bird_weight(x) for x in d], color=C["gold"], ls="--")
    a2.set_ylabel("body weight, kg", color=C["gold"])
    a2.grid(False)
    a = ax[1, 1]
    dd = np.arange(22)
    a.step(dd, [setpoint(x) for x in dd], where="post", color=C["orange"], label="air set-point, °C")
    a.fill_between(dd, [setpoint(x) - 1 for x in dd], [setpoint(x) + 2 for x in dd],
                   step="post", color=C["orange"], alpha=0.15, label="acceptable band")
    a.axhspan(33, 36, color=C["red"], alpha=0.06, label="original brief: 33-36 °C")
    a.set(xlabel="day of batch", ylabel="°C", title="Temperature and light schedule", ylim=(20, 38))
    a3 = a.twinx()
    a3.step(dd, [light_hours(x) for x in dd], where="post", color=C["grey"])
    a3.set_ylabel("light hours/day", color=C["grey"])
    a3.set_ylim(0, 26)
    a3.grid(False)
    a.legend(fontsize=7, loc="lower left")
    fig.tight_layout()
    save(fig, "01_heat_load.png")

    out = dict(
        UA_envelope_WK=round(ENCL.UA, 2), U_wall=round(ENCL.U, 3),
        peak_need_W=round(float(need.max()), 0),
        peak_need_cold_W=round(float(load_profile(6, -4)[5].max()), 0),
        week1_kWh_day=round(float(daily(need)[:7].mean()), 2),
        week1_kWh_day_cold=round(float(daily(need_cold)[:7].mean()), 2),
        batch_kWh_june=round(float(need.sum() / 1000), 1),
        batch_kWh_june_noHRV=round(float(need0.sum() / 1000), 1),
        batch_kWh_june_cold=round(float(need_cold.sum() / 1000), 1),
        batch_kWh_jan=round(float(need_jan.sum() / 1000), 1),
        heating_days_needed_june=int((daily(need) > 0.05).sum()),
        vent_min_day0=round(vent_min_m3h(0), 1), vent_min_day21=round(vent_min_m3h(21), 1),
    )
    out["hrv_saving_pct"] = round(100 * (1 - out["batch_kWh_june"] / out["batch_kWh_june_noHRV"]), 1)
    for k, v in out.items():
        print(f"  {k}: {v}")
    record("01_heat_load", out)


if __name__ == "__main__":
    main()
