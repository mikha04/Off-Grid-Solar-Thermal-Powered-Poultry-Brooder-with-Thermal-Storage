# Progress log

Add a dated entry each time work is done. Keep it short: what was done, what was found, what is next.

## 2026-12-12 (midday): Proposal restructured, literature review expanded

- Kept the lecturer's four headings; sub-headings added beneath them only.
- Literature review rewritten by theme (chick needs, conventional heat sources, solar brooders, solar water and PCM storage, ventilation), with a critical comparison of nine candidate solutions against the chosen design and a literature matrix. Six new verified sources (Ebrahem et al. 2022, Ekenyem et al. 2006, Zibokere and Akor 2001, Liang et al. 2022, Okonkwo et al. 2025, Tyris et al. 2023).
- Methodology now has a research approach, prototype siting (site plan from BRD-001), data sources that a student can access (NASA POWER, PVGIS, ZERA, Aviagen, supplier datasheets), two worked simulation examples (heat load; year-round sizing) and the test plan.
- Citations changed to Harvard author-date in the text with an alphabetical reference list (20 sources). Schedule table removed; Gantt chart only.
- BRD-001 notes numbering fixed.

## 2026-12-12 (later): Proposal aligned with the department's thesis-writing notes

- References converted to IEEE numbered style in order of citation.
- Problem statement written as a specific, testable gap, with a separate justification (why it matters, why feasible).
- Literature review organised by theme, each ending with what remains unresolved, plus a literature matrix (source, method, finding, limitation, relevance); grey literature identified.
- Methodology adds a test plan with instruments and pass criteria, software versions, and version control/progress log practice. Limitations now give reasons.
- Gantt chart redrawn: four phases, chapter drafts and monthly supervisor consultations; no proposal-stage items.
- Added a List of Abbreviations.

## 2026-12-12 (morning): Proposal cut to the lecturer's four-part outline

- Proposal now has only: 1 Project overview and scope (title, background, problem statement, aim and objectives), 2 Conceptual framework (literature review), 3 Practical methodology (data and materials, tools and techniques, limitations), 4 Project management and compliance (Gantt chart and timeline, risk assessment and ethics, references).
- Removed: research area, research questions, preliminary results, prototype design, validation and budget sections. The results and budget remain in `sim/results/` and `bom/bom.csv`.
- Added a List of Figures and a List of Tables with page numbers. 13 pages.

## 2026-12-12: Rev C, proposal corrections

- Set-point schedule changed to 36 °C at placement, lowered 1 °C/day to 30 °C on day 6, then 28 °C at day 14 and 26 °C at day 21 (params, firmware, sims).
- Enclosure skins changed from hardboard to 8 mm PVC ceiling board (cheap, washable); U = 0.58 W/m²K. New PVC strip cutting list on BRD-003 (13 lengths of 5.95 m).
- Budget capped at US$500: collector cut to 8 tubes, beeswax to 5 kg, 2 mm store shell. Cash total US$494.50 incl. 5 % contingency, with PV, battery and charge controller on loan.
- New sim 07: a batch started in every month, typical and stressed weather. No cold hours in any month with the firewood back-up; up to 11 kg of wood in a stressed June/July batch; overheating in Oct-Nov afternoons is the main weakness.
- Project span fixed at 7 Sep 2026 to 28 May 2027, with one 21-day trial (19 Apr to 9 May 2027). Gantt redrawn on a dated weekly grid with a dated task table.
- Proposal rewritten: five SMART objectives, academic problem statement, expanded literature review with verified references, results tables, itemised budget; significance section removed.

**Next:**
- Add the supervisor's name and submit the proposal (12 Dec 2026).
- Confirm the loan of the PV module, battery and charge controller with the laboratory.
- Get written quotations, especially for the PVC ceiling board, and NASA POWER daily data (Jan 2027).

## 2026-12-10 (afternoon): Rev B, store on the ground with firewood back-up

- Store moved off the collector onto a brick firebox at ground level so it can be heated with firewood.
- Electric element, PV diversion and the SSR removed. PV now runs only controls, fans, two pumps and the LED.
- Collector now has its own insulated header; a 12 V pump P2 circulates the solar loop under differential control.
- Re-ran sims 02, 03, 06: solar alone holds a typical June batch in band (100 %); the two-overcast-day case needs about 7 kg of wood (2 firings) per batch.
- Drawings to rev B (BRD-001, 006, 007, 008, 009, 010), 3D model, OpenSCAD, BOM (US$870 retail) and firmware updated.
- Proposal reformatted to the University front-page layout (UZ crest, Times New Roman, 1.5 spacing, contents with page numbers).

## 2026-12-10: Design baseline (rev A)

- Built the shared parameter file and the solar/weather model for Harare (Duffie & Beckman methods, monthly means derated 11 %).
- Simulations 01-06: heat load, collector/store/PCM sizing, PV and battery, HRV core, 2D airflow, economics.
- Selected design: 12 evacuated tubes, 100 L store, 10 kg beeswax, 100 mm tank insulation, 150 Wp PV, 12 V 40 Ah AGM.
- Drawing set rev A (BRD-001 to BRD-010) with DXF, STL assembly and OpenSCAD source.
- Costed BOM: US$768 retail, about US$620 with borrowed and salvaged items. This is over the US$450 allocation.
- First ESP32 control sketch.
- Proposal drafted on the department template.

Findings that change the brief are in [docs/design-review.md](docs/design-review.md).

**Next:**
- Fill in the missing student details and the supervisor's name, then submit the proposal (12 Dec 2026).
- Agree the budget option with the supervisor.
- Get NASA POWER daily data for Harare and rerun sims 01-03 with measured weather.
- Buy 2 kg of beeswax and run T-history tests (Jan 2027).
- Get written quotations for the tank shell, tubes, boards and electronics (Feb 2027).

## Planned milestones

| Date | Milestone |
|---|---|
| 12 Dec 2026 | Proposal submitted |
| 19 Mar 2027 | Design freeze, drawings rev B |
| 4 Jun 2027 | Prototype commissioned |
| 30 Jul 2027 | Two winter test batches complete |
| Oct 2027 | Dissertation submitted (date to be confirmed) |
