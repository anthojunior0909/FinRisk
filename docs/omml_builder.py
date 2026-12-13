"""Constructor de ecuaciones nativas de Microsoft Word (OMML / Cambria Math).

Genera nodos XML compatibles con Office Math Markup Language (ECMA-376) para
insertar fracciones, raíces, sumatorias, subíndices, superíndices y delimitadores
escalables completamente editables en Microsoft Word.
"""

from __future__ import annotations

from lxml import etree

M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
XML_SPACE = "{http://www.w3.org/XML/1998/namespace}space"

NSMAP = {"m": M_NS, "w": W_NS}


def _m(tag: str) -> etree._Element:
    return etree.Element(f"{{{M_NS}}}{tag}", nsmap=NSMAP)


def _w(tag: str) -> etree._Element:
    return etree.Element(f"{{{W_NS}}}{tag}", nsmap=NSMAP)


def _append_nodes(parent: etree._Element, nodes) -> None:
    if isinstance(nodes, (list, tuple)):
        for item in nodes:
            _append_nodes(parent, item)
    elif isinstance(nodes, str):
        parent.append(m_run(nodes))
    elif nodes is not None:
        parent.append(nodes)


def m_run(
    text: str,
    *,
    normal: bool = False,
    bold: bool = False,
    size_half_pt: int = 22,
) -> etree._Element:
    """Crea un run matemático <m:r> en Cambria Math."""
    r = _m("r")
    if normal or bold:
        mrpr = _m("rPr")
        if normal:
            mrpr.append(_m("nor"))
        if bold:
            sty = _m("sty")
            sty.set(f"{{{M_NS}}}val", "b" if normal else "bi")
            mrpr.append(sty)
        r.append(mrpr)

    wrpr = _w("rPr")
    rfonts = _w("rFonts")
    rfonts.set(f"{{{W_NS}}}ascii", "Cambria Math")
    rfonts.set(f"{{{W_NS}}}hAnsi", "Cambria Math")
    wrpr.append(rfonts)
    sz = _w("sz")
    sz.set(f"{{{W_NS}}}val", str(size_half_pt))
    wrpr.append(sz)
    r.append(wrpr)

    t = _m("t")
    t.set(XML_SPACE, "preserve")
    t.text = text
    r.append(t)
    return r


def m_op(text: str) -> etree._Element:
    """Operador o función matemática en estilo romano (sin cursiva)."""
    return m_run(text, normal=True)


def m_bold(text: str) -> etree._Element:
    """Vector o matriz en negrita matemática (estilo estándar)."""
    return m_run(text, normal=True, bold=True)


def m_frac(num, den) -> etree._Element:
    """Fracción vertical nativa <m:f>."""
    f = _m("f")
    n = _m("num")
    d = _m("den")
    _append_nodes(n, num)
    _append_nodes(d, den)
    f.append(n)
    f.append(d)
    return f


def m_rad(expr) -> etree._Element:
    """Raíz cuadrada nativa <m:rad>."""
    rad = _m("rad")
    pr = _m("radPr")
    dh = _m("degHide")
    dh.set(f"{{{M_NS}}}val", "1")
    pr.append(dh)
    rad.append(pr)
    rad.append(_m("deg"))
    e = _m("e")
    _append_nodes(e, expr)
    rad.append(e)
    return rad


def m_sub(base, sub) -> etree._Element:
    """Subíndice nativo <m:sSub>."""
    node = _m("sSub")
    e = _m("e")
    s = _m("sub")
    _append_nodes(e, base)
    _append_nodes(s, sub)
    node.append(e)
    node.append(s)
    return node


def m_sup(base, sup) -> etree._Element:
    """Superíndice nativo <m:sSup>."""
    node = _m("sSup")
    e = _m("e")
    s = _m("sup")
    _append_nodes(e, base)
    _append_nodes(s, sup)
    node.append(e)
    node.append(s)
    return node


def m_subsup(base, sub, sup) -> etree._Element:
    """Subíndice y superíndice simultáneos <m:sSubSup>."""
    node = _m("sSubSup")
    e = _m("e")
    sb = _m("sub")
    sp = _m("sup")
    _append_nodes(e, base)
    _append_nodes(sb, sub)
    _append_nodes(sp, sup)
    node.append(e)
    node.append(sb)
    node.append(sp)
    return node


def m_delim(inner, beg: str = "(", end: str = ")") -> etree._Element:
    """Delimitadores escalables (), [], ||, {}."""
    d = _m("d")
    pr = _m("dPr")
    bc = _m("begChr")
    bc.set(f"{{{M_NS}}}val", beg)
    ec = _m("endChr")
    ec.set(f"{{{M_NS}}}val", end)
    pr.append(bc)
    pr.append(ec)
    d.append(pr)
    e = _m("e")
    _append_nodes(e, inner)
    d.append(e)
    return d


def m_nary(symbol: str, sub, sup, body) -> etree._Element:
    """Operador n-ario (∑, ∏, ∫) con límites inferior y superior."""
    nary = _m("nary")
    pr = _m("naryPr")
    ch = _m("chr")
    ch.set(f"{{{M_NS}}}val", symbol)
    loc = _m("limLoc")
    loc.set(f"{{{M_NS}}}val", "undOvr")
    pr.append(ch)
    pr.append(loc)
    nary.append(pr)

    sb = _m("sub")
    sp = _m("sup")
    e = _m("e")
    _append_nodes(sb, sub)
    _append_nodes(sp, sup)
    _append_nodes(e, body)
    nary.append(sb)
    nary.append(sp)
    nary.append(e)
    return nary


def build_omath_para(nodes) -> etree._Element:
    """Envuelve una secuencia de nodos OMML en <m:oMathPara><m:oMath>...</m:oMath></m:oMathPara>."""
    para = _m("oMathPara")
    omath = _m("oMath")
    _append_nodes(omath, nodes)
    para.append(omath)
    return para
