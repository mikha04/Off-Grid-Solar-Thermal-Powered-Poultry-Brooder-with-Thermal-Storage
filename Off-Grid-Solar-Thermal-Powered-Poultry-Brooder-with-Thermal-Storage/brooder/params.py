"""Single source of truth for the design parameters.

Every simulation script and every CAD/drawing script imports from here, so a
change made in this file flows through to the sizing results, the drawings,
the 3D model and the bill of materials.

Units: SI unless the name says otherwise (_mm, _L, _kg, _W, _Wh, _Ah, _usd).
"""
from dataclasses import dataclass, field
import math

# ---------------------------------------------------------------- site ------
SITE = dict(
    name="Harare, Zimbabwe",
    lat_deg=-17.83,          # southern hemisphere
    lon_deg=31.05,
    altitude_m=1490,
    # Monthly mean daily global horizontal irradiation, kWh/m2/day, Jan..Dec.
    # WeatherSpark (MERRA-2 reanalysis) values for Harare.
    ghi_weatherspark=[6.8, 6.8, 6.8, 6.3, 5.7, 5.3, 5.5, 6.3, 7.1, 7.5, 7.2, 6.7],
    # Design derating applied to the reanalysis values (-11 %) so that the
    # annual total sits near ~2,100 kWh/m2/yr, the value usually quoted for the
    # Zimbabwe plateau. Replaced by measured/NASA POWER data in Objective 1.
    ghi_derate=0.89,
    # Mean daily min / max air temperature, deg C, Jan..Dec (Harare, typical).
    tmin=[16.0, 16.0, 14.5, 12.5, 9.5, 7.5, 7.0, 8.5, 11.5, 14.5, 15.5, 16.0],
    tmax=[26.0, 26.0, 26.0, 25.5, 23.5, 21.0, 21.0, 23.5, 26.5, 28.5, 27.5, 26.0],
    ground_reflectance=0.20,
)

# -------------------------------------------------------- bird / husbandry --
FLOCK = dict(
    n_birds=50,
    days=21,
    # Approximate as-hatched body weight, kg (Ross 308 objectives, rounded).
    weight_days=[0, 7, 14, 21],
    weight_kg=[0.042, 0.19, 0.50, 0.95],
    # Air temperature set-point schedule at chick height, deg C.
    # 36 C at placement, lowered by about 1 C a day to 30 C on day 6, then
    # eased to 26 C by day 21. In practice the first-week rate is adjusted to
    # chick behaviour and the ambient temperature.
    setpoint_days=[0, 6, 14, 21],
    setpoint_C=[36.0, 30.0, 28.0, 26.0],
    band_K=1.0,                 # +/- control band around the set-point
    co2_limit_ppm=2500.0,       # design limit (Ross / EU max 3000 ppm)
    co2_outdoor_ppm=420.0,
    rh_target=(0.60, 0.70),
    nh3_limit_ppm=10.0,
)

