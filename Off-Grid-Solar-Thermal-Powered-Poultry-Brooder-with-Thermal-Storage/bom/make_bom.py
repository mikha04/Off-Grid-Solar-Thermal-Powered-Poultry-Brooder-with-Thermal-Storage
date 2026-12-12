"""Bill of materials and project budget (US$, Harare, December 2026).

Columns:
  value  - market value of every item (what it would cost bought new)
  cash   - what the project actually spends. Items marked 'loan' are lent by
           the department's renewable-energy laboratory for the build and test
           period and returned afterwards; items marked 'salvage' come from a
           scrapyard or old equipment at the listed scrap price.

Price basis: 'Halsteds' = halsteds.co.zw online price (Dec 2026);
'est.' = Harare market estimate, replaced by written quotations before purchase
(Objective 2). Quantities for panels, EPS and timber come from cad/drawings.py.
"""
import csv, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "cad"))
sys.path.insert(0, os.path.dirname(HERE))
import drawings as d
from brooder.params import STORE, ELEC, ENCL

_, pvc, eps, pine_m = d.cutting_data()
CAP = 500.0

# (group, item, spec, qty, unit, unit_usd, basis, how)   how: buy / loan / salvage
ROWS = [
    ("A. Collector", "Evacuated tubes", "58 x 1800 mm water-in-glass, borosilicate", STORE.n_tubes, "ea", 10.10, "Halsteds", "buy"),
    ("A. Collector", "Tube seals", "58 mm silicone ring + dust cap", STORE.n_tubes, "ea", 0.60, "est.", "buy"),
    ("A. Collector", "Header", f"76 mm steel pipe 0.9 m, {STORE.n_tubes} sockets, welding", 1, "ea", 12.00, "est. (welder)", "buy"),
    ("A. Collector", "Collector frame", "25 x 25 x 3 angle 10 m, bolts, red oxide", 1, "lot", 10.00, "est.", "buy"),
    ("A. Collector", "Solar-loop pump P2", "12 V brushless DC, hot-water rated", 1, "ea", 10.00, "est.", "buy"),
    ("B. Store and firebox", "Store shell", f"{STORE.shell_mm:.0f} mm mild steel, ID {STORE.tank_id_mm:.0f} x {STORE.tank_len_mm}, welded, 7 bosses", 1, "ea", 40.00, "est. (welder)", "buy"),
    ("B. Store and firebox", "Store insulation", f"{STORE.insul_mm} mm glass wool 2 m2 + foil wrap", 1, "lot", 12.00, "est.", "buy"),
    ("B. Store and firebox", "Firebox", "110 common bricks, 25 kg cement, sand", 1, "lot", 18.00, "est.", "buy"),
    ("B. Store and firebox", "Firebox steelwork", "firebars, door, damper from scrap flat bar", 1, "lot", 6.00, "est. (scrap)", "buy"),
    ("B. Store and firebox", "Flue", "100 mm steel flue 1.5 m + cap", 1, "lot", 8.00, "est.", "buy"),
    ("B. Store and firebox", "Firebox plug", "mineral-wool offcut in a steel tray", 1, "ea", 4.00, "est.", "buy"),
    ("B. Store and firebox", "Beeswax (PCM)", "filtered, local apiary", STORE.pcm_kg, "kg", 4.50, "est.", "buy"),
    ("B. Store and firebox", "PCM capsules", f"PP-R 50 mm PN10, {STORE.n_capsules} x 0.9 m + end caps", 1, "lot", 6.00, "est.", "buy"),
    ("B. Store and firebox", "Pipework", "15 mm PP-R 16 m, fittings, 4 ball valves, 2 NRV, foam lagging", 1, "lot", 18.00, "est.", "buy"),
    ("B. Store and firebox", "Brooder-loop pump P1", "12 V brushless DC, hot-water rated", 1, "ea", 10.00, "est.", "buy"),
    ("C. Air handling", "Heater core", "used car heater matrix ~200 x 160 x 40", 1, "ea", 10.00, "est. (scrapyard)", "salvage"),
    ("C. Air handling", "Fans", "1 x 120 mm + 2 x 80 mm 12 V DC (from old PCs)", 1, "lot", 9.00, "est.", "salvage"),
    ("C. Air handling", "HRV core", "4 mm Correx 900 x 600 + hot-melt glue", 1, "lot", 4.00, "est.", "buy"),
    ("C. Air handling", "Ducts, grilles, filter", "50 mm PVC pipe 2 m, mesh, G3 filter pad", 1, "lot", 5.00, "est.", "buy"),
    ("D. Enclosure", "PVC ceiling panels", f"{ENCL.pvc_panel_w_mm} x {ENCL.skin_out_mm:.0f} mm, {ENCL.pvc_panel_len_mm} mm lengths", len(pvc), "length", 4.50, "est.", "buy"),
    ("D. Enclosure", "EPS board", "2400 x 1200 x 50, SD15", len(eps), "board", 11.00, "est.", "buy"),
    ("D. Enclosure", "SA pine", f"38 x 50 ({pine_m:.0f} m) + legs 50 x 76", round(pine_m + 2), "m", 0.45, "est.", "buy"),
    ("D. Enclosure", "Plywood 6 mm", "1220 x 610 (partition, heater-core bay lining)", 1, "sheet", 6.00, "est.", "buy"),
    ("D. Enclosure", "Fixings and sealing", "hinges, hasps, screws, PU glue, silicone, gasket, PC window offcuts", 1, "lot", 8.00, "est.", "buy"),
    ("E. Electrical", "PV module", f"{ELEC.pv_Wp:.0f} W mono, 12 V class", 1, "ea", 48.00, "est.", "loan"),
    ("E. Electrical", "Charge controller", "20 A PWM with load output", 1, "ea", 10.00, "est.", "loan"),
    ("E. Electrical", "Battery", f"12 V {ELEC.batt_Ah:.0f} Ah AGM deep-cycle", 1, "ea", 62.00, "est.", "loan"),
    ("E. Electrical", "Controller", "ESP32 DevKit + DS3231 RTC + INA219", 1, "lot", 10.00, "est.", "buy"),
    ("E. Electrical", "Sensors", "SHT31, 3 x DS18B20, MQ-137", 1, "lot", 12.00, "est.", "buy"),
    ("E. Electrical", "Switching", "4-ch MOSFET board (fans, pumps, LED)", 1, "lot", 5.00, "est.", "buy"),
    ("E. Electrical", "LED lamp", "12 V 3 W warm white + holder", 1, "ea", 3.00, "est.", "buy"),
    ("E. Electrical", "Cables and protection", "2.5/1.0 mm2 cable, fuse block, DC breaker, IP54 box", 1, "lot", 12.00, "est.", "buy"),
    ("F. Testing and reporting", "Consumables and printing", "SD card, firewood for the trial, printing and binding", 1, "lot", 14.00, "est.", "buy"),
]

