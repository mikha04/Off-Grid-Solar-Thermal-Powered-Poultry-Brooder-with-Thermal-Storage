"""Builds the dissertation proposal (.docx).

    python docs/proposal/build_proposal.py

Layout follows the student's earlier University of Zimbabwe proposal: UZ crest
on the cover, Times New Roman 12 pt, 1.5 line spacing, numbered upper-case
headings, page numbers bottom right and a table of contents with dot leaders.
Section content follows the department proposal template (E. Rashayi).

All numbers are read from sim/results/summary.json and bom/bom.csv. The table
of contents is built in two passes: the first pass is rendered to PDF with
LibreOffice to find the page of each heading.
"""
import os, sys, json, csv, re, subprocess, tempfile, shutil
from docx import Document
from docx.shared import Pt, Mm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, ROOT)
from brooder.params import ENCL, STORE, ELEC

TEMPLATE = os.environ.get("TEMPLATE", "/mnt/user-data/uploads/475169f7-BSc_DISSERTATION_PROPOSAL_TEMPLATE__by_E_Rashayi.docx")
OUT = os.path.join(HERE, "Mino_R235627K_Dissertation_Proposal.docx")
R = json.load(open(os.path.join(ROOT, "sim", "results", "summary.json")))
FIG = os.path.join(ROOT, "sim", "results")
PFIG = os.path.join(HERE, "figs")
FONT = "Times New Roman"

H = R["01_heat_load"]; S = R["02_system_sizing"]; PV = R["03_pv_battery"]; HR = R["04_hrv"]
AF = R["05_airflow_2d"]; EC = R["06_economics"]; YR = R["07_annual"]
FW = S["firewood"]
bom = list(csv.reader(open(os.path.join(ROOT, "bom", "bom.csv"))))
BOM_ROWS = [r for r in bom[1:] if r[0]]
BOM_VALUE = float(bom[-1][6]); BOM_CASH = float(bom[-1][7]); BOM_CONT = float(bom[-2][7])
AFB = AF["layouts"]["B: high supply jet, low return (same end)"]
AFA = AF["layouts"]["A: low supply jet, high return (same end)"]
sys.path.insert(0, HERE)
from make_figures import TASKS, PHASES


REFS = {
    "aviagen": "Aviagen, _Ross Broiler Management Handbook_. Huntsville, AL, USA: Aviagen, 2025. [Online]. Available: "
               "https://aviagen.com/assets/Tech_Center/Ross_Broiler/Aviagen-ROSS-Broiler-Handbook-EN.pdf",
    "deaton": "J. W. Deaton, S. L. Branton, J. D. Simmons, and B. D. Lott, “The effect of brooding temperature on "
              "broiler performance,” _Poultry Sci._, vol. 75, no. 10, pp. 1217–1220, 1996, doi: 10.3382/ps.0751217.",
    "phiri": "P. T. Phiri, F. Ruzhani, F. Madzokere, and P. Madududu, “Factors affecting the profitability of "
             "smallholder broiler production in Mutare district, Manicaland Province, Zimbabwe: A quantile regression "
             "approach,” _Cogent Econ. Finance_, vol. 11, no. 2, Art. no. 2242660, 2023.",
    "zera": "Zimbabwe Energy Regulatory Authority, “Fuel and LPG prices,” 2026. [Online]. Available: "
            "https://www.zera.co.zw/ (accessed Dec. 12, 2026).",
    "hove2000": "T. Hove, “Energy delivery of solar thermal collectors in Zimbabwe,” _Renew. Energy_, vol. 19, no. 4, "
                "pp. 495–511, 2000, doi: 10.1016/S0960-1481(99)00080-4.",
    "batid": "B. Batidzirai, E. H. Lysen, S. van Egmond, and W. G. J. H. M. van Sark, “Potential for solar water heating "
             "in Zimbabwe,” _Renew. Sustain. Energy Rev._, vol. 13, no. 3, pp. 567–582, 2009, "
             "doi: 10.1016/j.rser.2008.01.001.",
    "sharma": "A. Sharma, V. V. Tyagi, C. R. Chen, and D. Buddhi, “Review on thermal energy storage with phase change "
              "materials and applications,” _Renew. Sustain. Energy Rev._, vol. 13, no. 2, pp. 318–345, 2009, "
              "doi: 10.1016/j.rser.2007.10.005.",
    "mitdlab": "MIT D-Lab, “Off-grid chicken brooder: Improving the efficiency of the thermal batteries,” student "
               "project report, Massachusetts Inst. Technol., Cambridge, MA, USA, 2023. [Online]. Available: "
               "https://d-lab.mit.edu/academics/student-projects-presentations/d-lab-fall-2023-final-student-projects/grid-chicken",
    "buchwald": "R. Buchwald, M. D. Breed, and A. R. Greenberg, “The thermal properties of beeswaxes: Unexpected "
                "findings,” _J. Exp. Biol._, vol. 211, no. 1, pp. 121–127, 2008, doi: 10.1242/jeb.007583.",
    "omafra": "Ontario Ministry of Agriculture, Food and Rural Affairs, “Ventilation heat exchangers in livestock "
              "barns,” 2023. [Online]. Available: https://www.ontario.ca/page/ventilation-heat-exchangers-livestock-barns",
    "pedersen": "S. Pedersen and K. Sällvik, Eds., _Climatization of Animal Houses: Heat and Moisture Production at "
                "Animal and House Levels_, 4th Report of CIGR Section II Working Group. Horsens, Denmark: Danish Inst. "
                "Agric. Sci., 2002.",
    "nwakonobi": "T. U. Nwakonobi, S. E. Obetta, and M. N. Gabi, “Evaluation of a modified passive solar housing system "
                 "for poultry brooding,” _J. Sci. Technol. (Ghana)_, vol. 33, no. 2, 2013, doi: 10.4314/just.v33i2.63.",
    "aleks": "O. Aleksandrova, T. Zhmykhova, R. Värnik, and A.-H. Viira, “The one-way analysis of variance of "
             "heat-storage materials used in building of poultry houses,” _Processes_, vol. 11, no. 1, Art. no. 104, "
             "2023, doi: 10.3390/pr11010104.",
    "duffie": "J. A. Duffie and W. A. Beckman, _Solar Engineering of Thermal Processes_, 4th ed. Hoboken, NJ, USA: "
              "Wiley, 2013.",
    "kalogirou": "S. A. Kalogirou, _Solar Energy Engineering: Processes and Systems_, 2nd ed. Oxford, U.K.: Academic "
                 "Press, 2014.",
    "iso": "_Solar Energy – Solar Thermal Collectors – Test Methods_, ISO 9806:2017, International Organization for "
           "Standardization, Geneva, Switzerland, 2017.",
    "hove2014": "T. Hove, E. Manyumbu, and G. Rukweza, “Developing an improved global solar radiation map for Zimbabwe "
                "through correlating long-term ground- and satellite-based monthly clearness index values,” "
                "_Renew. Energy_, vol. 63, pp. 687–697, 2014.",
    "shukla": "A. Shukla, D. Buddhi, and R. L. Sawhney, “Solar water heaters with phase change material thermal energy "
              "storage medium: A review,” _Renew. Sustain. Energy Rev._, vol. 13, no. 8, pp. 2119–2125, 2009, "
              "doi: 10.1016/j.rser.2009.01.024.",
    "sulley": "P. Sulley, M. Maagi, B. Kichonge, and Y. Chande, “Hybrid solar/LPG systems: Enhancing poultry egg "
              "incubation with beeswax thermal energy storage,” _AIP Adv._, vol. 15, no. 3, Art. no. 035053, 2025, "
              "doi: 10.1063/5.0244704.",
    "incropera": "F. P. Incropera, D. P. DeWitt, T. L. Bergman, and A. S. Lavine, _Fundamentals of Heat and Mass "
                 "Transfer_, 6th ed. Hoboken, NJ, USA: Wiley, 2007.",
}


