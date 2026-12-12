"""04 - Cross-flow plate heat recovery ventilator (HRV) sizing.

Core: a stack of 4 mm fluted polypropylene sheet ('Correx'), each sheet's
flutes turned 90 degrees to the one below, so stale and fresh air cross in
alternate layers without mixing. Square core of side L.

Heat transfer: fully developed laminar flow in rectangular flutes
(Nu ~ 3.6 for a near-square duct, constant wall temperature, Incropera 2007),
wall conduction through 0.4 mm PP, epsilon-NTU for cross-flow with both
streams unmixed:
    eps = 1 - exp[(NTU^0.22 / Cr) * (exp(-Cr NTU^0.78) - 1)]
Pressure drop: f = 57/Re for a near-square duct, plus entry/exit losses.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
from brooder.params import RHO_AIR, CP_AIR
from brooder.models import vent_min_m3h
from brooder.plotstyle import plt, save, record, C

MU = 1.85e-5
K_AIR = 0.026
FLUTE_W, FLUTE_H, WALL = 3.6e-3, 3.2e-3, 0.4e-3     # 4 mm Correx flute
K_PP = 0.22


def core(L, n_layers, V_m3h):
    """Return effectiveness, pressure drop (Pa), area (m2) for a core of side L (m)
    with n_layers per stream, both streams at V_m3h."""
    Dh = 2 * FLUTE_W * FLUTE_H / (FLUTE_W + FLUTE_H)
    pitch = FLUTE_W + WALL
    n_flutes = int(L / pitch) * n_layers
    A_flow = n_flutes * FLUTE_W * FLUTE_H
    u = V_m3h / 3600 / A_flow
    Re = RHO_AIR * u * Dh / MU
    h = 3.6 * K_AIR / Dh
    A = 2 * L * L * n_layers                        # both faces of each layer
    U = 1 / (2 / h + WALL / K_PP)
    Cmin = RHO_AIR * CP_AIR * V_m3h / 3600
    NTU = U * A / Cmin
    Cr = 1.0
    eps = 1 - np.exp((NTU ** 0.22 / Cr) * (np.exp(-Cr * NTU ** 0.78) - 1))
    f = 57 / Re
    dp = f * (L / Dh) * RHO_AIR * u ** 2 / 2 + 1.5 * RHO_AIR * u ** 2 / 2
    return eps, dp, A, Re, u


def main():
    print("04 HRV")
    L = 0.20
    layers = np.arange(4, 31)
    flows = [vent_min_m3h(0), vent_min_m3h(10), vent_min_m3h(21)]
    fig, ax = plt.subplots(1, 2, figsize=(10, 3.4))
    for V, c in zip(flows, (C["blue"], C["green"], C["red"])):
        e = [core(L, n, V)[0] for n in layers]
        dp = [core(L, n, V)[1] for n in layers]
        ax[0].plot(layers, np.array(e) * 100, color=c, label=f"{V:.0f} m$^3$/h")
        ax[1].plot(layers, dp, color=c, label=f"{V:.0f} m$^3$/h")
    N = 16
    for a in ax:
        a.axvline(N, color=C["grey"], ls="--", lw=1)
        a.set_xlabel("layers per air stream (200 x 200 mm core)")
        a.legend(fontsize=7, title="flow", title_fontsize=7)
    ax[0].set(ylabel="sensible effectiveness, %", title="HRV effectiveness", ylim=(0, 100))
    ax[0].axhline(60, color=C["orange"], lw=0.8)
    ax[1].set(ylabel="Pa", title="Core pressure drop per stream")
    ax[1].axhline(25, color=C["orange"], lw=0.8)
    ax[1].text(5, 26.5, "practical limit for small 12 V axial fans", fontsize=7, color=C["orange"])
    fig.tight_layout()
    save(fig, "04_hrv.png")

    out = dict(core_mm=f"{L*1000:.0f} x {L*1000:.0f} x {(N*2)*(FLUTE_H+WALL)*1000:.0f}",
               layers_per_stream=N, sheets_total=2 * N)
    for V in flows:
        e, dp, A, Re, u = core(L, N, V)
        out[f"at_{V:.0f}m3h"] = dict(eff_pct=round(100 * e, 1), dp_Pa=round(dp, 1),
                                     Re=round(Re), u_ms=round(u, 2))
    out["area_m2"] = round(core(L, N, 10)[2], 2)
    for k, v in out.items():
        print(f"  {k}: {v}")
    record("04_hrv", out)


if __name__ == "__main__":
    main()
