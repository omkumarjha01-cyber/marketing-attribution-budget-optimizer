"""
Build a polished, multi-sheet, formula-driven Excel (.xlsx) workbook
(excel/Marketing_Analytics_Budget_Optimizer.xlsx) with ZERO external dependencies
using standard OpenXML (OOXML).

Sheets included:
  1. Executive_Summary       - Executive KPIs & Channel Performance (live formulas)
  2. Budget_Optimizer_WhatIf - Interactive What-If Budget Reallocation Simulator (editable yellow inputs)
  3. Attribution_Comparison  - Last-Touch vs First-Touch vs Linear vs Time-Decay + Assist Ratios
  4. Data_Quality_Audit      - Raw vs Clean Reconciliation & Issues Resolved
  5. Monthly_Trend_Pacing    - 12-Month Spend, Revenue, MER, CAC, MoM Growth & 3M Rolling ROAS
  6. Creative_Fatigue        - CTR Decay & CPC Inflation by Creative Age Band
  7. Campaign_Summary        - Full 45-Campaign Performance & Action Tiers
"""

from pathlib import Path
import json
import zipfile
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
CLEAN_DIR = ROOT / "data" / "clean"
EXCEL_DIR = ROOT / "excel"
EXCEL_DIR.mkdir(parents=True, exist_ok=True)


def col_letter(col_idx: int) -> str:
    """Convert 1-based column index to Excel column letters (1->A, 27->AA)."""
    res = ""
    while col_idx > 0:
        col_idx, rem = divmod(col_idx - 1, 26)
        res = chr(65 + rem) + res
    return res


# Style IDs mapped to styles.xml below:
S_DEFAULT = 0
S_TITLE = 1         # Dark Navy banner, white bold 14pt
S_SUBTITLE = 2      # Slate blue banner, light text 10pt italic
S_SECTION = 3       # Soft navy tint, bold dark navy 11pt
S_HEADER = 4        # Dark Navy fill, white bold 10pt, centered
S_TEXT = 5          # Normal left-aligned with thin gray border
S_TEXT_ALT = 6      # Light blue-gray alternating row text
S_TEXT_BOLD = 7     # Bold summary/total label with top/bottom borders
S_INT = 8           # #,##0
S_INT_ALT = 9
S_INT_BOLD = 10
S_CURR = 11         # $#,##0
S_CURR_ALT = 12
S_CURR_BOLD = 13
S_CURR2 = 14        # $#,##0.00
S_CURR2_ALT = 15
S_PCT = 16          # 0.0%
S_PCT_ALT = 17
S_PCT_BOLD = 18
S_ROAS = 19         # 0.00"x"
S_ROAS_ALT = 20
S_ROAS_BOLD = 21
S_INPUT_PCT = 22    # Editable yellow input cell, blue bold font, 0.0%
S_INPUT_DEC = 23    # Editable yellow input cell, blue bold font, 0.00
S_GOOD = 24         # Soft green fill, dark green bold text
S_BAD = 25          # Soft red fill, dark red bold text
S_WARN = 26         # Soft amber fill, dark amber bold text
S_NOTE = 27         # Italic gray explanatory note, no border
S_KPI_LBL = 28      # Light slate card label
S_KPI_VAL_CURR = 29 # Big bold currency KPI
S_KPI_VAL_ROAS = 30 # Big bold ROAS KPI
S_KPI_VAL_INT = 31  # Big bold integer KPI
S_KPI_VAL_PCT = 32  # Big bold percent KPI


def build_styles_xml() -> str:
    return """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <numFmts count="6">
    <numFmt numFmtId="164" formatCode="$#,##0;($#,##0);&quot;-&quot;"/>
    <numFmt numFmtId="165" formatCode="$#,##0.00;($#,##0.00);&quot;-&quot;"/>
    <numFmt numFmtId="166" formatCode="0.0%"/>
    <numFmt numFmtId="167" formatCode="0.00&quot;x&quot;"/>
    <numFmt numFmtId="168" formatCode="#,##0"/>
    <numFmt numFmtId="169" formatCode="0.00"/>
  </numFmts>
  <fonts count="11">
    <font><sz val="10"/><color rgb="FF1E293B"/><name val="Calibri"/></font>
    <font><b/><sz val="14"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>
    <font><i/><sz val="10"/><color rgb="FFE2E8F0"/><name val="Calibri"/></font>
    <font><b/><sz val="11"/><color rgb="FF0F172A"/><name val="Calibri"/></font>
    <font><b/><sz val="10"/><color rgb="FFFFFFFF"/><name val="Calibri"/></font>
    <font><b/><sz val="10"/><color rgb="FF0F172A"/><name val="Calibri"/></font>
    <font><b/><sz val="10"/><color rgb="FF0000CC"/><name val="Calibri"/></font>
    <font><b/><sz val="10"/><color rgb="FF166534"/><name val="Calibri"/></font>
    <font><b/><sz val="10"/><color rgb="FF991B1B"/><name val="Calibri"/></font>
    <font><b/><sz val="10"/><color rgb="FF92400E"/><name val="Calibri"/></font>
    <font><b/><sz val="13"/><color rgb="FF0F172A"/><name val="Calibri"/></font>
  </fonts>
  <fills count="11">
    <fill><patternFill patternType="none"/></fill>
    <fill><patternFill patternType="gray125"/></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FF0F172A"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FF1E3A5F"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFE2E8F0"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFF8FAFC"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFFEF9C3"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFDCFCE7"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFFEE2E2"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFFEF3C7"/></patternFill></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFF1F5F9"/></patternFill></fill>
  </fills>
  <borders count="4">
    <border><left/><right/><top/><bottom/><diagonal/></border>
    <border>
      <left style="thin"><color rgb="FFCBD5E1"/></left>
      <right style="thin"><color rgb="FFCBD5E1"/></right>
      <top style="thin"><color rgb="FFCBD5E1"/></top>
      <bottom style="thin"><color rgb="FFCBD5E1"/></bottom>
      <diagonal/>
    </border>
    <border>
      <left style="thin"><color rgb="FF94A3B8"/></left>
      <right style="thin"><color rgb="FF94A3B8"/></right>
      <top style="medium"><color rgb="FF0F172A"/></top>
      <bottom style="double"><color rgb="FF0F172A"/></bottom>
      <diagonal/>
    </border>
    <border>
      <left style="medium"><color rgb="FFD97706"/></left>
      <right style="medium"><color rgb="FFD97706"/></right>
      <top style="medium"><color rgb="FFD97706"/></top>
      <bottom style="medium"><color rgb="FFD97706"/></bottom>
      <diagonal/>
    </border>
  </borders>
  <cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>
  <cellXfs count="33">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
    <xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1" applyAlignment="1"><alignment horizontal="left" vertical="center"/></xf>
    <xf numFmtId="0" fontId="2" fillId="3" borderId="0" xfId="0" applyFont="1" applyFill="1" applyAlignment="1"><alignment horizontal="left" vertical="center"/></xf>
    <xf numFmtId="0" fontId="3" fillId="4" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="left" vertical="center"/></xf>
    <xf numFmtId="0" fontId="4" fillId="3" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center" wrapText="1"/></xf>
    <xf numFmtId="0" fontId="0" fillId="0" borderId="1" xfId="0" applyBorder="1" applyAlignment="1"><alignment horizontal="left" vertical="center"/></xf>
    <xf numFmtId="0" fontId="0" fillId="5" borderId="1" xfId="0" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="left" vertical="center"/></xf>
    <xf numFmtId="0" fontId="5" fillId="10" borderId="2" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="left" vertical="center"/></xf>
    <xf numFmtId="168" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyBorder="1" applyAlignment="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="168" fontId="0" fillId="5" borderId="1" xfId="0" applyNumberFormat="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="168" fontId="5" fillId="10" borderId="2" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="164" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyBorder="1" applyAlignment="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="164" fontId="0" fillId="5" borderId="1" xfId="0" applyNumberFormat="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="164" fontId="5" fillId="10" borderId="2" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="165" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyBorder="1" applyAlignment="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="165" fontId="0" fillId="5" borderId="1" xfId="0" applyNumberFormat="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="166" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyBorder="1" applyAlignment="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="166" fontId="0" fillId="5" borderId="1" xfId="0" applyNumberFormat="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="166" fontId="5" fillId="10" borderId="2" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="167" fontId="0" fillId="0" borderId="1" xfId="0" applyNumberFormat="1" applyBorder="1" applyAlignment="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="167" fontId="0" fillId="5" borderId="1" xfId="0" applyNumberFormat="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="167" fontId="5" fillId="10" borderId="2" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="166" fontId="6" fillId="6" borderId="3" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="169" fontId="6" fillId="6" borderId="3" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="right" vertical="center"/></xf>
    <xf numFmtId="0" fontId="7" fillId="7" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center"/></xf>
    <xf numFmtId="0" fontId="8" fillId="8" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center"/></xf>
    <xf numFmtId="0" fontId="9" fillId="9" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center"/></xf>
    <xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0" applyAlignment="1"><alignment horizontal="left" vertical="center" wrapText="1"/></xf>
    <xf numFmtId="0" fontId="5" fillId="4" borderId="1" xfId="0" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center"/></xf>
    <xf numFmtId="164" fontId="10" fillId="5" borderId="1" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center"/></xf>
    <xf numFmtId="167" fontId="10" fillId="5" borderId="1" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center"/></xf>
    <xf numFmtId="168" fontId="10" fillId="5" borderId="1" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center"/></xf>
    <xf numFmtId="166" fontId="10" fillId="5" borderId="1" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1"><alignment horizontal="center" vertical="center"/></xf>
  </cellXfs>
  <cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles>
  <dxfs count="0"/>
  <tableStyles count="0" defaultTableStyle="TableStyleMedium9" defaultPivotStyle="PivotStyleLight16"/>
</styleSheet>
"""


