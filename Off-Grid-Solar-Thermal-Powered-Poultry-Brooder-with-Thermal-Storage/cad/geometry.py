"""Parametric geometry of the prototype, derived from brooder/params.py.

Global frame (mm): x = along the brooder (service module at x < 0),
y = towards true north, z = up from the shed floor.
"""
import math
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from brooder.params import ENCL, STORE, ELEC

# ------------------------------------------------------------- enclosure ----
T = round(ENCL.wall_mm)                 # sandwich thickness: 8 + 50 + 8 -> 66
SKIN = ENCL.skin_out_mm
EPS = ENCL.eps_mm
FRAME = (38, T - 2 * SKIN)              # pine rail section seen in a wall: 38 wide x 50 deep
Li, Wi, Hi = ENCL.L_mm, ENCL.W_mm, ENCL.H_mm
Le, We, He = Li + 2 * T, Wi + 2 * T, Hi + 2 * T          # 1512 x 1112 x 612
LEG = ENCL.leg_h_mm
LEG_SEC = (50, 76)
Z0 = LEG                                  # underside of the floor panel
ZF = Z0 + T                               # litter level (inside floor)
SB = ENCL.service_bay_L_mm                # service module external length 360
SBi = SB - T                              # internal length (shares brooder end wall)
LID_HALF = Le / 2

# openings in the brooder end wall (layout B of the airflow study)
SUPPLY = dict(w=800, z0=400, z1=450)      # above litter, internal heights
RETURN = dict(w=800, z0=20, z1=100)
EXH_GRILLE = dict(w=150, z0=400, z1=470)  # far end wall, to HRV via 50 mm duct
BOOST_FAN = 120
WINDOW = (250, 250)

# service module internal partition: chamber R (recirculation) next to the
# brooder, chamber S (HRV) at the outer end
CH_R = 180                                # internal depth of chamber R (x)
CH_S = SBi - CH_R - 6                     # 6 mm plywood partition

HEATER_CORE = (200, 160, 40)              # w x h x d, used car heater matrix
FAN_RECIRC = 120
FAN_HRV = 80
FILTER = (800, 160, 20)
HRV_CORE = (200, 200, 115)                # 16 + 16 layers of 4 mm fluted PP
CONTROL_BOX = (200, 150, 80)
BATTERY = (197, 165, 170)                 # 12 V 40 Ah AGM case, approx.
PUMP = (110, 80, 90)

# ------------------------------------------------- collector (pumped loop) ---
N_TUBES = STORE.n_tubes
TUBE_D = STORE.tube_od_mm
TUBE_L = STORE.tube_len_mm
PITCH = STORE.tube_pitch_mm
TILT = STORE.tilt_deg
INSERT = 70                                                  # tube insertion into header
HEADER_ID, HEADER_OD = 70, 180                               # steel header, insulated
HEADER_L = N_TUBES * PITCH + 60
TUBE_FREE = TUBE_L - INSERT
HEADER_CZ = 300 + TUBE_FREE * math.sin(math.radians(TILT)) + HEADER_OD / 2
TUBE_DY = TUBE_FREE * math.cos(math.radians(TILT))
STAND_W = N_TUBES * PITCH + 2 * 60                           # between side frames
ANGLE = (25, 25, 3)
# kept for drawing code that refers to the collector top
TANK_CZ = HEADER_CZ

# ------------------------------------------- thermal store on a firebox -----
TANK_ID = int(round(STORE.tank_id_mm / 10.0) * 10)          # 380
TANK_L = STORE.tank_len_mm
SHELL_T = STORE.shell_mm
INS = STORE.insul_mm
CLAD = 0.5
TANK_OD = TANK_ID + 2 * (SHELL_T + INS + CLAD)              # over the insulated part
TANK_OL = TANK_L + 2 * (SHELL_T + INS + CLAD)
N_CAPS = STORE.n_capsules
CAP_D, CAP_L = STORE.capsule_od_mm, STORE.capsule_len_mm
CAP_ROWS = [(125, 4), (65, 6)]
# brick firebox (half-brick walls 110 thick), store shell bedded on the side walls
BRICK = 110
FB_IN = dict(L=TANK_L - 60, W=260, H=330)                    # fire chamber, internal
FB_EXT = dict(L=FB_IN["L"] + 2 * BRICK, W=FB_IN["W"] + 2 * BRICK, H=FB_IN["H"] + 40)
STORE_CZ = FB_EXT["H"] + TANK_ID / 2 - 40                    # shell sits 40 mm into the wall top
FLUE_D, FLUE_H = 100, 1500
DOOR = (220, 200)


def capsule_positions():
    pts = []
    for z, n in CAP_ROWS:
        for k in range(n):
            pts.append(((k - (n - 1) / 2) * 56, z))
    return pts[:N_CAPS] if N_CAPS <= len(pts) else pts


# ------------------------------------------------------------------ PV -----
PV = dict(L=1480, W=670, T=35, Wp=ELEC.pv_Wp)

# --------------------------------------------------------------- site -----
SHED_WALL_Y = Wi + 2 * T + 600            # north wall of the poultry shed
STORE_X, STORE_Y = -250, SHED_WALL_Y + 1500   # firebox centre: 1.4 m clear of the wall
COLLECTOR_Y = SHED_WALL_Y + 2400          # south edge of the collector stand
PV_X = STAND_W + 900


def summary():
    return dict(T=T, ext=(Le, We, He), service=SB, tank=(TANK_ID, TANK_L, TANK_OD),
                store_cz=round(STORE_CZ), firebox=FB_EXT, header_cz=round(HEADER_CZ),
                tube_dy=round(TUBE_DY), stand_w=STAND_W, caps=N_CAPS)


if __name__ == "__main__":
    print(summary())