# ------------------------------------------------------------- enclosure ----
@dataclass
class Enclosure:
    # internal clear dimensions of the chick space
    L_mm: int = 1400
    W_mm: int = 1000
    H_mm: int = 500
    # wall build-up (outside -> inside): PVC ceiling panel, EPS, PVC ceiling panel.
    # PVC ceiling panels are hollow-core extrusions (about 8 x 250 mm, sold in
    # 4 m and 5.95 m lengths); cheap, washable and rot-proof. The pine frame
    # carries all loads; the EPS is glued to both skins.
    skin_out_mm: float = 8.0
    eps_mm: float = 50.0          # expanded polystyrene, 15 kg/m3
    skin_in_mm: float = 8.0
    frame_mm: int = 50            # 38 x 50 SA pine studs set flat, 50 deep
    k_eps: float = 0.036
    R_pvc_panel: float = 0.08     # m2K/W, 8 mm hollow-core panel (two 1 mm walls + air cells)
    pvc_panel_w_mm: int = 250
    pvc_panel_len_mm: int = 5950
    leg_h_mm: int = 400
    service_bay_L_mm: int = 360   # insulated service module on one end (fan, heater core, HRV)
    thermal_bridge_factor: float = 1.15

    @property
    def wall_mm(self):
        return self.skin_out_mm + self.eps_mm + self.skin_in_mm

    @property
    def U(self):
        """Clear-wall U-value, W/m2K (ISO 6946 surface resistances)."""
        r = 0.13 + self.R_pvc_panel + self.eps_mm / 1000 / self.k_eps \
            + self.R_pvc_panel + 0.04
        return 1.0 / r

    @property
    def area_m2(self):
        L, W, H = self.L_mm / 1000, self.W_mm / 1000, self.H_mm / 1000
        return 2 * (L * W + L * H + W * H)

    @property
    def UA(self):
        return self.U * self.area_m2 * self.thermal_bridge_factor

    @property
    def volume_m3(self):
        return self.L_mm * self.W_mm * self.H_mm / 1e9

    @property
    def floor_m2(self):
        return self.L_mm * self.W_mm / 1e6

    @property
    def ext(self):
        """External dimensions of the chick box (mm), excluding legs/service bay."""
        t = self.wall_mm
        return (self.L_mm + 2 * t, self.W_mm + 2 * t, self.H_mm + 2 * t)

# ---------------------------------------------- collector + thermal store --
@dataclass
class ThermalStore:
    n_tubes: int = 8                  # 58 x 1800 water-in-glass tubes (0.64 m2)
    tube_od_mm: int = 58
    tube_len_mm: int = 1800
    tube_pitch_mm: int = 75
    aperture_per_tube_m2: float = 0.080
    water_per_tube_L: float = 2.9
    tilt_deg: float = 35.0            # latitude + ~17 deg for winter bias
    azimuth: str = "north"
    # Collector efficiency (aperture), EN ISO 9806 form, typical water-in-glass
    eta0: float = 0.62
    a1: float = 1.6                   # W/m2K
    a2: float = 0.006                 # W/m2K2
    tank_L: float = 100.0             # water volume in the tank itself
    tank_len_mm: int = 1000
    insul_mm: int = 100               # glass-wool blanket, cheap; 50 mm loses ~40 % of the load
    k_insul: float = 0.040
    pipe_UA: float = 0.4              # W/K, insulated 15 mm loop to the heater core
    # Beeswax PCM in sealed 50 mm PP-R capsules lying in the upper tank
    pcm_kg: float = 5.0
    pcm_T_solidus: float = 57.0
    pcm_T_liquidus: float = 64.0
    pcm_latent_kJkg: float = 150.0    # conservative (DSC 133-200 J/g reported)
    pcm_cp_s: float = 2.2             # kJ/kgK
    pcm_cp_l: float = 2.5
    pcm_rho: float = 950.0
    pcm_k: float = 0.25
    capsule_od_mm: float = 50.0
    capsule_wall_mm: float = 4.6      # PP-R PN10
    capsule_len_mm: float = 900.0
    capsule_fill: float = 0.90        # leave 10 % for wax expansion
    # Store sits on the ground on a brick firebox (firewood back-up), so the
    # collector is above it and the solar loop is pumped (P2, 12 V DC).
    header_L: float = 6.0             # insulated 8-port header on the collector
    loop_flow_Lmin: float = 2.0       # P2 flow, ~0.17 L/min per tube
    loop_dT_on: float = 6.0           # differential controller: header - store
    loop_dT_off: float = 2.0
    loop_pipe_UA: float = 0.6         # W/K, ~2 x 4 m of insulated 15 mm pipe
    shell_mm: float = 2.0             # mild steel, fire-side bare (no galvanising)
    firebox_exposed_frac: float = 0.30  # share of shell area facing the firebox
    U_firebox: float = 1.0            # W/m2K, firebox closed with door, damper shut and
                                      # the removable mineral-wool plug in place
    # Firewood back-up (manual): fire when the store is low at the evening check
    fire_kW_to_water: float = 2.0     # heat reaching the water while firing
    fire_eff: float = 0.30            # simple brick firebox under a drum
    wood_MJ_kg: float = 15.0          # air-dry hardwood, ~15 % moisture
    fire_check_hours: tuple = (17.0, 5.0)   # evening and early-morning rounds
    fire_trigger_C: float = 45.0      # fire if the store is below this at a check round
    fire_stop_C: float = 75.0
    fire_max_h: float = 3.0

    @property
    def aperture_m2(self):
        return self.n_tubes * self.aperture_per_tube_m2

    @property
    def water_L(self):
        return self.tank_L          # tubes + header are a separate node (pumped loop)

    @property
    def tank_id_mm(self):
        # PCM capsules displace water, so the shell is sized for water + PCM
        v = (self.tank_L + self.pcm_volume_L * 1.15) / 1000.0
        return 1000 * math.sqrt(4 * v / (math.pi * self.tank_len_mm / 1000))

    @property
    def pcm_volume_L(self):
        return self.pcm_kg / self.pcm_rho * 1000

    @property
    def n_capsules(self):
        di = (self.capsule_od_mm - 2 * self.capsule_wall_mm) / 1000
        v_one = math.pi / 4 * di ** 2 * self.capsule_len_mm / 1000 * self.capsule_fill
        return max(0, math.ceil(self.pcm_volume_L / 1000 / v_one)) if self.pcm_kg > 0 else 0

    @property
    def UA_pcm(self):
        """Water -> wax conductance, W/K (quasi-steady capsule model)."""
        if self.pcm_kg <= 0:
            return 0.0
        do = self.capsule_od_mm / 1000
        di = do - 2 * self.capsule_wall_mm / 1000
        L = self.capsule_len_mm / 1000 * self.n_capsules
        h_water = 150.0                       # natural convection in tank
        k_ppr = 0.24
        R = 1 / (h_water * math.pi * do * L) \
            + math.log(do / di) / (2 * math.pi * k_ppr * L) \
            + 1 / (8 * self.pcm_k / di * math.pi * di * L)   # mean melt-front term
        return 1.0 / R

    @property
    def UA_loss(self):
        d = self.tank_id_mm / 1000
        L = self.tank_len_mm / 1000
        area = math.pi * d * L + 2 * math.pi * d ** 2 / 4
        u = 1 / (self.insul_mm / 1000 / self.k_insul + 0.1)
        fx = self.firebox_exposed_frac
        return (u * area * (1 - fx) * 1.3          # insulated part, 1.3 for fittings
                + self.U_firebox * area * fx       # bare shell over the firebox
                + self.pipe_UA)

    @property
    def collector_water_L(self):
        return self.n_tubes * self.water_per_tube_L + self.header_L

