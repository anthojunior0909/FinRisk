"""Generador de las dos guías de estudio y sustentación de FinRisk (para exportar a PDF).

Genera:
1) docs/.tmp_guides/glosario_finrisk_para_ninos.docx -> docs/glosario_finrisk_para_ninos.pdf
2) docs/.tmp_guides/guion_exposicion_finrisk.docx    -> docs/guion_exposicion_finrisk.pdf
"""

from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.enum.table import WD_ALIGN_VERTICAL, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Cm, Pt, RGBColor

ROOT_DIR = Path(__file__).resolve().parent
TMP_DIR = ROOT_DIR / ".tmp_guides"

NAVY = RGBColor(0x0F, 0x29, 0x4A)
EMERALD = RGBColor(0x0F, 0x76, 0x6E)
AMBER = RGBColor(0xB4, 0x53, 0x09)
DARK = RGBColor(0x1E, 0x29, 0x3B)
MUTED = RGBColor(0x64, 0x74, 0x8B)

NAVY_HEX = "0F294A"
EMERALD_HEX = "0F766E"
AMBER_HEX = "D97706"
SKY_HEX = "0284C7"
CARD_BG_HEX = "F8FAFC"
TIP_BG_HEX = "FFFBEB"
ACTION_BG_HEX = "ECFEFF"
BORDER_HEX = "CBD5E1"
ROW_ALT_HEX = "F1F5F9"


def _set_shading(cell, fill_hex: str) -> None:
    cell._tc.get_or_add_tcPr().append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="{fill_hex}"/>'))


def _set_margins(cell, top=80, bottom=80, left=130, right=130) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    mar = OxmlElement("w:tcMar")
    for side, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        n = OxmlElement(f"w:{side}")
        n.set(qn("w:w"), str(val))
        n.set(qn("w:type"), "dxa")
        mar.append(n)
    tc_pr.append(mar)


def _prevent_split(row) -> None:
    row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))


def _repeat_header(row) -> None:
    row._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))


def _add_page_number_field(paragraph) -> None:
    run = paragraph.add_run()
    run.font.name = "Calibri"
    run.font.size = Pt(9.5)
    run.font.color.rgb = MUTED
    for kind in ("begin", "instr", "separate", "end"):
        if kind == "instr":
            instr = OxmlElement("w:instrText")
            instr.set(qn("xml:space"), "preserve")
            instr.text = " PAGE "
            run._r.append(instr)
        else:
            fc = OxmlElement("w:fldChar")
            fc.set(qn("w:fldCharType"), kind)
            run._r.append(fc)


def _init_doc(header_title: str) -> Document:
    doc = Document()
    sec = doc.sections[0]
    sec.page_width = Cm(21.0)
    sec.page_height = Cm(29.7)
    sec.top_margin = Cm(2.0)
    sec.bottom_margin = Cm(2.0)
    sec.left_margin = Cm(2.0)
    sec.right_margin = Cm(2.0)
    sec.different_first_page_header_footer = True

    normal = doc.styles["Normal"]
    normal.font.name = "Calibri"
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = DARK
    normal.paragraph_format.line_spacing = 1.22
    normal.paragraph_format.space_after = Pt(5)

    for lvl, sz, col in (("Heading 1", 15, NAVY), ("Heading 2", 12.5, EMERALD), ("Heading 3", 11, NAVY)):
        st = doc.styles[lvl]
        st.font.name = "Calibri"
        st.font.size = Pt(sz)
        st.font.bold = True
        st.font.color.rgb = col
        st.paragraph_format.space_before = Pt(12)
        st.paragraph_format.space_after = Pt(4)
        st.paragraph_format.keep_with_next = True

    p_hdr = sec.header.paragraphs[0]
    p_hdr.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r_hdr = p_hdr.add_run(header_title)
    r_hdr.font.name = "Calibri"
    r_hdr.font.size = Pt(8.5)
    r_hdr.font.italic = True
    r_hdr.font.color.rgb = MUTED

    p_ftr = sec.footer.paragraphs[0]
    p_ftr.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r_pre = p_ftr.add_run("Página ")
    r_pre.font.name = "Calibri"
    r_pre.font.size = Pt(9.5)
    r_pre.font.color.rgb = MUTED
    _add_page_number_field(p_ftr)
    return doc


def _add_banner(doc: Document, badge: str, title: str, subtitle: str, author_line: str) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.cell(0, 0)
    cell.width = Cm(17.0)
    _set_shading(cell, NAVY_HEX)
    _set_margins(cell, top=180, bottom=180, left=200, right=200)
    _prevent_split(tbl.rows[0])

    p0 = cell.paragraphs[0]
    p0.paragraph_format.space_after = Pt(4)
    r0 = p0.add_run(badge.upper())
    r0.font.size = Pt(9)
    r0.font.bold = True
    r0.font.color.rgb = RGBColor(0x5E, 0xEA, 0xD4)

    p1 = cell.add_paragraph()
    p1.paragraph_format.space_after = Pt(5)
    r1 = p1.add_run(title)
    r1.font.size = Pt(18)
    r1.font.bold = True
    r1.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    p2 = cell.add_paragraph()
    p2.paragraph_format.space_after = Pt(6)
    r2 = p2.add_run(subtitle)
    r2.font.size = Pt(10.5)
    r2.font.color.rgb = RGBColor(0xCB, 0xD5, 0xE1)

    p3 = cell.add_paragraph()
    p3.paragraph_format.space_after = Pt(0)
    r3 = p3.add_run(author_line)
    r3.font.size = Pt(9.5)
    r3.font.italic = True
    r3.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)


def _add_table(doc: Document, headers: list[str], rows: list[list[str]], widths_cm: list[float]) -> None:
    tbl = doc.add_table(rows=len(rows) + 1, cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl._tbl.tblPr.append(
        parse_xml(
            f'<w:tblBorders {nsdecls("w")}>'
            f'  <w:top w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>'
            f'  <w:bottom w:val="single" w:sz="6" w:space="0" w:color="{NAVY_HEX}"/>'
            f'  <w:insideH w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>'
            f'  <w:left w:val="none"/><w:right w:val="none"/><w:insideV w:val="none"/>'
            f"</w:tblBorders>"
        )
    )
    hdr = tbl.rows[0]
    _repeat_header(hdr)
    _prevent_split(hdr)
    for idx, text in enumerate(headers):
        c = hdr.cells[idx]
        c.width = Cm(widths_cm[idx])
        c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
        _set_shading(c, NAVY_HEX)
        _set_margins(c, top=75, bottom=75, left=100, right=100)
        p = c.paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        r = p.add_run(text)
        r.font.size = Pt(9.5)
        r.font.bold = True
        r.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF)

    for r_idx, row_data in enumerate(rows):
        row = tbl.rows[r_idx + 1]
        _prevent_split(row)
        alt = r_idx % 2 == 1
        for c_idx, val in enumerate(row_data):
            c = row.cells[c_idx]
            c.width = Cm(widths_cm[c_idx])
            c.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            if alt:
                _set_shading(c, ROW_ALT_HEX)
            _set_margins(c, top=65, bottom=65, left=100, right=100)
            p = c.paragraphs[0]
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.12
            r = p.add_run(val)
            r.font.size = Pt(9.2)
            if c_idx == 0:
                r.font.bold = True

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)


def _add_term_card(doc: Document, term: str, simple: str, analogy: str, in_finrisk: str, accent_hex: str) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = tbl.cell(0, 0)
    c.width = Cm(17.0)
    _set_shading(c, CARD_BG_HEX)
    _set_margins(c, top=85, bottom=85, left=140, right=130)
    c._tc.get_or_add_tcPr().append(
        parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            f'  <w:left w:val="single" w:sz="18" w:space="0" w:color="{accent_hex}"/>'
            f'  <w:top w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>'
            f'  <w:bottom w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>'
            f'  <w:right w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>'
            f"</w:tcBorders>"
        )
    )
    _prevent_split(tbl.rows[0])

    p0 = c.paragraphs[0]
    p0.paragraph_format.space_after = Pt(3)
    r0 = p0.add_run(term)
    r0.font.size = Pt(11)
    r0.font.bold = True
    r0.font.color.rgb = NAVY

    for lbl, txt, lbl_col in (
        ("En palabras simples: ", simple, DARK),
        ("Analogía cotidiana: ", analogy, AMBER),
        ("En FinRisk sirve para: ", in_finrisk, EMERALD),
    ):
        p = c.add_paragraph()
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.line_spacing = 1.15
        rl = p.add_run(lbl)
        rl.font.size = Pt(9.8)
        rl.font.bold = True
        rl.font.color.rgb = lbl_col
        rt = p.add_run(txt)
        rt.font.size = Pt(9.8)

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(4)