class Sheet:
    def __init__(self, name: str, col_widths: dict, freeze_row: int = 0):
        self.name = name
        self.col_widths = col_widths
        self.freeze_row = freeze_row
        self.cells = {}   # (row, col) -> (kind, value, style_id, cached_val)
        self.merges = []  # list of "A1:H1"
        self.row_heights = {}

    def set_str(self, r: int, c: int, val: str, style: int = S_TEXT):
        self.cells[(r, c)] = ("str", str(val), style, None)

    def set_num(self, r: int, c: int, val: float, style: int = S_INT):
        self.cells[(r, c)] = ("num", float(val), style, None)

    def set_formula(self, r: int, c: int, formula: str, cached_val, style: int = S_CURR):
        self.cells[(r, c)] = ("formula", formula, style, cached_val)

    def merge(self, r1: int, c1: int, r2: int, c2: int):
        self.merges.append(f"{col_letter(c1)}{r1}:{col_letter(c2)}{r2}")

    def banner(self, title: str, subtitle: str, max_col: int):
        self.row_heights[1] = 28
        self.row_heights[2] = 20
        for c in range(1, max_col + 1):
            self.set_str(1, c, title if c == 1 else "", S_TITLE)
            self.set_str(2, c, subtitle if c == 1 else "", S_SUBTITLE)
        self.merge(1, 1, 1, max_col)
        self.merge(2, 1, 2, max_col)

    def section(self, r: int, title: str, max_col: int):
        self.row_heights[r] = 22
        for c in range(1, max_col + 1):
            self.set_str(r, c, title if c == 1 else "", S_SECTION)
        self.merge(r, 1, r, max_col)

    def to_xml(self, is_first: bool = False) -> str:
        lines = [
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
            '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">',
        ]
        if self.cells:
            max_r = max(r for r, _ in self.cells.keys())
            max_c = max(c for _, c in self.cells.keys())
            lines.append(f'<dimension ref="A1:{col_letter(max_c)}{max_r}"/>')

        tab_sel = ' tabSelected="1"' if is_first else ''
        # Sheet views (freeze panes)
        if self.freeze_row > 0:
            top_cell = f"A{self.freeze_row + 1}"
            lines.append(
                f'<sheetViews><sheetView{tab_sel} workbookViewId="0">'
                f'<pane ySplit="{self.freeze_row}" topLeftCell="{top_cell}" activePane="bottomLeft" state="frozen"/>'
                f'<selection pane="bottomLeft" activeCell="{top_cell}" sqref="{top_cell}"/>'
                f'</sheetView></sheetViews>'
            )
        else:
            lines.append(f'<sheetViews><sheetView{tab_sel} workbookViewId="0"/></sheetViews>')

        lines.append('<sheetFormatPr defaultRowHeight="19"/>')

        if self.col_widths:
            lines.append("<cols>")
            for idx, width in sorted(self.col_widths.items()):
                lines.append(f'<col min="{idx}" max="{idx}" width="{width}" customWidth="1"/>')
            lines.append("</cols>")

        lines.append("<sheetData>")
        rows_map = {}
        for (r, c), payload in self.cells.items():
            rows_map.setdefault(r, []).append((c, payload))

        for r in sorted(rows_map.keys()):
            ht = f' ht="{self.row_heights[r]}" customHeight="1"' if r in self.row_heights else ""
            lines.append(f'<row r="{r}"{ht}>')
            for c, (kind, val, style, cached) in sorted(rows_map[r]):
                ref = f"{col_letter(c)}{r}"
                if kind == "str":
                    lines.append(f'<c r="{ref}" s="{style}" t="inlineStr"><is><t>{escape(val)}</t></is></c>')
                elif kind == "num":
                    lines.append(f'<c r="{ref}" s="{style}"><v>{val}</v></c>')
                elif kind == "formula":
                    f_esc = escape(val)
                    if isinstance(cached, str):
                        lines.append(f'<c r="{ref}" s="{style}" t="str"><f>{f_esc}</f><v>{escape(cached)}</v></c>')
                    else:
                        lines.append(f'<c r="{ref}" s="{style}"><f>{f_esc}</f><v>{cached}</v></c>')
            lines.append("</row>")
        lines.append("</sheetData>")

        if self.merges:
            lines.append(f'<mergeCells count="{len(self.merges)}">')
            for m in self.merges:
                lines.append(f'<mergeCell ref="{m}"/>')
            lines.append("</mergeCells>")

        lines.append("</worksheet>")
        return "\n".join(lines)


def write_xlsx(sheets: list[Sheet], out_path: Path):
    content_types = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
        '<Default Extension="xml" ContentType="application/xml"/>',
        '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
        '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>',
    ]
    for i in range(1, len(sheets) + 1):
        content_types.append(
            f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
        )
    content_types.append("</Types>")

    root_rels = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>