# ------------------------------------------------------------ PV + battery --
@dataclass
class Electrical:
    pv_Wp: float = 150.0
    pv_derate: float = 0.80            # temp, soiling, PWM, wiring
    batt_Ah: float = 40.0
    batt_V: float = 12.0
    batt_dod: float = 0.50             # lead-acid AGM
    # loads, W
    fan_recirc_W: float = 2.4          # 120 mm, runs with heat call
    fan_hrv_W: float = 1.4             # each, two fans, continuous
    fan_hrv_boost_W: float = 2.8       # each, at boost speed
    pump_W: float = 6.0                # P1 12 V brushless, brooder loop, runs with heat call
    loop_pump_W: float = 8.0           # P2 12 V brushless, solar loop, differential control
    led_W: float = 3.0
    ctrl_W: float = 0.8                # ESP32 + sensors + RTC

# --------------------------------------------------------------- airflow ---
AIR = dict(
    hx_airflow_m3h=90.0,       # recirculation through heater core (120 mm fan)
    hx_effectiveness=0.70,     # car heater core, water/air
    hrv_eff_design=0.60,       # target sensible effectiveness
    vent_max_m3h=120.0,        # boost ventilation (HRV bypassed, 120 mm fan)
)

ENCL = Enclosure()
STORE = ThermalStore()
ELEC = Electrical()

RHO_AIR = 1.15        # kg/m3 at ~1500 m altitude and 30 C
CP_AIR = 1006.0
CP_W = 4186.0