# ==============================================================================
# PDF 1: GLOSARIO EXPLICADO COMO PARA UN NIÑO
# ==============================================================================
def build_glossary_docx() -> Path:
    doc = _init_doc("FinRisk Explicado Súper Fácil — Glosario de Términos Técnicos")
    _add_banner(
        doc,
        "Guía de Comprensión Rápida · FinRisk",
        "Todos los Términos Técnicos de FinRisk Explicados Como Para un Niño",
        "30 conceptos de algoritmos probabilísticos, finanzas cuantitativas y paralelismo traducidos a ejemplos de la vida diaria.",
        "Curso: Análisis y Diseño de Algoritmos · UNA Puno · Anthony Junior Quispe Cruz",
    )

    sections: list[tuple[str, str, list[tuple[str, str, str, str]]]] = [
        (
            "1. Algoritmos Probabilísticos (Las Reglas del Azar)",
            EMERALD_HEX,
            [
                (
                    "Algoritmo Determinista vs. Probabilístico",
                    "Un algoritmo determinista siempre sigue exactamente los mismos pasos; uno probabilístico lanza monedas o dados en medio del proceso para explorar caminos más rápido.",
                    "Determinista es seguir una receta exacta; probabilístico es probar distintos caminos con brújula y dados cuando el mapa es gigante.",
                    "Como el futuro de la bolsa no se puede adivinar con una fórmula fija, FinRisk usa el azar controlado para simular miles de futuros posibles.",
                ),
                (
                    "Método de Monte Carlo",
                    "Repetir un experimento al azar miles de veces y promediar los resultados para aproximar la respuesta real.",
                    "Lanzar 10,000 dardos a una diana con los ojos vendados: contando cuántos caen en el centro sabes qué tan grande es el centro.",
                    "Simula hasta 50,000 futuros posibles de tu dinero en 1 año y calcula cuánto podrías ganar o perder.",
                ),
                (
                    "Algoritmo Las Vegas",
                    "Un algoritmo que prueba opciones al azar, pero SOLO se detiene cuando encuentra una respuesta 100 % correcta que cumple tu meta.",
                    "Tienes un llavero con 1,000 llaves y pruebas al azar: no sabes si abrirás al intento 5 o al 500, pero cuando abre el candado, sabes seguro que es la llave correcta.",
                    "Busca combinaciones de inversión al azar hasta encontrar una cartera que supere el Ratio de Sharpe mínimo que pediste.",
                ),
                (
                    "Clases de Complejidad ZPP, RP y BPP",
                    "Son etiquetas académicas para clasificar qué tan rápido y seguro es un algoritmo que usa azar: ZPP nunca miente (Las Vegas), mientras RP y BPP terminan rápido con un margen tiny de error (Monte Carlo).",
                    "ZPP es un alumno que tarda un poco más pero siempre entrega la respuesta exacta; BPP entrega rapidísimo y acierta el 99 % de las veces.",
                    "Permite ubicar formalmente los algoritmos de FinRisk dentro de la teoría del curso de Análisis y Diseño de Algoritmos.",
                ),
                (
                    "Semilla Aleatoria (Seed y PCG64)",
                    "Es un número secreto inicial (por ejemplo, 42) que hace que la computadora genere siempre exactamente la misma secuencia de números 'aleatorios'.",
                    "Es como barajar un mazo de cartas siguiendo un código secreto: si usas el mismo código mañana, salen exactamente las mismas cartas.",
                    "Permite que el profesor o las pruebas automáticas repitan tu simulación y obtengan exactamente los mismos resultados al centavo.",
                ),
                (
                    "Convergencia O(1 / √M)",
                    "Regla matemática que dice que mientras más simulaciones (M) haces, más pequeño es el error, pero para reducir el error a la mitad necesitas 4 veces más simulaciones.",
                    "Si preguntas a 10 personas qué helado prefieren, puedes equivocarte; si preguntas a 40, tu error baja a la mitad; con 1,000, aciertas casi perfecto.",
                    "Justifica por qué FinRisk simula 10,000 escenarios en lugar de solo 50, logrando resultados estables sin depender de cuántos activos tengas.",
                ),
            ],
        ),
        (
            "2. Datos del Mercado y Modelos Estocásticos (Cómo se Mueve el Dinero)",
            SKY_HEX,
            [
                (
                    "Activo Financiero y Ticker",
                    "Un activo es algo en lo que puedes invertir (una acción de Apple, un fondo SPY o Bitcoin). El ticker es su apodo corto en la bolsa (AAPL, SPY, BTC-USD).",
                    "Es como el código o camiseta de un jugador en un equipo: en vez de decir 'Apple Inc.', dices 'AAPL'.",
                    "Con el ticker, FinRisk descarga los precios históricos reales desde Yahoo Finance y los guarda en tu computadora.",
                ),
                (
                    "Log-Retorno Diario",
                    "Es la forma matemática más limpia de medir cuánto subió o bajó un precio de ayer a hoy usando logaritmos.",
                    "Si subes 10 escalones y bajas 10 escalones, vuelves al inicio; los log-retornos permiten sumar días igual de fácil sin errores.",
                    "Todos los cálculos de Monte Carlo, GARCH y Markowitz trabajan con log-retornos porque se pueden sumar directamente día por día.",
                ),
                (
                    "Calendarios Mixtos (252 días vs. 365 días)",
                    "Las acciones solo abren de lunes a viernes (~252 días al año), mientras que las criptomonedas nunca cierran (365 días).",
                    "Dos corredores: uno descansa sábado y domingo y el otro corre todos los días. El lunes debemos medir todo lo que avanzó el corredor 24/7 desde el viernes, sin borrarle el fin de semana.",
                    "FinRisk alinea primero las fechas comunes de precios y luego calcula el cambio viernes→lunes, evitando perder casi el 29 % de la volatilidad de Bitcoin.",
                ),
                (
                    "Correlación y Descomposición de Cholesky",
                    "La correlación mide si dos activos suben y bajan juntos. Cholesky es la fórmula que 'conecta' los dados de cada activo para que se muevan coordinados como en la realidad.",
                    "Si llueve, sube la venta de paraguas y baja la de helados: no son independientes. Cholesky asegura que en la simulación las acciones tecnológicas también se muevan juntas.",
                    "Evita simular una cartera falsa donde Apple sube 10 % mientras Microsoft cae 10 % al azar; mantiene las correlaciones reales del mercado.",
                ),
                (
                    "Movimiento Browniano Geométrico (GBM) y Corrección de Itô",
                    "Es el modelo clásico que imagina que los precios se mueven como el polen flotando en el agua: con una tendencia promedio y sacudidas aleatorias en forma de campana normal. Itô es el pequeño ajuste matemático por la volatilidad.",
                    "Imagina un barquito en un mar con olas suaves y predecibles: sabes más o menos hacia dónde va y qué tan altas son las olas normales.",
                    "Es el modelo base de FinRisk. Además, auditamos el código para NO restar Itô dos veces (un error común que bajaba artificialmente las ganancias).",
                ),
                (
                    "Distribución t de Student (Colas Pesadas y grados de libertad ν)",
                    "Una campana más ancha en los extremos que acepta que los eventos extremos (caídas gigantes) ocurren mucho más seguido de lo que cree la campana normal.",
                    "El modelo normal cree que solo hay olas pequeñas; la t de Student sabe que aunque sean raros, existen tsunamis que pueden golpear el barco.",
                    "Muestra un riesgo extremo (CVaR 99 %) mucho más realista para activos volátiles como criptomonedas o acciones tecnológicas.",
                ),
                (
                    "Cadena de Markov de 3 Regímenes (Normal, Crisis, Recuperación)",
                    "Un modelo donde el mercado tiene 'estados de ánimo' y la probabilidad de pasar a otro estado mañana depende únicamente de cómo está hoy.",
                    "Como el pronóstico del clima: si hoy hay Sol es probable que mañana siga soleado; si hoy hay Tormenta, mañana puede seguir lloviendo antes de despejarse.",
                    "Simula caídas prolongadas seguidas de recuperación, en lugar de asumir que todos los días del año tienen el mismo clima financiero.",
                ),
                (
                    "CCC-GARCH(1,1) y Look-Ahead Bias",
                    "GARCH hace que la volatilidad cambie cada día según lo que pasó ayer. Look-ahead bias es 'hacer trampa mirando el futuro' al entrenar el modelo.",
                    "Como un terremoto: después del golpe fuerte no viene calma inmediata, vienen réplicas que van bajando poco a poco. Sin look-ahead significa predecir las réplicas usando solo lo que ya tembló ayer.",
                    "Captura rachas reales de nerviosismo del mercado; en nuestra auditoría corregimos el bucle para garantizar cero fuga del futuro.",
                ),
            ],
        ),
        (
            "3. Eficiencia y Realismo de Mercado",
            AMBER_HEX,
            [
                (
                    "Variables Antitéticas (Antithetic Variates: Z y −Z)",
                    "Truco matemático para reducir el ruido de la simulación: por cada escenario al azar (+Z) que inventas, creas inmediatamente su opuesto exacto (−Z).",
                    "Si pesas algo con una balanza ligeramente chueca hacia la izquierda y luego hacia la derecha, el promedio de ambas mediciones es mucho más exacto.",
                    "Hace que los resultados de Monte Carlo sean mucho más estables y precisos usando el mismo tiempo de computadora.",
                ),
                (
                    "Fricciones Reales (Comisiones en bps, Rebalanceo, Impuestos y Drag)",
                    "Los costos de la vida real que reducen tu ganancia: comisiones por comprar/vender (1 bps = 0.01 %), volver a equilibrar pesos cada mes/trimestre e impuestos al ganar dinero.",
                    "Es como la diferencia entre tu sueldo bruto y lo que realmente llega a tu bolsillo después de pasajes, descuentos e impuestos.",
                    "FinRisk compara cuánto tendrías 'en papel' (Mediana Bruta) vs. cuánto te queda realmente (Mediana Neta) y muestra el porcentaje perdido (Friction Drag).",
                ),
            ],
        ),
        (
            "4. Medición y Validación del Riesgo",
            NAVY_HEX,
            [
                (
                    "Volatilidad y Ratio de Sharpe",
                    "Volatilidad es cuánto 'salta' o tiembla un precio. El Ratio de Sharpe mide cuánta ganancia extra te da una inversión por cada unidad de susto (riesgo) que aguantas.",
                    "Dos montañas rusas te llevan al mismo destino, pero una te marea muchísimo y la otra es suave: la suave tiene mejor Ratio de Sharpe.",
                    "Sirve para comparar carteras y decidir cuál ofrece el mejor equilibrio entre ganar dinero y dormir tranquilo.",
                ),
                (
                    "VaR (Value at Risk) y CVaR (Expected Shortfall)",
                    "VaR 95 % dice: 'el 95 % de las veces no perderás más de X %'. CVaR dice: 'si ocurre ese peor 5 % de mala suerte, en promedio perderás Y %'.",
                    "VaR es la altura del muro de contención que detiene el 95 % de las lluvias. CVaR es cuánta agua entra en promedio cuando una tormenta logra pasar por encima del muro.",
                    "FinRisk calcula ambos (incluyendo CVaR exacto discreto) para que no te confíes solo en el muro y sepas qué tan grave puede ser una caída extrema.",
                ),
                (
                    "Backtesting Out-of-Sample y Data Leakage",
                    "Probar si tu modelo habría funcionado en el pasado usando SOLO datos anteriores al día que intentas predecir (sin hacer trampa mirando datos posteriores, que se llama data leakage).",
                    "Es como estudiar para un examen con exámenes viejos sin ver las respuestas del examen de hoy: si apruebas así, tu método de verdad funciona.",
                    "Cada día del pasado, FinRisk usa los últimos 60 días para predecir el riesgo de mañana y verifica si el mercado real rompió o no ese límite.",
                ),
                (
                    "Prueba de Kupiec (POF) y Semáforo de Basilea",
                    "Kupiec es un examen estadístico que cuenta cuántas veces falló tu VaR y decide si fue mala suerte normal o si tu modelo está mal calibrado. Basilea lo pinta como un semáforo: Verde, Amarillo o Rojo.",
                    "Si tu alarma de lluvia debería sonar 5 de cada 100 días y sonó 25 veces, el semáforo se pone en Rojo: tu pronóstico está roto.",
                    "Le da validez científica a FinRisk para demostrar objetivamente si el riesgo estimado es confiable o subestima las pérdidas.",
                ),
            ],
        ),
        (
            "5. Optimización de Carteras y Crisis Financieras",
            EMERALD_HEX,
            [
                (
                    "Teoría de Markowitz y Frontera Eficiente",
                    "Método clásico para repartir tu dinero entre varios activos buscando la mejor combinación posible de ganancia con el menor riesgo.",
                    "Es el principio de 'no pongas todos los huevos en la misma canasta', pero calculado con precisión matemática para elegir el tamaño exacto de cada canasta.",
                    "FinRisk dibuja la nube de carteras posibles y resalta la frontera eficiente (las mejores combinaciones posibles).",
                ),
                (
                    "Shrinkage (James–Stein y Ledoit–Wolf)",
                    "Técnica estadística que 'encoge' ligeramente los números extremos del pasado hacia el promedio para evitar confiar ciegamente en que el activo que más subió el año pasado repetirá lo mismo.",
                    "Si un jugador metió 5 goles en un solo partido, no asumes que meterá 5 goles todos los partidos del año; ajustas tu expectativa un poco hacia su promedio normal.",
                    "Evita que Markowitz meta todo tu dinero en un solo activo que tuvo suerte temporal, generando carteras más equilibradas.",
                ),
                (
                    "Backtracking con Poda Branch-and-Bound Espectral",
                    "Algoritmo que busca la mejor cartera exacta probando combinaciones en un árbol, pero descarta ramas enteras antes de explorarlas si demuestra matemáticamente (usando λ_min) que nunca ganarán al mejor resultado actual.",
                    "Como buscar el tesoro más alto en un laberinto: si un cartel en la entrada de un pasillo dice 'aquí adentro nada supera lo que ya tienes', cierras ese pasillo sin caminarlo.",
                    "Encuentra el óptimo exacto sobre la malla discretizada en mucho menos tiempo que la fuerza bruta.",
                ),
                (
                    "Hit-and-Run MCMC y Politopo Convexo",
                    "El politopo es la 'zona permitida' donde los pesos suman 100 % y respetan mínimos y máximos. Hit-and-Run es un explorador que da saltos aleatorios uniformes dentro de esa zona sin quedarse pegado a las paredes.",
                    "Imagina un parque cercado: en vez de caminar pegado a la reja, el explorador elige una dirección al azar y salta a cualquier punto válido dentro del parque.",
                    "Es el motor interno del algoritmo Las Vegas en FinRisk para explorar millones de carteras válidas de forma justa y rápida.",
                ),
                (
                    "Stress Testing, Contagio (λ) y Common Random Numbers (CRN)",
                    "Stress Testing simula qué pasaría con tu cartera si mañana ocurriera una crisis como 2008 o COVID-19. Contagio (λ) hace que todo caiga junto. CRN usa los mismos números aleatorios en el escenario normal y en la crisis.",
                    "Es como una prueba de choque (crash test) para autos: pruebas el mismo muñeco en la misma pista, primero en día normal y luego en tormenta extrema, para medir exactamente el daño del choque.",
                    "Evalúa 5 crisis históricas reales comparando tu cartera normal vs. estresada sin ruido aleatorio extra.",
                ),
            ],
        ),
        (
            "6. Paralelismo e Ingeniería del Sistema",
            SKY_HEX,
            [
                (
                    "Paralelismo Multi-Núcleo (Threads vs. Processes y GIL)",
                    "Dividir un trabajo pesado entre varios cerebros (núcleos) de tu CPU al mismo tiempo. En Python, el GIL es un semáforo interno que NumPy libera cuando hace cálculos matemáticos pesados en C.",
                    "En vez de que 1 cocinero pique 10,000 papas, pones 4 cocineros a picar 2,500 cada uno al mismo tiempo.",
                    "Permite comparar en vivo cuánto más rápido corre Monte Carlo con 1, 2, 4 u 8 trabajadores.",
                ),
                (
                    "SeedSequence.spawn(P)",
                    "Herramienta de NumPy que reparte semillas aleatorias 100 % independientes a cada núcleo de CPU.",
                    "Si 4 niños lanzan dados en paralelo, te aseguras de que no estén copiándose exactamente la misma secuencia de números.",
                    "Garantiza que las simulaciones paralelas sean estadísticamente independientes y reproducibles.",
                ),
                (
                    "Speedup, Eficiencia y Ley de Amdahl",
                    "Speedup es cuántas veces más rápido fue tu programa en paralelo. La Ley de Amdahl explica que si una parte del trabajo NO se puede dividir (por ejemplo, juntar los resultados al final), esa parte pone un techo máximo a la velocidad.",
                    "Puedes abrir 4 cajas rápidas en un supermercado, pero si todos tienen que salir por una sola puerta angosta al final, nunca saldrás 4 veces más rápido.",
                    "El módulo de Benchmarks grafica tu Speedup real frente al ideal lineal y demuestra la Ley de Amdahl en tu propia laptop.",
                ),
                (
                    "API REST, FastAPI y Pydantic v2",
                    "Es el 'mesero' digital entre la pantalla web (React) y el cerebro matemático (Python). Pydantic es el portero que revisa que nadie envíe datos imposibles (como pesos negativos o capital cero).",
                    "Tú haces un pedido en la mesa (Frontend), el portero verifica que el pedido sea válido (Pydantic) y el mesero lo lleva a la cocina (FastAPI + NumPy).",
                    "Permite que toda la interfaz web sea rápida, segura y muestre mensajes claros si alguien escribe un dato inválido.",
                ),
                (
                    "Caché Local JSON Atómico (LocalJSONStore + RLock)",
                    "Guarda los precios descargados en archivos JSON dentro de tu disco duro usando un candado (RLock) y guardado atómico para que dos peticiones simultáneas nunca rompan un archivo.",
                    "En lugar de ir a la biblioteca cada vez que necesitas un dato, lo anotas en tu cuaderno personal y le pones llave para que nadie borre mientras escribes.",
                    "Elimina la necesidad de instalar MySQL o Docker, hace que el proyecto funcione al instante en cualquier PC y evita bloqueos de Yahoo Finance.",
                ),
            ],
        ),
    ]

    for sec_title, accent, items in sections:
        doc.add_heading(sec_title, level=1)
        for term, simple, analogy, in_finrisk in items:
            _add_term_card(doc, term, simple, analogy, in_finrisk, accent)

    doc.add_page_break()
    doc.add_heading("Chuleta Final: Respuestas en 1 Sola Frase (Para Repaso Exprés)", level=1)
    _add_table(
        doc,
        ["Si te preguntan...", "Responde en 1 frase clara"],
        [
            ["¿Qué es Monte Carlo?", "Simular miles de escenarios al azar para aproximar el riesgo futuro con precisión O(1/√M)."],
            ["¿Qué es Las Vegas?", "Buscar al azar hasta hallar una cartera 100 % válida que supere el Sharpe objetivo."],
            ["¿Diferencia entre VaR y CVaR?", "VaR es el límite donde empieza el peor 5 %; CVaR es la pérdida promedio dentro de ese peor 5 %."],
            ["¿Qué hace la prueba de Kupiec?", "Comprueba históricamente, sin mirar el futuro, si el VaR falló las veces esperadas o falló de más."],
            ["¿Para qué sirve Shrinkage?", "Encoge retornos y covarianzas extremas hacia el promedio para estabilizar Markowitz."],
            ["¿Qué poda usa Backtracking?", "Branch-and-Bound espectral usando el menor autovalor λ_min(Σ) para descartar ramas subóptimas."],
            ["¿Por qué Hit-and-Run MCMC?", "Porque muestrea uniformemente dentro de los límites [w_min, w_max] sin amontonarse en los bordes."],
            ["¿Por qué GARCH y no solo GBM?", "Porque en la vida real la volatilidad viene en rachas (terremoto y réplicas), no es constante."],
            ["¿Qué dice la Ley de Amdahl?", "La parte secuencial que no se puede paralelizar limita la aceleración máxima aunque agregues núcleos."],
            ["¿Por qué JSON en vez de MySQL?", "Aligera el despliegue sin servidores SQL ni Docker, con seguridad concurrente vía RLock y escritura atómica."],
        ],
        [4.8, 12.2],
    )

    TMP_DIR.mkdir(parents=True, exist_ok=True)
    out = TMP_DIR / "glosario_finrisk_para_ninos.docx"
    doc.save(str(out))
    return out


