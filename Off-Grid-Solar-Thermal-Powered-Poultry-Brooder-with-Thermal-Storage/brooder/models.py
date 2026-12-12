"""Bird heat/CO2 production and the coupled system model.

Bird model
  Total heat production per bird (CIGR, Pedersen & Saelvik 2002):
      Phi_tot = 10.62 * m^0.75  [W],  m in kg, at 20 C
  Temperature correction (CIGR form):  x [1 + 4e-5 (20 - T)^3]
  Sensible share: assumption, 0.60 at 20 C falling to 0.35 at 35 C (the CIGR
  trend that evaporative loss dominates at brooding temperatures).
  CO2: 0.185 m3/h per hpu (1 hpu = 1 kW total heat at 20 C).

System model (lumped, explicit Euler, dt = 120 s)
  Brooder air+litter node  <- heater core, birds, lamp;  -> envelope, ventilation
  Collector node (tubes + header) -> store via pumped loop P2 (differential control)
  Store water node <- solar loop, firewood (manual);  -> PCM, heater core, losses
  PCM node (enthalpy method)
  Battery state of charge    <- PV;                       -> fans, pump, LED, controller
"""
from dataclasses import dataclass, replace
import numpy as np
from .params import FLOCK, AIR, RHO_AIR, CP_AIR, CP_W, ENCL, STORE, ELEC


def bird_weight(day):
    return float(np.interp(day, FLOCK["weight_days"], FLOCK["weight_kg"]))


def setpoint(day):
    return float(np.interp(day, FLOCK["setpoint_days"], FLOCK["setpoint_C"]))


def bird_heat_total(m, T):
    return 10.62 * m ** 0.75 * (1 + 4e-5 * (20 - T) ** 3)


def sensible_fraction(T):
    return float(np.clip(0.60 - (T - 20) * (0.25 / 15), 0.35, 0.60))


def vent_min_m3h(day, n=None):
    """Minimum ventilation from the CO2 limit (dominant) with a 3 m3/h floor."""
    n = n or FLOCK["n_birds"]
    hpu = n * 10.62 * bird_weight(day) ** 0.75 / 1000.0
    co2 = 0.185 * hpu
    v = co2 / ((FLOCK["co2_limit_ppm"] - FLOCK["co2_outdoor_ppm"]) * 1e-6)
    return max(3.0, v)


def light_hours(day):
    """Photoperiod: 23L:1D days 0-3, ramp to 20L by day 7, 18L from day 8."""
    if day < 4:
        return 23.0
    if day < 8:
        return 23.0 - (day - 3) * 0.75
    return 18.0


def light_on(t_s):
    day = t_s / 86400.0
    h = (t_s % 86400) / 3600.0
    dark = 24 - light_hours(int(day))
    # dark period starts at 22:00
    start = 22.0
    end = (start + dark) % 24
    if dark <= 0:
        return True
    if start < end:
        return not (start <= h < end)
    return not (h >= start or h < end)


# ------------------------------------------------------------- PCM enthalpy --
def pcm_H(T, s):
    """Specific enthalpy J/kg relative to solid at 20 C."""
    Ts, Tl = s.pcm_T_solidus, s.pcm_T_liquidus
    cs, cl, L = s.pcm_cp_s * 1e3, s.pcm_cp_l * 1e3, s.pcm_latent_kJkg * 1e3
    if T <= Ts:
        return cs * (T - 20)
    Hs = cs * (Ts - 20)
    if T <= Tl:
        return Hs + (L / (Tl - Ts) + 0.5 * (cs + cl)) * (T - Ts)
    Hl = Hs + L + 0.5 * (cs + cl) * (Tl - Ts)
    return Hl + cl * (T - Tl)


def pcm_T(H, s):
    Ts, Tl = s.pcm_T_solidus, s.pcm_T_liquidus
    cs, cl, L = s.pcm_cp_s * 1e3, s.pcm_cp_l * 1e3, s.pcm_latent_kJkg * 1e3
    Hs = cs * (Ts - 20)
    Hl = Hs + L + 0.5 * (cs + cl) * (Tl - Ts)
    if H <= Hs:
        return 20 + H / cs
    if H <= Hl:
        return Ts + (H - Hs) / (L / (Tl - Ts) + 0.5 * (cs + cl))
    return Tl + (H - Hl) / cl