def set_font(style_or_run_rpr):
    rpr = style_or_run_rpr
    fonts = rpr.find(qn("w:rFonts"))
    if fonts is None:
        fonts = OxmlElement("w:rFonts"); rpr.insert(0, fonts)
    for a in list(fonts.attrib):
        del fonts.attrib[a]
    for a in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        fonts.set(qn(a), FONT)


def build(toc_pages=None):
    doc = Document(TEMPLATE)
    body = doc.element.body
    for el in list(body):
        if el.tag != qn("w:sectPr"):
            body.remove(el)
    for name in ("Normal", "Heading 1", "Heading 2", "List Paragraph"):
        st = doc.styles[name]
        set_font(st.element.get_or_add_rPr())
        st.font.color.rgb = RGBColor(0, 0, 0)
    normal = doc.styles["Normal"]
    normal.font.size = Pt(12)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.5
    st3 = doc.styles["Heading 3"]
    set_font(st3.element.get_or_add_rPr())
    st3.font.color.rgb = RGBColor(0, 0, 0); st3.font.size = Pt(12); st3.font.bold = True; st3.font.italic = True
    st3.paragraph_format.space_before = Pt(10); st3.paragraph_format.space_after = Pt(4)
    st3.paragraph_format.keep_with_next = True
    for name, size in (("Heading 1", 14), ("Heading 2", 12)):
        st = doc.styles[name]
        st.font.size = Pt(size); st.font.bold = True
        st.paragraph_format.space_before = Pt(12)
        st.paragraph_format.space_after = Pt(6)
        st.paragraph_format.line_spacing = 1.5
        st.paragraph_format.keep_with_next = True

    # page numbers, bottom right
    sec = doc.sections[0]
    fp = sec.footer.paragraphs[0] if sec.footer.paragraphs else sec.footer.add_paragraph()
    fp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    run = fp.add_run()
    for kind, txt in (("begin", None), (None, "PAGE"), ("end", None)):
        if kind:
            fc = OxmlElement("w:fldChar"); fc.set(qn("w:fldCharType"), kind); run._r.append(fc)
        else:
            it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = txt; run._r.append(it)
    run.font.size = Pt(10)

    FIGN = [0]; TABN = [0]; HEADS = []; CAPS = []; CITED = []

    def _cite(m):
        out = []
        for k in [x.strip().lstrip("@") for x in m.group(1).split(";")]:
            if k not in CITED:
                CITED.append(k)
            out.append(f"[{CITED.index(k) + 1}]")
        return ", ".join(out)

    def _runs(p, text, bold=False, italic=False, size=None):
        text = re.sub(r"\[(@[^\]]+)\]", _cite, text)
        for part in re.split(r"(\*\*[^*]+\*\*|(?<![\w/.])_[^_]+_(?![\w/]))", text):
            if not part:
                continue
            b, i, t = bold, italic, part
            if part.startswith("**"):
                b, t = True, part[2:-2]
            elif part.startswith("_") and part.endswith("_") and len(part) > 2:
                i, t = True, part[1:-1]
            r = p.add_run(t)
            r.bold = b; r.italic = i
            if size:
                r.font.size = Pt(size)

    def P(text="", bold=False, italic=False, size=None, align=None, after=None, before=None, spacing=None):
        p = doc.add_paragraph()
        if text:
            _runs(p, text, bold, italic, size)
        p.alignment = {"c": WD_ALIGN_PARAGRAPH.CENTER, "j": WD_ALIGN_PARAGRAPH.JUSTIFY,
                       "r": WD_ALIGN_PARAGRAPH.RIGHT}.get(align, None)
        if after is not None:
            p.paragraph_format.space_after = Pt(after)
        if before is not None:
            p.paragraph_format.space_before = Pt(before)
        if spacing is not None:
            p.paragraph_format.line_spacing = spacing
        return p

    J = lambda t: P(t, align="j")

    def H1(t):
        HEADS.append((1, t.upper())); return doc.add_heading(t.upper(), level=1)

    def H2(t):
        HEADS.append((2, t.upper())); return doc.add_heading(t.upper(), level=2)

    def H3(t):
        HEADS.append((3, t)); return doc.add_heading(t, level=3)

    def bullets(items, numbered=False):
        for i, it in enumerate(items):
            p = doc.add_paragraph(style="List Paragraph")
            p.paragraph_format.left_indent = Mm(8)
            p.paragraph_format.first_line_indent = Mm(-6)
            p.paragraph_format.space_after = Pt(3)
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            _runs(p, (f"{i+1}.\t" if numbered else "•\t") + it)
            p.paragraph_format.tab_stops.add_tab_stop(Mm(8))

    def figure(path, caption, width_mm=150):
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.keep_with_next = True
        p.paragraph_format.line_spacing = 1.0
        p.add_run().add_picture(path, width=Mm(width_mm))
        FIGN[0] += 1
        CAPS.append(("F", f"Figure {FIGN[0]}: {caption}"))
        P(f"Figure {FIGN[0]}: {caption}", italic=True, size=10, align="c", after=10, spacing=1.15)

    def shade(cell, hexcol):
        tcPr = cell._tc.get_or_add_tcPr()
        sh = OxmlElement("w:shd"); sh.set(qn("w:val"), "clear"); sh.set(qn("w:color"), "auto"); sh.set(qn("w:fill"), hexcol)
        tcPr.append(sh)

    def table(rows, widths_mm, caption=None, header=True, size=10):
        if caption:
            TABN[0] += 1
            CAPS.append(("T", f"Table {TABN[0]}: {caption}"))
            c = P(f"Table {TABN[0]}: {caption}", italic=True, size=10, after=2, spacing=1.15)
            c.paragraph_format.keep_with_next = True
        t = doc.add_table(rows=len(rows), cols=len(rows[0]))
        t.style = "Table Grid"; t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        grid = t._tbl.tblGrid
        for j, gc in enumerate(grid.findall(qn("w:gridCol"))):
            gc.set(qn("w:w"), str(int(widths_mm[j] * 56.7)))
        if header:   # repeat the header row if the table breaks across pages
            trPr = t.rows[0]._tr.get_or_add_trPr()
            th = OxmlElement("w:tblHeader"); th.set(qn("w:val"), "true"); trPr.append(th)
        for r_ in t.rows:   # never split a row across pages
            cs = OxmlElement("w:cantSplit"); cs.set(qn("w:val"), "true"); r_._tr.get_or_add_trPr().append(cs)
        for i, row in enumerate(rows):
            for j, val in enumerate(row):
                cell = t.cell(i, j)
                cell.width = Mm(widths_mm[j])
                cell.text = ""
                par = cell.paragraphs[0]
                par.paragraph_format.space_after = Pt(0)
                par.paragraph_format.line_spacing = 1.0
                par.paragraph_format.keep_with_next = len(rows) <= 9 and i < len(rows) - 1   # short tables stay together
                _runs(par, str(val), bold=(header and i == 0), size=size)
                if header and i == 0:
                    shade(cell, "DCE6EE")
        P("", after=2, spacing=1.0)
        return t

    def page_break():
        doc.add_paragraph().add_run().add_break(WD_BREAK.PAGE)

    # ======================================================== cover page ====
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.line_spacing = 1.0
    p.add_run().add_picture(os.path.join(PFIG, "uz_logo.png"), width=Mm(105))
    for t in ("UNIVERSITY OF ZIMBABWE", "FACULTY OF ENGINEERING AND THE BUILT ENVIRONMENT",
              "DEPARTMENT OF ELECTRICAL ENGINEERING"):
        P(t, bold=True, size=14, align="c", after=0)
    P("Project Proposal", bold=True, size=14, align="c", before=12, after=6)
    P("Project Topic:", bold=True, size=14, align="c", after=0)
    P("Design and Development of an Off-Grid Solar Thermal Powered Poultry Brooder with Thermal Storage",
      size=14, align="c", after=8)
    for lab, val in (("Name of Researcher:", "Mikhail Mino"), ("Registration Number:", "R235627K"),
                     ("Programme:", "BSc (Hons) Energy and Power Systems Engineering"),
                     ("Supervisor:", "[add supervisor's name]"), ("Date:", "12 December 2026")):
        q = P(align="c", after=0)
        r1 = q.add_run(lab + " "); r1.bold = True; r1.font.size = Pt(14)
        r2 = q.add_run(val); r2.font.size = Pt(14)
    page_break()

    # ============================================================ contents ===
    tp = P("Table of Contents", size=16, after=6)
    tp.runs[0].font.color.rgb = RGBColor(0x2E, 0x54, 0x8C)
    for lvl, t in (toc_pages or {}).get("heads", []):
        q = doc.add_paragraph()
        q.paragraph_format.left_indent = Mm({1: 4, 2: 10, 3: 16}[lvl])
        q.paragraph_format.space_after = Pt(2)
        q.paragraph_format.line_spacing = 1.15
        q.paragraph_format.tab_stops.add_tab_stop(Mm(159), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        r = q.add_run(f"{t}\t{toc_pages['pages'].get(t, '')}")
        r.bold = lvl == 1; r.italic = lvl == 3; r.font.size = Pt(10.5 if lvl == 1 else 10)
    if not toc_pages:
        P("(contents)")
    page_break()

    # ========================================== lists of figures and tables ===
    for kind, title in (("F", "List of Figures"), ("T", "List of Tables")):
        tp = P(title, size=16, after=6, before=0 if kind == "F" else 18)
        tp.runs[0].font.color.rgb = RGBColor(0x2E, 0x54, 0x8C)
        for k, cap in (toc_pages or {}).get("caps", []):
            if k != kind:
                continue
            q = doc.add_paragraph()
            q.paragraph_format.left_indent = Mm(18)
            q.paragraph_format.first_line_indent = Mm(-14)
            q.paragraph_format.space_after = Pt(3)
            q.paragraph_format.line_spacing = 1.15
            q.paragraph_format.tab_stops.add_tab_stop(Mm(159), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
            r = q.add_run(f"{cap}\t{toc_pages['cap_pages'].get(cap, '')}")
            r.font.size = Pt(10.5)
    page_break()

    ty, st = YR["typical"], YR["stress"]
    months = YR["months"]
    fws, fwt = FW["stress"], FW["typical"]
    jun_t, jun_s = ty[5], st[5]

    # ===================================================== abbreviations ====
    tp = P("List of Abbreviations", size=16, after=6)
    tp.runs[0].font.color.rgb = RGBColor(0x2E, 0x54, 0x8C)
    table([["Abbreviation", "Meaning"],
           ["CIGR", "International Commission of Agricultural and Biosystems Engineering"],
           ["CO₂", "Carbon dioxide"], ["EPS", "Expanded polystyrene"],
           ["HRV", "Heat recovery ventilator"], ["LPG", "Liquefied petroleum gas"],
           ["NASA POWER", "NASA Prediction of Worldwide Energy Resources database"],
           ["NH₃", "Ammonia"], ["PCM", "Phase change material"], ["PP-R", "Polypropylene random copolymer"],
           ["PV", "Photovoltaic"], ["PVGIS", "Photovoltaic Geographical Information System (EU JRC)"],
           ["RH", "Relative humidity"], ["RMSE", "Root mean square error"],
           ["SMART", "Specific, measurable, achievable, realistic, time-bound"],
           ["ZERA", "Zimbabwe Energy Regulatory Authority"]], [35, 125], size=10)
    page_break()

    R1 = R["01_heat_load"]
    ty, st = YR["typical"], YR["stress"]

    # ================================================ 1 overview and scope ===
    H1("1. Project overview and scope")
    H2("1.1 Approved title")
    J("**Design and Development of an Off-Grid Solar Thermal Powered Poultry Brooder with Thermal Storage**")

    H2("1.2 Background")
    J("Day-old broiler chicks cannot regulate their own body temperature and depend on an external heat source "
      "for the first two to three weeks of life. The brooding schedule adopted for this project starts at 36 °C "
      "at chick height on the day of placement and lowers the set-point by about 1 °C per day over the first "
      "five to seven days, the rate being adjusted to the ambient temperature and to the behaviour of the chicks. "
      "The temperature is then eased more slowly to about 26 °C by day 21, while relative humidity is kept "
      "between 60 and 70 % and ammonia below 10 ppm (Aviagen, 2025). Chicks that are kept too cold grow more "
      "slowly and die in greater numbers (Deaton et al., 1996).")
    J("Small-scale broiler production is one of the most common farm enterprises in Zimbabwe, and its margins "
      "are thin. Phiri et al. (2023) surveyed 110 producers in Mutare district and found that feed made up 56.8 % "
      "of variable costs and that the mean gross margin was about US$65 per batch of 100 birds. Brooding heat "
      "comes mainly from grid-powered infrared lamps, LPG, charcoal or firewood. Load-shedding cuts the lamps at "
      "night, LPG prices moved between US$1.56 and US$1.96 per kg during 2026 (ZERA, 2026), and open fires lit "
      "every night bring fire and fume risks.")
    J("Zimbabwe receives a mean daily global irradiation of about 5.3 kWh/m² even in June, and solar water "
      "heating is an established technology in the country (Hove, 2000; Batidzirai et al., 2009). The difficulty "
      "is timing: chicks need most heat at night and before dawn, when there is no sun and the outside air in "
      "the cool months falls to 7 to 10 °C. Thermal storage bridges that gap. Water stores sensible heat "
      "cheaply, and phase change materials (PCMs) such as beeswax add latent heat over a narrow temperature band "
      "(Sharma et al., 2009).")
    J("The proposed system is shown in Figure 1. An evacuated-tube collector charges a 100 L water store "
      "containing beeswax capsules. The store stands on a small brick firebox at ground level so that it can be "
      "topped up with firewood during long overcast spells. A pump and a car heater core deliver the stored heat "
      "to an insulated brooder for 50 chicks on demand, a heat recovery ventilator (HRV) removes moisture, CO₂ "
      f"and ammonia while keeping most of the heat, and a {ELEC.pv_Wp:.0f}W photovoltaic module powers the "
      "fans, pumps, lighting and controller.")
    figure(os.path.join(PFIG, "concept.png"), "Block diagram of the proposed system: heat and electrical flows "
           "between the subsystems", 150)

    H2("1.3 Problem statement")
    J("Existing brooding methods available to Zimbabwean smallholders depend either on grid electricity, which "
      "is interrupted at night when heat is most needed, or on fuel bought for every batch. The low-cost "
      "alternatives reported in the literature do not close this gap. Wax heat-storage brooders must be "
      "recharged by hand over a fire every day and have no ventilation control (MIT D-Lab, 2023), and PV "
      "brooders that heat with lamps store energy in batteries at about US$250 per usable kWh, against about "
      "US$33 per kWh in water and wax (estimates from Harare prices). Beeswax also begins to melt at about "
      "60 °C (Buchwald, Breed and Greenberg, 2008), well above the 26 to 36 °C required in the brooder, so it "
      "cannot regulate the brooder on its own and must feed a controlled delivery path.")
    J("**Problem:** no low-cost brooder built from locally available parts has been shown to hold the chick-zone "
      "air temperature within −1 K to +2 K of the age-dependent set-point for at least 95 % of a 21-day batch "
      "using stored solar heat, while also controlling humidity and ammonia without discarding the stored heat. "
      "This project tackles that gap for a 50-chick unit in Harare, with a firewood back-up for overcast spells "
      "and a cash budget of US$500.")
    J("**Justification.** The problem matters because brooding heat is a recurring cash cost and a cause of "
      "chick losses for farmers whose margins are already small. The approach is feasible as a final-year "
      "project because evacuated tubes, small 12 V pumps, beeswax and PVC ceiling board are sold in Harare, the "
      "department can lend the PV module and battery, and a partner farmer can supply birds for one trial.")

    H2("1.4 Aim and objectives")
    J("**Aim:** To design, build and test an off-grid brooder for 50 broiler chicks that holds the chick-level "
      "air temperature within the age-dependent comfort band for at least 95 % of a 21-day batch, using solar "
      "heat stored in water and beeswax at ground level with a firewood back-up, and PV-powered ventilation "
      "and control.")
    J("**Objectives:**")
    bullets([
        "To determine, by 29 January 2027, the hourly heat and minimum-ventilation demand of a 50-chick brooder "
        "over a 21-day batch started in each of the twelve months, using the CIGR bird heat model and long-term "
        "Harare weather data.",
        "To size the collector, ground-level store, beeswax charge and firebox by year-round hourly simulation "
        "so that no batch in any month spends more than 2 hours below set-point −2 K with the firewood back-up, "
        "and to complete the detailed drawings by 5 February 2027.",
        "To build the prototype within a cash budget of US$500 and commission it by 16 April 2027, including an "
        "empty-box heat-loss test and a weighed firewood charging test.",
        "To run one 21-day trial with 50 broiler chicks between April and May 2027, logging chick-zone "
        "temperature, humidity, ammonia, store temperature, firewood use and electrical energy every 30 s, with "
        "a target of at least 95 % of the time within set-point −1 K to +2 K.",
        "To calibrate the model against the trial data (target RMSE of 2 K or less for brooder air) and use it, "
        "by 21 May 2027, to estimate year-round firewood use and solar share and to compare the cost per batch "
        "with LPG and grid-lamp brooding.",
    ], numbered=True)

    # ============================================ 2 conceptual framework ===
    H1("2. Conceptual framework")
    H2("2.1 Literature review")
    J("The review is organised by theme rather than by source. It first sets out what the chicks need, then "
      "examines the heat sources that smallholders use today, the solar brooding designs that have been "
      "tried, and the storage and ventilation technologies on which the chosen design depends. It closes with "
      "a critical comparison of the candidate solutions and the research gap. Peer-reviewed studies carry the "
      "main argument. Breeder guides and student project reports (Aviagen, 2025; MIT D-Lab, 2023) are grey "
      "literature and are used only for design targets and practical context.")

    H3("2.1.1 Thermal and air-quality needs of brooding chicks")
    J("There is broad agreement that the first week of brooding sets the highest temperature demand. The "
      "Ross management handbook gives age-based targets for air temperature, humidity and air quality and asks "
      "farmers to adjust them by watching how the chicks spread out under the heat (Aviagen, 2025). Deaton et "
      "al. (1996) tested this experimentally: brooding regimes that started below 35 °C saved fuel but raised "
      "ascites and overall mortality, so under-heating carries a real cost. For engineering design, the CIGR "
      "working group gives the total heat production of a broiler as 10.62 m^0.75 W, where m is body mass in "
      "kg, splits it into sensible and latent parts that depend on air temperature, and relates CO₂ production "
      "to it (Pedersen and Sällvik, 2002). Applied to 50 chicks, this gives about 50 W of bird heat on day one "
      "rising to nearly 500 W by day 21. The heating demand therefore falls away in week three while the "
      "ventilation needed to keep CO₂ below 2500 ppm rises about tenfold. These sources set the targets but say "
      "nothing about the night-time heat demand of a small insulated brooder in Harare across the year, which "
      "Objective 1 provides.")

    H3("2.1.2 Heat sources used by smallholders")
    J("Studies that compare conventional heat sources show that none is cheap and reliable at the same time. "
      "Ebrahem, Moustafa and Abd El-Salam (2022) heated small brooding boxes of 11 chicks with LPG, biogas and "
      "electric lamps through an Egyptian winter and found that LPG was the cheapest per cycle, biogas cost "
      "about 20 % more, and lamps cost the most, about 68 % more than LPG. Ekenyem et al. (2006) compared "
      "biogas, charcoal and kerosene heat for 90 broiler chicks over 28 days and reported significant "
      "differences in chick performance between the heat sources, which shows that the choice of heat source "
      "affects the birds as well as the cost. Combustion heaters inside the brooder also add moisture and "
      "combustion gases that must be ventilated away, and lamps fail whenever the grid does. Biogas avoids "
      "fuel purchases but needs a digester, a steady supply of dung and daily attention, which few small "
      "broiler farmers have. For Zimbabwean conditions, where load-shedding is frequent and LPG prices vary "
      "(ZERA, 2026), these studies point towards a heat source that is paid for once and stored on site.")

    H3("2.1.3 Solar brooding designs")
    J("Solar brooders reported in the literature fall into four groups, each with a distinct weakness. "
      "Passive designs use the building as collector and store. Nwakonobi, Obetta and Gabi (2013) tested a "
      "modified passive solar brooding house for four weeks at full capacity, and Okonkwo et al. (2025) "
      "studied Trombe-wall brooding of day-old chicks in Nigeria. Such houses are cheap but cannot raise the "
      "air to 36 °C on a cold night, because the stored heat is released whether or not the chicks need it. "
      "Active solar air systems collect heat in air and store it in a rock bed. Zibokere and Akor (2001) built "
      "a brooder with a 1.35 m² flat-plate air collector and a 2 m³ pebble bed, tested it over five batches of "
      "100 chicks, and recorded about half the chick mortality and 68 % less kerosene than a conventional "
      "brooder. Their result is the strongest field evidence that solar brooding works, but the rock bed was "
      "large: rock stores roughly a third as much heat per cubic metre as water. On commercial farms, Liang, "
      "Janorschke and Hayes (2022) used low-cost fabric collectors to pre-heat ventilation air in a broiler "
      "house and found that the collectors ran only about two hours a day during brooding, which shows that "
      "air collectors without storage help in the day and not at night.")
    J("The third group stores heat in PCMs charged off the solar system. MIT D-Lab (2023) developed a brooder "
      "in Cameroon that used jars of beeswax heated in boiling water; it needed no electricity, but the wax had "
      "to be recharged over a fire every day and the box had no ventilation. The fourth group uses PV, a "
      "battery and a heat lamp. The same report notes that a solar PV brooder sold in Cameroon cost about US$600 "
      "and was hard for farmers to repair (MIT D-Lab, 2023). Across the four groups, the open question is how "
      "to charge a compact store from the sun automatically and release its heat under control at night, "
      "while keeping ventilation within limits.")

    H3("2.1.4 Solar water heating and thermal storage")
    J("Solar water heating is the most mature solar thermal technology, and the methods for predicting its "
      "output are well established (Duffie and Beckman, 2013). Evacuated tubes lose less heat than flat plates "
      "at high operating temperatures, which matters for a store that runs between 40 and 75 °C. Zimbabwean "
      "studies agree that the resource is good: Hove (2000) calculated the long-term energy delivery of common "
      "collector types at Zimbabwean sites for several operating temperatures, Hove, Manyumbu and Rukweza "
      "(2014) produced an improved national radiation map from ground and satellite data, and Batidzirai et al. "
      "(2009) showed that solar water heating is economically attractive in the country. All three studies, "
      "however, deal with domestic hot water at a fixed delivery temperature, not with a store that is drawn "
      "down every night to heat air.")
    J("Water is the cheapest sensible store, with a volumetric heat capacity of about 4.2 MJ/m³K. PCMs add "
      "latent heat in a narrow temperature band, but organic waxes conduct heat poorly, so the container must "
      "give a large heat-transfer area (Sharma et al., 2009). Buchwald, Breed and Greenberg (2008) measured "
      "beeswaxes by calorimetry and found that they begin to change phase well below their visual melting "
      "point and that their properties vary with source, so local wax must be tested before it is relied on. "
      "Sulley et al. (2025) used beeswax as the store of a hybrid solar and LPG egg incubator in Tanzania, the "
      "closest published poultry application. None of these sources tests whether beeswax adds useful storage "
      "when the sun alone may not raise the store above the wax's melting range in winter. Objective 2 tests "
      "this with measured wax properties, and the firewood back-up guarantees that the wax can be melted when "
      "the sun cannot do it.")

    H3("2.1.5 Ventilation and heat recovery")
    J("In cold weather the minimum ventilation needed for CO₂, moisture and ammonia is usually the largest "
      "avoidable heat loss from an animal house. Pre-heating the incoming air with solar collectors reduced "
      "heating demand in a commercial broiler house (Liang, Janorschke and Hayes, 2022). Simulation studies "
      "of heat pumps with heat recovery for broiler houses show the same priority: Tyris et al. (2023) modelled "
      "a 10,000-bird house in Greece and treated heat recovery as part of the climate system from the outset. "
      "Recovering heat from the exhaust air is therefore well supported, but the published systems are sized "
      "for large houses. A heat-recovery core for the very low airflows of a 50-chick brooder, a few cubic "
      "metres per hour in the first days, has not been reported.")

    H3("2.1.6 Critical comparison of candidate solutions")
    J("Table 1 compares the solutions that could be used for a 50-chick off-grid brooder against the criteria "
      "that matter most to a Zimbabwean smallholder. The ratings combine the evidence above with the design "
      "calculations of this project.")
    table([["Solution", "Heat at night without grid", "Running cost", "Capital cost", "Control and air quality",
             "Main weakness"],
           ["Grid infrared lamps", "No", "High", "Low", "Fair; no stored heat",
            "Fails during load-shedding (Ebrahem et al., 2022)"],
           ["LPG brooder", "Yes", "Medium, price varies", "Low", "Fair; adds moisture and gases",
            "Fuel bought every batch (ZERA, 2026)"],
           ["Charcoal, wood or kerosene stove", "Yes", "Medium", "Very low", "Poor; fumes, fire risk",
            "Needs tending all night (Ekenyem et al., 2006)"],
           ["Biogas burner", "Yes", "Low", "High (digester)", "Fair", "Needs dung supply and daily care"],
           ["PV, battery and lamp", "Yes", "Low", "High", "Good", "Battery cost and life (MIT D-Lab, 2023)"],
           ["Passive solar or Trombe wall", "Partly", "None", "Medium", "Poor at night",
            "Cannot reach 36 °C on cold nights (Nwakonobi et al., 2013)"],
           ["Solar air collector and rock bed", "Yes", "None", "Medium", "Fair",
            "Bulky store, 2 m³ for 100 chicks (Zibokere and Akor, 2001)"],
           ["Air-source heat pump", "No (needs grid)", "Low", "High", "Good",
            "Grid-dependent, costly for a small unit (Tyris et al., 2023)"],
           ["Hand-charged beeswax jars", "Yes", "Low", "Low", "Poor; no ventilation",
            "Daily manual recharging (MIT D-Lab, 2023)"],
           ["Chosen: solar water store with beeswax, firewood back-up and HRV", "Yes", "Very low",
            "Medium", "Good; controlled delivery and HRV", "Pumps and controls to maintain; firewood in winter"]],
          [30, 22, 21, 19, 32, 41], caption="Critical comparison of candidate brooding solutions", size=8.5)
    J("The comparison shows why the chosen solution is preferred, and also where it is weaker. Against grid "
      "lamps and heat pumps, it works through load-shedding because its energy is stored as heat on site. "
      "Against LPG, charcoal and biogas, it removes the recurring fuel cost for most of the year and keeps "
      "combustion outside the brooder. Against PV and battery heating, it stores energy at a fraction of the "
      "cost per kWh, and uses PV only for the small fan, pump and control loads. Against the solar air and rock "
      "bed design of Zibokere and Akor (2001), which is the strongest alternative, water stores about three "
      "times more heat per unit volume and can be fired directly with wood, so the store is compact and has a "
      "back-up. Against hand-charged wax, the collector charges the store automatically and the controller "
      "releases heat only when the chicks need it.")
    J("The chosen design has real drawbacks that the project must face. It has more parts than any "
      "alternative: two pumps, a controller and sensors that a farmer must be able to repair. Glass tubes can "
      "break. In June and July some firewood is still needed, so the system reduces fuel use rather than "
      "removing it. A brooder that holds heat well can also overheat on hot afternoons late in the batch. The "
      "value of beeswax in a store that the sun alone may not melt is uncertain. These weaknesses are tested "
      "directly by the objectives and are stated as limitations in Section 3.5.")

    H3("2.1.7 Literature matrix and research gap")
    J("Table 2 summarises the main sources in a literature matrix, showing each method, finding, limitation "
      "and its relevance to this project.")
    table([["Source", "Method and context", "Key finding", "Limitation", "Relevance"],
           ["Deaton et al. (1996)", "Controlled brooding trial", "Starting below 35 °C raised mortality",
            "Large house, gas heat", "Supports 36 °C start"],
           ["Pedersen and Sällvik (2002)", "CIGR review of heat data", "Heat and CO₂ production by mass",
            "Mainly temperate data", "Basis of heat and ventilation model"],
           ["Ebrahem et al. (2022)", "LPG, biogas, lamps compared", "Lamps costliest, LPG cheapest",
            "Egyptian prices", "Cost baseline for heat sources"],
           ["Zibokere and Akor (2001)", "Air collector and rock bed brooder", "Half the mortality, 68 % fuel saved",
            "Bulky store, kerosene back-up", "Strongest evidence for solar brooding"],
           ["Liang et al. (2022)", "Solar air pre-heat, broiler house", "Collectors ran about 2 h a day",
            "No storage", "Shows need for night storage"],
           ["MIT D-Lab (2023)", "Beeswax-jar brooder, Cameroon", "Works without electricity",
            "Manual daily charging", "Closest brooder; automate charging"],
           ["Hove (2000)", "Collector output, Zimbabwe", "Output at several temperatures",
            "Domestic hot water", "Collector sizing for Harare"],
           ["Buchwald et al. (2008)", "Calorimetry of beeswax", "Phase change starts below visual melting",
            "Laboratory only", "Wax must be tested"],
           ["Sulley et al. (2025)", "Solar/LPG incubator with beeswax", "Beeswax works as a poultry heat store",
            "Incubator, not brooder", "Supports beeswax use"],
           ["Tyris et al. (2023)", "Heat pump model, broiler house", "Heat recovery integral to climate system",
            "Grid power, large house", "Supports adding an HRV"]],
          [28, 33, 35, 30, 39], caption="Literature matrix of the main sources reviewed", size=8.5)
    J("**Research gap.** Heat storage, solar collection and ventilation have each been studied, but not "
      "together at brooder scale. No reviewed work sizes a solar collector, a compact store, a back-up and a "
      "heat-recovering ventilation system as one unit for a small brooder, measures it with live chicks, or "
      "assesses it over the whole year for Zimbabwean conditions. This project builds on the sources above to "
      "fill that gap.")

    # ============================================== 3 practical methodology ===
    H1("3. Practical methodology")
    H2("3.1 Research approach")
    J("The project follows a design, build and test approach for a hardware thesis. The system is first "
      "modelled and sized in simulation (Objectives 1 and 2), then built and commissioned against a written "
      "test plan (Objective 3), tested with chicks (Objective 4), and finally used to calibrate the model so "
      "that year-round performance can be estimated from one trial (Objective 5). The heat flows in the system "
      "follow Figure 1: the collector charges the store through pump P2 when it is at least 6 K warmer than "
      "the store, the farmer lights the firebox when the controller raises an alarm at the 17:00 or 05:00 "
      "check and the store is below 45 °C, and pump P1 sends hot water to the heater core whenever the brooder "
      "air falls below set-point.")

    H2("3.2 Prototype siting and layout")
    J("The prototype will be installed at the partner farm beside an existing poultry shed (Figure 2). The "
      "brooder stands inside the shed on 400 mm legs so that it is protected from rain and wind. The collector "
      "and PV module stand outside on the north side of the shed, facing true north at a tilt of 35°, where "
      "they are unshaded from 08:00 to 16:00 in June. The store and firebox stand between them on cleared "
      "ground, 1.4 m from the shed wall, with the fire door facing west, away from the shed. This arrangement "
      "keeps the solar loop to about 4 m and the brooder loop to about 3 m of insulated pipe, keeps the fire "
      "outside the building, and lets the farmer reach the fire door and the brooder lid without climbing. "
      "The layout is drawn on sheet BRD-001 of the drawing set.")
    figure(os.path.join(PFIG, "site_layout.png"), "Site plan of the prototype at the partner farm "
           "(from drawing BRD-001, dimensions in mm)", 125)

    H2("3.3 Data and material collection")
    J("Table 3 lists the data and materials the project needs. All data sources are free to access online or "
      "can be obtained by a student through the department, and all materials are available from Harare "
      "suppliers.")
    table([["Data or material", "Source and how it will be obtained", "When"],
           ["Hourly irradiance and air temperature, Harare", "NASA POWER database (power.larc.nasa.gov) and "
            "PVGIS typical meteorological year (re.jrc.ec.europa.eu), both free downloads; checked against "
            "Hove, Manyumbu and Rukweza (2014)", "Jan 2027"],
           ["Brooding targets", "Ross Broiler Management Handbook, free PDF from Aviagen (2025)", "Jan 2027"],
           ["Bird heat and CO₂ production", "CIGR report by Pedersen and Sällvik (2002)", "Jan 2027"],
           ["Collector performance coefficients", "Supplier datasheet and published test certificate for "
            "58 × 1800 mm evacuated tubes", "Jan 2027"],
           ["Beeswax melting range and latent heat", "Published data (Buchwald, Breed and Greenberg, 2008) and "
            "a T-history test of local wax in the department laboratory", "Jan 2027"],
           ["Thermal properties of PVC board and EPS", "Manufacturers' datasheets from Harare suppliers", "Jan 2027"],
           ["Component prices", "Online prices (Halsteds, Electrosales) and written quotations", "Feb 2027"],
           ["LPG price and firewood price", "ZERA published LPG prices; firewood price from a local market survey",
            "Feb 2027"],
           ["Construction materials", "Bought locally; PV module, battery and charge controller on loan from "
            "the department", "Feb 2027"],
           ["Test instruments", "Pyranometer, reference heater, spring balance and anemometer borrowed from the "
            "department laboratory", "Mar to May 2027"],
           ["Prototype performance", "Own measurements logged every 30 s by the ESP32 controller", "Apr to May 2027"],
           ["Bird performance", "Farmer's records of mortality and mean weight at days 7, 14 and 21",
            "Apr to May 2027"]],
          [40, 103, 22], caption="Data and materials and how they will be obtained", size=9)

    H2("3.4 Tools and techniques")
    J("Table 4 lists the tools used at each stage, with software versions so that the work can be reproduced. "
      "All code, drawings and the manuscript are kept under version control in a GitHub repository, and a short "
      "progress log is written before each supervisor meeting.")
    table([["Stage", "Tool or technique"],
           ["Heat and ventilation demand", "Envelope model (ISO 6946 U-values) and CIGR bird heat and CO₂ model "
            "in Python 3.13 with NumPy 2.5 and SciPy 1.18"],
           ["Solar resource", "Erbs diffuse split, Collares-Pereira and Rabl hourly split and isotropic tilt "
            "model (Duffie and Beckman, 2013)"],
           ["System sizing", "Coupled transient model of collector loop, store, beeswax enthalpy, brooder air and "
            "battery, 120 s time step, run for each month"],
           ["Heat recovery ventilator", "ε-NTU method for a cross-flow plate exchanger"],
           ["Air distribution", "2D stream-function and vorticity model with buoyancy"],
           ["Drawings and 3D model", "Parametric drafting in Python (Matplotlib 3.11) to A3 PDF and DXF; "
            "OpenSCAD model"],
           ["Control and logging", "ESP32 with DS18B20, SHT31, MQ-137 and INA219 sensors, programmed in the "
            "Arduino IDE 2; data written to SD card"],
           ["Analysis", "Hour-by-hour comparison of measured and simulated temperatures (mean bias, RMSE)"]],
          [42, 123], caption="Tools and techniques", size=9.5)

    H3("3.4.1 Simulation example 1: heat and ventilation demand")
    J(f"The Python heat-load model was used to estimate the demand of a June batch, the coldest case (Figure 3). "
      f"With PVC and 50 mm EPS walls the brooder loses {R1['UA_envelope_WK']:.1f} W per kelvin. On day 0 the "
      f"36 °C set-point and the small chicks give the largest heat demand, about {R1['peak_need_W']:.0f} W on a "
      f"normal night and {R1['peak_need_cold_W']:.0f} W in a cold snap. As the set-point falls and the birds "
      f"grow, their own heat covers more of the losses, and from about day {R1['heating_days_needed_june']} "
      "no heating is needed. The whole batch needs "
      f"{R1['batch_kWh_june']:.1f} kWh of heat with the HRV and {R1['batch_kWh_june_noHRV']:.1f} kWh without "
      f"it, so heat recovery cuts the demand by about {R1['hrv_saving_pct']:.0f} %. This result sets the size "
      "of the store and justifies including the HRV.")
    figure(os.path.join(FIG, "01_heat_load.png"), "Simulated June batch: heat balance, daily heat demand, "
           "minimum ventilation, and the temperature and light schedule", 150)

    H3("3.4.2 Simulation example 2: year-round sizing with firewood back-up")
    J("The coupled system model was then run for a batch started in each month, once with typical weather and "
      "once with a stress case of two overcast days in the first week and nights 3 K colder than normal "
      f"(Figure 4 and Table 5). With {STORE.n_tubes} tubes, a {STORE.tank_L:.0f} L store and "
      f"{STORE.pcm_kg:.0f} kg of beeswax, the brooder never fell more than 2 K below set-point in any of the 24 "
      "runs. From September to April the sun alone charged the store in typical weather. From May to August "
      f"one or two fires per batch were needed, using up to {ty[6]['wood_kg']:.0f} kg of wood, and the June and "
      f"July stress cases needed {st[5]['fires']} fires and about {st[5]['wood_kg']:.0f} kg. The simulation also "
      "exposed a weakness: in October and November the brooder ran more than 2 K above set-point for up to "
      f"{max(r['hours_hot'] for r in ty):.0f} hours per batch on hot afternoons in the third week, when the "
      "outside air is warmer than the set-point. This is why the trial is planned for the cooler months and "
      "shading is noted for summer use.")
    figure(os.path.join(FIG, "07_annual.png"), "Simulated batch started in each month: heat into the store from "
           "the sun and from firewood, firewood used, and hours too warm", 150)
    yrows = [["Start month", "Wood, typical (kg)", "Wood, stress (kg)", "Fires, stress",
              "Solar share, stress (%)", "Hours too warm"]]
    for m, a, b in zip(YR["months"], ty, st):
        yrows.append([m, f"{a['wood_kg']:.1f}", f"{b['wood_kg']:.1f}", f"{b['fires']}",
                      f"{b['solar_share_pct']:.0f}", f"{a['hours_hot']:.0f}"])
    table(yrows, [24, 28, 28, 22, 30, 28], caption="Simulated year-round performance per 21-day batch", size=9)

    H3("3.4.3 Test plan")
    J("Table 6 is the test plan, written before testing so that each result is judged against a fixed criterion.")
    table([["Test", "Quantity measured", "Instrument", "Pass criterion"],
           ["Envelope heat loss", "Conductance UA (W/K)", "Reference heater, DS18B20 sensors",
            "Within ±15 % of the design value"],
           ["Collector charging", "Daily heat into store (kWh)", "Pyranometer, store sensors",
            "Within ±20 % of the model"],
           ["Firewood charging", "Heat to water per kg of wood", "Spring balance, store sensors",
            "Efficiency of at least 25 %"],
           ["Heat recovery", "HRV effectiveness", "Four DS18B20 sensors, anemometer", "At least 50 % at full flow"],
           ["21-day chick trial", "Time in band; RH; NH₃", "SHT31, MQ-137, data logger",
            "≥ 95 % in band; RH 60-70 %; NH₃ < 10 ppm"],
           ["Model calibration", "Brooder air temperature error", "Logged against simulated data", "RMSE ≤ 2 K"]],
          [32, 40, 50, 43], caption="Test plan with pass criteria", size=9.5)

    H2("3.5 Limitations (what the project will not do)")
    bullets([
        "Only one 50-chick prototype will be built, because the budget and time allow one unit; larger flocks are "
        "out of scope.",
        "Only the first 21 days of brooding are covered, because heating demand ends at about day 14; grow-out "
        "housing is not considered.",
        "Only one 21-day trial with chicks will be run, in April and May, because the project ends in May 2027. "
        "Mid-winter and summer performance will be estimated with the calibrated model, not measured.",
        "Bird data from one batch will be used to check welfare and trends, not to prove statistically "
        "significant effects on growth, which would need replicated trials.",
        "The firewood back-up will be lit by hand when the controller raises an alarm; automatic firing is out "
        "of scope for safety and cost reasons.",
        "Air distribution will be studied with a 2D model to compare inlet layouts; a full 3D CFD study is out "
        "of scope.",
        "Cooling in hot weather is limited to ventilation; shading, evaporative or active cooling will not be built.",
    ])

    # ======================================== 4 project management ====
    H1("4. Project management and compliance")
    H2("4.1 Gantt chart and timeline")
    J("The project runs from September 2026 to May 2027 in four phases: research and design, approval and "
      "build, testing and analysis, and thesis writing (Figure 5). Thesis chapters are drafted as the work they "
      "describe is completed, so that the introduction and literature review are finished while the prototype "
      "is being built, and each draft is reviewed at the monthly supervisor consultations.")
    figure(os.path.join(PFIG, "gantt.png"), "Gantt chart of the project, September 2026 to May 2027", 165)

    H2("4.2 Risk assessment and ethical approval")
    J("**Ethical approval.** The project involves no human participants and no sensitive personal data. It does "
      "involve live animals, so approval will be sought from the University's research ethics committee before "
      "any birds are placed (planned by 12 March 2027). The chicks belong to the partner farmer and are raised "
      "under normal practice; only the heat source changes. Welfare safeguards are temperature and ammonia "
      "alarms, checks twice a day, a back-up heat lamp, and a rule to move the chicks to the farmer's normal "
      "brooder if the chick-zone temperature stays more than 2 K below set-point for 2 hours.")
    J("Table 7 lists the main hazards of the build and the trial and how each will be controlled.")
    table([["Hazard", "Risk", "Control"],
           ["Fire spreading from the firebox", "Medium", "Firebox on cleared ground 1.4 m from the shed wall; "
            "spark arrestor on the flue; door closed while firing; sand bucket on site"],
           ["Burns from the store, flue and hot water", "Medium", "Insulated store and pipes; flue guard; "
            "open-vented store; gloves when firing"],
           ["Toxic fumes", "Low", "Bare mild steel over the fire (no galvanising or paint); dry wood only; PVC "
            "panels kept away from hot parts"],
           ["Glass tube breakage", "Medium", "Gloves and eye protection when fitting; spare tube"],
           ["Electrical (12 V DC battery)", "Low", "Fuse on every circuit and at the battery terminal"],
           ["Ammonia and dust exposure", "Low", "Continuous minimum ventilation; dust mask during cleaning"],
           ["Chick cold stress or loss", "Medium", "Alarms, back-up lamp, move-out rule; daily welfare log"]],
          [40, 19, 106], caption="Preliminary risk assessment", size=9.5)

    H2("4.3 References")
    refs = [
        "Aviagen (2025) _Ross Broiler Management Handbook_. Huntsville, AL: Aviagen. Available at: "
        "https://aviagen.com/assets/Tech_Center/Ross_Broiler/Aviagen-ROSS-Broiler-Handbook-EN.pdf "
        "(Accessed: 12 December 2026).",
        "Batidzirai, B., Lysen, E.H., van Egmond, S. and van Sark, W.G.J.H.M. (2009) 'Potential for solar water "
        "heating in Zimbabwe', _Renewable and Sustainable Energy Reviews_, 13(3), pp. 567–582. "
        "doi:10.1016/j.rser.2008.01.001.",
        "Buchwald, R., Breed, M.D. and Greenberg, A.R. (2008) 'The thermal properties of beeswaxes: unexpected "
        "findings', _Journal of Experimental Biology_, 211(1), pp. 121–127. doi:10.1242/jeb.007583.",
        "Deaton, J.W., Branton, S.L., Simmons, J.D. and Lott, B.D. (1996) 'The effect of brooding temperature on "
        "broiler performance', _Poultry Science_, 75(10), pp. 1217–1220. doi:10.3382/ps.0751217.",
        "Duffie, J.A. and Beckman, W.A. (2013) _Solar Engineering of Thermal Processes_. 4th edn. Hoboken, NJ: "
        "Wiley.",
        "Ebrahem, M.E., Moustafa, M.M. and Abd El-Salam, M.F. (2022) 'Biogas utilization system for warming "
        "poultry houses', _Misr Journal of Agricultural Engineering_, 39(2), pp. 341–352. "
        "doi:10.21608/mjae.2022.122971.1066.",
        "Ekenyem, B.U., Madubuike, F.N., Chineke, T.C., Sydney, C.W. and Ndubuisi, C.I. (2006) 'Effect of cow dung "
        "based biogas energy on the performance of starter broiler chicks', _Journal of Agriculture and Food "
        "Sciences_, 4(2), pp. 103–107.",
        "Hove, T. (2000) 'Energy delivery of solar thermal collectors in Zimbabwe', _Renewable Energy_, 19(4), "
        "pp. 495–511. doi:10.1016/S0960-1481(99)00080-4.",
        "Hove, T., Manyumbu, E. and Rukweza, G. (2014) 'Developing an improved global solar radiation map for "
        "Zimbabwe through correlating long-term ground- and satellite-based monthly clearness index values', "
        "_Renewable Energy_, 63, pp. 687–697.",
        "Liang, Y., Janorschke, M. and Hayes, C.E. (2022) 'Low-cost solar collectors to pre-heat ventilation air "
        "in broiler houses', _Energies_, 15(4), 1468. doi:10.3390/en15041468.",
        "MIT D-Lab (2023) _Off-Grid Chicken Brooder: Improving the Efficiency of the Thermal Batteries_. "
        "Cambridge, MA: Massachusetts Institute of Technology. Available at: "
        "https://d-lab.mit.edu/academics/student-projects-presentations/d-lab-fall-2023-final-student-projects/grid-chicken "
        "(Accessed: 12 December 2026).",
        "Nwakonobi, T.U., Obetta, S.E. and Gabi, M.N. (2013) 'Evaluation of a modified passive solar housing "
        "system for poultry brooding', _Journal of Science and Technology (Ghana)_, 33(2). "
        "doi:10.4314/just.v33i2.63.",
        "Okonkwo, W.I., Ejiogu, E., Ojike, O., Ezenne, G.I., Idika, I.K. and Onyechi, A.U. (2025) 'Solar-powered "
        "Trombe wall brooding of day-old poultry chicks', _International Journal of Poultry Science_, 24, "
        "pp. 31–36. doi:10.3923/ijps.2025.31.36.",
        "Pedersen, S. and Sällvik, K. (eds.) (2002) _Climatization of Animal Houses: Heat and Moisture Production "
        "at Animal and House Levels_. 4th Report of CIGR Section II Working Group. Horsens: Danish Institute of "
        "Agricultural Sciences.",
        "Phiri, P.T., Ruzhani, F., Madzokere, F. and Madududu, P. (2023) 'Factors affecting the profitability of "
        "smallholder broiler production in Mutare district, Manicaland Province, Zimbabwe: a quantile regression "
        "approach', _Cogent Economics & Finance_, 11(2), 2242660.",
        "Sharma, A., Tyagi, V.V., Chen, C.R. and Buddhi, D. (2009) 'Review on thermal energy storage with phase "
        "change materials and applications', _Renewable and Sustainable Energy Reviews_, 13(2), pp. 318–345. "
        "doi:10.1016/j.rser.2007.10.005.",
        "Sulley, P., Maagi, M., Kichonge, B. and Chande, Y. (2025) 'Hybrid solar/LPG systems: enhancing poultry "
        "egg incubation with beeswax thermal energy storage', _AIP Advances_, 15(3), 035053. "
        "doi:10.1063/5.0244704.",
        "Tyris, D., Gkountas, A., Bakalis, P., Panagakis, P. and Manolakos, D. (2023) 'A dynamic heat pump model "
        "for indoor climate control of a broiler house', _Energies_, 16(6), 2770.",
        "Zibokere, D.S. and Akor, A.J. (2001) 'Development of a solar supplemented chick brooding system in Port "
        "Harcourt, Nigeria', _Journal of Agricultural Engineering_, 38(3).",
        "Zimbabwe Energy Regulatory Authority (ZERA) (2026) _Fuel and LPG prices_. Available at: "
        "https://www.zera.co.zw/ (Accessed: 12 December 2026).",
    ]
    for r_ in refs:
        p = P(r_, size=11, after=4, spacing=1.15)
        p.paragraph_format.left_indent = Mm(8)
        p.paragraph_format.first_line_indent = Mm(-8)

    doc.core_properties.title = "Project proposal: Off-Grid Solar Thermal Powered Poultry Brooder with Thermal Storage"
    doc.core_properties.author = "Mikhail Mino"
    doc.save(OUT)
    return HEADS, CAPS


def page_map(heads, caps):
    """Render OUT to PDF and find the page on which each heading and caption appears."""
    tmp = tempfile.mkdtemp()
    shutil.copy(OUT, tmp)
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", tmp,
                    os.path.join(tmp, os.path.basename(OUT))], capture_output=True, timeout=240)
    pdf = os.path.join(tmp, os.path.basename(OUT).replace(".docx", ".pdf"))
    n = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", pdf], capture_output=True, text=True).stdout).group(1))
    texts = [re.sub(r"\s+", " ", subprocess.run(["pdftotext", "-f", str(i), "-l", str(i), "-layout", pdf, "-"],
                                               capture_output=True, text=True).stdout) for i in range(1, n + 1)]
    # body starts on the first page after the lists that holds the first heading
    first = next(i for i in range(n) if "LIST OF TABLES" not in texts[i].upper() and
                 re.sub(r"\s+", " ", heads[0][1])[:30] in texts[i] and "Table of Contents" not in texts[i])
    pages, start = {}, first
    for _, h in heads:
        key = re.sub(r"\s+", " ", h)[:40]
        for i in range(start, n):
            if key in texts[i]:
                pages[h] = i + 1; start = i; break
    cap_pages = {}
    for kind in ("F", "T"):
        start = first
        for k, c in caps:
            if k != kind:
                continue
            key = re.sub(r"\s+", " ", c)[:28]
            for i in range(start, n):
                if key in texts[i]:
                    cap_pages[c] = i + 1; start = i; break
    shutil.rmtree(tmp)
    return pages, cap_pages


if __name__ == "__main__":
    heads, caps = build()
    pages, cp = page_map(heads, caps)
    build(dict(heads=heads, pages=pages, caps=caps, cap_pages=cp))
    pages2, cp2 = page_map(heads, caps)
    if (pages2, cp2) != (pages, cp):
        build(dict(heads=heads, pages=pages2, caps=caps, cap_pages=cp2))
    missing = [h for _, h in heads if h not in pages2] + [c for _, c in caps if c not in cp2]
    print("wrote", OUT, "| headings:", len(heads), "| captions:", len(caps), "| not found:", missing)
