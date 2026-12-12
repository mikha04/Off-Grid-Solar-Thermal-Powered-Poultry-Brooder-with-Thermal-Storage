"""Solar geometry, synthetic weather and plane-of-array irradiance.

Methods (Duffie & Beckman, 2013):
  * extraterrestrial daily irradiation H0 (eq. 1.10.3)
  * Erbs et al. daily diffuse fraction (eq. 2.11.2)
  * Collares-Pereira & Rabl / Liu-Jordan hourly split (eq. 2.13.1-2)
  * isotropic-sky transposition to a tilted plane (eq. 2.15.1)
Sign convention: latitude negative south; surface azimuth gamma = 180 deg for a
north-facing surface in the southern hemisphere.
"""
import numpy as np
from .params import SITE

GSC = 1367.0  # W/m2


def declination(n):
    return np.radians(23.45) * np.sin(np.radians(360 * (284 + n) / 365))


def H0_daily(n, lat):
    """Extraterrestrial daily irradiation on a horizontal surface, J/m2."""
    d = declination(n)
    ws = np.arccos(np.clip(-np.tan(lat) * np.tan(d), -1, 1))
    return (24 * 3600 * GSC / np.pi) * (1 + 0.033 * np.cos(2 * np.pi * n / 365)) * (
        np.cos(lat) * np.cos(d) * np.sin(ws) + ws * np.sin(lat) * np.sin(d))


def erbs_daily_diffuse_fraction(KT, ws):
    if ws <= np.radians(81.4):
        if KT < 0.715:
            return 1.0 - 0.2727 * KT + 2.4495 * KT**2 - 11.9514 * KT**3 + 9.3879 * KT**4
        return 0.143
    if KT < 0.722:
        return 1.0 + 0.2832 * KT - 2.5557 * KT**2 + 0.8448 * KT**3
    return 0.175


def daily_kt_sequence(month, ndays, rng, sd, overcast=None):
    """AR(1) sequence of daily clearness index around the monthly mean.

    overcast: optional (start_day, n_days, KT) to force a dull spell.
    """
    lat = np.radians(SITE["lat_deg"])
    n_mid = int(30.4 * (month - 1) + 15)
    H = SITE["ghi_weatherspark"][month - 1] * SITE["ghi_derate"] * 3.6e6
    kt_mean = H / H0_daily(n_mid, lat)
    kt = np.empty(ndays)
    x = 0.0
    for i in range(ndays):
        x = 0.5 * x + rng.normal(0, sd)
        kt[i] = np.clip(kt_mean + x, 0.12, 0.76)
    kt *= kt_mean / kt.mean()          # keep the monthly mean exact
    kt = np.clip(kt, 0.12, 0.76)
    if overcast:
        s, k, v = overcast
        kt[s:s + k] = v
    return kt, kt_mean


def hourly_weather(month, ndays, dt_s, rng, sd=0.06, overcast=None,
                   tmin_offset=0.0, tilt_deg=35.0):
    """Return time array (s), ambient T (C), G on tilted plane (W/m2), GHI."""
    lat = np.radians(SITE["lat_deg"])
    beta = np.radians(tilt_deg)
    gamma = np.radians(180.0)
    rho_g = SITE["ground_reflectance"]
    kt, kt_mean = daily_kt_sequence(month, ndays, rng, sd, overcast)
    n0 = int(30.4 * (month - 1) + 1)
    steps = int(ndays * 86400 / dt_s)
    t = np.arange(steps) * dt_s
    Ta = np.empty(steps)
    Gt = np.zeros(steps)
    Gh = np.zeros(steps)
    tmin0 = SITE["tmin"][month - 1] + tmin_offset
    tmax0 = SITE["tmax"][month - 1]
    for i in range(steps):
        day = int(t[i] // 86400)
        hour = (t[i] % 86400) / 3600.0       # solar time, h
        n = n0 + day
        d = declination(n)
        ws = np.arccos(np.clip(-np.tan(lat) * np.tan(d), -1, 1))
        # cloudy days are cooler by day and milder at night
        k = kt[day] / kt_mean
        tmax = tmax0 - 4.0 * max(0.0, 1 - k)
        tmin = tmin0 + 2.0 * max(0.0, 1 - k)
        sunrise = 12 - np.degrees(ws) / 15
        if hour < sunrise:
            frac = (hour + 24 - 14) / (24 - 14 + sunrise)
            Ta[i] = tmax - (tmax - tmin) * np.sin(frac * np.pi / 2)
        elif hour <= 14:
            Ta[i] = tmin + (tmax - tmin) * np.sin((hour - sunrise) / (14 - sunrise) * np.pi / 2)
        else:
            frac = (hour - 14) / (24 - 14 + sunrise)
            Ta[i] = tmax - (tmax - tmin) * np.sin(frac * np.pi / 2)
        w = np.radians(15 * (hour - 12))
        if abs(w) >= ws:
            continue
        H = kt[day] * H0_daily(n, lat)
        Hd = erbs_daily_diffuse_fraction(kt[day], ws) * H
        a = 0.409 + 0.5016 * np.sin(ws - np.pi / 3)
        b = 0.6609 - 0.4767 * np.sin(ws - np.pi / 3)
        rt = (np.pi / 24) * (a + b * np.cos(w)) * (np.cos(w) - np.cos(ws)) / (
            np.sin(ws) - ws * np.cos(ws))
        rd = (np.pi / 24) * (np.cos(w) - np.cos(ws)) / (np.sin(ws) - ws * np.cos(ws))
        I = max(0.0, rt * H / 3600)          # W/m2 mean over the hour
        Id = min(I, max(0.0, rd * Hd / 3600))
        Ib = I - Id
        cosz = np.cos(lat) * np.cos(d) * np.cos(w) + np.sin(lat) * np.sin(d)
        cost = (np.sin(d) * np.sin(lat) * np.cos(beta)
                - np.sin(d) * np.cos(lat) * np.sin(beta) * np.cos(gamma)
                + np.cos(d) * np.cos(lat) * np.cos(beta) * np.cos(w)
                + np.cos(d) * np.sin(lat) * np.sin(beta) * np.cos(gamma) * np.cos(w)
                + np.cos(d) * np.sin(beta) * np.sin(gamma) * np.sin(w))
        Rb = max(0.0, cost) / max(cosz, 0.087)
        Gt[i] = Ib * Rb + Id * (1 + np.cos(beta)) / 2 + I * rho_g * (1 - np.cos(beta)) / 2
        Gh[i] = I
    return t, Ta, Gt, Gh, kt