CASH_FACTOR = {"buy": 1.0, "salvage": 1.0, "loan": 0.0}
NOTE = {"buy": "", "salvage": "salvaged (scrap price)", "loan": "on loan from department laboratory"}


def main():
    out = []
    val = cash = 0.0
    groups = {}
    for grp, item, spec, q, u, up, src, how in ROWS:
        v = round(q * up, 2)
        c = round(v * CASH_FACTOR[how], 2)
        val += v
        cash += c
        g = groups.setdefault(grp, [0.0, 0.0])
        g[0] += v; g[1] += c
        out.append([grp, item, spec, q, u, f"{up:.2f}", f"{v:.2f}", f"{c:.2f}", src, NOTE[how]])
    cont = round(0.05 * cash, 2)
    path = os.path.join(HERE, "bom.csv")
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Group", "Item", "Specification", "Qty", "Unit", "Unit US$", "Value US$",
                    "Cash US$", "Price basis", "Note"])
        w.writerows(out)
        w.writerow(["", "Subtotal", "", "", "", "", f"{val:.2f}", f"{cash:.2f}", "", ""])
        w.writerow(["", "Contingency 5 % of cash", "", "", "", "", "", f"{cont:.2f}", "", ""])
        w.writerow(["", "TOTAL", "", "", "", "", f"{val:.2f}", f"{cash + cont:.2f}", "", f"cap {CAP:.0f}"])
    total = cash + cont
    print(f"value {val:.2f}  cash {cash:.2f}  + cont {cont:.2f} = {total:.2f} (cap {CAP:.0f})")
    for g, (v, c) in groups.items():
        print(f"   {g:24s} value {v:7.2f}  cash {c:7.2f}")
    assert total <= CAP, "budget cap exceeded"
    return out, val, cash, cont, groups


if __name__ == "__main__":
    main()