</Relationships>"""

    wb_sheets = []
    wb_rels = [
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
    ]
    for i, sh in enumerate(sheets, start=1):
        wb_sheets.append(f'<sheet name="{escape(sh.name)}" sheetId="{i}" r:id="rId{i}"/>')
        wb_rels.append(
            f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>'
        )
    wb_rels.append(
        f'<Relationship Id="rId{len(sheets)+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
    )
    wb_rels.append("</Relationships>")

    workbook_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
        'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
        '<bookViews><workbookView xWindow="0" yWindow="0" windowWidth="24000" windowHeight="14000"/></bookViews>'
        f'<sheets>{"".join(wb_sheets)}</sheets>'
        '<calcPr calcId="191029" fullCalcOnLoad="1"/>'
        '</workbook>'
    )

    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", "\n".join(content_types))
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("xl/workbook.xml", workbook_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", "\n".join(wb_rels))
        zf.writestr("xl/styles.xml", build_styles_xml())
        for i, sh in enumerate(sheets, start=1):
            zf.writestr(f"xl/worksheets/sheet{i}.xml", sh.to_xml(is_first=(i == 1)))


def build_workbook():
    with open(CLEAN_DIR / "verified_summary.json", "r", encoding="utf-8") as f:
        data = json.load(f)

    kpis = data["kpis"]
    channels = data["channels"]
    campaigns = data["campaigns"]
    monthly = data["monthly"]
    fatigue = data["creative_fatigue"]
    assists = {a["channel_name"]: a for a in data["assists"]}
    dq_audit = data["dq_audit"]

    # Sort channels consistently by Spend descending for clean display
    channels = sorted(channels, key=lambda x: x["total_spend"], reverse=True)
    n_ch = len(channels)
    n_camp = len(campaigns)

    # =========================================================================
    # SHEET 7 (built logically first to know row ranges): Campaign_Summary
    # =========================================================================
    sh_camp = Sheet(
        "Campaign_Summary",
        col_widths={1: 13, 2: 38, 3: 17, 4: 14, 5: 13, 6: 16, 7: 14, 8: 12, 9: 13, 10: 15, 11: 15, 12: 13, 13: 13, 14: 24},
        freeze_row=4
    )
    sh_camp.banner(
        "CAMPAIGN-LEVEL PERFORMANCE & WASTED SPEND AUDIT (FY 2025)",
        "45 Cleaned Campaigns | Sorted by Time-Decay ROAS Ascending (Wasted Spend Highlighted First)",
        14
    )
    camp_headers = [
        "Campaign ID", "Campaign Name", "Channel", "Objective", "Funnel Stage", "Region",
        "Total Spend", "Clicks", "Attr. Leads", "Last-Touch Rev", "Time-Decay Rev",
        "TD ROAS", "% of Budget", "Action Recommendation"
    ]
    sh_camp.row_heights[4] = 28
    for idx, h in enumerate(camp_headers, start=1):
        sh_camp.set_str(4, idx, h, S_HEADER)

    camp_start = 5
    camp_end = camp_start + n_camp - 1
    tot_camp_row = camp_end + 1
    tot_spend = kpis["total_spend"]

    for i, c in enumerate(campaigns):
        r = camp_start + i
        alt = (i % 2 == 1)
        st_txt = S_TEXT_ALT if alt else S_TEXT
        st_int = S_INT_ALT if alt else S_INT
        st_cur = S_CURR_ALT if alt else S_CURR
        st_pct = S_PCT_ALT if alt else S_PCT
        st_roas = S_ROAS_ALT if alt else S_ROAS

        roas_val = round(c["rev_time_decay"] / c["total_spend"], 4) if c["total_spend"] else 0.0
        share_val = round(c["total_spend"] / tot_spend, 6)
        tier = c["action_tier"]
        st_tier = S_BAD if "Cut" in tier else (S_GOOD if "Scale" in tier else S_WARN)

        sh_camp.set_str(r, 1, c["campaign_id"], st_txt)
        sh_camp.set_str(r, 2, c["campaign_name"], st_txt)
        sh_camp.set_str(r, 3, c["channel_name"], st_txt)
        sh_camp.set_str(r, 4, c["objective"], st_txt)
        sh_camp.set_str(r, 5, c["funnel_stage"], st_txt)
        sh_camp.set_str(r, 6, c["target_region"], st_txt)
        sh_camp.set_num(r, 7, c["total_spend"], st_cur)
        sh_camp.set_num(r, 8, c["clicks"], st_int)
        sh_camp.set_num(r, 9, c["attr_leads"], st_int)
        sh_camp.set_num(r, 10, c["rev_last_touch"], st_cur)
        sh_camp.set_num(r, 11, c["rev_time_decay"], st_cur)
        sh_camp.set_formula(r, 12, f"IFERROR(K{r}/G{r},0)", roas_val, st_roas)
        sh_camp.set_formula(r, 13, f"G{r}/$G${tot_camp_row}", share_val, st_pct)
        sh_camp.set_formula(
            r, 14,
            f'IF(L{r}<1,"Cut / Pause (Wasted)",IF(L{r}>=3.5,"Scale (High Efficiency)","Maintain / Optimize"))',
            tier, st_tier
        )

    sh_camp.set_str(tot_camp_row, 1, "TOTAL", S_TEXT_BOLD)
    for col in range(2, 7):
        sh_camp.set_str(tot_camp_row, col, "", S_TEXT_BOLD)
    sh_camp.set_formula(tot_camp_row, 7, f"SUM(G{camp_start}:G{camp_end})", kpis["total_spend"], S_CURR_BOLD)
    sh_camp.set_formula(tot_camp_row, 8, f"SUM(H{camp_start}:H{camp_end})", sum(x["clicks"] for x in campaigns), S_INT_BOLD)
    sh_camp.set_formula(tot_camp_row, 9, f"SUM(I{camp_start}:I{camp_end})", round(sum(x["attr_leads"] for x in campaigns), 1), S_INT_BOLD)
    sh_camp.set_formula(tot_camp_row, 10, f"SUM(J{camp_start}:J{camp_end})", round(sum(x["rev_last_touch"] for x in campaigns), 2), S_CURR_BOLD)
    sh_camp.set_formula(tot_camp_row, 11, f"SUM(K{camp_start}:K{camp_end})", round(sum(x["rev_time_decay"] for x in campaigns), 2), S_CURR_BOLD)
    sh_camp.set_formula(tot_camp_row, 12, f"IFERROR(K{tot_camp_row}/G{tot_camp_row},0)", kpis["blended_roas_mer"], S_ROAS_BOLD)
    sh_camp.set_formula(tot_camp_row, 13, f"SUM(M{camp_start}:M{camp_end})", 1.0, S_PCT_BOLD)
    sh_camp.set_str(tot_camp_row, 14, f"{kpis['wasted_campaign_count']} Wasted | {kpis['star_campaign_count']} Star", S_TEXT_BOLD)

    # =========================================================================
    # SHEET 3: Attribution_Comparison
    # =========================================================================
    sh_attr = Sheet(
        "Attribution_Comparison",
        col_widths={1: 18, 2: 14, 3: 15, 4: 12, 5: 15, 6: 12, 7: 15, 8: 12, 9: 15, 10: 12, 11: 15, 12: 14, 13: 14},
        freeze_row=4
    )
    sh_attr.banner(
        "MULTI-TOUCH ATTRIBUTION MODEL COMPARISON (FY 2025)",
        "Last-Touch vs. First-Touch vs. Linear vs. Time-Decay — Proving Upper-Funnel Assist Value",
        13
    )
    attr_headers = [
        "Channel", "Total Spend", "Last-Touch Rev", "LT ROAS", "First-Touch Rev", "FT ROAS",
        "Linear Rev", "Lin ROAS", "Time-Decay Rev", "TD ROAS", "TD vs LT Shift %",
        "Assisted Wins", "Assist:Close Ratio"
    ]
    sh_attr.row_heights[4] = 28
    for idx, h in enumerate(attr_headers, start=1):
        sh_attr.set_str(4, idx, h, S_HEADER)

    for i, ch in enumerate(channels):
        r = 5 + i
        alt = (i % 2 == 1)
        st_txt = S_TEXT_ALT if alt else S_TEXT
        st_cur = S_CURR_ALT if alt else S_CURR
        st_roas = S_ROAS_ALT if alt else S_ROAS
        st_int = S_INT_ALT if alt else S_INT
        a_info = assists[ch["channel_name"]]
        assisted_wins = int(a_info["first_touch_assists"] + a_info["mid_funnel_assists"])
        shift_dec = round((ch["rev_time_decay"] - ch["rev_last_touch"]) / ch["rev_last_touch"], 4)
        st_shift = S_GOOD if shift_dec > 0.1 else (S_BAD if shift_dec < -0.15 else (S_PCT_ALT if alt else S_PCT))

        sh_attr.set_str(r, 1, ch["channel_name"], st_txt)
        sh_attr.set_formula(r, 2, f'SUMIFS(Campaign_Summary!$G${camp_start}:$G${camp_end},Campaign_Summary!$C${camp_start}:$C${camp_end},A{r})', ch["total_spend"], st_cur)
        sh_attr.set_num(r, 3, ch["rev_last_touch"], st_cur)
        sh_attr.set_formula(r, 4, f"IFERROR(C{r}/B{r},0)", round(ch["rev_last_touch"] / ch["total_spend"], 4), st_roas)
        sh_attr.set_num(r, 5, ch["rev_first_touch"], st_cur)
        sh_attr.set_formula(r, 6, f"IFERROR(E{r}/B{r},0)", round(ch["rev_first_touch"] / ch["total_spend"], 4), st_roas)
        sh_attr.set_num(r, 7, ch["rev_linear"], st_cur)
        sh_attr.set_formula(r, 8, f"IFERROR(G{r}/B{r},0)", round(ch["rev_linear"] / ch["total_spend"], 4), st_roas)
        sh_attr.set_num(r, 9, ch["rev_time_decay"], st_cur)
        sh_attr.set_formula(r, 10, f"IFERROR(I{r}/B{r},0)", round(ch["rev_time_decay"] / ch["total_spend"], 4), st_roas)
        sh_attr.set_formula(r, 11, f"IFERROR((I{r}-C{r})/C{r},0)", shift_dec, S_PCT_ALT if alt else S_PCT)
        sh_attr.set_num(r, 12, assisted_wins, st_int)
        sh_attr.set_num(r, 13, a_info["assist_to_close_ratio"], st_roas)

    tot_a = 5 + n_ch
    sh_attr.set_str(tot_a, 1, "TOTAL / BLENDED", S_TEXT_BOLD)
    for c_idx in [2, 3, 5, 7, 9]:
        cl = col_letter(c_idx)
        val = kpis["total_spend"] if c_idx == 2 else kpis["total_revenue"]
        sh_attr.set_formula(tot_a, c_idx, f"SUM({cl}5:{cl}{tot_a-1})", val, S_CURR_BOLD)
    for c_idx, rev_c in [(4, "C"), (6, "E"), (8, "G"), (10, "I")]:
        sh_attr.set_formula(tot_a, c_idx, f"IFERROR({rev_c}{tot_a}/B{tot_a},0)", kpis["blended_roas_mer"], S_ROAS_BOLD)
    sh_attr.set_formula(tot_a, 11, f"IFERROR((I{tot_a}-C{tot_a})/C{tot_a},0)", 0.0, S_PCT_BOLD)
    sh_attr.set_formula(tot_a, 12, f"SUM(L5:L{tot_a-1})", sum(int(assists[x["channel_name"]]["first_touch_assists"] + assists[x["channel_name"]]["mid_funnel_assists"]) for x in channels), S_INT_BOLD)
    sh_attr.set_str(tot_a, 13, "-", S_TEXT_BOLD)

    sh_attr.section(tot_a + 2, "KEY ATTRIBUTION INSIGHT FOR LEADERSHIP", 13)
    sh_attr.set_str(
        tot_a + 3, 1,
        "1) YouTube Ads appears unprofitable under Last-Touch (0.49x ROAS) but delivers 2.63x ROAS (+440% credit shift) under Time-Decay because it initiates multi-touch enterprise journeys.",
        S_NOTE
    )
    sh_attr.merge(tot_a + 3, 1, tot_a + 3, 13)
    sh_attr.set_str(
        tot_a + 4, 1,
        "2) Meta Ads jumps from 1.37x (Last-Touch) to 3.28x (+139% credit shift). Cutting Meta/YouTube based on Last-Touch would starve Google Search branded demand.",
        S_NOTE
    )
    sh_attr.merge(tot_a + 4, 1, tot_a + 4, 13)

    # =========================================================================
    # SHEET 2: Budget_Optimizer_WhatIf (Interactive Simulator!)
    # =========================================================================
    sh_opt = Sheet(
        "Budget_Optimizer_WhatIf",
        col_widths={1: 30, 2: 16, 3: 16, 4: 14, 5: 16, 6: 16, 7: 16, 8: 16, 9: 15, 10: 15},
        freeze_row=0
    )
    sh_opt.banner(
        "INTERACTIVE WHAT-IF BUDGET REALLOCATION SIMULATOR",
        "Edit YELLOW input cells to test reallocation scenarios | Conservative diminishing-returns curve applied automatically",
        10
    )

    sh_opt.section(4, "1. SCENARIO ASSUMPTIONS (EDIT YELLOW INPUT CELLS)", 10)
    sh_opt.set_str(5, 1, "Wasted Campaign Budget Cut % (ROAS < 1.0x)", S_TEXT)
    sh_opt.set_num(5, 2, 0.70, S_INPUT_PCT)
    sh_opt.set_str(5, 3, "Reallocate 70% of sub-1.0x spend into proven Star campaigns (ROAS >= 3.5x)", S_NOTE)
    sh_opt.merge(5, 3, 5, 10)

    sh_opt.set_str(6, 1, "Diminishing Returns Efficiency Factor", S_TEXT_ALT)
    sh_opt.set_num(6, 2, 0.85, S_INPUT_DEC)
    sh_opt.set_str(6, 3, "0.85 = conservative 15% marginal efficiency hair-cut when scaling winning campaigns", S_NOTE)
    sh_opt.merge(6, 3, 6, 10)

    sh_opt.section(8, "2. CAMPAIGN-LEVEL WASTED SPEND REALLOCATION MODEL (DYNAMIC FORMULAS)", 10)
    opt_headers = [
        "Scenario Metric", "Current Baseline", "Projected Scenario", "Net Variance", "% Change"
    ]
    sh_opt.row_heights[9] = 26
    for idx, h in enumerate(opt_headers, start=1):
        sh_opt.set_str(9, idx, h, S_HEADER)

    # Row 10: Total Marketing Spend (Budget-Neutral)
    sh_opt.set_str(10, 1, "Total Annual Marketing Spend", S_TEXT)
    sh_opt.set_formula(10, 2, f"Campaign_Summary!G{tot_camp_row}", kpis["total_spend"], S_CURR)
    sh_opt.set_formula(10, 3, "B10", kpis["total_spend"], S_CURR)
    sh_opt.set_formula(10, 4, "C10-B10", 0.0, S_CURR)
    sh_opt.set_formula(10, 5, "IFERROR(D10/B10,0)", 0.0, S_PCT)

    # Row 11: Wasted Campaign Spend Pool (ROAS < 1.0x)
    sh_opt.set_str(11, 1, "Wasted Spend Pool (7 Campaigns < 1.0x ROAS)", S_TEXT_ALT)
    sh_opt.set_formula(11, 2, f'SUMIFS(Campaign_Summary!G{camp_start}:G{camp_end},Campaign_Summary!L{camp_start}:L{camp_end},"<1")', kpis["wasted_spend"], S_CURR_ALT)
    sh_opt.set_formula(11, 3, "B11*(1-B5)", round(kpis["wasted_spend"] * 0.30, 2), S_CURR_ALT)
    sh_opt.set_formula(11, 4, "C11-B11", round(-kpis["reallocated_budget_70pct"], 2), S_CURR_ALT)
    sh_opt.set_formula(11, 5, "IFERROR(D11/B11,0)", -0.70, S_PCT_ALT)

    # Row 12: Budget Freed & Reallocated to Star Campaigns
    sh_opt.set_str(12, 1, "Budget Reallocated to Star Campaigns (>= 3.5x)", S_TEXT)
    sh_opt.set_num(12, 2, 0.0, S_CURR)
    sh_opt.set_formula(12, 3, "B11*B5", kpis["reallocated_budget_70pct"], S_CURR)
    sh_opt.set_formula(12, 4, "C12-B12", kpis["reallocated_budget_70pct"], S_CURR)
    sh_opt.set_str(12, 5, "Budget-Neutral", S_GOOD)

    # Row 13: Star Campaigns Average ROAS (Helper/Display)
    sh_opt.set_str(13, 1, "Star Campaigns Blended ROAS (Marginal = x0.85)", S_TEXT_ALT)
    star_roas = kpis["star_avg_roas"]
    sh_opt.set_formula(
        13, 2,
        f'IFERROR(SUMIFS(Campaign_Summary!K{camp_start}:K{camp_end},Campaign_Summary!L{camp_start}:L{camp_end},">=3.5")/SUMIFS(Campaign_Summary!G{camp_start}:G{camp_end},Campaign_Summary!L{camp_start}:L{camp_end},">=3.5"),0)',
        star_roas, S_ROAS_ALT
    )
    sh_opt.set_formula(13, 3, "B13*B6", round(star_roas * 0.85, 2), S_ROAS_ALT)
    sh_opt.set_formula(13, 4, "C13-B13", round(star_roas * (0.85 - 1.0), 2), S_ROAS_ALT)
    sh_opt.set_formula(13, 5, "B6-1", -0.15, S_PCT_ALT)

    # Row 14: Revenue Foregone from Cut Wasted Spend
    wasted_rev = round(sum(c["rev_time_decay"] for c in campaigns if c["roas_time_decay"] < 1.0), 2)
    sh_opt.set_str(14, 1, "Revenue Foregone from Cut Wasted Spend", S_TEXT)
    sh_opt.set_formula(14, 2, f'SUMIFS(Campaign_Summary!K{camp_start}:K{camp_end},Campaign_Summary!L{camp_start}:L{camp_end},"<1")', wasted_rev, S_CURR)
    sh_opt.set_formula(14, 3, "B14*B5", round(wasted_rev * 0.70, 2), S_CURR)
    sh_opt.set_formula(14, 4, "-C14", round(-wasted_rev * 0.70, 2), S_CURR)
    sh_opt.set_str(14, 5, "Minimal Loss", S_TEXT)

    # Row 15: Total Annual Marketing Revenue
    sh_opt.set_str(15, 1, "TOTAL ANNUAL REVENUE (TIME-DECAY / CRM)", S_TEXT_BOLD)
    sh_opt.set_formula(15, 2, f"Campaign_Summary!K{tot_camp_row}", kpis["total_revenue"], S_CURR_BOLD)
    sh_opt.set_formula(15, 3, "B15+(C12*C13)-C14", kpis["projected_total_revenue"], S_CURR_BOLD)
    sh_opt.set_formula(15, 4, "C15-B15", kpis["projected_net_rev_lift"], S_CURR_BOLD)
    sh_opt.set_formula(15, 5, "IFERROR(D15/B15,0)", round(kpis["projected_roas_lift_pct"] / 100.0, 4), S_PCT_BOLD)

    # Row 16: Blended Marketing ROAS (MER)
    sh_opt.set_str(16, 1, "BLENDED MARKETING ROAS (MER)", S_TEXT_BOLD)
    sh_opt.set_formula(16, 2, "IFERROR(B15/B10,0)", kpis["blended_roas_mer"], S_ROAS_BOLD)
    sh_opt.set_formula(16, 3, "IFERROR(C15/C10,0)", kpis["projected_roas_mer"], S_ROAS_BOLD)
    sh_opt.set_formula(16, 4, "C16-B16", round(kpis["projected_roas_mer"] - kpis["blended_roas_mer"], 2), S_ROAS_BOLD)
    sh_opt.set_formula(16, 5, "IFERROR(D16/B16,0)", round(kpis["projected_roas_lift_pct"] / 100.0, 4), S_PCT_BOLD)

    # Section 3: Channel-Level Custom Budget Reallocation Simulator (Editable per-channel deltas!)
    sh_opt.section(19, "3. CHANNEL-LEVEL CUSTOM REALLOCATION SANDBOX (EDIT COLUMN D % SHIFTS)", 10)
    ch_opt_headers = [
        "Channel", "Current Spend", "Current TD ROAS", "Budget Shift % (Edit)",
        "Proposed Spend", "Current TD Rev", "Projected TD Rev", "Incremental Rev", "Projected ROAS", "Strategy"
    ]
    sh_opt.row_heights[20] = 28
    for idx, h in enumerate(ch_opt_headers, start=1):
        sh_opt.set_str(20, idx, h, S_HEADER)

    recommended_shifts = {
        "Google Search": 0.05,
        "Meta Ads": -0.05,
        "LinkedIn Ads": 0.08,
        "YouTube Ads": -0.18,
        "Email Marketing": 0.20,
    }
    strategies = {
        "Google Search": "Cut broad generic, scale exact/RLSA",
        "Meta Ads": "Pause cold broad, rotate creatives <45d",
        "LinkedIn Ads": "Cut broad titles, scale Enterprise ABM",
        "YouTube Ads": "Cut unskippable blast, keep assist video",
        "Email Marketing": "Scale lifecycle & trial nurture (19.6x)",
    }

    ch_opt_start = 21
    ch_opt_end = ch_opt_start + n_ch - 1
    tot_ch_opt = ch_opt_end + 1
    tot_proj_spend = 0.0
    tot_proj_rev = 0.0

    for i, ch in enumerate(channels):
        r = ch_opt_start + i
        alt = (i % 2 == 1)
        st_txt = S_TEXT_ALT if alt else S_TEXT
        st_cur = S_CURR_ALT if alt else S_CURR
        st_roas = S_ROAS_ALT if alt else S_ROAS

        cname = ch["channel_name"]
        shift = recommended_shifts.get(cname, 0.0)
        cur_spend = ch["total_spend"]
        cur_rev = ch["rev_time_decay"]
        cur_roas = round(cur_rev / cur_spend, 4)
        prop_spend = round(cur_spend * (1.0 + shift), 2)
        delta_s = prop_spend - cur_spend
        # If scaling up, apply diminishing returns factor ($B$6); if cutting wasted spend, only lose 0.45x of avg channel ROAS
        proj_rev = round(cur_rev + (delta_s * cur_roas * 0.85 if delta_s > 0 else delta_s * cur_roas * 0.45), 2)
        inc_rev = round(proj_rev - cur_rev, 2)
        proj_roas = round(proj_rev / prop_spend, 4) if prop_spend else 0.0

        tot_proj_spend += prop_spend
        tot_proj_rev += proj_rev

        sh_opt.set_str(r, 1, cname, st_txt)
        sh_opt.set_formula(r, 2, f"Attribution_Comparison!B{5+i}", cur_spend, st_cur)
        sh_opt.set_formula(r, 3, f"Attribution_Comparison!J{5+i}", cur_roas, st_roas)
        sh_opt.set_num(r, 4, shift, S_INPUT_PCT)
        sh_opt.set_formula(r, 5, f"B{r}*(1+D{r})", prop_spend, st_cur)
        sh_opt.set_formula(r, 6, f"Attribution_Comparison!I{5+i}", cur_rev, st_cur)
        sh_opt.set_formula(r, 7, f"F{r}+IF(E{r}>B{r},(E{r}-B{r})*C{r}*$B$6,(E{r}-B{r})*C{r}*0.45)", proj_rev, st_cur)
        sh_opt.set_formula(r, 8, f"G{r}-F{r}", inc_rev, st_cur)
        sh_opt.set_formula(r, 9, f"IFERROR(G{r}/E{r},0)", proj_roas, st_roas)
        sh_opt.set_str(r, 10, strategies.get(cname, ""), st_txt)

    sh_opt.set_str(tot_ch_opt, 1, "TOTAL PORTFOLIO", S_TEXT_BOLD)
    sh_opt.set_formula(tot_ch_opt, 2, f"SUM(B{ch_opt_start}:B{ch_opt_end})", kpis["total_spend"], S_CURR_BOLD)
    sh_opt.set_formula(tot_ch_opt, 3, f"IFERROR(F{tot_ch_opt}/B{tot_ch_opt},0)", kpis["blended_roas_mer"], S_ROAS_BOLD)
    sh_opt.set_formula(tot_ch_opt, 4, f"IFERROR((E{tot_ch_opt}-B{tot_ch_opt})/B{tot_ch_opt},0)", round((tot_proj_spend - kpis["total_spend"]) / kpis["total_spend"], 4), S_PCT_BOLD)
    sh_opt.set_formula(tot_ch_opt, 5, f"SUM(E{ch_opt_start}:E{ch_opt_end})", round(tot_proj_spend, 2), S_CURR_BOLD)
    sh_opt.set_formula(tot_ch_opt, 6, f"SUM(F{ch_opt_start}:F{ch_opt_end})", kpis["total_revenue"], S_CURR_BOLD)
    sh_opt.set_formula(tot_ch_opt, 7, f"SUM(G{ch_opt_start}:G{ch_opt_end})", round(tot_proj_rev, 2), S_CURR_BOLD)
    sh_opt.set_formula(tot_ch_opt, 8, f"G{tot_ch_opt}-F{tot_ch_opt}", round(tot_proj_rev - kpis["total_revenue"], 2), S_CURR_BOLD)
    sh_opt.set_formula(tot_ch_opt, 9, f"IFERROR(G{tot_ch_opt}/E{tot_ch_opt},0)", round(tot_proj_rev / tot_proj_spend, 4), S_ROAS_BOLD)
    sh_opt.set_str(tot_ch_opt, 10, "Net Budget Delta Check", S_TEXT_BOLD)

    # =========================================================================
    # SHEET 4: Data_Quality_Audit
    # =========================================================================
    sh_dq = Sheet(
        "Data_Quality_Audit",
        col_widths={1: 22, 2: 14, 3: 14, 4: 18, 5: 14, 6: 82},
        freeze_row=4
    )
    sh_dq.banner(
        "DATA CLEANING & QUALITY ASSURANCE RECONCILIATION REPORT",
        "Automated ELT Audit: 37,314 Raw Rows Ingested across 4 Platforms -> 36,178 Verified Star Schema Rows",
        6
    )
    dq_headers = [
        "Target Clean Table", "Raw Rows", "Clean Rows", "Removed / Quarantined", "Retention %", "Key Data Quality Issues Resolved (SQL + Python)"
    ]
    sh_dq.row_heights[4] = 28
    for idx, h in enumerate(dq_headers, start=1):
        sh_dq.set_str(4, idx, h, S_HEADER)

    for i, item in enumerate(dq_audit):
        r = 5 + i
        alt = (i % 2 == 1)
        st_txt = S_TEXT_ALT if alt else S_TEXT
        st_int = S_INT_ALT if alt else S_INT
        st_pct = S_PCT_ALT if alt else S_PCT
        ret = round(item["clean_rows"] / item["raw_rows"], 4)
        sh_dq.row_heights[r] = 30
        sh_dq.set_str(r, 1, item["table"], st_txt)
        sh_dq.set_num(r, 2, item["raw_rows"], st_int)
        sh_dq.set_num(r, 3, item["clean_rows"], st_int)
        sh_dq.set_formula(r, 4, f"B{r}-C{r}", item["removed_rows"], st_int)
        sh_dq.set_formula(r, 5, f"IFERROR(C{r}/B{r},0)", ret, st_pct)
        sh_dq.set_str(r, 6, item["issues_fixed"], st_txt)

    tot_dq = 5 + len(dq_audit)
    tot_raw = sum(x["raw_rows"] for x in dq_audit)
    tot_cln = sum(x["clean_rows"] for x in dq_audit)
    sh_dq.set_str(tot_dq, 1, "TOTAL PIPELINE", S_TEXT_BOLD)
    sh_dq.set_formula(tot_dq, 2, f"SUM(B5:B{tot_dq-1})", tot_raw, S_INT_BOLD)
    sh_dq.set_formula(tot_dq, 3, f"SUM(C5:C{tot_dq-1})", tot_cln, S_INT_BOLD)
    sh_dq.set_formula(tot_dq, 4, f"B{tot_dq}-C{tot_dq}", tot_raw - tot_cln, S_INT_BOLD)
    sh_dq.set_formula(tot_dq, 5, f"IFERROR(C{tot_dq}/B{tot_dq},0)", round(tot_cln / tot_raw, 4), S_PCT_BOLD)
    sh_dq.set_str(tot_dq, 6, "100% Referential Integrity Verified Across All Fact & Dimension Tables", S_GOOD)

    # =========================================================================
    # SHEET 5: Monthly_Trend_Pacing
    # =========================================================================
    sh_mo = Sheet(
        "Monthly_Trend_Pacing",
        col_widths={1: 12, 2: 10, 3: 14, 4: 13, 5: 10, 6: 10, 7: 10, 8: 11, 9: 15, 10: 12, 11: 13, 12: 14, 13: 14},
        freeze_row=4
    )
    sh_mo.banner(
        "MONTHLY MARKETING PACING, FUNNEL & ROLLING ROAS TREND (FY 2025)",
        "Seasonality, MoM Revenue Growth %, Blended CAC & 3-Month Rolling MER",
        13
    )
    mo_headers = [
        "Year-Month", "Month", "Ad Spend", "Clicks", "Leads", "MQLs", "SQLs",
        "Won Deals", "Revenue", "MER / ROAS", "Blended CAC", "MoM Rev %", "3M Roll ROAS"
    ]
    sh_mo.row_heights[4] = 28
    for idx, h in enumerate(mo_headers, start=1):
        sh_mo.set_str(4, idx, h, S_HEADER)

    prev_rev = None
    roas_hist = []
    for i, m in enumerate(monthly):
        r = 5 + i
        alt = (i % 2 == 1)
        st_txt = S_TEXT_ALT if alt else S_TEXT
        st_int = S_INT_ALT if alt else S_INT
        st_cur = S_CURR_ALT if alt else S_CURR
        st_roas = S_ROAS_ALT if alt else S_ROAS
        st_pct = S_PCT_ALT if alt else S_PCT

        mer = round(m["revenue"] / m["spend"], 4)
        cac = round(m["spend"] / m["won_deals"], 2)
        roas_hist.append(mer)
        roll3 = round(sum(roas_hist[max(0, i - 2): i + 1]) / len(roas_hist[max(0, i - 2): i + 1]), 4)

        sh_mo.set_str(r, 1, m["year_month"], st_txt)
        sh_mo.set_str(r, 2, m["month_name"], st_txt)
        sh_mo.set_num(r, 3, m["spend"], st_cur)
        sh_mo.set_num(r, 4, m["clicks"], st_int)
        sh_mo.set_num(r, 5, m["leads"], st_int)
        sh_mo.set_num(r, 6, m["mqls"], st_int)
        sh_mo.set_num(r, 7, m["sqls"], st_int)
        sh_mo.set_num(r, 8, m["won_deals"], st_int)
        sh_mo.set_num(r, 9, m["revenue"], st_cur)
        sh_mo.set_formula(r, 10, f"IFERROR(I{r}/C{r},0)", mer, st_roas)
        sh_mo.set_formula(r, 11, f"IFERROR(C{r}/H{r},0)", cac, st_cur)
        if i == 0:
            sh_mo.set_str(r, 12, "-", st_txt)
        else:
            mom = round((m["revenue"] - prev_rev) / prev_rev, 4)
            sh_mo.set_formula(r, 12, f"IFERROR((I{r}-I{r-1})/I{r-1},0)", mom, st_pct)
        start_roll = max(5, r - 2)
        sh_mo.set_formula(r, 13, f"AVERAGE(J{start_roll}:J{r})", roll3, st_roas)
        prev_rev = m["revenue"]

    tot_mo = 5 + len(monthly)
    sh_mo.set_str(tot_mo, 1, "FY 2025", S_TEXT_BOLD)
    sh_mo.set_str(tot_mo, 2, "TOTAL", S_TEXT_BOLD)
    sh_mo.set_formula(tot_mo, 3, f"SUM(C5:C{tot_mo-1})", kpis["total_spend"], S_CURR_BOLD)
    sh_mo.set_formula(tot_mo, 4, f"SUM(D5:D{tot_mo-1})", sum(x["clicks"] for x in monthly), S_INT_BOLD)
    sh_mo.set_formula(tot_mo, 5, f"SUM(E5:E{tot_mo-1})", kpis["total_leads"], S_INT_BOLD)
    sh_mo.set_formula(tot_mo, 6, f"SUM(F5:F{tot_mo-1})", kpis["total_mqls"], S_INT_BOLD)
    sh_mo.set_formula(tot_mo, 7, f"SUM(G5:G{tot_mo-1})", kpis["total_sqls"], S_INT_BOLD)
    sh_mo.set_formula(tot_mo, 8, f"SUM(H5:H{tot_mo-1})", kpis["total_won"], S_INT_BOLD)
    sh_mo.set_formula(tot_mo, 9, f"SUM(I5:I{tot_mo-1})", kpis["total_revenue"], S_CURR_BOLD)
    sh_mo.set_formula(tot_mo, 10, f"IFERROR(I{tot_mo}/C{tot_mo},0)", kpis["blended_roas_mer"], S_ROAS_BOLD)
    sh_mo.set_formula(tot_mo, 11, f"IFERROR(C{tot_mo}/H{tot_mo},0)", kpis["blended_cac"], S_CURR_BOLD)
    sh_mo.set_str(tot_mo, 12, "-", S_TEXT_BOLD)
    sh_mo.set_formula(tot_mo, 13, f"AVERAGE(J5:J{tot_mo-1})", round(sum(roas_hist) / len(roas_hist), 4), S_ROAS_BOLD)

    # =========================================================================
    # SHEET 6: Creative_Fatigue
    # =========================================================================
    sh_fat = Sheet(
        "Creative_Fatigue",
        col_widths={1: 18, 2: 24, 3: 16, 4: 15, 5: 12, 6: 12, 7: 20},
        freeze_row=4
    )
    sh_fat.banner(
        "AD CREATIVE FATIGUE ANALYSIS (CTR DECAY & CPC INFLATION)",
        "Performance degradation after 45 days without creative refresh across Paid Social & Video",
        7
    )
    fat_headers = [
        "Channel", "Creative Age Band", "Active Creatives", "Total Spend", "Avg CTR %", "Avg CPC", "Fatigue Status"
    ]
    sh_fat.row_heights[4] = 28
    for idx, h in enumerate(fat_headers, start=1):
        sh_fat.set_str(4, idx, h, S_HEADER)

    for i, f_row in enumerate(fatigue):
        r = 5 + i
        alt = (i % 2 == 1)
        st_txt = S_TEXT_ALT if alt else S_TEXT
        st_int = S_INT_ALT if alt else S_INT
        st_cur = S_CURR_ALT if alt else S_CURR
        st_cur2 = S_CURR2_ALT if alt else S_CURR2
        st_pct = S_PCT_ALT if alt else S_PCT
        band = f_row["creative_age_band"]
        status = "REFRESH URGENT" if "61+" in band else ("WATCH (FATIGUING)" if "46-60" in band else "HEALTHY")
        st_stat = S_BAD if "URGENT" in status else (S_WARN if "WATCH" in status else S_GOOD)

        sh_fat.set_str(r, 1, f_row["channel_name"], st_txt)
        sh_fat.set_str(r, 2, band, st_txt)
        sh_fat.set_num(r, 3, f_row["creatives"], st_int)
        sh_fat.set_num(r, 4, f_row["spend"], st_cur)
        sh_fat.set_num(r, 5, round(f_row["ctr_pct"] / 100.0, 5), st_pct)
        sh_fat.set_num(r, 6, f_row["cpc"], st_cur2)
        sh_fat.set_str(r, 7, status, st_stat)

    # =========================================================================
    # SHEET 1: Executive_Summary (First tab the hiring manager opens!)
    # =========================================================================
    sh_exec = Sheet(
        "Executive_Summary",
        col_widths={1: 20, 2: 14, 3: 13, 4: 11, 5: 11, 6: 12, 7: 13, 8: 13, 9: 13, 10: 14, 11: 13},
        freeze_row=0
    )
    sh_exec.banner(
        "NOVAPULSE DIGITAL — MULTI-CHANNEL MARKETING ATTRIBUTION & BUDGET OPTIMIZER",
        "FY 2025 Executive Summary | SQL (MySQL 8.0) + Excel Dynamic Model + Power BI Star Schema",
        11
    )

    sh_exec.section(4, "1. EXECUTIVE HEADLINE KPIs (DYNAMICALLY LINKED)", 11)
    sh_exec.row_heights[5] = 22
    sh_exec.row_heights[6] = 28

    cards = [
        (1, 2, "Total Ad Spend", f"Monthly_Trend_Pacing!C{tot_mo}", kpis["total_spend"], S_KPI_VAL_CURR),
        (3, 4, "Total Revenue", f"Monthly_Trend_Pacing!I{tot_mo}", kpis["total_revenue"], S_KPI_VAL_CURR),
        (5, 6, "Blended ROAS (MER)", f"Monthly_Trend_Pacing!J{tot_mo}", kpis["blended_roas_mer"], S_KPI_VAL_ROAS),
        (7, 8, "Wasted Spend (<1x)", "Budget_Optimizer_WhatIf!B11", kpis["wasted_spend"], S_KPI_VAL_CURR),
        (9, 11, "Projected Rev Lift (70% Shift)", "Budget_Optimizer_WhatIf!D15", kpis["projected_net_rev_lift"], S_KPI_VAL_CURR),
    ]
    for c1, c2, lbl, fml, val, st_v in cards:
        for c in range(c1, c2 + 1):
            sh_exec.set_str(5, c, lbl if c == c1 else "", S_KPI_LBL)
            if c == c1:
                sh_exec.set_formula(6, c, fml, val, st_v)
            else:
                sh_exec.set_str(6, c, "", st_v)
        sh_exec.merge(5, c1, 5, c2)
        sh_exec.merge(6, c1, 6, c2)

    sh_exec.section(8, "2. CHANNEL PERFORMANCE & UNIT ECONOMICS (TIME-DECAY ATTRIBUTION)", 11)
    ex_headers = [
        "Channel", "Total Spend", "Clicks", "CTR %", "CPC", "Attr. Wins",
        "CAC", "Last-Touch ROAS", "Time-Decay ROAS", "TD vs LT Shift", "12m LTV:CAC"
    ]
    sh_exec.row_heights[9] = 28
    for idx, h in enumerate(ex_headers, start=1):
        sh_exec.set_str(9, idx, h, S_HEADER)

    for i, ch in enumerate(channels):
        r = 10 + i
        alt = (i % 2 == 1)
        st_txt = S_TEXT_ALT if alt else S_TEXT
        st_int = S_INT_ALT if alt else S_INT
        st_cur = S_CURR_ALT if alt else S_CURR
        st_cur2 = S_CURR2_ALT if alt else S_CURR2
        st_pct = S_PCT_ALT if alt else S_PCT
        st_roas = S_ROAS_ALT if alt else S_ROAS

        sh_exec.set_str(r, 1, ch["channel_name"], st_txt)
        sh_exec.set_formula(r, 2, f"Attribution_Comparison!B{5+i}", ch["total_spend"], st_cur)
        sh_exec.set_num(r, 3, ch["clicks"], st_int)
        sh_exec.set_num(r, 4, round(ch["ctr_pct"] / 100.0, 5), st_pct)
        sh_exec.set_formula(r, 5, f"IFERROR(B{r}/C{r},0)", ch["cpc"], st_cur2)
        sh_exec.set_num(r, 6, ch["attr_wins"], st_int)
        sh_exec.set_formula(r, 7, f"IFERROR(B{r}/F{r},0)", ch["cac"], st_cur)
        sh_exec.set_formula(r, 8, f"Attribution_Comparison!D{5+i}", ch["roas_last_touch"], st_roas)
        sh_exec.set_formula(r, 9, f"Attribution_Comparison!J{5+i}", ch["roas_time_decay"], st_roas)
        sh_exec.set_formula(r, 10, f"Attribution_Comparison!K{5+i}", round(ch["credit_shift_pct"] / 100.0, 4), st_pct)
        sh_exec.set_num(r, 11, ch["ltv_cac_ratio"], st_roas)

    tot_ex = 10 + n_ch
    sh_exec.set_str(tot_ex, 1, "TOTAL / BLENDED", S_TEXT_BOLD)
    sh_exec.set_formula(tot_ex, 2, f"SUM(B10:B{tot_ex-1})", kpis["total_spend"], S_CURR_BOLD)
    sh_exec.set_formula(tot_ex, 3, f"SUM(C10:C{tot_ex-1})", sum(x["clicks"] for x in channels), S_INT_BOLD)
    sh_exec.set_num(tot_ex, 4, round(sum(x["clicks"] for x in channels) / sum(x["impressions"] for x in channels), 5), S_PCT_BOLD)
    sh_exec.set_formula(tot_ex, 5, f"IFERROR(B{tot_ex}/C{tot_ex},0)", round(kpis["total_spend"] / sum(x["clicks"] for x in channels), 2), S_CURR_BOLD)
    sh_exec.set_formula(tot_ex, 6, f"SUM(F10:F{tot_ex-1})", kpis["total_won"], S_INT_BOLD)
    sh_exec.set_formula(tot_ex, 7, f"IFERROR(B{tot_ex}/F{tot_ex},0)", kpis["blended_cac"], S_CURR_BOLD)
    sh_exec.set_formula(tot_ex, 8, f"Attribution_Comparison!D{tot_a}", kpis["blended_roas_mer"], S_ROAS_BOLD)
    sh_exec.set_formula(tot_ex, 9, f"Attribution_Comparison!J{tot_a}", kpis["blended_roas_mer"], S_ROAS_BOLD)
    sh_exec.set_num(tot_ex, 10, 0.0, S_PCT_BOLD)
    sh_exec.set_num(tot_ex, 11, kpis["blended_ltv_cac"], S_ROAS_BOLD)

    sh_exec.section(tot_ex + 2, "3. TOP 4 EXECUTIVE RECOMMENDATIONS", 11)
    recs = [
        f"1. Reallocate 70% of Wasted Spend ($220.2K across 7 sub-1.0x campaigns) into proven Star campaigns -> Projected +$1.24M revenue (+23.7% ROAS lift to 5.41x) with $0 extra budget.",
        "2. Retire Last-Touch Reporting Immediately: Adopt Time-Decay Multi-Touch Attribution. Last-Touch undervalues YouTube Ads by 440% (0.49x vs 2.63x) and Meta Ads by 139% (1.37x vs 3.28x).",
        "3. Enforce a 45-Day Creative Refresh SLA on Meta & YouTube: Creatives aged 61+ days suffer severe CTR erosion and CPC inflation (see Creative_Fatigue tab).",
        "4. Fix UTM Governance & CRM Deduplication Upstream: Data cleaning caught 1,136 invalid/duplicate rows, 300 duplicate CRM leads, and 314 '(not set)' UTMs inflating historical CPL."
    ]
    for idx, rec in enumerate(recs):
        rr = tot_ex + 3 + idx
        sh_exec.row_heights[rr] = 22
        sh_exec.set_str(rr, 1, rec, S_NOTE)
        sh_exec.merge(rr, 1, rr, 11)

    sheets = [sh_exec, sh_opt, sh_attr, sh_dq, sh_mo, sh_fat, sh_camp]
    out_file = EXCEL_DIR / "Marketing_Analytics_Budget_Optimizer.xlsx"
    write_xlsx(sheets, out_file)
    print(f"Created Excel workbook: {out_file} ({out_file.stat().st_size:,} bytes, {len(sheets)} sheets)")


if __name__ == "__main__":
    build_workbook()
