"""05 - Simplified 2D airflow and temperature field inside the brooder.

Long vertical section through the chick space (1.40 m x 0.50 m), night-time
week-1 condition (outdoor 8 C, chicks on day 3). Model:
  * 2D incompressible flow, stream function / vorticity form, Boussinesq buoyancy
  * constant eddy viscosity (nu_t = 1.5e-4 m2/s, Pr_t = 0.85), a deliberately
    simple closure: results are for comparing layouts, not absolute accuracy
  * walls: no-slip, U-value heat loss to outside (Robin condition); the two
    side walls not in the section are a volumetric loss term
  * floor: chick sensible heat as a uniform flux
  * closed heater loop: air leaving through the return opening is reheated by
    the heater core and re-enters at the supply; heater power is set by a PI
    controller holding the chick-zone (0-100 mm) mean at the day-3 set-point
Three layouts of the openings on the service-module end wall are compared.
"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla
from brooder.params import ENCL, AIR, RHO_AIR, CP_AIR, FLOCK
from brooder.models import bird_heat_total, bird_weight, sensible_fraction, setpoint
from brooder.plotstyle import plt, save, record, C

L, H, W = ENCL.L_mm / 1000, ENCL.H_mm / 1000, ENCL.W_mm / 1000
DX = 0.0125
NX, NY = int(round(L / DX)) + 1, int(round(H / DX)) + 1
NU = 1.5e-4
ALPHA = NU / 0.85
G, BETA = 9.81, 1 / 305.0
T_OUT = 8.0
DAY = 3
U_WALL = ENCL.U


def build_poisson():
    nI = (NX - 2) * (NY - 2)
    idx = np.arange(nI).reshape(NY - 2, NX - 2)
    main = -4 * np.ones(nI)
    rows, cols, vals = [np.arange(nI)], [np.arange(nI)], [main]
    for dj, di in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        a = idx[max(0, -dj):NY - 2 - max(0, dj), max(0, -di):NX - 2 - max(0, di)].ravel()
        b = idx[max(0, dj):NY - 2 + min(0, dj), max(0, di):NX - 2 + min(0, di)].ravel()
        rows.append(a); cols.append(b); vals.append(np.ones(len(a)))
    A = sp.csc_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))),
                      shape=(nI, nI)) / DX ** 2
    return spla.splu(A)


def boundary_psi(openings):
    """openings: list of (wall, s0, s1, u_out) with wall in 'left','top','right','bottom'
    and s along the wall in metres (x for top/bottom, y for left/right).
    Returns psi on the boundary (array NY x NX, only edges meaningful), and the
    mask of boundary nodes inside openings."""
    psi = np.zeros((NY, NX))
    mask = np.zeros((NY, NX), bool)
    path = [(0, i) for i in range(NX)] + [(j, NX - 1) for j in range(1, NY)] + \
           [(NY - 1, i) for i in range(NX - 2, -1, -1)] + [(j, 0) for j in range(NY - 2, 0, -1)]

    def wall_of(a, b):
        (j0, i0), (j1, i1) = a, b
        if j0 == j1 == 0: return "bottom", (i0 + i1) / 2 * DX
        if i0 == i1 == NX - 1: return "right", (j0 + j1) / 2 * DX
        if j0 == j1 == NY - 1: return "top", (i0 + i1) / 2 * DX
        return "left", (j0 + j1) / 2 * DX

    def u_out(wall, s):
        for w, s0, s1, u in openings:
            if w == wall and s0 <= s <= s1:
                return u
        return 0.0

    val = 0.0
    psi[path[0]] = 0.0
    for a, b in zip(path[:-1], path[1:]):
        w, s = wall_of(a, b)
        val += u_out(w, s) * DX
        psi[b] = val
        if u_out(w, s) != 0:
            mask[a] = mask[b] = True
    psi[0, 0] = 0.0
    return psi, mask


def run(layout, t_end=900.0, verbose=False):
    V = AIR["hx_airflow_m3h"] / 3600 / W            # m2/s per metre depth
    ops = layout["openings"](V)
    psi_b, omask = boundary_psi(ops)
    # where is the supply? (negative u_out = inflow)
    sup = [o for o in ops if o[3] < 0][0]
    lu = build_poisson()
    Ts = setpoint(DAY)
    T = np.full((NY, NX), Ts)
    om = np.zeros((NY, NX))
    psi = psi_b.copy()
    q_birds = FLOCK["n_birds"] * bird_heat_total(bird_weight(DAY), Ts) * sensible_fraction(Ts)
    q_floor = q_birds / (L * W)
    k_eff = RHO_AIR * CP_AIR * ALPHA
    Q_heat, integ = 60.0, 0.0
    chick = slice(1, int(0.10 / DX) + 1)
    dt = 0.4 * DX / 0.55          # fixed: buoyant plumes reach ~0.5 m/s whatever the supply speed
    dt = min(dt, 0.2 * DX ** 2 / NU)
    n = int(t_end / dt)
    acc = dict(T=np.zeros_like(T), u=np.zeros_like(T), v=np.zeros_like(T), Q=0.0, k=0)
    sup_nodes = np.zeros((NY, NX), bool)
    for j in range(NY):
        for i in (0, NX - 1):
            y = j * DX
            if sup[0] == ("left" if i == 0 else "right") and sup[1] <= y <= sup[2]:
                sup_nodes[j, i] = True
    for j in (0, NY - 1):
        for i in range(NX):
            x = i * DX
            if sup[0] == ("bottom" if j == 0 else "top") and sup[1] <= x <= sup[2]:
                sup_nodes[j, i] = True
    ret_nodes = omask & ~sup_nodes
    ret_idx = []
    for j, i in zip(*np.nonzero(ret_nodes)):
        jj = 1 if j == 0 else (NY - 2 if j == NY - 1 else j)
        ii = 1 if i == 0 else (NX - 2 if i == NX - 1 else i)
        if (j in (0, NY - 1)) and (i in (0, NX - 1)):
            continue
        ret_idx.append(((j, i), (jj if j in (0, NY - 1) else j, ii if i in (0, NX - 1) else i)))
    for step in range(n):
        # velocities
        u = np.zeros_like(T); v = np.zeros_like(T)
        u[1:-1, 1:-1] = (psi[2:, 1:-1] - psi[:-2, 1:-1]) / (2 * DX)
        v[1:-1, 1:-1] = -(psi[1:-1, 2:] - psi[1:-1, :-2]) / (2 * DX)
        # wall vorticity (Thom), zero at openings
        om[0, :] = 2 * (psi[0, :] - psi[1, :]) / DX ** 2
        om[-1, :] = 2 * (psi[-1, :] - psi[-2, :]) / DX ** 2
        om[:, 0] = 2 * (psi[:, 0] - psi[:, 1]) / DX ** 2
        om[:, -1] = 2 * (psi[:, -1] - psi[:, -2]) / DX ** 2
        om[omask] = 0.0

        def adv_diff(f, kappa):
            fc = f[1:-1, 1:-1]
            uc, vc = u[1:-1, 1:-1], v[1:-1, 1:-1]
            fx = np.where(uc > 0, fc - f[1:-1, :-2], f[1:-1, 2:] - fc) / DX
            fy = np.where(vc > 0, fc - f[:-2, 1:-1], f[2:, 1:-1] - fc) / DX
            lap = (f[1:-1, 2:] + f[1:-1, :-2] + f[2:, 1:-1] + f[:-2, 1:-1] - 4 * fc) / DX ** 2
            return -uc * fx - vc * fy + kappa * lap

        dTdx = (T[1:-1, 2:] - T[1:-1, :-2]) / (2 * DX)
        om_new = om.copy()
        om_new[1:-1, 1:-1] += dt * (adv_diff(om, NU) + G * BETA * dTdx)
        side_loss = 2 * U_WALL * (T[1:-1, 1:-1] - T_OUT) / (RHO_AIR * CP_AIR * W)
        T_new = T.copy()
        T_new[1:-1, 1:-1] += dt * (adv_diff(T, ALPHA) - side_loss)
        om = om_new
        # temperature boundary conditions
        kh = k_eff / DX
        T_new[-1, :] = (kh * T_new[-2, :] + U_WALL * T_OUT) / (kh + U_WALL)          # lid
        T_new[0, :] = (kh * T_new[1, :] + q_floor + U_WALL * T_OUT) / (kh + U_WALL)  # floor
        T_new[:, 0] = (kh * T_new[:, 1] + U_WALL * T_OUT) / (kh + U_WALL)
        T_new[:, -1] = (kh * T_new[:, -2] + U_WALL * T_OUT) / (kh + U_WALL)
        # return opening: zero-gradient; its interior neighbours give the air leaving
        for (b, nb) in ret_idx:
            T_new[b] = T_new[nb]
        T_ret = float(np.mean([T_new[nb] for _, nb in ret_idx]))
        T_in = T_ret + Q_heat / W / (RHO_AIR * CP_AIR * abs(V))
        T_new[sup_nodes] = T_in
        T = T_new
        # PI heater control on chick-zone mean
        err = Ts - T[chick, 1:-1].mean()
        integ += err * dt
        Q_heat = float(np.clip(60 + 40 * err + 0.6 * integ, 0, 400))
        # Poisson
        rhs = -om[1:-1, 1:-1].copy()
        rhs[0, :] -= psi[0, 1:-1] / DX ** 2
        rhs[-1, :] -= psi[-1, 1:-1] / DX ** 2
        rhs[:, 0] -= psi[1:-1, 0] / DX ** 2
        rhs[:, -1] -= psi[1:-1, -1] / DX ** 2
        psi[1:-1, 1:-1] = lu.solve(rhs.ravel()).reshape(NY - 2, NX - 2)
        if step * dt > t_end - 300:
            acc["T"] += T; acc["u"] += u; acc["v"] += v; acc["Q"] += Q_heat; acc["k"] += 1
        if verbose and step % 2000 == 0:
            print(f"    t={step*dt:6.0f}s Tchick={T[chick,1:-1].mean():.2f} Q={Q_heat:.0f}W Tin={T_in:.1f}")
    k = acc["k"]
    Tm, um, vm = acc["T"] / k, acc["u"] / k, acc["v"] / k
    speed = np.hypot(um, vm)
    cz = Tm[chick, 1:-1]
    res = dict(chick_T_mean=round(float(cz.mean()), 2),
               chick_T_std=round(float(cz.std()), 2),
               chick_T_min=round(float(cz.min()), 1), chick_T_max=round(float(cz.max()), 1),
               pct_chick_zone_33_36=round(float(100 * np.mean((cz >= Ts - 1) & (cz <= Ts + 2))), 1),
               chick_speed_max=round(float(speed[chick, 1:-1].max()), 3),
               chick_speed_p95=round(float(np.percentile(speed[chick, 1:-1], 95)), 3),
               stratification_K=round(float(Tm[-6:-1, 1:-1].mean() - cz.mean()), 2),
               heater_W=round(acc["Q"] / k, 1))
    return res, Tm, um, vm


LAYOUTS = {
    "A: low supply jet, high return (same end)": dict(
        openings=lambda V: [("left", 0.02, 0.07, -V / 0.05), ("left", 0.40, 0.48, V / 0.08)]),
    "B: high supply jet, low return (same end)": dict(
        openings=lambda V: [("left", 0.40, 0.45, -V / 0.05), ("left", 0.02, 0.10, V / 0.08)]),
    "C: low diffuser, high return at far end": dict(
        openings=lambda V: [("left", 0.03, 0.23, -V / 0.20), ("top", 1.20, 1.35, V / 0.15)]),
}


def main():
    print("05 2D airflow")
    results, fields = {}, {}
    for name, lay in LAYOUTS.items():
        r, Tm, um, vm = run(lay)
        results[name] = r
        fields[name] = (Tm, um, vm)
        print("  ", name, r)
    fig, ax = plt.subplots(3, 1, figsize=(9, 9.2))
    x = np.linspace(0, L, NX); y = np.linspace(0, H, NY)
    Ts = setpoint(DAY)
    for a, (name, (Tm, um, vm)) in zip(ax, fields.items()):
        cf = a.contourf(x, y, Tm, levels=np.linspace(Ts - 6, Ts + 8, 29), cmap="RdYlBu_r", extend="both")
        a.streamplot(x, y, um, vm, color="k", density=1.1, linewidth=0.5, arrowsize=0.6)
        a.axhline(0.10, color="w", ls="--", lw=0.8)
        r = results[name]
        a.set_title(f"{name}\nchick zone mean {r['chick_T_mean']:.1f} C, spread +/-{r['chick_T_std']:.1f} K, "
                    f"{r['pct_chick_zone_33_36']:.0f} % in band, max air speed {r['chick_speed_max']:.2f} m/s",
                    fontsize=8.5)
        a.set_aspect("equal"); a.grid(False)
        a.set_ylabel("height, m")
        plt.colorbar(cf, ax=a, shrink=0.8, label="C")
    ax[-1].set_xlabel("length from service-module end wall, m")
    fig.tight_layout()
    save(fig, "05_airflow_2d.png")
    best = max(results, key=lambda k: results[k]["pct_chick_zone_33_36"] - 100 * results[k]["chick_speed_max"])
    record("05_airflow_2d", dict(day=DAY, T_out=T_OUT, layouts=results, preferred=best,
                                 grid=f"{NX} x {NY} ({DX*1000:.1f} mm)", nu_t=NU))
    print("  preferred:", best)


if __name__ == "__main__":
    main()