# ==============================================================================
# PDF 2: GUIÓN COMPLETO DE EXPOSICIÓN + DEFENSA DEL INFORME
# ==============================================================================
def _add_slide_script_card(
    doc: Document,
    slide_header: str,
    duration: str,
    goal: str,
    screen_action: str,
    spoken: str,
    bridge: str,
) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    c = tbl.cell(0, 0)
    c.width = Cm(17.0)
    _set_shading(c, CARD_BG_HEX)
    _set_margins(c, top=85, bottom=85, left=140, right=130)
    c._tc.get_or_add_tcPr().append(
        parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            f'  <w:left w:val="single" w:sz="18" w:space="0" w:color="{NAVY_HEX}"/>'
            f'  <w:top w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>'
            f'  <w:bottom w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>'
            f'  <w:right w:val="single" w:sz="4" w:space="0" w:color="{BORDER_HEX}"/>'
            f"</w:tcBorders>"
        )
    )
    _prevent_split(tbl.rows[0])

    p0 = c.paragraphs[0]
    p0.paragraph_format.space_after = Pt(3)
    r0 = p0.add_run(f"{slide_header}   ")
    r0.font.size = Pt(11)
    r0.font.bold = True
    r0.font.color.rgb = NAVY
    rt = p0.add_run(f"[⏱ {duration}]")
    rt.font.size = Pt(9.5)
    rt.font.bold = True
    rt.font.color.rgb = EMERALD

    p_goal = c.add_paragraph()
    p_goal.paragraph_format.space_after = Pt(3)
    rg1 = p_goal.add_run("Objetivo: ")
    rg1.font.size = Pt(9.5)
    rg1.font.bold = True
    rg1.font.color.rgb = MUTED
    rg2 = p_goal.add_run(goal)
    rg2.font.size = Pt(9.5)
    rg2.font.italic = True
    rg2.font.color.rgb = MUTED

    p_act = c.add_paragraph()
    p_act.paragraph_format.space_after = Pt(4)
    ra1 = p_act.add_run("En pantalla (Acción): ")
    ra1.font.size = Pt(9.6)
    ra1.font.bold = True
    ra1.font.color.rgb = RGBColor(0x03, 0x69, 0xA1)
    ra2 = p_act.add_run(screen_action)
    ra2.font.size = Pt(9.6)

    p_say = c.add_paragraph()
    p_say.paragraph_format.space_after = Pt(4)
    p_say.paragraph_format.line_spacing = 1.2
    rs1 = p_say.add_run("Qué decir: ")
    rs1.font.size = Pt(10)
    rs1.font.bold = True
    rs1.font.color.rgb = NAVY
    rs2 = p_say.add_run(f"«{spoken}»")
    rs2.font.size = Pt(10)

    p_br = c.add_paragraph()
    p_br.paragraph_format.space_after = Pt(0)
    rb1 = p_br.add_run("Puente a la siguiente: ")
    rb1.font.size = Pt(9.4)
    rb1.font.bold = True
    rb1.font.color.rgb = AMBER
    rb2 = p_br.add_run(bridge)
    rb2.font.size = Pt(9.4)
    rb2.font.italic = True

    sp = doc.add_paragraph()
    sp.paragraph_format.space_after = Pt(5)