def pcm_melt_fraction(H, s):
    Ts = s.pcm_T_solidus
    cs, cl, L = s.pcm_cp_s * 1e3, s.pcm_cp_l * 1e3, s.pcm_latent_kJkg * 1e3
    Hs = cs * (Ts - 20)
    Hl = Hs + L + 0.5 * (cs + cl) * (s.pcm_T_liquidus - Ts)
    return float(np.clip((H - Hs) / (Hl - Hs), 0, 1))


# ------------------------------------------------------------ system model --
@dataclass
class Options:
    hrv: bool = True
    firewood: bool = False          # manual firewood back-up under the store
    brooder_C: float = 45e3         # J/K, air + litter + lining + chicks
    T_w0: float = 60.0


def simulate(weather, encl=ENCL, store=STORE, elec=ELEC, opt=Options(), dt=120.0,
             record=True):
    """Nodes: brooder air, collector loop water (tubes + header), store water,
    beeswax, battery. The store stands on a firebox at ground level, so heat
    reaches it from the collector only while the solar-loop pump P2 runs."""
    t, Ta, Gt, Gh, kt = weather
    n = len(t)
    n_birds = FLOCK["n_birds"]
    C_w = store.water_L * CP_W
    C_c = store.collector_water_L * CP_W
    m_pcm = store.pcm_kg
    UA_env = encl.UA
    UA_tank = store.UA_loss
    UA_pcm = store.UA_pcm
    mcp_loop = store.loop_flow_Lmin / 60 * CP_W              # W/K while P2 runs
    hx_C = RHO_AIR * CP_AIR * AIR["hx_airflow_m3h"] / 3600
    batt_cap = elec.batt_Ah * elec.batt_V * 3600             # J
    batt_min = batt_cap * (1 - elec.batt_dod)

    T_b = setpoint(0)
    T_w = opt.T_w0
    T_c = opt.T_w0
    H_p = pcm_H(T_w, store) if m_pcm > 0 else 0.0
    E_b = batt_cap
    heat_on = False
    loop_on = False
    firing, fire_left = False, 0.0

    rec = {k: np.zeros(n) for k in
           ("T_b", "T_w", "T_c", "T_pcm", "melt", "Q_hx", "Q_coll", "Q_fire", "Q_env",
            "Q_vent", "Q_birds", "soc", "vent", "Tset", "P_pv", "P_load")} if record else None
    acc = dict(E_coll=0.0, E_loop=0.0, E_fire=0.0, wood_kg=0.0, fires=0, E_hx=0.0, E_unmet=0.0,
               E_pv=0.0, E_load=0.0, E_shed=0.0, E_spill=0.0)

    for i in range(n):
        day = t[i] / 86400.0
        hour = (t[i] % 86400) / 3600.0
        Ts = setpoint(day)
        m = bird_weight(day)
        phi = bird_heat_total(m, T_b)
        Q_birds = n_birds * phi * sensible_fraction(T_b)

        # proportional cooling ventilation (PWM fans): ramps from the CO2
        # minimum to the maximum between Ts+0.5 and Ts+2 K, opening the HRV
        # bypass in proportion so warm air is not recovered when it is not wanted
        x = min(1.0, max(0.0, (T_b - Ts - 0.5) / 1.5))
        boost = x > 0.5
        vmin = vent_min_m3h(day)
        V = vmin + x * (AIR["vent_max_m3h"] - vmin)
        eps = (AIR["hrv_eff_design"] if opt.hrv else 0.0) * (1 - x)
        Q_vent = RHO_AIR * CP_AIR * V / 3600 * (1 - eps) * (T_b - Ta[i])
        Q_env = UA_env * (T_b - Ta[i])

        if T_b < Ts - 0.5:
            heat_on = True
        elif T_b > Ts + 0.3:
            heat_on = False
        # solar-loop differential controller
        if T_c > T_w + store.loop_dT_on:
            loop_on = True
        elif T_c < T_w + store.loop_dT_off:
            loop_on = False

        # electrical balance
        lamp = light_on(t[i])
        P_load = elec.ctrl_W + 2 * (elec.fan_hrv_boost_W if boost else elec.fan_hrv_W) \
            + (elec.led_W if lamp else 0.0)
        have_power = E_b > batt_min or Gt[i] > 150
        can_heat = heat_on and have_power
        if can_heat:
            P_load += elec.pump_W + elec.fan_recirc_W
        run_loop = loop_on and have_power
        if run_loop:
            P_load += elec.loop_pump_W
        P_pv = elec.pv_Wp * Gt[i] / 1000 * elec.pv_derate
        E_b += (P_pv - P_load) * dt
        if E_b > batt_cap:
            acc["E_spill"] += E_b - batt_cap
            E_b = batt_cap
        if E_b < batt_min:
            acc["E_shed"] += (batt_min - E_b)
            E_b = batt_min

        # firewood back-up: checked at the evening round, fired until the store
        # reaches fire_stop_C or fire_max_h has passed
        if opt.firewood and not firing and T_w < store.fire_trigger_C and \
                any(abs(hour - h) < dt / 7200 for h in store.fire_check_hours):
            firing, fire_left = True, store.fire_max_h * 3600
            acc["fires"] += 1
        Q_fire = 0.0
        if firing:
            Q_fire = store.fire_kW_to_water * 1000
            fire_left -= dt
            if fire_left <= 0 or T_w >= store.fire_stop_C:
                firing = False

        Q_hx = 0.0
        if can_heat and T_w > T_b:
            Q_hx = AIR["hx_effectiveness"] * hx_C * (T_w - T_b)
        Q_heat_need = max(0.0, Q_env + Q_vent - Q_birds)
        if heat_on and Q_hx < 1e-6:
            acc["E_unmet"] += Q_heat_need * dt

        lamp_heat = elec.led_W if lamp else 0.0
        dTb = (Q_hx + Q_birds + lamp_heat - Q_env - Q_vent) / opt.brooder_C * dt

        # collector node (water-in-glass tubes + header), mean temperature T_c
        dT = T_c - Ta[i]
        G = Gt[i]
        Q_coll = store.aperture_m2 * (store.eta0 * G - store.a1 * dT - store.a2 * dT * dT)
        if G <= 0:
            Q_coll = -store.aperture_m2 * 0.6 * store.a1 * dT
        if T_c > 98 and Q_coll > 0:
            Q_coll = 0.0                                    # boiling at the open vent
        Q_loop = mcp_loop * (T_c - T_w) if run_loop else 0.0
        Q_loop_loss = store.loop_pipe_UA * (T_c - Ta[i]) if run_loop else 0.0
        dTc = (Q_coll - Q_loop - Q_loop_loss) / C_c * dt

        Q_loss = UA_tank * (T_w - Ta[i])
        if m_pcm > 0:
            T_p = pcm_T(H_p, store)
            Q_p = UA_pcm * (T_w - T_p)
            H_p += Q_p * dt / m_pcm
        else:
            T_p, Q_p = T_w, 0.0
        dTw = (Q_loop + Q_fire - Q_hx - Q_loss - Q_p) / C_w * dt

        T_b += dTb
        T_w = min(T_w + dTw, 100.0)
        T_c = min(T_c + dTc, 100.0)

        acc["E_coll"] += max(Q_coll, 0) * dt
        acc["E_loop"] += Q_loop * dt
        acc["E_fire"] += Q_fire * dt
        acc["E_hx"] += Q_hx * dt
        acc["E_pv"] += P_pv * dt
        acc["E_load"] += P_load * dt
        if record:
            r = rec
            r["T_b"][i], r["T_w"][i], r["T_c"][i], r["T_pcm"][i] = T_b, T_w, T_c, T_p
            r["melt"][i] = pcm_melt_fraction(H_p, store) if m_pcm > 0 else 0
            r["Q_hx"][i], r["Q_coll"][i], r["Q_fire"][i] = Q_hx, Q_coll, Q_fire
            r["Q_env"][i], r["Q_vent"][i], r["Q_birds"][i] = Q_env, Q_vent, Q_birds
            r["soc"][i] = E_b / batt_cap
            r["vent"][i], r["Tset"][i] = V, Ts
            r["P_pv"][i], r["P_load"][i] = P_pv, P_load

    fires = acc.pop("fires")
    out = {k: v / 3.6e6 for k, v in acc.items() if k != "wood_kg"}       # kWh
    out["fires"] = fires
    out["wood_kg"] = acc["E_fire"] / store.fire_eff / (store.wood_MJ_kg * 1e6)
    if record:
        Tb, Tset = rec["T_b"], rec["Tset"]
        out["frac_in_band"] = float(np.mean((Tb >= Tset - 1.0) & (Tb <= Tset + 2.0)))
        out["frac_cold"] = float(np.mean(Tb < Tset - 2.0))
        out["hours_cold"] = float(np.sum(Tb < Tset - 2.0) * dt / 3600)
        out["Tb_min"] = float(Tb.min())
        out["Tw_min"] = float(rec["T_w"].min())
        out["Tw_max"] = float(rec["T_w"].max())
        out["Tc_max"] = float(rec["T_c"].max())
        out["soc_min"] = float(rec["soc"].min())
        out["rec"] = rec
    return out
