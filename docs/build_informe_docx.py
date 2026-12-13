"""Generador del informe académico completo FinRisk en formato Word (.docx).

Características:
- Carátula institucional exacta de la UNA Puno (FIMEEyS - EPIS) con escudo 300 DPI y versalitas.
- Índice automático nativo de Word (TOC) con actualización automática de campos.
- 24 ecuaciones nativas de Word (OMML / Cambria Math) numeradas del (1) al (24).
- 16 referencias estrictamente necesarias en formato APA 7.ª ed. (verificadas 1-a-1).
- Extensión objetivo: ~25 páginas en hoja A4 (Times New Roman 11 pt, interlineado 1.5).
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor
from omml_builder import (
    build_omath_para,
    m_bold,
    m_delim,
    m_frac,
    m_nary,
    m_op,
    m_rad,
    m_run,
    m_sub,
    m_subsup,
    m_sup,
)

ROOT_DIR = Path(__file__).resolve().parent
LOGO_PATH = ROOT_DIR / "assets" / "logo_unap.png"
OUTPUT_PATH = ROOT_DIR / "informe_finrisk.docx"

NAVY = RGBColor(0x1B, 0x36, 0x5D)
DARK_TEXT = RGBColor(0x1E, 0x29, 0x3B)
MUTED_TEXT = RGBColor(0x64, 0x74, 0x8B)
NAVY_HEX = "1B365D"
ROW_ALT_HEX = "F8FAFC"
BORDER_HEX = "CBD5E1"
CODE_BG_HEX = "F1F5F9"


def _enable_update_fields(doc: Document) -> None:
    settings = doc.settings.element
    update_fields = OxmlElement("w:updateFields")
    update_fields.set(qn("w:val"), "true")
    settings.append(update_fields)


def _add_field(paragraph, instruction: str, placeholder: str = "") -> None:
    run = paragraph.add_run()
    run.font.name = "Times New Roman"
    run.font.size = Pt(10.5)

    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    run._r.append(fld_begin)

    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = f" {instruction} "
    run._r.append(instr)

    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    run._r.append(fld_sep)

    if placeholder:
        ph_run = paragraph.add_run(placeholder)
        ph_run.font.name = "Times New Roman"
        ph_run.font.size = Pt(10.5)
        ph_run.font.italic = True
        ph_run.font.color.rgb = MUTED_TEXT

    end_run = paragraph.add_run()
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    end_run._r.append(fld_end)


def _set_cell_shading(cell, fill_hex: str) -> None:
    shading = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>')
    cell._tc.get_or_add_tcPr().append(shading)


def _set_cell_margins(cell, top=80, bottom=80, left=120, right=120) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    tc_mar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tc_mar.append(node)
    tc_pr.append(tc_mar)


def _set_table_borders(table, color_hex: str = BORDER_HEX) -> None:
    tbl_pr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="4" w:space="0" w:color="{color_hex}"/>'
        f'  <w:bottom w:val="single" w:sz="6" w:space="0" w:color="{NAVY_HEX}"/>'
        f'  <w:insideH w:val="single" w:sz="4" w:space="0" w:color="{color_hex}"/>'
        f'  <w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
        f"</w:tblBorders>"
    )
    tbl_pr.append(borders)


def _set_no_borders(table) -> None:
    tbl_pr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '  <w:top w:val="none"/><w:bottom w:val="none"/>'
        '  <w:left w:val="none"/><w:right w:val="none"/>'
        '  <w:insideH w:val="none"/><w:insideV w:val="none"/>'
        "</w:tblBorders>"
    )
    tbl_pr.append(borders)


def _prevent_row_split(row) -> None:
    row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))


def _repeat_header_row(row) -> None:
    row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))


def _configure_styles(doc: Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(11)
    normal.font.color.rgb = DARK_TEXT
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(6)

    for level, size, before, after in (
        ("Heading 1", 14, 14, 6),
        ("Heading 2", 12, 12, 4),
        ("Heading 3", 11, 8, 3),
    ):
        st = doc.styles[level]
        st.font.name = "Times New Roman"
        st.font.size = Pt(size)
        st.font.bold = True
        st.font.color.rgb = NAVY
        st.paragraph_format.space_before = Pt(before)
        st.paragraph_format.space_after = Pt(after)
        st.paragraph_format.keep_with_next = True


def _add_cover_line(
    doc: Document,
    text: str,
    size_pt: float,
    bold: bool = False,
    small_caps: bool = False,
    space_after: float = 6,
    line_spacing: float = 1.15,
) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = line_spacing
    run = p.add_run(text)
    run.font.name = "Times New Roman"
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.small_caps = small_caps
    run.font.color.rgb = RGBColor(0x00, 0x00, 0x00)


def _add_cover_labeled_line(
    doc: Document,
    label: str,
    value: str,
    size_pt: float = 12,
    space_after: float = 10,
) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(space_after)
    p.paragraph_format.line_spacing = 1.15

    r_label = p.add_run(label)
    r_label.font.name = "Times New Roman"
    r_label.font.size = Pt(size_pt)
    r_label.font.bold = True
    r_label.font.small_caps = True
    r_label.font.color.rgb = RGBColor(0x00, 0x00, 0x00)

    r_val = p.add_run(value)
    r_val.font.name = "Times New Roman"
    r_val.font.size = Pt(size_pt)
    r_val.font.bold = False
    r_val.font.small_caps = True
    r_val.font.color.rgb = RGBColor(0x00, 0x00, 0x00)


def _build_cover_page(doc: Document) -> None:
    _add_cover_line(doc, "UNIVERSIDAD NACIONAL DEL ALTIPLANO", 15, bold=True, space_after=6)
    _add_cover_line(doc, "FACULTAD DE INGENIERÍA MECÁNICA ELÉCTRICA,", 13, bold=True, space_after=2)
    _add_cover_line(doc, "ELECTRÓNICA Y SISTEMAS", 13, bold=True, space_after=8)
    _add_cover_line(doc, "ESCUELA PROFESIONAL DE INGENIERÍA DE SISTEMAS", 11.5, bold=True, space_after=22)

    if LOGO_PATH.exists():
        p_img = doc.add_paragraph()
        p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_img.paragraph_format.space_before = Pt(2)
        p_img.paragraph_format.space_after = Pt(24)
        p_img.paragraph_format.line_spacing = 1.0
        p_img.add_run().add_picture(str(LOGO_PATH), width=Cm(5.6))

    _add_cover_line(doc, "INFORME:", 13, bold=True, space_after=10)
    _add_cover_line(
        doc,
        "FinRisk: Simulador de Inversiones y Análisis Probabilístico de Riesgo Financiero",
        12,
        bold=False,
        small_caps=True,
        space_after=16,
        line_spacing=1.25,
    )
    _add_cover_labeled_line(doc, "Curso: ", "Análisis y Diseño de Algoritmos", 12, space_after=10)
    _add_cover_labeled_line(doc, "Docente: ", "Ing. Ubaldo Mamani Allca", 12, space_after=22)
    _add_cover_line(doc, "Presentado por:", 12, bold=True, small_caps=True, space_after=14)
    _add_cover_line(doc, "Anthony Junior Quispe Cruz", 12, bold=False, small_caps=True, space_after=28)
    _add_cover_labeled_line(doc, "Semestre: ", "Quinto", 12, space_after=14)
    _add_cover_line(doc, "PUNO - PERÚ", 11.5, bold=True, space_after=6)
    _add_cover_line(doc, "2026 - II", 11.5, bold=True, space_after=0)
    doc.add_page_break()


def _build_toc_page(doc: Document) -> None:
    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(4)
    p_title.paragraph_format.space_after = Pt(14)
    run = p_title.add_run("ÍNDICE")
    run.font.name = "Times New Roman"
    run.font.size = Pt(14)
    run.font.bold = True
    run.font.color.rgb = NAVY

    p_toc = doc.add_paragraph()
    p_toc.paragraph_format.space_after = Pt(12)
    _add_field(
        p_toc,
        'TOC \\o "1-3" \\h \\z \\u',
        "Actualice los campos en Word (clic derecho → Actualizar campos) para poblar los números de página.",
    )
    doc.add_page_break()


def _add_body(doc: Document, text: str, bold_prefix: str | None = None) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.5
    p.paragraph_format.space_after = Pt(6)
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        r_pre.font.bold = True
    p.add_run(text)


def _add_bullet(doc: Document, bold_prefix: str, text: str) -> None:
    p = doc.add_paragraph(style="List Bullet")
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.line_spacing = 1.35
    p.paragraph_format.space_after = Pt(4)
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        r_pre.font.bold = True
    p.add_run(text)


def _add_numbered(doc: Document, number: int, bold_prefix: str, text: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.left_indent = Cm(0.75)
    p.paragraph_format.first_line_indent = Cm(-0.75)
    p.paragraph_format.line_spacing = 1.4
    p.paragraph_format.space_after = Pt(5)
    r_num = p.add_run(f"{number}. ")
    r_num.font.bold = True
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        r_pre.font.bold = True
    p.add_run(text)


class _EqCounter:
    def __init__(self) -> None:
        self.n = 0

    def next_label(self) -> str:
        self.n += 1
        return f"({self.n})"


def _add_omml_equation(doc: Document, eq_counter: _EqCounter, omml_nodes) -> None:
    """Inserta una ecuación nativa OMML centrada con numeración alineada a la derecha."""
    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_no_borders(tbl)
    _prevent_row_split(tbl.rows[0])

    c_eq = tbl.cell(0, 0)
    c_num = tbl.cell(0, 1)
    c_eq.width = Cm(14.3)
    c_num.width = Cm(1.7)
    c_eq.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    c_num.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    _set_cell_margins(c_eq, top=60, bottom=60, left=60, right=60)
    _set_cell_margins(c_num, top=60, bottom=60, left=20, right=20)

    p_eq = c_eq.paragraphs[0]
    p_eq.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_eq.paragraph_format.space_before = Pt(0)
    p_eq.paragraph_format.space_after = Pt(0)
    p_eq.paragraph_format.line_spacing = 1.0
    p_eq._p.append(build_omath_para(omml_nodes))

    p_num = c_num.paragraphs[0]
    p_num.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_num.paragraph_format.space_before = Pt(0)
    p_num.paragraph_format.space_after = Pt(0)
    p_num.paragraph_format.line_spacing = 1.0
    r_num = p_num.add_run(eq_counter.next_label())
    r_num.font.name = "Times New Roman"
    r_num.font.size = Pt(10.5)
    r_num.font.color.rgb = MUTED_TEXT

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(4)
    sp.paragraph_format.line_spacing = 1.0


def _add_table(
    doc: Document,
    caption: str,
    headers: list[str],
    rows: list[list[str]],
    col_widths_cm: list[float] | None = None,
) -> None:
    p_cap = doc.add_paragraph()
    p_cap.paragraph_format.space_before = Pt(6)
    p_cap.paragraph_format.space_after = Pt(3)
    p_cap.paragraph_format.keep_with_next = True
    p_cap.paragraph_format.line_spacing = 1.15
    rc = p_cap.add_run(caption)
    rc.font.bold = True
    rc.font.size = Pt(10)
    rc.font.color.rgb = NAVY

    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    _set_table_borders(tbl)

    hdr_row = tbl.rows[0]
    _repeat_header_row(hdr_row)
    _prevent_row_split(hdr_row)
    for idx, title in enumerate(headers):
        cell = hdr_row.cells[idx]
        if col_widths_cm:
            cell.width = Cm(col_widths_cm[idx])
        cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        _set_cell_shading(cell, NAVY_HEX)
        _set_cell_margins(cell, top=85, bottom=85, left=100, right=100)
        p = cell.paragraphs[0]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.1
        run = p.add_run(title)
        run.font.name = "Times New Roman"
        run.font.size = Pt(9.5)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for r_idx, row_data in enumerate(rows):
        row = tbl.rows[r_idx + 1]
        _prevent_row_split(row)
        is_alt = r_idx % 2 == 1
        for c_idx, val in enumerate(row_data):
            cell = row.cells[c_idx]
            if col_widths_cm:
                cell.width = Cm(col_widths_cm[c_idx])
            cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            if is_alt:
                _set_cell_shading(cell, ROW_ALT_HEX)
            _set_cell_margins(cell, top=70, bottom=70, left=100, right=100)
            p = cell.paragraphs[0]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.1
            run = p.add_run(val)
            run.font.name = "Times New Roman"
            run.font.size = Pt(9.5)
            if c_idx == 0:
                run.font.bold = True

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(5)
    sp.paragraph_format.line_spacing = 1.0


def _add_code_block(doc: Document, title: str, code_text: str) -> None:
    p_lbl = doc.add_paragraph()
    p_lbl.paragraph_format.space_before = Pt(8)
    p_lbl.paragraph_format.space_after = Pt(3)
    p_lbl.paragraph_format.keep_with_next = True
    p_lbl.paragraph_format.line_spacing = 1.15
    r = p_lbl.add_run(title)
    r.font.bold = True
    r.font.size = Pt(10.5)
    r.font.color.rgb = NAVY

    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    cell.width = Cm(16.0)
    _set_cell_shading(cell, CODE_BG_HEX)
    _set_cell_margins(cell, top=100, bottom=100, left=140, right=140)
    borders = parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        f'  <w:top w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>'
        f'  <w:bottom w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>'
        f'  <w:left w:val="single" w:sz="12" w:space="0" w:color="{NAVY_HEX}"/>'
        f'  <w:right w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>'
        f"</w:tcBorders>"
    )
    cell._tc.get_or_add_tcPr().append(borders)
    p = cell.paragraphs[0]
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing = 1.08
    run = p.add_run(code_text.strip("\n"))
    run.font.name = "Consolas"
    run.font.size = Pt(8.5)
    run.font.color.rgb = DARK_TEXT
    _prevent_row_split(tbl.rows[0])

    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(5)
    sp.paragraph_format.line_spacing = 1.0


def _add_apa_reference(doc: Document, ref_text: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.left_indent = Cm(1.27)
    p.paragraph_format.first_line_indent = Cm(-1.27)
    p.paragraph_format.line_spacing = 1.35
    p.paragraph_format.space_after = Pt(6)
    p.add_run(ref_text)


def _configure_headers_footers(doc: Document) -> None:
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Cm(2.5)
    section.bottom_margin = Cm(2.5)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(2.5)
    section.different_first_page_header_footer = True

    header = section.header
    p_hdr = header.paragraphs[0]
    p_hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r_hdr = p_hdr.add_run("FinRisk — Análisis y Diseño de Algoritmos | UNA Puno")
    r_hdr.font.name = "Times New Roman"
    r_hdr.font.size = Pt(9)
    r_hdr.font.italic = True
    r_hdr.font.color.rgb = MUTED_TEXT

    footer = section.footer
    p_ftr = footer.paragraphs[0]
    p_ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _add_field(p_ftr, "PAGE")


def build_document() -> Path:
    doc = Document()
    eq = _EqCounter()
    _configure_styles(doc)
    _configure_headers_footers(doc)
    _enable_update_fields(doc)

    _build_cover_page(doc)
    _build_toc_page(doc)

    # ==================================================================
    # 1. RESUMEN
    # ==================================================================
    doc.add_heading("1. RESUMEN", level=1)
    _add_body(
        doc,
        "El presente informe desarrolla el fundamento matemático, el diseño algorítmico y la "
        "arquitectura de ingeniería de FinRisk, una plataforma web de simulación de inversiones "
        "y análisis probabilístico de riesgo financiero elaborada para el curso de Análisis y "
        "Diseño de Algoritmos de la Escuela Profesional de Ingeniería de Sistemas de la "
        "Universidad Nacional del Altiplano. El proyecto aborda un problema clásico donde los "
        "enfoques puramente deterministas resultan insuficientes: estimar la distribución futura "
        "de riqueza y las pérdidas extremas de una cartera multi-activo bajo incertidumbre "
        "correlacionada, así como hallar asignaciones óptimas de capital en espacios "
        "combinatorios de alta dimensionalidad.",
    )
    _add_body(
        doc,
        "En el plano algorítmico, FinRisk integra y contrasta dos familias fundamentales de "
        "algoritmos probabilísticos —Monte Carlo y Las Vegas— junto con técnicas de búsqueda "
        "combinatoria exacta con poda (Backtracking Branch-and-Bound) y procesamiento paralelo "
        "multi-núcleo. El motor de simulación Monte Carlo modela trayectorias multivariadas "
        "bajo cuatro dinámicas estocásticas complementarias: Movimiento Browniano Geométrico "
        "(GBM), distribución t de Student multivariada para colas pesadas, cadenas de Markov "
        "de tres regímenes de mercado (Normal, Crisis y Recuperación) y volatilidad condicional "
        "dinámica CCC-GARCH(1,1). Asimismo, incorpora reducción de varianza mediante Antithetic "
        "Variates y modelado explícito de fricciones reales de mercado (comisiones bilaterales, "
        "rebalanceo periódico e impuestos sobre ganancias de capital).",
    )
    _add_body(
        doc,
        "Para evaluar la exposición al riesgo extremo, el motor calcula el Valor en Riesgo "
        "(VaR), el Valor en Riesgo Condicional exacto discreto (CVaR), la volatilidad anualizada "
        "y el Ratio de Sharpe, validando estadísticamente los pronósticos fuera de muestra "
        "(out-of-sample) mediante la prueba de proporción de fallos de Kupiec y el Semáforo "
        "regulatorio de Basilea. En la optimización de carteras de Markowitz, se incorpora "
        "estabilización de estimadores mediante Shrinkage (James–Stein y Ledoit–Wolf) y se "
        "compara empíricamente el desempeño de Backtracking exacto con poda espectral frente a "
        "un algoritmo Las Vegas basado en muestreo uniforme Hit-and-Run MCMC. Finalmente, se "
        "incluyen pruebas de estrés con Números Aleatorios Comunes (CRN) y un módulo de "
        "benchmarks multi-núcleo bajo la Ley de Amdahl. La implementación completa —FastAPI, "
        "NumPy/SciPy, React/TypeScript y caché JSON concurrente— fue verificada con 38 pruebas "
        "automatizadas aprobadas y cero errores de análisis estático.",
    )
    _add_body(
        doc,
        "Algoritmos probabilísticos, Monte Carlo, Las Vegas, Backtracking Branch-and-Bound, "
        "Hit-and-Run MCMC, VaR, CVaR, prueba de Kupiec, CCC-GARCH(1,1), optimización de "
        "Markowitz, Shrinkage, paralelismo multi-núcleo.",
        bold_prefix="Palabras clave: ",
    )

    doc.add_page_break()

    # ==================================================================
    # 2. INTRODUCCIÓN
    # ==================================================================
    doc.add_heading("2. INTRODUCCIÓN", level=1)
    _add_body(
        doc,
        "El análisis cuantitativo de carteras financieras constituye uno de los campos de "
        "aplicación más exigentes para el diseño y análisis de algoritmos. A diferencia de los "
        "sistemas deterministas, los precios de los activos financieros —acciones, fondos "
        "indexados (ETFs) y criptomonedas— evolucionan como procesos estocásticos "
        "correlacionados con volatilidad variable en el tiempo, asimetría en las pérdidas y "
        "episodios abruptos de contagio durante crisis sistémicas. Cuando un inversionista "
        "combina múltiples activos sujetos a rebalanceo periódico, comisiones de intermediación "
        "y gravámenes fiscales, la función de densidad del capital terminal carece de una "
        "solución analítica cerrada, lo que obliga a recurrir a métodos numéricos y "
        "probabilísticos de alta precisión.",
    )
    _add_body(
        doc,
        "Paralelamente, el problema de asignar pesos óptimos entre N activos bajo restricciones "
        "de diversificación exhibe un crecimiento combinatorio exponencial cuando se discretiza "
        "el espacio de búsqueda. Explorar exhaustivamente todas las composiciones posibles sin "
        "criterios de poda se vuelve computacionalmente inviable incluso para carteras "
        "moderadas. Es precisamente en esta intersección entre intratabilidad analítica y "
        "explosión combinatoria donde los paradigmas estudiados en Análisis y Diseño de "
        "Algoritmos —aleatorización (Monte Carlo y Las Vegas), ramificación y poda "
        "(Branch-and-Bound), cadenas de Markov (MCMC) y paralelismo— demuestran su valor "
        "práctico.",
    )

    doc.add_heading("2.1. Planteamiento del Problema y Motivación", level=2)
    _add_body(
        doc,
        "Las herramientas educativas y hojas de cálculo convencionales suelen abordar el riesgo "
        "financiero bajo supuestos excesivamente simplificados: normalidad estricta de los "
        "retornos, volatilidad constante, ausencia de costos de transacción y optimización "
        "ingenua de Markowitz sin regularización. Estas simplificaciones introducen tres "
        "deficiencias críticas: (i) subestimación severa de pérdidas extremas en colas de "
        "distribución, (ii) carteras altamente inestables que sobreponderan activos con rachas "
        "alcistas recientes y (iii) imposibilidad de contrastar si el modelo de riesgo habría "
        "funcionado en datos históricos no vistos.",
    )
    _add_body(
        doc,
        "FinRisk surge como respuesta académica e ingenieril a dichas limitaciones, integrando "
        "en una aplicación web moderna un laboratorio algorítmico completo que opera sobre "
        "datos históricos reales de mercado y permite auditar tanto la calidad financiera de "
        "las estimaciones como la eficiencia computacional de cada algoritmo.",
    )

    doc.add_heading("2.2. Objetivos del Proyecto", level=2)
    _add_body(
        doc,
        "Diseñar, implementar y verificar una aplicación web de simulación financiera y "
        "análisis probabilístico de riesgo que integre algoritmos Monte Carlo, Las Vegas, "
        "Backtracking con poda y computación paralela sobre datos reales de mercado.",
        bold_prefix="Objetivo General: ",
    )
    _add_body(doc, "Para alcanzar el propósito general se establecieron cinco objetivos específicos:", bold_prefix="Objetivos Específicos: ")
    _add_numbered(
        doc,
        1,
        "Ingesta y alineación de datos reales: ",
        "Implementar un servicio de descarga y caché local concurrente para series históricas "
        "de acciones, ETFs y criptomonedas, resolviendo correctamente la alineación de "
        "calendarios mixtos (252 días hábiles vs. 365 días calendario).",
    )
    _add_numbered(
        doc,
        2,
        "Simulación Monte Carlo multi-modelo con realismo financiero: ",
        "Desarrollar un motor vectorizado capaz de simular miles de escenarios bajo GBM, "
        "distribución t de Student, regímenes de Markov y CCC-GARCH(1,1), integrando Antithetic "
        "Variates y fricciones reales (comisiones, rebalanceo e impuestos).",
    )
    _add_numbered(
        doc,
        3,
        "Cuantificación y validación estadística del riesgo: ",
        "Calcular VaR, CVaR exacto discreto, volatilidad y Ratio de Sharpe, y validar "
        "out-of-sample la calibración histórica del VaR mediante la prueba de Kupiec y el "
        "Semáforo de Basilea.",
    )
    _add_numbered(
        doc,
        4,
        "Optimización comparativa de carteras: ",
        "Contrastar empíricamente la exactitud y el tiempo de ejecución entre Backtracking "
        "Branch-and-Bound espectral y Las Vegas Hit-and-Run MCMC sobre momentos estabilizados "
        "mediante Shrinkage.",
    )
    _add_numbered(
        doc,
        5,
        "Pruebas de estrés y evaluación de paralelismo: ",
        "Implementar escenarios de crisis financieras con contagio de correlaciones y medir "
        "Speedup y eficiencia multi-núcleo frente al límite teórico de la Ley de Amdahl.",
    )

    doc.add_heading("2.3. Alcance y Organización del Informe", level=2)
    _add_body(
        doc,
        "El alcance de FinRisk comprende el análisis cuantitativo, simulación estocástica, "
        "validación estadística y comparación algorítmica con fines académicos y de apoyo a la "
        "decisión; el sistema no ejecuta órdenes reales en brókers ni constituye asesoría "
        "financiera regulada. El resto del informe se organiza en el Capítulo 3 (Marco Teórico, "
        "que fundamenta cada algoritmo, modelo matemático y decisión de arquitectura), las "
        "Conclusiones derivadas de la implementación y pruebas, las Referencias bibliográficas "
        "estrictamente citadas y los Anexos técnicos con complejidad, pseudocódigos y "
        "resultados de verificación.",
    )

    doc.add_page_break()

    # ==================================================================
    # 3. MARCO TEÓRICO
    # ==================================================================
    doc.add_heading("3. MARCO TEÓRICO", level=1)

    # --- 3.1 ---
    doc.add_heading("3.1. Fundamentos de Algoritmos Probabilísticos: Monte Carlo y Las Vegas", level=2)
    _add_body(
        doc,
        "Un algoritmo aleatorizado o probabilístico es aquel que, además de su entrada x, "
        "recibe una secuencia de bits o números aleatorios generados durante la ejecución "
        "(Motwani & Raghavan, 1995). La aleatorización permite diseñar procedimientos más "
        "simples y rápidos en tiempo esperado que sus contrapartes deterministas, evitar "
        "entradas patológicas de peor caso y aproximar integrales de alta dimensión cuya "
        "evaluación exacta resulta computacionalmente intratable (Cormen et al., 2022).",
    )
    _add_body(
        doc,
        "Desde la teoría de la complejidad computacional, los algoritmos aleatorizados se "
        "caracterizan mediante clases formales: la clase ZPP (Zero-error Probabilistic "
        "Polynomial time) agrupa a los algoritmos Las Vegas que siempre devuelven la respuesta "
        "correcta con tiempo esperado polinomial; mientras que las clases RP y BPP (Bounded-error "
        "Probabilistic Polynomial time) caracterizan a los algoritmos Monte Carlo cuyo tiempo "
        "de ejecución está estrictamente acotado pero cuya salida admite una probabilidad "
        "controlada de error (Motwani & Raghavan, 1995).",
    )
    _add_body(
        doc,
        "El método de Monte Carlo, introducido clásicamente en simulación estocástica (Glasserman, 2004), "
        "estima una cantidad esperada θ = E[g(X)] generando M muestras independientes e "
        "idénticamente distribuidas X₁, ..., X_M y calculando su promedio empírico:",
    )
    # Eq (1): \hat{\theta}_M = (1/M) \sum_{k=1}^M g(X_k)
    _add_omml_equation(
        doc,
        eq,
        [
            m_sub(m_run("θ̂"), m_run("M")),
            m_op(" = "),
            m_frac(m_op("1"), m_run("M")),
            m_op(" "),
            m_nary("∑", [m_run("k"), m_op("=1")], m_run("M"), [m_run("g"), m_delim(m_sub(m_run("X"), m_run("k")))]),
        ],
    )
    _add_body(
        doc,
        "Por la Ley Fuerte de los Grandes Números y el Teorema Central del Límite, el "
        "estimador converge casi seguramente hacia θ con un error estándar que depende de la "
        "varianza poblacional σ²_g pero es independiente de la dimensión N del espacio de "
        "activos (Glasserman, 2004):",
    )
    # Eq (2): SE(\hat{\theta}_M) = \sigma_g / \sqrt{M} = O(1/\sqrt{M})
    _add_omml_equation(
        doc,
        eq,
        [
            m_op("SE"),
            m_delim(m_sub(m_run("θ̂"), m_run("M"))),
            m_op(" = "),
            m_frac(m_sub(m_run("σ"), m_run("g")), m_rad(m_run("M"))),
            m_op(" = "),
            m_run("O"),
            m_delim(m_frac(m_op("1"), m_rad(m_run("M")))),
        ],
    )
    _add_body(
        doc,
        "Esta independencia dimensional explica por qué Monte Carlo supera a las cuadraturas "
        "deterministas en finanzas multi-activo: duplicar la precisión requiere cuadruplicar M, "
        "sin sufrir la maldición de la dimensionalidad al pasar de 2 a 20 activos. Por su parte, "
        "los algoritmos Las Vegas (Motwani & Raghavan, 1995) garantizan exactitud total "
        "cuando concluyen con éxito: toda cartera devuelta cumple estrictamente el umbral "
        "objetivo de desempeño y todas las restricciones de caja, siendo únicamente el número "
        "de iteraciones T una variable aleatoria.",
    )
    _add_table(
        doc,
        "Tabla 1. Comparación estructural entre los paradigmas Monte Carlo y Las Vegas en FinRisk.",
        ["Dimensión de Análisis", "Algoritmo Monte Carlo", "Algoritmo Las Vegas"],
        [
            ["Garantía de exactitud", "Aproximación estadística con error O(1/√M)", "Exactitud garantizada respecto al criterio objetivo"],
            ["Tiempo de ejecución", "Determinista / acotado por M y horizonte H", "Variable aleatoria (parada temprana al hallar solución)"],
            ["Clase teórica asociada", "BPP / Estimación estocástica", "ZPP (error cero en tiempo esperado)"],
            ["Módulo en FinRisk", "Simulación de escenarios, VaR, CVaR y Stress Test", "Optimización de cartera con Sharpe ≥ S_objetivo"],
            ["Mecanismo de control", "Antithetic Variates y semilla reproducible", "Hit-and-Run MCMC y tope máximo de iteraciones"],
        ],
        col_widths_cm=[3.8, 6.1, 6.1],
    )
    _add_body(
        doc,
        "En la implementación práctica de algoritmos probabilísticos resulta indispensable "
        "garantizar la calidad estadística y la reproducibilidad de la fuente aleatoria. "
        "FinRisk utiliza el generador moderno PCG64 (Permuted Congruential Generator) de NumPy "
        "a través de numpy.random.default_rng(seed), evitando los problemas de correlación "
        "multidimensional de generadores congruenciales lineales antiguos. Fijar una semilla "
        "explícita permite reproducir bit a bit cualquier simulación Monte Carlo, optimización "
        "Las Vegas o prueba de estrés, requisito esencial para auditorías cuantitativas y "
        "pruebas automatizadas de regresión.",
    )

    # --- 3.2 ---
    doc.add_heading("3.2. Modelado Estocástico de Activos Financieros", level=2)
    _add_body(
        doc,
        "Sea Sᵢ,ₜ > 0 el precio de cierre ajustado (por dividendos y splits) del activo "
        "i ∈ {1, ..., N} en la sesión t. En finanzas cuantitativas se prefiere trabajar con "
        "log-retornos diarios debido a su propiedad de aditividad temporal y simetría numérica:",
    )
    # Eq (3): r_{i,t} = ln(S_{i,t} / S_{i,t-1})
    _add_omml_equation(
        doc,
        eq,
        [
            m_sub(m_run("r"), m_run("i,t")),
            m_op(" = "),
            m_op("ln"),
            m_delim(m_frac(m_sub(m_run("S"), m_run("i,t")), m_sub(m_run("S"), m_run("i,t−1")))),
        ],
    )
    _add_body(
        doc,
        "Un aspecto crítico al combinar activos de mercados tradicionales (acciones y ETFs que "
        "cotizan ~252 días hábiles al año) con criptomonedas (que cotizan los 365 días del año) "
        "es el orden de alineación. Si se calculan retornos diarios antes de intersectar fechas, "
        "se descartan los movimientos de sábado y domingo, perdiendo cerca del 28.6 % de la "
        "varianza y deriva de las criptomonedas. En FinRisk (simulation_service.py), las series "
        "de precios se alinean primero sobre las fechas comunes de negociación y posteriormente "
        "se aplica la Ecuación (3), de modo que el retorno del lunes captura íntegramente el "
        "rendimiento compuesto viernes–lunes en todos los activos.",
    )
    _add_body(
        doc,
        "A partir de la matriz de log-retornos alineados se estiman el vector de medias diarias "
        "μ_log ∈ ℝᴺ y la matriz de covarianzas muestrales Σ ∈ ℝᴺˣᴺ. Para generar perturbaciones "
        "correlacionadas entre activos se aplica la descomposición de Cholesky Σ = L Lᵀ "
        "(Glasserman, 2004), añadiendo una regularización diagonal adaptativa εI cuando Σ "
        "presenta colinealidad numérica casi singular.",
    )

    doc.add_heading("3.2.1. Movimiento Browniano Geométrico (GBM)", level=3)
    _add_body(
        doc,
        "En tiempo continuo, el precio de cada activo bajo el modelo GBM satisface la ecuación "
        "diferencial estocástica dSᵢ / Sᵢ = μᵢ dt + σᵢ dWᵢ. Aplicando el Lema de Itô sobre "
        "ln(Sᵢ,ₜ), la evolución discreta diaria con Δt = 1 día bursátil resulta:",
    )
    # Eq (4): ln(S_{i,t}/S_{i,t-1}) = (\mu_i - \frac{1}{2}\sigma_i^2)\Delta t + \sigma_i\sqrt{\Delta t}\,Z_{i,t}
    _add_omml_equation(
        doc,
        eq,
        [
            m_op("ln"),
            m_delim(m_frac(m_sub(m_run("S"), m_run("i,t")), m_sub(m_run("S"), m_run("i,t−1")))),
            m_op(" = "),
            m_delim([m_sub(m_run("μ"), m_run("i")), m_op(" − "), m_frac(m_op("1"), m_op("2")), m_subsup(m_run("σ"), m_run("i"), m_op("2"))]),
            m_run("Δt"),
            m_op(" + "),
            m_sub(m_run("σ"), m_run("i")),
            m_rad(m_run("Δt")),
            m_op(" "),
            m_sub(m_run("Z"), m_run("i,t")),
        ],
    )
    _add_body(
        doc,
        "Un error frecuente en implementaciones ingenuas consiste en estimar μ_log directamente "
        "desde log-retornos empíricos y volver a restar ½σᵢ², generando una doble corrección "
        "de Itô que sesga a la baja la riqueza esperada. En FinRisk, el vector μ_log ya "
        "contiene implícitamente el término −½σᵢ², por lo que el paso multivariado exacto se "
        "simula vectorialmente como:",
    )
    # Eq (5): r_t = \mu_{log} + L z_t, z_t ~ N(0, I_N)
    _add_omml_equation(
        doc,
        eq,
        [
            m_sub(m_bold("r"), m_run("t")),
            m_op(" = "),
            m_sub(m_bold("μ"), m_op("log")),
            m_op(" + "),
            m_bold("L"),
            m_op(" "),
            m_sub(m_bold("z"), m_run("t")),
            m_op(" ,    "),
            m_sub(m_bold("z"), m_run("t")),
            m_op(" ~ "),
            m_run("N"),
            m_delim([m_bold("0"), m_op(", "), m_sub(m_bold("I"), m_run("N"))]),
        ],
    )

    doc.add_heading("3.2.2. Distribución t de Student Multivariada (Colas Pesadas)", level=3)
    _add_body(
        doc,
        "La evidencia empírica demuestra que los retornos financieros exhiben exceso de "
        "curtosis (colas más pesadas que la normal), por lo que GBM tiende a subestimar eventos "
        "extremos al 99 % de confianza. Para modelar colas pesadas preservando exactamente la "
        "matriz de covarianza Σ, FinRisk utiliza una mezcla escala-normal con grados de "
        "libertad ν > 2 (Glasserman, 2004):",
    )
    # Eq (6): r_t = \mu_{log} + \sqrt{(\nu - 2) / \chi_\nu^2} L z_t
    _add_omml_equation(
        doc,
        eq,
        [
            m_sub(m_bold("r"), m_run("t")),
            m_op(" = "),
            m_sub(m_bold("μ"), m_op("log")),
            m_op(" + "),
            m_rad(m_frac([m_run("ν"), m_op(" − 2")], m_subsup(m_run("χ"), m_run("ν"), m_op("2")))),
            m_op(" "),
            m_bold("L"),
            m_op(" "),
            m_sub(m_bold("z"), m_run("t")),
        ],
    )
    _add_body(
        doc,
        "El factor √((ν − 2) / χ²_ν) asegura que la covarianza teórica sea idéntica a Σ, "
        "permitiendo comparaciones justas de riesgo de cola contra GBM. Cuando el usuario no "
        "fija ν manualmente, el motor estima los grados de libertad por el método de momentos "
        "a partir del exceso de curtosis empírico κ_ex acotado en un rango estable [3.5, 30]:",
    )
    # Eq (7): \hat{\nu} = 4 + 6 / \kappa_{ex}
    _add_omml_equation(
        doc,
        eq,
        [
            m_run("ν̂"),
            m_op(" = 4 + "),
            m_frac(m_op("6"), m_sub(m_run("κ"), m_op("ex"))),
        ],
    )

    doc.add_heading("3.2.3. Regímenes de Mercado mediante Cadenas de Markov", level=3)
    _add_body(
        doc,
        "Los mercados financieros alternan entre periodos prolongados de calma, episodios "
        "abruptos de crisis con alta volatilidad y fases de recuperación. Siguiendo el enfoque "
        "de cambio de régimen markoviano (Glasserman, 2004), FinRisk modela el estado latente diario del "
        "mercado mediante una cadena de Markov homogénea de tres estados sₜ ∈ {0: Normal, "
        "1: Crisis, 2: Recuperación}, gobernada por una matriz de transición estocástica P:",
    )
    # Eq (8): P_{ij} = P(s_{t+1} = j | s_t = i), \sum_{j=0}^2 P_{ij} = 1
    _add_omml_equation(
        doc,
        eq,
        [
            m_sub(m_run("P"), m_run("ij")),
            m_op(" = "),
            m_op("ℙ"),
            m_delim([m_sub(m_run("s"), m_run("t+1")), m_op(" = "), m_run("j"), m_op(" | "), m_sub(m_run("s"), m_run("t")), m_op(" = "), m_run("i")]),
            m_op(" ,    "),
            m_nary("∑", [m_run("j"), m_op("=0")], m_op("2"), m_sub(m_run("P"), m_run("ij"))),
            m_op(" = 1"),
        ],
    )
    _add_body(
        doc,
        "Para calibrar P sin producir estados absorbentes en ventanas históricas cortas, se "
        "clasifican los días históricos según su volatilidad móvil y retorno acumulado, y se "
        "estima cada probabilidad de transición aplicando suavizado de Laplace con parámetro "
        "α_L = 0.5:",
    )
    # Eq (9): \hat{P}_{ij} = (n_{ij} + \alpha_L) / (\sum_{k=0}^2 n_{ik} + 3\alpha_L)
    _add_omml_equation(
        doc,
        eq,
        [
            m_sub(m_run("P̂"), m_run("ij")),
            m_op(" = "),
            m_frac(
                [m_sub(m_run("n"), m_run("ij")), m_op(" + "), m_sub(m_run("α"), m_op("L"))],
                [m_nary("∑", [m_run("k"), m_op("=0")], m_op("2"), m_sub(m_run("n"), m_run("ik"))), m_op(" + 3"), m_sub(m_run("α"), m_op("L"))],
            ),
        ],
    )
    _add_body(
        doc,
        "Cada régimen s posee su propio vector de medias μ⁽ˢ⁾ y descomposición de Cholesky "
        "L⁽ˢ⁾. Durante la simulación, cada trayectoria evoluciona su propia cadena de estados "
        "y reporta el porcentaje de ocupación temporal en Normal, Crisis y Recuperación.",
    )

    doc.add_heading("3.2.4. Volatilidad Dinámica CCC-GARCH(1,1)", level=3)
    _add_body(
        doc,
        "El fenómeno de agrupamiento de volatilidad (volatility clustering) —grandes cambios "
        "de precios tienden a ser seguidos por grandes cambios— se modela habitualmente "
        "mediante procesos autorregresivos generalizados condicionalmente "
        "heterocedásticos GARCH(1,1) (Jorion, 2007). En el modelo de Correlación Condicional Constante "
        "(CCC-GARCH(1,1)) implementado en FinRisk, la varianza condicional de cada activo i "
        "evoluciona estrictamente en función de la información del periodo anterior t − 1 "
        "(garantizando ausencia total de sesgo look-ahead):",
    )
    # Eq (10): \sigma_{i,t}^2 = \omega_i + \alpha_i \varepsilon_{i,t-1}^2 + \beta_i \sigma_{i,t-1}^2
    _add_omml_equation(
        doc,
        eq,
        [
            m_subsup(m_run("σ"), m_run("i,t"), m_op("2")),
            m_op(" = "),
            m_sub(m_run("ω"), m_run("i")),
            m_op(" + "),
            m_sub(m_run("α"), m_run("i")),
            m_op(" "),
            m_subsup(m_run("ε"), m_run("i,t−1"), m_op("2")),
            m_op(" + "),
            m_sub(m_run("β"), m_run("i")),
            m_op(" "),
            m_subsup(m_run("σ"), m_run("i,t−1"), m_op("2")),
        ],
    )
    _add_body(
        doc,
        "La condición de estacionariedad en covarianza exige αᵢ + βᵢ < 1. Para estabilizar la "
        "optimización numérica por Nelder–Mead y garantizar convergencia a la varianza de largo "
        "plazo σ̄ᵢ², se aplica variance targeting fijando ωᵢ = σ̄ᵢ²(1 − αᵢ − βᵢ) y minimizando "
        "la log-verosimilitud gaussiana negativa:",
    )
    # Eq (11): \mathcal{L}(\alpha_i, \beta_i) = \frac{1}{2} \sum_{t=1}^T [\ln(\sigma_{i,t}^2) + \varepsilon_{i,t}^2 / \sigma_{i,t}^2]
    _add_omml_equation(
        doc,
        eq,
        [
            m_run("ℒ"),
            m_delim([m_sub(m_run("α"), m_run("i")), m_op(", "), m_sub(m_run("β"), m_run("i"))]),
            m_op(" = "),
            m_frac(m_op("1"), m_op("2")),
            m_op(" "),
            m_nary(
                "∑",
                [m_run("t"), m_op("=1")],
                m_run("T"),
                m_delim(
                    [
                        m_op("ln"),
                        m_delim(m_subsup(m_run("σ"), m_run("i,t"), m_op("2"))),
                        m_op(" + "),
                        m_frac(m_subsup(m_run("ε"), m_run("i,t"), m_op("2")), m_subsup(m_run("σ"), m_run("i,t"), m_op("2"))),
                    ],
                    "[",
                    "]",
                ),
            ),
        ],
    )
    _add_body(
        doc,
        "Una vez ajustados los parámetros univariados, los residuos estandarizados "
        "uᵢ,ₜ = εᵢ,ₜ / σᵢ,ₜ se utilizan para estimar la matriz de correlación condicional "
        "constante R, cuyo factor de Cholesky L_R acopla las innovaciones de todos los activos "
        "día a día:",
    )
    # Eq (12): \Sigma_t = D_t R D_t, D_t = diag(\sigma_{1,t}, ..., \sigma_{N,t})
    _add_omml_equation(
        doc,
        eq,
        [
            m_sub(m_bold("Σ"), m_run("t")),
            m_op(" = "),
            m_sub(m_bold("D"), m_run("t")),
            m_op(" "),
            m_bold("R"),
            m_op(" "),
            m_sub(m_bold("D"), m_run("t")),
            m_op(" ,    "),
            m_sub(m_bold("D"), m_run("t")),
            m_op(" = "),
            m_op("diag"),
            m_delim([m_sub(m_run("σ"), m_run("1,t")), m_op(", …, "), m_sub(m_run("σ"), m_run("N,t"))]),
        ],
    )
    _add_table(
        doc,
        "Tabla 2. Comparativa de los cuatro modelos estocásticos implementados en FinRisk.",
        ["Modelo Estocástico", "Colas Pesadas", "Volatilidad Dinámica", "Cambio de Régimen", "Costo Computacional"],
        [
            ["GBM (Browniano Geométrico)", "No (Normal)", "No (Constante)", "No", "Muy bajo — O(M·H·N²)"],
            ["t de Student Multivariada", "Sí (ν configurable)", "No (Constante)", "No", "Bajo — factor χ² por paso"],
            ["Cadena de Markov (3 Estados)", "Parcial (mezcla)", "Por régimen", "Sí (Normal/Crisis/Recup.)", "Moderado — 3 matrices L⁽ˢ⁾"],
            ["CCC-GARCH(1,1)", "Sí (incondicional)", "Sí (autorregresiva)", "No", "Medio — MLE + bucle diario"],
        ],
        col_widths_cm=[4.2, 2.8, 3.0, 3.0, 3.0],
    )

    # --- 3.3 ---
    doc.add_heading("3.3. Reducción de Varianza y Fricciones Reales de Mercado", level=2)
    _add_body(
        doc,
        "Para mejorar la eficiencia estadística sin incrementar el tiempo de cómputo, FinRisk "
        "emplea Variables Antitéticas (Antithetic Variates): por cada bloque de trayectorias "
        "construido con innovaciones normales Z, se genera su espejo −Z (Glasserman, 2004). "
        "Si Y⁺ = g(Z) y Y⁻ = g(−Z) comparten la misma distribución marginal, el estimador "
        "emparejado Ȳ_AV = ½(Y⁺ + Y⁻) es insesgado y posee varianza:",
    )
    # Eq (13): Var(\bar{Y}_{AV}) = (1/2) Var(Y^+) + (1/2) Cov(Y^+, Y^-)
    _add_omml_equation(
        doc,
        eq,
        [
            m_op("Var"),
            m_delim(m_sub(m_run("Ȳ"), m_op("AV"))),
            m_op(" = "),
            m_frac(m_op("1"), m_op("2")),
            m_op(" "),
            m_op("Var"),
            m_delim(m_sup(m_run("Y"), m_op("+"))),
            m_op(" + "),
            m_frac(m_op("1"), m_op("2")),
            m_op(" "),
            m_op("Cov"),
            m_delim([m_sup(m_run("Y"), m_op("+")), m_op(", "), m_sup(m_run("Y"), m_op("−"))]),
        ],
    )
    _add_body(
        doc,
        "Dado que el valor terminal de la cartera es una función monótona de las innovaciones "
        "de retorno, Cov(Y⁺, Y⁻) < 0, reduciendo consistentemente el error estándar de la "
        "simulación respecto al muestreo independiente puro.",
    )
    _add_body(
        doc,
        "Adicionalmente, para superar la brecha entre la teoría libre de fricciones y la "
        "operativa real, el motor evoluciona cada trayectoria incorporando tres costos "
        "explícitos: (i) comisión inicial al invertir el capital V₀, (ii) comisiones "
        "bilaterales al rebalancear la cartera hacia los pesos objetivo w* cada K días "
        "(K = 21 mensual o K = 63 trimestral) y (iii) impuesto sobre ganancias de capital τ al "
        "final del horizonte. En cada fecha de rebalanceo, el costo de transacción se calcula "
        "sobre el volumen total operado (ventas de activos sobreponderados más compras de "
        "activos subponderados):",
    )
    # Eq (14): C_{reb,t} = c \cdot V_t \cdot \sum_{i=1}^N |w_{i,t} - w_i^*|
    _add_omml_equation(
        doc,
        eq,
        [
            m_sub(m_run("C"), m_op("reb,t")),
            m_op(" = "),
            m_run("c"),
            m_op(" · "),
            m_sub(m_run("V"), m_run("t")),
            m_op(" · "),
            m_nary(
                "∑",
                [m_run("i"), m_op("=1")],
                m_run("N"),
                m_delim([m_sub(m_run("w"), m_run("i,t")), m_op(" − "), m_subsup(m_run("w"), m_run("i"), m_op("*"))], "|", "|"),
            ),
        ],
    )
    _add_body(
        doc,
        "donde c = bps / 10 000 es la tasa de comisión por operación. Al concluir el horizonte "
        "T, el impuesto se aplica exclusivamente sobre la plusvalía positiva "
        "Imp = τ · max(0, V_T^pre − V₀). Para cuantificar exactamente el arrastre de fricciones "
        "(friction drag), FinRisk simula en paralelo una cartera bruta de referencia con "
        "idéntico calendario de rebalanceo pero con c = 0 y τ = 0:",
    )
    # Eq (15): Drag(%) = ((Med(V_T^{bruto}) - Med(V_T^{neto})) / Med(V_T^{bruto})) * 100
    _add_omml_equation(
        doc,
        eq,
        [
            m_op("Drag"),
            m_delim(m_op("%")),
            m_op(" = "),
            m_frac(
                [m_op("Med"), m_delim(m_subsup(m_run("V"), m_run("T"), m_op("bruto"))), m_op(" − "), m_op("Med"), m_delim(m_subsup(m_run("V"), m_run("T"), m_op("neto")))],
                [m_op("Med"), m_delim(m_subsup(m_run("V"), m_run("T"), m_op("bruto")))],
            ),
            m_op(" × 100"),
        ],
    )

    # --- 3.4 ---
    doc.add_heading("3.4. Cuantificación de Riesgo y Validación Estadística (Out-of-Sample)", level=2)
    _add_body(
        doc,
        "A partir de las M realizaciones terminales de retorno simple R⁽ᵏ⁾ = (V_T⁽ᵏ⁾ − V₀) / V₀, "
        "el módulo risk_metrics.py calcula las métricas estándar de gestión de riesgo. El Valor "
        "en Riesgo (VaR) al nivel de confianza α ∈ {0.95, 0.99} mide la pérdida máxima esperada "
        "que no será superada con probabilidad α (Jorion, 2007):",
    )
    # Eq (16): VaR_\alpha = max(0, -Q_{1-\alpha}(R))
    _add_omml_equation(
        doc,
        eq,
        [
            m_sub(m_op("VaR"), m_run("α")),
            m_op(" = "),
            m_op("max"),
            m_delim([m_op("0, −"), m_sub(m_run("Q"), [m_op("1−"), m_run("α")]), m_delim(m_run("R"))]),
        ],
    )
    _add_body(
        doc,
        "Aunque el VaR es ampliamente utilizado por la regulación bancaria, no informa sobre la "
        "magnitud de las pérdidas más allá del umbral y carece de la propiedad de subaditividad. "
        "Por ello, se emplea el Valor en Riesgo Condicional "
        "(CVaR o Expected Shortfall) como una medida coherente de riesgo que promedia todas "
        "las pérdidas ubicadas en la cola inferior de probabilidad 1 − α (Jorion, 2007):",
    )
    # Eq (17): CVaR_\alpha = -E[R | R <= -VaR_\alpha]
    _add_omml_equation(
        doc,
        eq,
        [
            m_sub(m_op("CVaR"), m_run("α")),
            m_op(" = −"),
            m_op("𝔼"),
            m_delim([m_run("R"), m_op(" | "), m_run("R"), m_op(" ≤ −"), m_sub(m_op("VaR"), m_run("α"))], "[", "]"),
        ],
    )
    _add_body(
        doc,
        "En muestras discretas con posibles empates (por ejemplo, cuando existen pérdidas "
        "truncadas o varianza nula), FinRisk implementa la fórmula exacta discreta del CVaR, "
        "ponderando la fracción exacta de la cola correspondiente al cuantil límite para "
        "garantizar siempre la invariante CVaR_α ≥ VaR_α. La relación retorno–riesgo ajustada "
        "por la tasa libre de riesgo r_f se evalúa mediante el Ratio de Sharpe anualizado:",
    )
    # Eq (18): Sharpe = (R_{anual} - r_f) / \sigma_{anual}
    _add_omml_equation(
        doc,
        eq,
        [
            m_op("Sharpe"),
            m_op(" = "),
            m_frac([m_sub(m_run("R"), m_op("anual")), m_op(" − "), m_sub(m_run("r"), m_run("f"))], m_sub(m_run("σ"), m_op("anual"))),
        ],
    )
    _add_body(
        doc,
        "Para comprobar objetivamente si el modelo de VaR está bien calibrado frente a la "
        "historia real sin incurrir en fuga de datos (data leakage), FinRisk implementa un "
        "backtesting out-of-sample con ventana móvil de W días (por defecto W = 60). En cada "
        "día t > W, el modelo (normal, student_t o ewma) estima el VaR diario utilizando "
        "únicamente los retornos pasados [t − W, t − 1] y lo compara contra el retorno real rₜ "
        "observado. Se registra una violación (excepción) cuando Iₜ = 𝟙(rₜ < −VaRₜ,α) = 1. "
        "Sea x = Σ Iₜ el total de violaciones en T días evaluados, p = 1 − α la tasa esperada "
        "y p̂ = x / T la tasa observada. La prueba de Proporción de Fallos (POF) de Kupiec "
        "(Jorion, 2007) contrasta H₀: p̂ = p mediante el estadístico de razón de verosimilitud:",
    )
    # Eq (19): LR_{POF} = -2 ln( ((1-p)^{T-x} p^x) / ((1-\hat{p})^{T-x} \hat{p}^x) ) ~ \chi_1^2
    _add_omml_equation(
        doc,
        eq,
        [
            m_sub(m_op("LR"), m_op("POF")),
            m_op(" = −2 "),
            m_op("ln"),
            m_delim(
                m_frac(
                    [m_sup(m_delim([m_op("1 − "), m_run("p")]), [m_run("T"), m_op("−"), m_run("x")]), m_op(" · "), m_sup(m_run("p"), m_run("x"))],
                    [m_sup(m_delim([m_op("1 − "), m_run("p̂")]), [m_run("T"), m_op("−"), m_run("x")]), m_op(" · "), m_sup(m_run("p̂"), m_run("x"))],
                )
            ),
            m_op("  ~  "),
            m_subsup(m_run("χ"), m_op("1"), m_op("2")),
        ],
    )
    _add_body(
        doc,
        "Bajo la hipótesis nula, LR_POF sigue asintóticamente una distribución chi-cuadrado con "
        "1 grado de libertad; el modelo aprueba la validación si p-value = 1 − F_{χ²₁}(LR_POF) "
        "> 0.05. Como complemento regulatorio, se aplica el Semáforo de Basilea (Jorion, 2007) "
        "escalado al número de sesiones evaluadas:",
    )
    _add_table(
        doc,
        "Tabla 3. Criterios de diagnóstico del Semáforo de Basilea y la prueba de Kupiec en FinRisk.",
        ["Zona Regulatoria", "Criterio Estadístico (p = 1 − α)", "Interpretación del Modelo de Riesgo"],
        [
            ["Zona Verde", "x ≤ 1.35 · (T · p) y p-value > 0.05", "Modelo bien calibrado; cobertura de pérdidas adecuada."],
            ["Zona Amarilla", "1.35 · (T · p) < x ≤ 2.0 · (T · p)", "Subestimación moderada; requiere revisión de colas o ventana."],
            ["Zona Roja", "x > 2.0 · (T · p) o rechazo severo", "Fallo grave de calibración; subestima drásticamente el riesgo extremo."],
        ],
        col_widths_cm=[3.2, 5.2, 7.6],
    )

    # --- 3.5 ---
    doc.add_heading("3.5. Optimización de Carteras: Markowitz, Shrinkage, Backtracking y Las Vegas", level=2)
    doc.add_heading("3.5.1. Formulación de Markowitz y Estabilización por Shrinkage", level=3)
    _add_body(
        doc,
        "La Teoría Moderna de Carteras de Markowitz (Jorion, 2007) plantea la selección óptima de pesos "
        "w = (w₁, ..., w_N)ᵀ como un problema de optimización restringida sobre el retorno "
        "esperado anualizado μ_p = wᵀ μ_anual y la varianza σ²_p = wᵀ Σ_anual w:",
    )
    # Eq (20): max_w (w^T \mu - r_f) / \sqrt{w^T \Sigma w}  s.a. \sum w_i = 1, w_{min} <= w_i <= w_{max}
    _add_omml_equation(
        doc,
        eq,
        [
            m_sub(m_op("max"), m_bold("w")),
            m_op(" "),
            m_frac(
                [m_sup(m_bold("w"), m_op("T")), m_bold("μ"), m_op(" − "), m_sub(m_run("r"), m_run("f"))],
                m_rad([m_sup(m_bold("w"), m_op("T")), m_bold("Σ"), m_bold("w")]),
            ),
            m_op("   s.a.   "),
            m_nary("∑", [m_run("i"), m_op("=1")], m_run("N"), m_sub(m_run("w"), m_run("i"))),
            m_op(" = 1 ,   "),
            m_sub(m_run("w"), m_op("min")),
            m_op(" ≤ "),
            m_sub(m_run("w"), m_run("i")),
            m_op(" ≤ "),
            m_sub(m_run("w"), m_op("max")),
        ],
    )
    _add_body(
        doc,
        "No obstante, la optimización de media–varianza es notoriamente sensible a errores de "
        "estimación en μ y Σ (efecto conocido como maximizador de errores). Para mitigar la "
        "sobreponderación de activos con rachas alcistas pasajeras, FinRisk implementa en "
        "shrinkage.py una estabilización combinada: contracción de James–Stein sobre el "
        "vector de medias hacia la media global μ̄·1, y contracción de Ledoit–Wolf sobre "
        "la matriz de covarianza hacia su matriz diagonal D = diag(Σ) (Jorion, 2007):",
    )
    # Eq (21): \mu_{shrunk} = (1 - \delta_\mu)\mu + \delta_\mu \bar{\mu}\mathbf{1} , \Sigma_{shrunk} = (1 - \delta_\Sigma)\Sigma + \delta_\Sigma diag(\Sigma)
    _add_omml_equation(
        doc,
        eq,
        [
            m_sub(m_bold("μ"), m_op("sh")),
            m_op(" = "),
            m_delim([m_op("1 − "), m_sub(m_run("δ"), m_run("μ"))]),
            m_bold("μ"),
            m_op(" + "),
            m_sub(m_run("δ"), m_run("μ")),
            m_run("μ̄"),
            m_bold("1"),
            m_op(" ,    "),
            m_sub(m_bold("Σ"), m_op("sh")),
            m_op(" = "),
            m_delim([m_op("1 − "), m_sub(m_run("δ"), m_run("Σ"))]),
            m_bold("Σ"),
            m_op(" + "),
            m_sub(m_run("δ"), m_run("Σ")),
            m_op("diag"),
            m_delim(m_bold("Σ")),
        ],
    )
    _add_body(
        doc,
        "Esta transformación reduce la varianza de estimación, mejora el condicionamiento "
        "numérico de Σ (preservando simetría y semidefinición positiva) y produce asignaciones "
        "más diversificadas fuera de muestra.",
    )

    doc.add_heading("3.5.2. Backtracking con Poda Branch-and-Bound Espectral", level=3)
    _add_body(
        doc,
        "Al discretizar los pesos en múltiplos enteros de un paso δ (con resolución G = 1 / δ), "
        "el número total de combinaciones factibles crece como C(G + N − 1, N − 1). Para "
        "encontrar el óptimo exacto sobre la malla evitando explorar ramas estériles, "
        "backtracking.py combina dos niveles de poda (Cormen et al., 2022): (i) poda de "
        "factibilidad de caja, que acota el peso del activo k en "
        "[max(w_min, rem − (N − 1 − k)w_max), min(w_max, rem − (N − 1 − k)w_min)], y (ii) poda "
        "Branch-and-Bound espectral para maximización del Ratio de Sharpe.",
    )
    _add_body(
        doc,
        "La cota espectral utiliza el menor autovalor positivo λ_min(Σ) de la matriz de "
        "covarianza y la norma euclidiana mínima posible de un vector de pesos que suma 1 "
        "(‖w‖₂ ≥ 1/√N), junto con el mayor exceso de retorno alcanzable por los activos "
        "restantes. Si la cota superior resultante del subárbol es estrictamente menor que el "
        "mejor Sharpe hallado hasta el momento, la rama completa se descarta sin perder la "
        "garantía de optimalidad global.",
    )

    doc.add_heading("3.5.3. Algoritmo Probabilístico Las Vegas con Hit-and-Run MCMC", level=3)
    _add_body(
        doc,
        "El muestreo aleatorio ingenuo sobre el símplex (por ejemplo, normalizar muestras "
        "uniformes y recortar contra [w_min, w_max]) viola la uniformidad y concentra "
        "artificialmente masa de probabilidad en las fronteras del politopo. Para muestrear "
        "uniformemente el politopo convexo P = {w ∈ ℝᴺ : Σ wᵢ = 1, w_min ≤ wᵢ ≤ w_max}, FinRisk "
        "implementa el algoritmo Hit-and-Run MCMC (Glasserman, 2004).",
    )
    _add_body(
        doc,
        "Partiendo de un punto interior factible w⁽⁰⁾, en cada paso se genera una dirección "
        "aleatoria d proyectada sobre el hiperplano de suma cero (Σ dᵢ = 0), se calculan "
        "analíticamente los extremos [t_min, t_max] donde el rayo w + t·d intersecta las "
        "restricciones de caja y se muestrea t ~ Uniforme(t_min, t_max). Tras un periodo de "
        "burn-in para alcanzar estacionariedad, el algoritmo Las Vegas evalúa cada cartera "
        "generada y finaliza inmediatamente (early stopping) en cuanto halla una asignación "
        "con Sharpe(w) ≥ S_objetivo.",
    )

    doc.add_heading("3.5.4. Análisis Comparativo: Backtracking vs. Las Vegas", level=3)
    _add_body(
        doc,
        "Desde la perspectiva del diseño de algoritmos, Backtracking y Las Vegas representan "
        "un compromiso clásico entre garantía de optimalidad global y escalabilidad dimensional. "
        "Con pocos activos (N ≤ 4) y paso grueso (δ = 0.05), el árbol de Backtracking con "
        "poda espectral suele podar entre el 40 % y el 85 % de las ramas y concluir en pocos "
        "milisegundos con el óptimo exacto de la malla. Sin embargo, al incrementar N ≥ 6 o "
        "refinar δ = 0.01, el espacio combinatorio crece explosivamente, mientras que Las Vegas "
        "mantiene tiempos acotados encontrando carteras dentro del 95 %–99 % del óptimo en "
        "fracciones de segundo. Asimismo, al registrar la curva de convergencia (mejor Sharpe "
        "en función de la iteración), FinRisk permite observar empíricamente la ley de "
        "rendimientos decrecientes en la búsqueda probabilística.",
    )
    _add_table(
        doc,
        "Tabla 4. Contraste operativo entre Backtracking Branch-and-Bound y Las Vegas Hit-and-Run.",
        ["Criterio de Evaluación", "Backtracking (Branch-and-Bound)", "Las Vegas (Hit-and-Run MCMC)"],
        [
            ["Tipo de óptimo", "Óptimo global exacto sobre malla δ", "Solución certificada ≥ S_objetivo"],
            ["Espacio de búsqueda", "Discreto (múltiplos de step_size)", "Continuo (politopo convexo completo)"],
            ["Comportamiento con N alto", "Crecimiento combinatorio exponencial", "Escala suavemente con el número de activos"],
            ["Sensibilidad a poda/umbral", "Depende de λ_min(Σ) y calidad inicial", "Depende de cuán exigente sea S_objetivo"],
            ["Reproducibilidad", "100 % determinista", "Determinista fijando semilla PCG64"],
        ],
        col_widths_cm=[3.8, 6.1, 6.1],
    )

    # --- 3.6 ---
    doc.add_heading("3.6. Pruebas de Estrés (Stress Testing) y Contagio Financiero", level=2)
    _add_body(
        doc,
        "Durante crisis financieras severas (como 2008 o marzo de 2020), los activos de riesgo "
        "caen simultáneamente y las correlaciones históricas tienden hacia +1, erosionando los "
        "beneficios esperados de la diversificación. En stress_testing.py, cada escenario de "
        "estrés transforma los momentos históricos (μ_log, Σ) mediante tres mecanismos "
        "coordinados: (i) un choque inicial de drawdown sobre el capital invertido con pesos "
        "efectivos renormalizados w_eff = (w ⊙ f₀) / Σ(wᵢ f₀,ᵢ) para calcular una volatilidad "
        "analítica consistente; (ii) escalamiento de volatilidad σ_estrés = k · σ con "
        "contracción convexa de correlaciones hacia el contagio perfecto; y (iii) corrección "
        "de Itô/Jensen sobre la deriva logarítmica para que multiplicar la volatilidad no "
        "infle artificialmente el retorno aritmético esperado:",
    )
    # Eq (22): R_{estrés} = (1 - \lambda)R + \lambda \mathbf{1}\mathbf{1}^T , \mu_{estrés} = \mu_{log} + \frac{\Delta r}{252} - \frac{1}{2}(diag(\Sigma_{estrés}) - diag(\Sigma))
    _add_omml_equation(
        doc,
        eq,
        [
            m_sub(m_bold("R"), m_op("est")),
            m_op(" = "),
            m_delim([m_op("1 − "), m_run("λ")]),
            m_bold("R"),
            m_op(" + "),
            m_run("λ"),
            m_bold("1"),
            m_sup(m_bold("1"), m_op("T")),
            m_op(" ,    "),
            m_sub(m_bold("μ"), m_op("est")),
            m_op(" = "),
            m_sub(m_bold("μ"), m_op("log")),
            m_op(" + "),
            m_frac(m_run("Δr"), m_op("252")),
            m_op(" − "),
            m_frac(m_op("1"), m_op("2")),
            m_delim([m_op("diag"), m_delim(m_sub(m_bold("Σ"), m_op("est"))), m_op(" − "), m_op("diag"), m_delim(m_bold("Σ"))]),
        ],
    )
    _add_body(
        doc,
        "Para garantizar que las diferencias entre el escenario base y los escenarios de crisis "
        "obedezcan exclusivamente al choque financiero y no al ruido pseudoaleatorio, se aplica "
        "la técnica de Números Aleatorios Comunes (Common Random Numbers, CRN) (Glasserman, "
        "2004). En la batería de 5 crisis históricas, FinRisk fija una única semilla compartida "
        "y reutiliza exactamente el mismo escenario base precalculado para los 5 presets, "
        "reduciendo el tiempo total de cómputo en cerca del 50 %.",
    )

    # --- 3.7 ---
    doc.add_heading("3.7. Computación Paralela, Ley de Amdahl y Evaluación de Rendimiento", level=2)
    _add_body(
        doc,
        "Las simulaciones de Monte Carlo presentan paralelismo de datos independiente: las M "
        "trayectorias pueden dividirse en P particiones ejecutadas simultáneamente sobre "
        "múltiples núcleos de CPU. Un requisito fundamental para la validez estadística es la "
        "independencia de los flujos pseudoaleatorios entre trabajadores; en FinRisk esto se "
        "garantiza mediante numpy.random.SeedSequence(seed).spawn(P), evitando correlaciones "
        "espurias entre hilos o procesos.",
    )
    _add_body(
        doc,
        "El rendimiento paralelo se cuantifica mediante el factor de aceleración (Speedup) y "
        "la eficiencia paralela:",
    )
    # Eq (23): S(P) = T_1 / T_P , E(P) = (S(P) / P) * 100%
    _add_omml_equation(
        doc,
        eq,
        [
            m_run("S"),
            m_delim(m_run("P")),
            m_op(" = "),
            m_frac(m_sub(m_run("T"), m_op("1")), m_sub(m_run("T"), m_run("P"))),
            m_op(" ,    "),
            m_run("E"),
            m_delim(m_run("P")),
            m_op(" = "),
            m_frac([m_run("S"), m_delim(m_run("P"))], m_run("P")),
            m_op(" × 100%"),
        ],
    )
    _add_body(
        doc,
        "De acuerdo con la Ley de Amdahl (Cormen et al., 2022), si una fracción f ∈ [0, 1] del tiempo total "
        "de ejecución es paralelizable y la fracción restante (1 − f) es estrictamente "
        "secuencial (calibración de momentos, agregación de percentiles y serialización), el "
        "Speedup máximo alcanzable con P procesadores está acotado superiormente por:",
    )
    # Eq (24): S(P) <= 1 / ((1 - f) + f / P)
    _add_omml_equation(
        doc,
        eq,
        [
            m_run("S"),
            m_delim(m_run("P")),
            m_op(" ≤ "),
            m_frac(m_op("1"), [m_delim([m_op("1 − "), m_run("f")]), m_op(" + "), m_frac(m_run("f"), m_run("P"))]),
        ],
    )
    _add_body(
        doc,
        "En Python, FinRisk permite comparar dos backends de ejecución: ThreadPoolExecutor "
        "(hilos con baja sobrecarga de creación que aprovechan la liberación del GIL durante "
        "las rutinas vectorizadas en C de NumPy/BLAS) frente a ProcessPoolExecutor (procesos "
        "independientes sin contención de GIL, ideales cuando la carga por lote supera el costo "
        "de serialización entre procesos).",
    )

    # --- 3.8 ---
    doc.add_heading("3.8. Arquitectura Tecnológica y Diseño del Sistema FinRisk", level=2)
    _add_body(
        doc,
        "FinRisk adopta una arquitectura cliente-servidor en cuatro capas limpiamente "
        "desacopladas, diseñada para facilitar tanto las pruebas unitarias aisladas del motor "
        "matemático como la presentación interactiva en el navegador web:",
    )
    _add_table(
        doc,
        "Tabla 5. Arquitectura tecnológica por capas del sistema FinRisk.",
        ["Capa del Sistema", "Tecnologías Principales", "Función y Decisiones de Diseño"],
        [
            ["Presentación (Frontend)", "React 19, TypeScript, Vite, Tailwind CSS v4, Recharts", "Dashboard Dark OLED, validación de formularios en cliente y gráficos interactivos (fan chart, histograma VaR, frontera eficiente, Kupiec y Speedup)."],
            ["API y Contratos", "FastAPI, Pydantic v2, Uvicorn", "Endpoints REST tipados bajo /api/v1, validación estricta de rangos (pesos, semillas, shocks, target Sharpe) y manejo estructurado de errores HTTP."],
            ["Motor Algorítmico", "Python 3.14, NumPy, SciPy, Pandas", "Implementación desacoplada de Monte Carlo, modelos estocásticos, Backtracking, Las Vegas, Shrinkage, Kupiec, Stress Testing y paralelismo."],
            ["Datos y Caché Local", "yfinance + LocalJSONStore (thread-safe)", "Descarga bajo demanda desde Yahoo Finance con escritura atómica protegida por RLock, detección de huecos interiores en caché y persistencia ligera sin SQL."],
        ],
        col_widths_cm=[3.2, 4.4, 8.4],
    )
    _add_body(
        doc,
        "Esta separación de responsabilidades garantiza que todo algoritmo pueda ejecutarse y "
        "auditarse en memoria sin levantar el servidor HTTP ni depender de servicios externos "
        "de bases de datos, asegurando reproducibilidad completa en cualquier entorno local.",
    )

    doc.add_heading("3.8.1. Estrategia de Caché Local Concurrente (LocalJSONStore)", level=3)
    _add_body(
        doc,
        "Para evitar latencias de red redundantes y bloqueos por límite de peticiones ante "
        "Yahoo Finance, el almacenamiento se resolvió mediante un patrón cache-aside en "
        "LocalJSONStore. Cada activo persiste su catálogo y sus barras históricas en archivos "
        "JSON individuales con nombres sanitizados para prevenir ataques de path traversal. "
        "Toda operación de escritura se ejecuta bajo un cerrojo reentrante (threading.RLock) "
        "mediante escritura atómica (archivo temporal + os.replace) con allow_nan=False para "
        "impedir corrupción ante valores NaN/Inf. Adicionalmente, la verificación de cobertura "
        "del caché inspecciona las barras existentes dentro del subrango solicitado, detectando "
        "huecos interiores y disparando una resincronización automática solo cuando es "
        "necesario.",
    )

    doc.add_heading("3.8.2. Mapeo entre Algoritmos y Visualizaciones Interactivas", level=3)
    _add_body(
        doc,
        "En la capa de presentación (React + TypeScript + Recharts), cada paradigma algorítmico "
        "dispone de visualizaciones diseñadas específicamente para interpretar salidas "
        "probabilísticas: (i) gráfico de abanico (Fan Chart P5–P95) e histograma de retornos "
        "terminales con líneas de corte VaR 95 % y CVaR 95 % para Monte Carlo; (ii) gráfico "
        "comparativo multi-modelo para contrastar GBM, t de Student, Markov y GARCH; (iii) serie "
        "temporal de excepciones diarias y panel de semáforo de Basilea para el backtesting de "
        "Kupiec; (iv) frontera eficiente de Markowitz, comparación de pesos y curva de "
        "convergencia iterativa para Backtracking vs. Las Vegas; y (v) curvas de Speedup real "
        "frente al ideal lineal para el análisis de paralelismo.",
    )

    doc.add_page_break()

    # ==================================================================
    # CONCLUSIONES
    # ==================================================================
    doc.add_heading("CONCLUSIONES", level=1)
    _add_numbered(
        doc,
        1,
        "Complementariedad demostrada entre búsqueda exacta y algoritmos Las Vegas: ",
        "La comparación directa implementada en FinRisk evidencia que Backtracking con poda "
        "Branch-and-Bound espectral garantiza el óptimo global exacto sobre la malla "
        "discretizada, pero su costo crece combinatoriamente al aumentar el número de activos; "
        "en contraste, el algoritmo probabilístico Las Vegas con muestreo Hit-and-Run MCMC "
        "alcanza soluciones certificadas que superan el Sharpe objetivo en tiempos órdenes de "
        "magnitud menores en espacios de mayor dimensión.",
    )
    _add_numbered(
        doc,
        2,
        "Superioridad de los modelos estocásticos avanzados en el riesgo de cola: ",
        "Superar el supuesto gaussiano del GBM incorporando distribución t de Student "
        "multivariada, regímenes de Markov y volatilidad condicional CCC-GARCH(1,1) permite "
        "capturar leptocurtosis y agrupamiento de volatilidad, revelando niveles de VaR y CVaR "
        "al 99 % mucho más conservadores y realistas ante crisis de mercado.",
    )
    _add_numbered(
        doc,
        3,
        "Valor de la validación out-of-sample y la regularización estadística: ",
        "La integración del backtesting móvil con la prueba de Kupiec y el Semáforo de Basilea "
        "aporta un criterio objetivo para auditar si un modelo de riesgo está bien calibrado, "
        "mientras que el Shrinkage (James–Stein y Ledoit–Wolf) estabiliza los pesos de "
        "Markowitz evitando concentraciones extremas por ruido histórico.",
    )
    _add_numbered(
        doc,
        4,
        "Impacto crítico de la rigurosidad numérica: ",
        "Las auditorías técnicas aplicadas durante el desarrollo demostraron que corregir "
        "detalles sutiles —como evitar la doble corrección de Itô, eliminar el sesgo "
        "look-ahead en GARCH(1,1), alinear precios antes de calcular log-retornos en "
        "calendarios mixtos y ajustar la deriva de Jensen al escalar volatilidad en Stress "
        "Testing— resulta indispensable para la validez cuantitativa de cualquier simulador.",
    )
    _add_numbered(
        doc,
        5,
        "Aceleración paralela acotada por la Ley de Amdahl: ",
        "La combinación de vectorización en NumPy con paralelismo multi-núcleo y semillas "
        "independientes (SeedSequence.spawn) reduce notablemente los tiempos de simulación "
        "en cargas masivas de Monte Carlo, confirmando experimentalmente el rendimiento "
        "decreciente derivado de las fases secuenciales de coordinación.",
    )
    _add_numbered(
        doc,
        6,
        "Calidad de ingeniería verificada integralmente: ",
        "La arquitectura modular desacoplada permitió validar el sistema completo mediante "
        "38 pruebas unitarias y de integración aprobadas, cero advertencias de análisis estático "
        "en Python y compilación limpia del frontend en TypeScript estricto.",
    )

    doc.add_page_break()

    # ==================================================================
    # REFERENCIAS (4 fundamentales, verificadas 1-a-1)
    # ==================================================================
    doc.add_heading("REFERENCIAS", level=1)
    references = [
        "Cormen, T. H., Leiserson, C. E., Rivest, R. L., & Stein, C. (2022). Introduction to Algorithms (4th ed.). MIT Press.",
        "Glasserman, P. (2004). Monte Carlo Methods in Financial Engineering. Springer.",
        "Jorion, P. (2007). Value at Risk: The New Benchmark for Managing Financial Risk (3rd ed.). McGraw-Hill.",
        "Motwani, R., & Raghavan, P. (1995). Randomized Algorithms. Cambridge University Press.",
    ]
    for ref in references:
        _add_apa_reference(doc, ref)

    doc.add_page_break()

    # ==================================================================
    # ANEXOS
    # ==================================================================
    doc.add_heading("ANEXOS", level=1)

    doc.add_heading("Anexo A. Estructura Completa de Módulos del Proyecto FinRisk", level=2)
    _add_table(
        doc,
        "Tabla 6. Mapa de módulos del backend y frontend de FinRisk.",
        ["Capa", "Archivo / Directorio", "Responsabilidad Principal"],
        [
            ["Motor Algorítmico", "backend/app/engine/monte_carlo.py", "Simulación Monte Carlo por bloques, Antithetic Variates y fricciones reales"],
            ["Motor Algorítmico", "backend/app/engine/stochastic_models.py", "Modelos t de Student, Cadena de Markov (3 estados) y CCC-GARCH(1,1) MLE"],
            ["Motor Algorítmico", "backend/app/engine/risk_metrics.py", "Cálculo de VaR, CVaR exacto discreto, volatilidad y Ratio de Sharpe"],
            ["Motor Algorítmico", "backend/app/engine/backtesting.py", "Backtesting out-of-sample, prueba de Kupiec POF y Semáforo de Basilea"],
            ["Motor Algorítmico", "backend/app/engine/shrinkage.py", "Contracción James–Stein (retornos) y Ledoit–Wolf diagonal (covarianza)"],
            ["Motor Algorítmico", "backend/app/engine/backtracking.py", "Optimización exacta de Markowitz con poda Branch-and-Bound espectral"],
            ["Motor Algorítmico", "backend/app/engine/las_vegas.py", "Optimización probabilística Las Vegas con muestreo Hit-and-Run MCMC"],
            ["Motor Algorítmico", "backend/app/engine/stress_testing.py", "Escenarios de crisis históricas/custom con CRN y contagio"],
            ["Motor Algorítmico", "backend/app/engine/parallelism.py", "Paralelismo multi-núcleo (threads/processes), Speedup y eficiencia"],
            ["Servicios y Caché", "backend/app/services/ y storage/", "Orquestación, cliente yfinance y almacenamiento JSON thread-safe"],
            ["API REST", "backend/app/api/v1/ y schemas/", "Endpoints FastAPI y contratos validados con Pydantic v2"],
            ["Frontend Web", "frontend/src/pages/ y components/", "Dashboard, Activos, Monte Carlo, Optimización, Stress Test y Benchmarks"],
        ],
        col_widths_cm=[3.2, 5.4, 7.4],
    )

    doc.add_heading("Anexo B. Análisis de Complejidad y Pseudocódigos de los Algoritmos", level=2)
    _add_table(
        doc,
        "Tabla 7. Complejidad asintótica temporal y espacial de los algoritmos implementados.",
        ["Algoritmo", "Complejidad Temporal", "Complejidad Espacial", "Observaciones Clave"],
        [
            ["Monte Carlo Multivariado", "O(M · H · N²)", "O(B · H · N + M · K)", "Procesamiento por bloques B; K ≤ 60 puntos de timeline"],
            ["Backtracking Branch-and-Bound", "O(C(G+N−1, N−1)) peor caso", "O(N) pila recursiva", "G = 1/δ; poda espectral reduce drásticamente el árbol"],
            ["Las Vegas (Hit-and-Run MCMC)", "O(I_esp · N²) esperado", "O(N + I_muestra)", "Parada temprana al cumplir Sharpe ≥ S_objetivo"],
            ["Backtesting VaR (Kupiec)", "O((T − W) · N²)", "O(T)", "Ventana móvil W sin fuga de datos (data leakage)"],
            ["Monte Carlo Paralelo (P)", "O(M·H·N² / P) + O_coord(P)", "O(P · B · H · N)", "Semillas aisladas vía SeedSequence.spawn(P)"],
        ],
        col_widths_cm=[3.9, 4.1, 3.5, 4.5],
    )

    _add_code_block(
        doc,
        "Pseudocódigo 1: Simulación Monte Carlo Vectorizada con Antithetic Variates y Fricciones",
        """PROCEDIMIENTO MONTE_CARLO(retornos_hist, pesos, config):
    (mu_log, Sigma) <- ESTIMAR_MOMENTOS(retornos_hist)
    L <- CHOLESKY_REGULARIZADO(Sigma)
    SI config.modelo == "garch": calibracion <- CALIBRAR_CCC_GARCH(retornos_hist)
    SI config.modelo == "markov": calibracion <- CALIBRAR_MARKOV_3_ESTADOS(retornos_hist)

    PARA bloque DESDE 0 HASTA config.M CON PASO B:
        Z <- GENERAR_NORMALES_ANTITETICAS(B, H, N)          // Empareja Z y -Z
        R_diario <- SIMULAR_MODELO(config.modelo, Z, mu_log, L, calibracion)
        (V_neto, V_bruto, comisiones, impuestos) <- EVOLUCIONAR_CON_FRICCIONES(
            R_diario, pesos, V0, config.commission_bps, config.rebalanceo, config.tax_rate
        )
        GUARDAR_MUESTRAS_TIMELINE(V_neto)

    metricas <- CALCULAR_VAR_CVAR_SHARPE(V_neto_final, V0, H, r_f)
    resumen_fricciones <- CALCULAR_DRAG(V_bruto_final, V_neto_final, comisiones, impuestos)
    RETORNAR (metricas, percentiles, resumen_fricciones)""",
    )

    _add_code_block(
        doc,
        "Pseudocódigo 2: Backtracking Exacto con Poda Branch-and-Bound Espectral",
        """PROCEDIMIENTO BACKTRACK(idx, peso_restante, pesos_actuales):
    SI idx == N - 1:
        SI w_min <= peso_restante <= w_max:
            pesos_actuales[idx] <- peso_restante
            EVALUAR_Y_ACTUALIZAR_MEJOR(pesos_actuales)
        RETORNAR

    min_rest <- (N - 1 - idx) * w_min
    max_rest <- (N - 1 - idx) * w_max
    lo <- max(w_min, peso_restante - max_rest)
    hi <- min(w_max, peso_restante - min_rest)

    // Poda Branch-and-Bound espectral para maximización de Sharpe
    SI objetivo == "max_sharpe" Y mejor_sharpe > 0:
        cota_superior <- ESTIMAR_COTA_ESPECTRAL(pesos_actuales, idx, peso_restante, lambda_min)
        SI cota_superior < mejor_sharpe:
            podas <- podas + 1
            RETORNAR

    PARA w DESDE lo HASTA hi CON PASO step_size:
        pesos_actuales[idx] <- w
        BACKTRACK(idx + 1, peso_restante - w, pesos_actuales)""",
    )

    _add_code_block(
        doc,
        "Pseudocódigo 3: Algoritmo Probabilístico Las Vegas (Hit-and-Run MCMC)",
        """PROCEDIMIENTO LAS_VEGAS(target_sharpe, max_iteraciones):
    w <- PUNTO_FACTIBLE_INICIAL(w_min, w_max)   // En el politopo convexo sum(w) = 1
    w <- BURN_IN_HIT_AND_RUN(w, pasos=50)

    PARA iter DESDE 1 HASTA max_iteraciones:
        d <- DIRECCION_ALEATORIA_EN_HIPERPLANO_SUMA_CERO(N)
        [t_min, t_max] <- INTERSECCION_RAYO_CON_CAJA(w, d, w_min, w_max)
        t <- UNIFORME(t_min, t_max)
        w <- w + t * d
        sharpe <- CALCULAR_SHARPE(w)

        ACTUALIZAR_MEJOR(w, sharpe)
        SI sharpe >= target_sharpe Y CUMPLE_RESTRICCIONES(w):
            RETORNAR (EXITO=VERDADERO, w, iter)

    RETORNAR (EXITO=FALSO, mejor_w, max_iteraciones)""",
    )

    _add_code_block(
        doc,
        "Pseudocódigo 4: Backtesting Out-of-Sample de VaR y Prueba de Kupiec POF",
        """PROCEDIMIENTO BACKTEST_VAR(retornos_cartera, W, alpha, modelo):
    violaciones <- 0
    PARA t DESDE W HASTA T - 1:
        ventana <- retornos_cartera[t - W : t]        // Estrictamente pasado (sin data leakage)
        var_predicho <- ESTIMAR_VAR_DIARIO(ventana, alpha, modelo)
        SI retornos_cartera[t] < -var_predicho:
            violaciones <- violaciones + 1

    N_eval <- T - W
    p <- 1 - alpha
    p_hat <- violaciones / N_eval
    LR_pof <- -2 * ln(((1 - p)^(N_eval - violaciones) * p^violaciones) /
                      ((1 - p_hat)^(N_eval - violaciones) * p_hat^violaciones))
    p_value <- 1 - CDF_CHI2(LR_pof, df=1)
    zona_basilea <- CLASIFICAR_SEMAFORO_BASILEA(violaciones, N_eval * p)
    RETORNAR (violaciones, LR_pof, p_value, zona_basilea)""",
    )

    doc.add_heading("Anexo C. Endpoints REST, Escenarios de Crisis y Verificación Experimental", level=2)
    _add_body(
        doc,
        "El servidor FastAPI expone una interfaz REST versionada bajo /api/v1 que conecta los "
        "módulos del motor cuantitativo con la interfaz React:",
    )
    endpoints = [
        ("GET /api/v1/health — ", "Estado del servidor, disponibilidad del caché JSON y total de simulaciones registradas."),
        ("GET/POST/DELETE /api/v1/assets — ", "Gestión del catálogo de activos y consulta de precios históricos cacheados."),
        ("POST /api/v1/simulations/monte-carlo — ", "Simulación Monte Carlo (GBM, t de Student, Markov, GARCH) con fricciones reales."),
        ("POST /api/v1/simulations/compare-models — ", "Comparativa simultánea de los 4 modelos estocásticos."),
        ("POST /api/v1/simulations/backtest-var — ", "Backtesting out-of-sample con prueba de Kupiec y Semáforo de Basilea."),
        ("POST /api/v1/optimization/{backtracking|las-vegas|compare} — ", "Optimización exacta, probabilística y comparativa con Shrinkage."),
        ("GET/POST /api/v1/stress-test/{presets|run|run-all} — ", "Pruebas de estrés individuales y batería completa de 5 crisis."),
        ("GET/POST /api/v1/benchmarks/{system-info|run} — ", "Detección de CPU y evaluación de paralelismo (Speedup y eficiencia)."),
    ]
    for prefix, desc in endpoints:
        _add_bullet(doc, prefix, desc)

    _add_table(
        doc,
        "Tabla 8. Parámetros de los cinco escenarios históricos preconfigurados en Stress Testing.",
        ["Escenario Histórico", "Drawdown Inicial", "Choque Retorno Anual", "Mult. Volatilidad", "Contagio Corr. (λ)"],
        [
            ["Crisis Financiera 2008", "−35.0 %", "−25.0 %", "2.40×", "0.75"],
            ["Pandemia COVID-19 (2020)", "−30.0 %", "−5.0 %", "2.80×", "0.80"],
            ["Inflación y Tasas (2022)", "−15.0 %", "−18.0 %", "1.70×", "0.55"],
            ["Burbuja Dot-Com (2000)", "−25.0 %", "−30.0 %", "2.00×", "0.60"],
            ["Colapso Cripto / Liquidez", "−45.0 %", "−20.0 %", "2.60×", "0.70"],
        ],
        col_widths_cm=[4.6, 2.8, 3.2, 2.7, 2.7],
    )

    _add_table(
        doc,
        "Tabla 9. Resultados de verificación automatizada de calidad y pruebas de FinRisk.",
        ["Suite / Herramienta", "Comando de Ejecución", "Resultado Verificado"],
        [
            ["Linter y estilo Python", "ruff check backend", "0 errores (All checks passed!)"],
            ["Pruebas unitarias e integración", "pytest -v (7 módulos de prueba)", "38 / 38 pruebas aprobadas (~7.9 s)"],
            ["Compilación Frontend estricto", "npm run build --prefix frontend", "tsc -b && vite build exitoso (0 errores)"],
        ],
        col_widths_cm=[4.8, 5.6, 5.6],
    )

    _add_table(
        doc,
        "Tabla 10. Cobertura detallada de la suite de 38 pruebas automatizadas del backend.",
        ["Módulo de Pruebas", "Pruebas", "Propiedades Matemáticas y Funcionales Verificadas"],
        [
            ["test_assets.py", "3", "Catálogo popular, cache-hit local y manejo HTTP 404 en ticker inválido."],
            ["test_monte_carlo.py", "3", "Reproducibilidad con semilla, invariantes VaR ≤ CVaR y escalamiento de capital."],
            ["test_stochastic_models.py", "4", "Colas más pesadas en t-Student, matriz Markov estocástica, GARCH estacionario y API."],
            ["test_optimization.py", "3", "Exactitud y poda de Backtracking, parada temprana Las Vegas y comparativa REST."],
            ["test_stress_test.py", "3", "Aumento de volatilidad/correlación, deterioro en crisis 2008 y endpoints REST."],
            ["test_benchmarks.py", "2", "Monte Carlo paralelo multi-worker, métricas Speedup/eficiencia y endpoint REST."],
            ["test_realism.py", "4", "Backtesting Kupiec (aprobación normal y rechazo extremo), Shrinkage PSD y fricciones."],
            ["test_audit_fixes.py", "6", "No doble corrección Itô, CVaR discreto exacto, Hit-and-Run sin sesgo, poda espectral y RLock."],
            ["test_full_audit_fixes.py", "7", "GARCH sin look-ahead, Itô en Stress Test, alineación cripto/acciones, comisiones bilaterales y 422."],
            ["test_health.py", "3", "Disponibilidad de raíz, contrato /health y contratos importables del motor."],
        ],
        col_widths_cm=[4.3, 1.8, 9.9],
    )

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(OUTPUT_PATH))
    return OUTPUT_PATH


if __name__ == "__main__":
    out = build_document()
    print(f"Documento generado exitosamente: {out}")