def build_script_docx() -> Path:
    doc = _init_doc("Guión Completo de Exposición y Defensa del Informe — FinRisk")
    _add_banner(
        doc,
        "Guión de Orador + Defensa Técnica del Informe · FinRisk",
        "Guión Completo para Exponer con la Presentación Interactiva y Defender el Informe",
        "Incluye libreto paso a paso (Slides 01–20), clics exactos, mapa de las 4 referencias, ubicación exacta en código Python de cada pseudocódigo y 16 preguntas de defensa.",
        "Presentador: Anthony Junior Quispe Cruz · Docente: Ing. Ubaldo Mamani Allca · UNA Puno 2026-II",
    )

    # --- SECCIÓN 1: FICHA DE CONTROL ---
    doc.add_heading("1. Preparación Rápida y Controles de la Presentación Interactiva", level=1)
    _add_table(
        doc,
        ["Atajo / Control", "Acción en la Presentación", "Cuándo usarlo en tu exposición"],
        [
            ["→ / ← / Espacio", "Volar a la siguiente / anterior estación", "Avance normal entre las 20 estaciones del lienzo espacial."],
            ["M  o  botón ✦ Mapa", "Zoom-out al Mapa Completo (6 Islas)", "Al iniciar (Slide 1) o al cerrar para mostrar la visión global del proyecto."],
            ["C", "Reencuadrar estación actual al 100 %", "Si hiciste zoom manual con la rueda del mouse y quieres volver al centro."],
            ["R  o  ↻ Animar", "Repetir animación HyperFrames", "Si quieres volver a mostrar un conteo o una analogía animada."],
            ["💡 Analogía / 📐 Técnica", "Cambiar vista del diagrama (8 slides)", "Empieza explicando con la analogía; cambia a Técnica si el docente pide la gráfica formal."],
            ["F  /  H", "Pantalla completa / Ocultar barra", "Presiona F antes de empezar para proyectar sin barras del navegador."],
        ],
        [4.0, 5.2, 7.8],
    )
    p_tip = doc.add_paragraph()
    r_tip = p_tip.add_run(
        "Tiempo total estimado: 13 a 14 minutos de exposición fluida (dejando 3 a 5 minutos para preguntas o demo rápida en http://localhost:5173). "
        "Consejo de oro: mira al docente y al público, NO leas la pantalla; las preguntas-título y las analogías animadas trabajan a tu favor."
    )
    r_tip.font.italic = True
    r_tip.font.color.rgb = EMERALD

    # --- SECCIÓN 2: GUIÓN DIAPOSITIVA POR DIAPOSITIVA ---
    doc.add_heading("2. Guión Paso a Paso (20 Estaciones en 6 Islas Espaciales)", level=1)

    slides_script = [
        (
            "Slide 01 · Portada — FinRisk: Riesgo Financiero Probabilístico",
            "0:35",
            "Presentación institucional y gancho inicial.",
            "Proyecta en pantalla completa (F). Deja girar suavemente la escena 3D de fondo.",
            "Buenas tardes ingeniero Ubaldo Mamani y compañeros. Soy Anthony Junior Quispe Cruz, del quinto semestre de Ingeniería de Sistemas. Hoy presento FinRisk, una plataforma web de simulación de inversiones y análisis probabilístico de riesgo financiero desarrollada para el curso de Análisis y Diseño de Algoritmos, donde llevamos Monte Carlo, Las Vegas, Backtracking con poda y paralelismo a datos reales de mercado.",
            "Empecemos viendo qué propone exactamente FinRisk frente a la incertidumbre del mercado. (Presiona →)",
        ),
        (
            "Slide 02 · ¿Qué propone FinRisk frente a la incertidumbre financiera?",
            "0:40",
            "Resumir la propuesta de valor en 4 pilares claros.",
            "Deja que suban los contadores KPI (20, 24, 4, 38/38).",
            "En una sola vista, FinRisk integra cuatro pilares: primero, simulamos miles de escenarios futuros con cuatro modelos estocásticos; segundo, validamos históricamente si nuestras predicciones de riesgo aciertan; tercero, optimizamos carteras comparando búsqueda exacta frente a algoritmos Las Vegas; y cuarto, medimos cuánto acelera todo esto al paralelizarlo en múltiples núcleos, respaldado por 38 pruebas automatizadas.",
            "Pero, ¿por qué tuvimos que recurrir a algoritmos probabilísticos y no a fórmulas clásicas? (Presiona →)",
        ),
        (
            "Slide 03 · ¿Por qué fallan los métodos deterministas en carteras reales?",
            "0:45",
            "Justificar el problema algorítmico y financiero.",
            "Señala las tres limitaciones (intratabilidad analítica, explosión combinatoria y falta de validación).",
            "Porque en el mundo real hay dos paredes matemáticas. Primera: cuando combinas varios activos con comisiones, rebalanceo y volatilidad cambiante, no existe una fórmula cerrada que te diga exactamente cuánto ganarás o perderás. Segunda: si quieres probar todas las formas posibles de repartir tu dinero en pasos de 5 %, las combinaciones explotan exponencialmente conforme agregas activos. Ahí es donde los algoritmos probabilísticos y la poda son indispensables.",
            "Con este problema claro, definimos nuestro objetivo general y cinco objetivos específicos. (Presiona →)",
        ),
        (
            "Slide 04 · ¿Qué objetivos resuelve FinRisk y cuál es su alcance real?",
            "0:40",
            "Mostrar claridad metodológica y honestidad sobre el alcance.",
            "Recorre visualmente los 5 objetivos y destaca el cuadro de alcance.",
            "Nuestro objetivo general fue construir y verificar un simulador probabilístico completo sobre datos reales. Esto se divide en cinco objetivos: ingesta y alineación de datos reales, simulación Monte Carlo multi-modelo con fricciones, validación estadística del riesgo, optimización comparativa y pruebas de estrés con benchmarks paralelos. Es importante aclarar el alcance: FinRisk es una herramienta académica y de apoyo a la decisión; no ejecuta órdenes automáticas en brókers.",
            "Ahora saltamos a la Isla 2 para ver el corazón algorítmico del curso. (Presiona →)",
        ),
        (
            "Slide 05 · ¿Cuándo conviene usar Monte Carlo y cuándo Las Vegas?",
            "0:55",
            "Contrastar los dos paradigmas probabilísticos con la analogía animada.",
            "Inicia en 💡 Analogía Animada (Dardos vs. Llaves). Si el docente pregunta por convergencia, haz clic en 📐 Vista Técnica.",
            "Esta es la distinción clave del curso. En la animación de la izquierda, Monte Carlo es como lanzar miles de dardos a una diana: el tiempo es fijo y mientras más dardos lanzas, más exacta es tu estimación, reduciendo el error como 1 entre la raíz de M. A la derecha, Las Vegas es como probar llaves en un candado: no sabes cuántos intentos tomará, pero cuando abre, tienes garantía del 100 % de que es una solución correcta. En FinRisk usamos Monte Carlo para simular escenarios y Las Vegas para buscar carteras que superen un Sharpe objetivo.",
            "Antes de simular, tuvimos que resolver un problema sutil con los datos reales. (Presiona →)",
        ),
        (
            "Slide 06 · ¿Cómo alinear acciones y criptomonedas sin perder varianza?",
            "0:45",
            "Mostrar rigor en preprocesamiento de datos (252d vs 365d).",
            "Deja correr la analogía de los dos corredores (Oficina vs. 24/7). Opcional: alterna a 📐 Vista Técnica.",
            "Cuando mezclas acciones como Apple, que solo abren de lunes a viernes, con Bitcoin, que cotiza los 365 días, un error común es calcular retornos diarios y luego borrar sábado y domingo. Como ven en la animación de los dos corredores, eso le borraría casi el 29 % de movimiento real a Bitcoin. En FinRisk primero alineamos los precios en fechas comunes y recién ahí calculamos el log-retorno lunes contra viernes, integrando todo el fin de semana, y conectamos las correlaciones con la descomposición de Cholesky.",
            "Con los datos bien alineados, pasamos a la Isla 3: nuestros cuatro modelos estocásticos. (Presiona →)",
        ),
        (
            "Slide 07 · ¿Por qué GBM subestima las caídas extremas frente a t de Student?",
            "0:45",
            "Explicar colas pesadas con la analogía del barco y la ola gigante.",
            "Muestra la analogía animada del barco en mar calmo vs. ola gigante (tsunami).",
            "El modelo clásico GBM asume que los retornos siguen una campana normal, como un mar con olas suaves y predecibles. Además, en nuestra auditoría verificamos que no se aplique una doble corrección de Itô. Sin embargo, el mercado real tiene 'cisnes negros': la distribución t de Student multivariada introduce colas pesadas, como esa ola gigante roja que ven en pantalla, capturando caídas extremas que GBM casi ignora.",
            "Pero las crisis no duran solo un día; tienen memoria de estado. (Presiona →)",
        ),
        (
            "Slide 08 · ¿Cómo simulan las Cadenas de Markov el paso a una crisis?",
            "0:45",
            "Explicar regímenes de mercado con el pronóstico del clima.",
            "Deja correr la animación del clima (☀️ Sol → ⛈️ Tormenta → 🌤️ Despeje). Si te piden la matriz P, clic en 📐 Vista Técnica.",
            "Para modelar periodos prolongados de caída y rebote usamos una Cadena de Markov de tres estados. La analogía perfecta es el clima: si hoy hay sol, mañana probablemente siga soleado; si entramos en tormenta —es decir, Crisis— la volatilidad se mantiene alta varios días antes de pasar a Despeje o Recuperación. Calibramos la matriz de transición con suavizado de Laplace para evitar estados atrapados.",
            "Y además del régimen, ¿qué pasa con las réplicas de volatilidad día a día? (Presiona →)",
        ),
        (
            "Slide 09 · ¿Cómo captura CCC-GARCH(1,1) las rachas de volatilidad sin sesgo?",
            "0:55",
            "Demostrar GARCH con el sismógrafo y el comparador interactivo de 4 modelos.",
            "Señala el sismógrafo animado (terremoto y réplicas). Luego haz clic en los botones superiores: GBM → t-Student → CCC-GARCH(1,1) para que el público vea subir el CVaR 99 % en el abanico.",
            "GARCH funciona como un sismógrafo: tras un terremoto fuerte en el mercado, el suelo no se calma de golpe; vienen réplicas decrecientes hasta regresar a la calma normal. Algo clave que auditamos en nuestro código fue eliminar el sesgo look-ahead: la varianza de hoy se calcula estrictamente con el error de ayer. Si comparamos aquí arriba GBM frente a t-Student y CCC-GARCH, vemos cómo el riesgo extremo CVaR 99 % sube drásticamente al incorporar realismo estocástico.",
            "Ahora bien, ¿cómo hacemos estas simulaciones más precisas y realistas en costos? (Presiona →)",
        ),
        (
            "Slide 10 · ¿Cómo reducir la varianza y medir el costo real de invertir?",
            "0:45",
            "Explicar Antithetic Variates y demostrar el simulador de fricciones.",
            "Haz clic en 'Sin rebalanceo' → 'Trimestral' → 'Mensual' para mostrar cómo cambia el Friction Drag.",
            "Usamos dos mejoras. Primero, Variables Antitéticas: por cada escenario +Z generamos su espejo −Z, cancelando ruido aleatorio y reduciendo la varianza sin duplicar trabajo. Segundo, modelamos la vida real: comisiones bilaterales por comprar y vender en cada rebalanceo, más impuestos sobre ganancias. Como ven al cambiar a rebalanceo mensual, operar más seguido eleva las comisiones y el arrastre neto sobre la riqueza final.",
            "Entramos ahora a la Isla 4: cómo medimos y validamos el riesgo. (Presiona →)",
        ),
        (
            "Slide 11 · ¿Por qué el VaR no basta y necesitamos el CVaR exacto?",
            "0:45",
            "Explicar VaR vs CVaR con la analogía del muro y el agua que rebalsa.",
            "Deja correr la analogía del Dique. Luego haz clic en '99 %' para mostrar el histograma técnico de cola.",
            "El VaR al 95 % es como la altura de un muro de contención que detiene el 95 % de las lluvias normales. Pero el VaR no te dice qué tan grave es la inundación cuando una tormenta supera ese muro. Por eso calculamos el CVaR exacto discreto: mide el promedio de pérdida dentro de ese peor 5 % o 1 % de escenarios extremos, siendo una medida coherente de riesgo.",
            "Pero, ¿cómo sabemos si nuestro modelo de VaR realmente habría acertado en el pasado? (Presiona →)",
        ),
        (
            "Slide 12 · ¿Cómo validar históricamente si nuestro modelo de VaR acierta?",
            "0:45",
            "Demostrar backtesting sin data leakage con Kupiec y Basilea.",
            "Mueve el slider de violaciones (ej. de 10 a 22) para que el Semáforo de Basilea pase de Verde a Amarillo y Rojo en vivo.",
            "Aplicamos backtesting out-of-sample con una ventana móvil de 60 días: cada día estimamos el VaR mirando únicamente hacia atrás, con cero data leakage. La prueba de razón de verosimilitud de Kupiec compara las fallas reales contra las esperadas. Miren cómo al subir las excepciones en el simulador, el estadístico LR se dispara y el Semáforo de Basilea pasa automáticamente de Zona Verde a Zona Roja, alertando que el modelo está mal calibrado.",
            "Ya sabemos medir y validar el riesgo; ahora vamos a la Isla 5: cómo elegir los mejores pesos de cartera. (Presiona →)",
        ),
        (
            "Slide 13 · ¿Cómo evitar que Markowitz sobrepondere rachas pasajeras?",
            "0:40",
            "Explicar Markowitz + Shrinkage (James–Stein y Ledoit–Wolf).",
            "Señala las dos fronteras animadas (punteada ruidosa vs. verde estabilizada con Shrinkage).",
            "Markowitz busca la combinación de pesos que maximiza el Ratio de Sharpe en la frontera eficiente. El problema clásico es que si un activo subió mucho el último año por suerte, Markowitz le asigna casi todo el capital. Para evitarlo integramos Shrinkage: contraemos los retornos extremos con James–Stein y la covarianza con Ledoit–Wolf, logrando carteras más estables y diversificadas.",
            "Ahora viene la gran comparación algorítmica de optimización. (Presiona →)",
        ),
        (
            "Slide 14 · ¿Búsqueda exacta con poda o muestreo Las Vegas Hit-and-Run?",
            "0:55",
            "Contrastar Backtracking espectral vs Las Vegas Hit-and-Run con la analogía del laberinto y el parque.",
            "Inicia en 💡 Analogía Animada (Laberinto vs. Parque). Cambia el número de activos N en el simulador interactivo para mostrar la explosión combinatoria.",
            "Para resolver Markowitz comparamos dos algoritmos. Backtracking con poda Branch-and-Bound espectral es como recorrer un laberinto cerrando pasillos enteros con una X roja antes de entrar si nuestra cota con λ_min prueba que no pueden mejorar el mejor Sharpe. Garantiza el óptimo exacto, pero al subir el número de activos N el árbol explota. En cambio, Las Vegas con Hit-and-Run MCMC es como un explorador saltando uniformemente dentro de un parque vallado hasta encontrar una vista que supere la meta: escala muchísimo mejor en dimensiones altas.",
            "Y una vez optimizada la cartera, ¿resistiría una crisis real como la del 2008? (Presiona →)",
        ),
        (
            "Slide 15 · ¿Qué ocurre con la cartera cuando todas las correlaciones colapsan?",
            "0:45",
            "Demostrar Stress Testing, contagio λ y CRN.",
            "Haz clic en 'Crisis 2008' y luego en 'COVID-19 2020' para mostrar el cambio en la matriz de calor de correlaciones.",
            "En una crisis severa ocurre el contagio financiero: activos que normalmente no se movían juntos empiezan a caer al mismo tiempo y sus correlaciones se acercan a 1. En FinRisk aplicamos cinco crisis históricas con Números Aleatorios Comunes para aislar el impacto puro de la crisis, e incorporamos la corrección de Itô/Jensen para que multiplicar la volatilidad nunca infle falsamente el retorno esperado.",
            "Finalmente volamos a la Isla 6: paralelismo, arquitectura, pseudocódigos y conclusiones. (Presiona →)",
        ),
        (
            "Slide 16 · ¿Cuánto acelera el paralelismo multi-núcleo bajo la Ley de Amdahl?",
            "0:50",
            "Explicar paralelismo con la analogía de las cajas de supermercado y el slider de Amdahl.",
            "Inicia en 💡 Analogía (4 cajas vs. 1 puerta). Mueve el slider de fracción paralelizable f para mostrar cómo cambia la curva de Speedup.",
            "Monte Carlo es ideal para paralelizar porque cada trayectoria es independiente y repartimos semillas aisladas con SeedSequence.spawn. Pero, ¿por qué con 4 núcleos no vamos exactamente 4 veces más rápido? La analogía lo explica perfecto: puedes abrir 4 cajas rápidas en el supermercado, pero si al final todos salen por una sola puerta —la agregación secuencial (1 − f)— esa puerta pone el techo máximo predicho por la Ley de Amdahl.",
            "Veamos cómo se organiza todo esto a nivel de arquitectura de software. (Presiona →)",
        ),
        (
            "Slide 17 · ¿Cómo se articula la arquitectura de 4 capas y su caché concurrente?",
            "0:40",
            "Mostrar desacoplamiento limpio sin SQL ni Docker.",
            "Señala el paquete animado recorriendo las 4 capas (Frontend → FastAPI → NumPy → LocalJSONStore).",
            "Diseñamos FinRisk en cuatro capas desacopladas: interfaz en React y TypeScript, API REST con FastAPI y validación estricta en Pydantic v2, motor científico puro en NumPy y SciPy, y un caché local en JSON protegido con RLock y escritura atómica. Esto elimina dependencias pesadas de bases de datos SQL o Docker y permite probar todo el motor matemático de forma aislada.",
            "En la siguiente estación resumimos los nueve módulos y su complejidad Big-O. (Presiona →)",
        ),
        (
            "Slide 18 · ¿Qué complejidad temporal y espacial tiene cada algoritmo?",
            "0:35",
            "Destacar el análisis asintótico exigido en ADA.",
            "Señala brevemente la tabla de complejidad Big-O (Monte Carlo O(M·H·N²), Backtracking combinatorio, Las Vegas esperado).",
            "Aquí sintetizamos los nueve módulos del motor y su complejidad asintótica: Monte Carlo corre en O(M·H·N²) por bloques controlando memoria; Backtracking tiene peor caso combinatorio mitigado por la poda espectral; Las Vegas depende de las iteraciones esperadas hasta alcanzar el Sharpe objetivo; y el paralelismo divide la carga principal entre P trabajadores más la sobrecarga secuencial.",
            "Si desean ver el detalle algorítmico, aquí tenemos la traza paso a paso de los cuatro pseudocódigos. (Presiona →)",
        ),
        (
            "Slide 19 · ¿Cómo se ejecutan paso a paso los 4 algoritmos centrales?",
            "0:35",
            "Mostrar trazabilidad entre pseudocódigo del informe y ejecución.",
            "Haz clic brevemente en la pestaña 'Backtracking' o 'Las Vegas' para mostrar el resaltado paso a paso.",
            "En esta estación podemos recorrer línea por línea los cuatro pseudocódigos del Anexo B del informe: Monte Carlo con fricciones, Backtracking con poda espectral, Las Vegas Hit-and-Run y Backtesting de Kupiec, cada uno implementado directamente en su módulo Python correspondiente.",
            "Para cerrar, pasemos a nuestras conclusiones y verificación final. (Presiona →)",
        ),
        (
            "Slide 20 · ¿Qué conclusiones y resultados verificados deja FinRisk?",
            "0:45",
            "Cerrar con autoridad mostrando las 38/38 pruebas y referencias.",
            "Alterna rápidamente a la pestaña 'Suite 38/38' para exhibir la verificación, y luego presiona M si deseas despedirte mostrando el mapa completo.",
            "Como cierre, FinRisk demuestra tres cosas: primero, la complementariedad práctica entre búsqueda exacta con poda y algoritmos Las Vegas; segundo, que el realismo estocástico y la validación out-of-sample son esenciales para no subestimar crisis; y tercero, que todo el sistema está verificado con cero errores de linter, compilación limpia en TypeScript y 38 de 38 pruebas automatizadas aprobadas. Muchas gracias, quedo atento a sus preguntas.",
            "Fin de la exposición. Listo para ronda de preguntas o demo en vivo en http://localhost:5173.",
        ),
    ]

    for hdr, dur, goal, act, say, bridge in slides_script:
        _add_slide_script_card(doc, hdr, dur, goal, act, say, bridge)

    # --- SECCIÓN 3: QUÉ SE EXTRJO DE CADA REFERENCIA ---
    doc.add_page_break()
    doc.add_heading("3. Defensa del Informe: ¿Qué Información se Sacó de Cada Referencia?", level=1)
    p_ref_intro = doc.add_paragraph(
        "Si el docente te pregunta «¿qué sacaste exactamente de tus referencias bibliográficas?», "
        "usa esta tabla exacta de correspondencia 1-a-1 (las 4 referencias del informe son libros "
        "clásicos de referencia y cada una sustenta partes concretas de tu Marco Teórico):"
    )
    p_ref_intro.paragraph_format.space_after = Pt(6)

    _add_table(
        doc,
        ["Referencia en el Informe (APA)", "Capítulos donde se cita", "Información exacta extraída y aplicada en FinRisk"],
        [
            [
                "Cormen, Leiserson, Rivest, & Stein (2022)\nIntroduction to Algorithms (4th ed.)",
                "Cap. 3.1, 3.5.2, 3.7 y Anexo B",
                "• Fundamentos de análisis asintótico (notación Big-O temporal y espacial).\n"
                "• Diseño de algoritmos de Backtracking y poda Branch-and-Bound.\n"
                "• Análisis de algoritmos paralelos, Speedup y límite de la Ley de Amdahl.",
            ],
            [
                "Motwani & Raghavan (1995)\nRandomized Algorithms",
                "Cap. 3.1 y Tabla 1",
                "• Definición formal de algoritmos aleatorizados.\n"
                "• Clasificación y contraste exacto entre Monte Carlo y Las Vegas.\n"
                "• Clases de complejidad probabilística: ZPP (error cero, Las Vegas), RP y BPP (error acotado, Monte Carlo).",
            ],
            [
                "Glasserman (2004)\nMonte Carlo Methods in Financial Engineering",
                "Cap. 3.1, 3.2, 3.3, 3.5.3 y 3.6",
                "• Convergencia del error estándar de Monte Carlo O(1/√M).\n"
                "• Simulación multivariada con descomposición de Cholesky, GBM (Itô), t de Student por mezcla escala-normal y cambio de régimen markoviano.\n"
                "• Técnicas de reducción de varianza: Antithetic Variates (Z, −Z) y Common Random Numbers (CRN) en Stress Testing.\n"
                "• Muestreo MCMC Hit-and-Run sobre politopos convexos.",
            ],
            [
                "Jorion (2007)\nValue at Risk (3rd ed.)",
                "Cap. 3.2.4, 3.4 y 3.5.1",
                "• Definición formal de Valor en Riesgo (VaR) y Valor en Riesgo Condicional (CVaR / Expected Shortfall).\n"
                "• Backtesting out-of-sample, prueba de proporción de fallos de Kupiec (LR_POF ~ χ²₁) y Semáforo de Basilea.\n"
                "• Modelado de volatilidad dinámica GARCH(1,1).\n"
                "• Teoría Moderna de Carteras de Markowitz y estabilización por Shrinkage (James–Stein y Ledoit–Wolf).",
            ],
        ],
        [4.5, 2.7, 9.8],
    )

    # --- SECCIÓN 4: MAPA PSEUDOCÓDIGO -> CÓDIGO PYTHON EXACTO ---
    doc.add_heading("4. Defensa de Código: Dónde Está Cada Pseudocódigo y Algoritmo en Python", level=1)
    p_code_intro = doc.add_paragraph(
        "Si el docente te dice «ábreme tu VS Code y muéstrame dónde programaste el Pseudocódigo 2 "
        "o la fórmula de Kupiec», ve directo a estos archivos, funciones y números de línea exactos "
        "(todos dentro de backend/app/):"
    )
    p_code_intro.paragraph_format.space_after = Pt(6)

    _add_table(
        doc,
        ["Pseudocódigo / Algoritmo del Informe", "Archivo Python Exacto", "Función y Línea Exacta"],
        [
            [
                "Pseudocódigo 1:\nMonte Carlo + Antithetic + Fricciones",
                "engine/monte_carlo.py\nengine/stochastic_models.py",
                "run_monte_carlo_simulation() → L159\n_evolve_portfolio_with_frictions() → L103\n_safe_cholesky() → L21 · _draw_antithetic_normals() → L34",
            ],
            [
                "Pseudocódigo 2:\nBacktracking Branch-and-Bound Espectral",
                "engine/backtracking.py",
                "run_backtracking_optimization() → L58\n_objective_score() → L45\n(cálculo de λ_min y poda espectral dentro de backtrack)",
            ],
            [
                "Pseudocódigo 3:\nLas Vegas Hit-and-Run MCMC",
                "engine/las_vegas.py",
                "run_las_vegas_optimization() → L106\n_hit_and_run_step() → L40\n_sample_bounded_weights() → L84",
            ],
            [
                "Pseudocódigo 4:\nBacktesting VaR + Prueba de Kupiec POF",
                "engine/backtesting.py",
                "run_var_backtest() → L61\n_compute_kupiec_pof() → L38\n(ventana móvil sin data leakage + Basilea)",
            ],
            [
                "Modelos t-Student, Markov y CCC-GARCH(1,1)",
                "engine/stochastic_models.py",
                "estimate_student_t_df() → L56 · simulate_student_t_batch() → L68\ncalibrate_markov_regimes() → L111 · simulate_markov_batch() → L178\n_fit_univariate_garch() → L221 · calibrate_garch_11() → L267",
            ],
            [
                "VaR, CVaR Discreto Exacto y Sharpe",
                "engine/risk_metrics.py",
                "_exact_discrete_cvar() → L38\ncompute_risk_metrics() → L64\nbuild_histogram() → L136",
            ],
            [
                "Shrinkage (James–Stein + Ledoit–Wolf)",
                "engine/shrinkage.py",
                "apply_markowitz_shrinkage() → L6",
            ],
            [
                "Stress Testing (Contagio λ, Itô y CRN)",
                "engine/stress_testing.py",
                "apply_stress_to_moments() → L115\n_simulate_from_moments() → L146\nrun_stress_test() → L222",
            ],
            [
                "Paralelismo (SeedSequence, Speedup, Amdahl)",
                "engine/parallelism.py",
                "_run_mc_worker() → L54\nrun_parallel_monte_carlo() → L100\nbenchmark_monte_carlo_scaling() → L173",
            ],
            [
                "Alineación Calendarios Mixtos (252d vs 365d)",
                "services/simulation_service.py",
                "_load_aligned_log_returns_with_dates() → L50",
            ],
        ],
        [4.6, 4.7, 7.7],
    )

    # --- SECCIÓN 5: BANCO DE 16 PREGUNTAS DEL INFORME ---
    doc.add_page_break()
    doc.add_heading("5. Banco de 16 Preguntas Difíciles Sobre Cualquier Parte del Informe", level=1)

    qa_list = [
        (
            "1. ¿Por qué tu proyecto combina Monte Carlo y Las Vegas? ¿No bastaba solo uno?",
            "Resuelven problemas distintos. Monte Carlo sirve para estimar distribuciones de riesgo (VaR, CVaR, riqueza futura) donde no existe fórmula cerrada y el tiempo es fijo. Las Vegas sirve para optimización combinatoria: garantiza que si devuelve una cartera, cumple 100 % el Ratio de Sharpe objetivo y todas las restricciones de caja.",
        ),
        (
            "2. ¿Qué pasa si en Las Vegas pongo un Target Sharpe imposible de alcanzar?",
            "En la teoría pura un algoritmo Las Vegas podría no terminar; en la implementación real (las_vegas.py) imponemos un tope max_iterations (hasta 200,000). Si no alcanza el umbral, devuelve success=False junto con la mejor cartera encontrada hasta ese punto para no colgar el servidor.",
        ),
        (
            "3. ¿Cómo funciona exactamente la poda espectral de tu Backtracking?",
            "En backtracking.py calculamos el menor autovalor positivo λ_min(Σ) de la covarianza. Como la varianza de cualquier cartera cumple wᵀΣw ≥ λ_min·‖w‖₂² y el exceso de retorno del resto de activos está acotado por el máximo retorno restante, obtenemos una cota superior del Sharpe de toda la rama. Si esa cota es menor que el mejor Sharpe ya hallado, podo toda la rama sin perder el óptimo exacto.",
        ),
        (
            "4. ¿Por qué usaste Hit-and-Run MCMC en Las Vegas en lugar de generar números aleatorios y dividirlos por su suma?",
            "Porque cuando tienes límites mínimos y máximos por activo [w_min, w_max], generar pesos aleatorios y recortarlos contra los bordes rompe la uniformidad y amontona muestras en las esquinas. Hit-and-Run camina en direcciones aleatorias dentro del hiperplano ∑w_i=1 respetando exactamente la caja, muestreando uniformemente todo el politopo convexo.",
        ),
        (
            "5. ¿Qué significa evitar la doble corrección de Itô en GBM (Ecuaciones 4 y 5)?",
            "En tiempo continuo el log-retorno tiene deriva μ − ½σ². Cuando estimamos μ_log directamente como el promedio de log-retornos históricos ln(S_t/S_{t-1}), ese promedio YA incluye el término −½σ². Si volviéramos a restar ½σ², aplicaríamos Itô dos veces y sesgaríamos a la baja el valor esperado. Esto está verificado en test_audit_fixes.py.",
        ),
        (
            "6. ¿Por qué al mezclar acciones y criptomonedas alineas precios antes de calcular log-retornos?",
            "Porque si calculas log-retornos primero y luego intersectas fechas, descartas sábado y domingo de las criptomonedas (~28.6 % de su varianza). Al alinear primero los precios en fechas comunes en simulation_service.py, el log-retorno del lunes es ln(P_Lun / P_Vie), capturando íntegro el salto del fin de semana.",
        ),
        (
            "7. ¿Qué era el sesgo look-ahead en CCC-GARCH(1,1) y cómo lo evitaste?",
            "En GARCH(1,1), la varianza condicional de hoy σ²_t debe depender solo del error de ayer ε²_{t-1}. Si actualizas σ²_t con ε²_t antes de evaluar la verosimilitud de hoy, haces trampa mirando el presente. En stochastic_models.py evaluamos la log-verosimilitud primero y luego actualizamos σ² para t+1, verificado en test_full_audit_fixes.py.",
        ),
        (
            "8. ¿Qué es variance targeting en GARCH(1,1)?",
            "En vez de optimizar libremente tres parámetros (ω, α, β) —lo que suele volver inestable a Nelder–Mead— fijamos ω = σ̄²(1 − α − β) donde σ̄² es la varianza muestral. Así solo optimizamos α y β bajo α + β < 1, garantizando que la volatilidad siempre revierta a la varianza de largo plazo.",
        ),
        (
            "9. ¿Por qué el CVaR es mejor que el VaR y qué tiene de especial tu implementación?",
            "El VaR solo indica el umbral donde empieza la cola mala (5 % o 1 %) pero ignora cuán catastróficas son las pérdidas más allá y no es subaditivo. El CVaR promedia toda la cola extrema. En risk_metrics.py implementamos el CVaR discreto exacto que maneja empates y muestras finitas garantizando siempre CVaR ≥ VaR.",
        ),
        (
            "10. ¿Cómo garantizas que el backtesting de Kupiec no tenga data leakage?",
            "En backtesting.py usamos una ventana móvil estrictamente pasada [t − W, t − 1] para estimar el VaR del día t, y luego lo comparamos contra el retorno real r_t. Nunca usamos datos del día t ni posteriores para calcular el umbral de ese día.",
        ),
        (
            "11. ¿Cómo interpretas el p-value de Kupiec y el Semáforo de Basilea?",
            "La hipótesis nula H₀ es que la tasa observada de violaciones coincide con la esperada (p = 5 % para VaR 95 %). Si p-value > 0.05 no rechazamos H₀ y el modelo está calibrado. Basilea clasifica el exceso de violaciones en Zona Verde (ok), Amarilla (revisar) o Roja (modelo subestima severamente el riesgo).",
        ),
        (
            "12. ¿Por qué aplicaste ajuste de Itô/Jensen al escalar volatilidad en Stress Testing?",
            "Porque en un modelo log-normal E[S_T/S_0] = exp(T(drift + ½σ²)). Si multiplicas σ por 2.8× en una crisis como COVID-2020 sin restar ½(σ²_estrés − σ²) a la deriva logarítmica, el retorno aritmético esperado paradójicamente SUBE durante la crisis. En stress_testing.py corregimos ese término exactamente.",
        ),
        (
            "13. ¿Qué son los Common Random Numbers (CRN) en la batería de 5 crisis?",
            "Significa usar exactamente la misma semilla y números aleatorios para simular el escenario base y las 5 crisis históricas. Así eliminamos el ruido muestral y la diferencia de riqueza refleja puramente el impacto del choque financiero, además de reutilizar el baseline para ahorrar ~50 % de cómputo.",
        ),
        (
            "14. ¿Por qué en Python los hilos (Threads) sí aceleran Monte Carlo pese al GIL?",
            "Porque el GIL solo bloquea bytecode de Python puro. Nuestras simulaciones en monte_carlo.py usan operaciones matriciales vectorizadas de NumPy/BLAS escritas en C, que liberan el GIL durante el cálculo pesado; además, ProcessPoolExecutor permite comparar sin GIL.",
        ),
        (
            "15. ¿Por qué quitaste MySQL y usaste LocalJSONStore?",
            "Para evitar fricción de infraestructura (servicios SQL/Docker) en un simulador de análisis cuantitativo cuyo volumen de series cabe en pocos megabytes. LocalJSONStore garantiza integridad concurrente con threading.RLock, sanitización contra path traversal, allow_nan=False y escritura atómica con os.replace.",
        ),
        (
            "16. ¿Cómo demostraste que el software realmente funciona sin errores matemáticos?",
            "Con tres capas de verificación: linter estático ruff con 0 errores, compilación estricta TypeScript en frontend y una suite de 38 pruebas automatizadas en pytest (10 archivos de prueba) que verifican propiedades matemáticas exactas: no doble Itô, no look-ahead en GARCH, CVaR exacto, Kupiec, Shrinkage PSD, fricciones bilaterales y HTTP 422 en entradas inválidas.",
        ),
    ]

    for q, a in qa_list:
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(4)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.keep_with_next = True
        rq = p.add_run(q)
        rq.font.bold = True
        rq.font.size = Pt(10.2)
        rq.font.color.rgb = NAVY

        pa = doc.add_paragraph()
        pa.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pa.paragraph_format.left_indent = Cm(0.5)
        pa.paragraph_format.space_after = Pt(5)
        pa.paragraph_format.line_spacing = 1.18
        ra = pa.add_run(a)
        ra.font.size = Pt(9.8)

    TMP_DIR.mkdir(parents=True, exist_ok=True)
    out = TMP_DIR / "guion_exposicion_finrisk.docx"
    doc.save(str(out))
    return out


if __name__ == "__main__":
    p1 = build_glossary_docx()
    p2 = build_script_docx()
    print(f"DOCX generados:\n- {p1}\n- {p2}")
