# Off-Grid Solar Thermal Powered Poultry Brooder with Thermal Storage

BSc (Hons) Energy and Power Systems Engineering final-year project, University of Zimbabwe.
Mikhail Mino (R235627K). Supervisor: _to be added_.

A 50-chick brooder for Zimbabwean smallholder farmers that runs off-grid. Eight evacuated tubes heat a 100 L water store that also holds 5 kg of beeswax as a phase change material (PCM). The store stands at ground level on a small brick firebox, so the farmer can top it up with firewood during long overcast spells; a 12 V pump (P2) circulates the solar loop. A second pump and a car heater core deliver the stored heat to an insulated brooder when it is needed. A heat recovery ventilator (HRV) removes moisture, CO2 and ammonia and keeps most of the heat. A 150W PV module runs the fans, pumps, LED light and an ESP32 controller. The enclosure is PVC ceiling board on 50 mm EPS.

![Concept](docs/proposal/figs/concept.png)

## Status

| Stage | State |
|---|---|
| Proposal | Corrected version for submission on 12 Dec 2026 ([docx](docs/proposal/Mino_R235627K_Dissertation_Proposal.docx), [pdf](docs/proposal/Mino_R235627K_Dissertation_Proposal.pdf)) |
| Simulations | Full set done incl. year-round runs (`sim/07_annual.py`) |
| Drawings and 3D model | Rev C, 10 sheets (`cad/out/`): PVC ceiling-board enclosure, 8 tubes, 36 °C start schedule |
| Bill of materials | US$494.50 cash incl. 5 % contingency (cap US$500); quotations due Jan 2027 (`bom/bom.csv`) |
| Controller firmware | First sketch, not bench-tested (`firmware/`) |
| Prototype build | Feb to Mar 2027, commissioned by 16 Apr 2027 |
| Trial with chicks | One 21-day batch, 19 Apr to 9 May 2027; submission 28 May 2027 |

See [PROGRESS.md](PROGRESS.md) for the dated log and [docs/design-review.md](docs/design-review.md) for the engineering review of the original brief.

## Headline results (preliminary, from `sim/results/summary.json`)

| Quantity | Value |
|---|---|
| Set-point schedule | 36 °C at placement, -1 °C/day to 30 °C on day 6, 28 °C day 14, 26 °C day 21 |
| Brooder envelope conductance | 3.48 W/K (PVC / 50 mm EPS / PVC, U = 0.582 W/m²K) |
| Peak heat demand, June night | 100 W (116 W in a cold snap) |
| Heat per 21-day June batch | 9.9 kWh with HRV, 28.9 kWh without |
| Collector / store / PCM | 8 tubes (0.64 m²), pumped loop, 100 L water, 5 kg beeswax, ground-level store on a brick firebox |
| Year-round, batch started in any month | 0 h more than 2 K below set-point with firewood back-up |
| Firewood per batch | 0 kg Sep-Apr (typical), up to 6.8 kg (typical) / 11.0 kg (stress) in Jun-Jul |
| Weak point | up to 56 h per batch more than 2 K too warm in Oct-Nov (week 3 afternoons) |
| Best air layout (2D model) | warm supply high, return low on the same end wall |
| Cash budget | US$494.50 incl. contingency; PV, battery and charge controller on loan; full value about US$591 |

## Repository layout

```
brooder/        shared parameters (params.py), solar/weather model, system model
sim/            simulation scripts 01-07 and their results (figures + summary.json)
cad/            drawing generator, 3D model, OpenSCAD source; out/ holds PDF, PNG, DXF, STL
bom/            costed bill of materials (generated)
firmware/       ESP32 controller sketch
docs/proposal/  proposal builder, figures and the submitted proposal
```

Everything is generated from `brooder/params.py`. Change a parameter there and rerun:

```bash
pip install -r requirements.txt
python sim/01_heat_load.py
python sim/02_system_sizing.py
python sim/03_pv_battery.py
python sim/04_hrv.py
python sim/05_airflow_2d.py      # about 5 minutes
python sim/06_economics.py
python sim/07_annual.py         # year-round runs
python cad/model3d.py
python cad/drawings.py
python bom/make_bom.py
python docs/proposal/make_figures.py
TEMPLATE=path/to/department_template.docx python docs/proposal/build_proposal.py   # needs LibreOffice for the contents page numbers
```

## Drawing set

| No. | Title |
|---|---|
| BRD-001 | General arrangement and site layout |
| BRD-002 | Brooder enclosure, general arrangement |
| BRD-003 | Panel cutting layout and cutting list |
| BRD-004 | Service module, air handling |
| BRD-005 | Heat recovery ventilator core, detail |
| BRD-006 | Thermal store on firebox, with beeswax PCM |
| BRD-007 | Collector, header and stand |
| BRD-008 | Hydraulic and air flow schematic (P&ID) |
| BRD-009 | Electrical single-line and control I/O |
| BRD-010 | Isometric assembly and parts list |

The combined set is `cad/out/BRD_drawing_set.pdf`. Each sheet also has a DXF (views at true 1:1 scale, layers OUTLINE, HIDDEN, CENTER, DIM, TEXT) for LibreCAD or AutoCAD. The 3D model is `cad/out/brooder_assembly.stl`, and `cad/brooder.scad` opens in OpenSCAD.

## Model limitations

The system model uses lumped (single-node) store and brooder temperatures. The 2D airflow model uses a constant eddy viscosity and is for comparing layouts, not for absolute values. The weather is synthetic, built from monthly means. All of these will be checked against prototype measurements in winter 2027.
