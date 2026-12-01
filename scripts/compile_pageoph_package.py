"""Compile PAGEOPH Markdown manuscript, supplementary info, and response docs to Word DOCX with native OMML math."""

from __future__ import annotations

import argparse
import os
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor
from lxml import etree

WORD_MAIN_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
WORD_MATH_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
XML_NS = "http://www.w3.org/XML/1998/namespace"
NSMAP = {"m": WORD_MATH_NS, "w": WORD_MAIN_NS}

_SYMBOL_COMMANDS: dict[str, str] = {
    "Delta": "Δ",
    "Omega": "Ω",
    "sigma": "σ",
    "theta": "θ",
    "pi": "π",
    "rho": "ρ",
    "ge": "≥",
    "le": "≤",
    "approx": "≈",
    "sim": "~",
    "pm": "±",
    "cdot": "·",
    "circ": "°",
    "times": "×",
    "lvert": "|",
    "rvert": "|",
    "land": "∧",
    "lor": "∨",
    "neg": "¬",
    "cap": "∩",
    "cup": "∪",
    "in": "∈",
    "rightarrow": "→",
    "to": "→",
    "implies": "⟹",
    "ddagger": "‡",
    "dagger": "†",
    "dots": "…",
    "quad": "  ",
    "qquad": "    ",
}

_PLAIN_UNICODE_REPLACEMENTS: list[tuple[str, str]] = [
    (r"\\_", "_"),
    (r"\\%", "%"),
    (r"\\text\{([^}]*)\}", r"\1"),
    (r"\\mathrm\{([^}]*)\}", r"\1"),
    (r"\\mathbf\{([^}]*)\}", r"\1"),
    (r"\\Delta", "Δ"),
    (r"\\Omega", "Ω"),
    (r"\\sigma\^0", "σ⁰"),
    (r"\\sigma", "σ"),
    (r"\\theta", "θ"),
    (r"\\pi", "π"),
    (r"\\rho", "ρ"),
    (r"\\ge", "≥"),
    (r"\\le", "≤"),
    (r"\\approx", "≈"),
    (r"\\sim", "~"),
    (r"\\pm", "±"),
    (r"\\cdot", "·"),
    (r"\\circ", "°"),
    (r"\\times", "×"),
    (r"\\land", "∧"),
    (r"\\lor", "∨"),
    (r"\\neg", "¬"),
    (r"\\cap", "∩"),
    (r"\\cup", "∪"),
    (r"\\in", "∈"),
    (r"\\rightarrow", "→"),
    (r"\\to\b", "→"),
    (r"\\implies", "⟹"),
    (r"\\ddagger", "‡"),
    (r"\\dagger", "†"),
    (r"\^([†‡\*])", r"\1"),
    (r"\\,", " "),
    (r"\\;", " "),
]


@dataclass(frozen=True)
class RunStyle:
    """Visual styling propagated into both Word text runs and OMML math runs."""

    font_size: float = 10.5
    font_name: str = "Calibri"
    color_hex: str | None = None
    bold: bool = False
    italic: bool = False


def _m(tag: str) -> str:
    return f"{{{WORD_MATH_NS}}}{tag}"


def _w(tag: str) -> str:
    return f"{{{WORD_MAIN_NS}}}{tag}"


def _make_rPr(style: RunStyle, *, math_font: bool = True, force_bold: bool = False) -> etree._Element:
    rPr = etree.Element(_w("rPr"))
    rFonts = etree.SubElement(rPr, _w("rFonts"))
    font = "Cambria Math" if math_font else style.font_name
    rFonts.set(_w("ascii"), font)
    rFonts.set(_w("hAnsi"), font)
    rFonts.set(_w("cs"), font)
    if force_bold or style.bold:
        etree.SubElement(rPr, _w("b"))
    sz_val = str(max(12, int(round(style.font_size * 2))))
    sz = etree.SubElement(rPr, _w("sz"))
    sz.set(_w("val"), sz_val)
    szCs = etree.SubElement(rPr, _w("szCs"))
    szCs.set(_w("val"), sz_val)
    if style.color_hex:
        col = etree.SubElement(rPr, _w("color"))
        col.set(_w("val"), style.color_hex)
    return rPr


def _omml_run(text: str, style: RunStyle, *, upright: bool = False, bold: bool = False) -> etree._Element:
    """Create a styled OpenXML <m:r> math run."""
    run = etree.Element(_m("r"))
    if upright or bold:
        mrPr = etree.SubElement(run, _m("rPr"))
        if upright:
            etree.SubElement(mrPr, _m("nor"))
        elif bold:
            sty = etree.SubElement(mrPr, _m("sty"))
            sty.set(_m("val"), "b")
    run.append(_make_rPr(style, math_font=True, force_bold=bold))
    t = etree.SubElement(run, _m("t"))
    if text.startswith(" ") or text.endswith(" ") or "  " in text:
        t.set(f"{{{XML_NS}}}space", "preserve")
    t.text = text
    return run


class _LatexOmmlParser:
    """Recursive-descent parser converting manuscript LaTeX math to native Word OMML elements."""

    def __init__(self, src: str, style: RunStyle) -> None:
        self.src = src.strip()
        self.pos = 0
        self.length = len(self.src)
        self.style = style

    def parse_to_elements(self, stop_tokens: tuple[str, ...] = ()) -> list[etree._Element]:
        elements: list[etree._Element] = []
        while self.pos < self.length:
            if stop_tokens and any(self.src.startswith(tok, self.pos) for tok in stop_tokens):
                break
            ch = self.src[self.pos]
            if ch == "}":
                break
            elems = self._parse_atom_with_scripts(stop_tokens)
            elements.extend(elems)
        return elements

    def _skip_spaces(self) -> bool:
        skipped = False
        while self.pos < self.length and self.src[self.pos].isspace():
            self.pos += 1
            skipped = True
        return skipped

    def _read_braced(self) -> str:
        self._skip_spaces()
        if self.pos >= self.length or self.src[self.pos] != "{":
            return ""
        self.pos += 1
        depth = 1
        start = self.pos
        while self.pos < self.length and depth > 0:
            c = self.src[self.pos]
            if c == "\\":
                self.pos += 2
                continue
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    content = self.src[start:self.pos]
                    self.pos += 1
                    return content
            self.pos += 1
        return self.src[start:]

    def _read_script_arg(self) -> list[etree._Element]:
        self._skip_spaces()
        if self.pos >= self.length:
            return [_omml_run("", self.style)]
        if self.src[self.pos] == "{":
            raw = self._read_braced()
            return _LatexOmmlParser(raw, self.style).parse_to_elements()
        if self.src[self.pos] == "\\":
            atom = self._parse_command()
            return [atom] if isinstance(atom, etree._Element) else atom
        ch = self.src[self.pos]
        self.pos += 1
        return [_omml_run(ch, self.style)]

    def _wrap_container(self, container_tag: str, nodes: list[etree._Element]) -> etree._Element:
        c = etree.Element(_m(container_tag))
        for n in nodes:
            c.append(n)
        return c

    def _parse_atom_with_scripts(self, stop_tokens: tuple[str, ...] = ()) -> list[etree._Element]:
        base_nodes = self._parse_primary(stop_tokens)
        if not base_nodes:
            return []

        # Special handling when n-ary operator already absorbed its scripts/body.
        if len(base_nodes) == 1 and base_nodes[0].tag == _m("nary"):
            return base_nodes

        sub_nodes: list[etree._Element] | None = None
        sup_nodes: list[etree._Element] | None = None

        while True:
            save = self.pos
            self._skip_spaces()
            if self.pos >= self.length:
                self.pos = save
                break
            nxt = self.src[self.pos]
            if nxt == "_" and sub_nodes is None:
                self.pos += 1
                sub_nodes = self._read_script_arg()
            elif nxt == "^" and sup_nodes is None:
                self.pos += 1
                sup_nodes = self._read_script_arg()
            else:
                self.pos = save
                break

        if sub_nodes is None and sup_nodes is None:
            return base_nodes

        if sub_nodes is not None and sup_nodes is not None:
            node = etree.Element(_m("sSubSup"))
            node.append(self._wrap_container("e", base_nodes))
            node.append(self._wrap_container("sub", sub_nodes))
            node.append(self._wrap_container("sup", sup_nodes))
            return [node]
        if sub_nodes is not None:
            node = etree.Element(_m("sSub"))
            node.append(self._wrap_container("e", base_nodes))
            node.append(self._wrap_container("sub", sub_nodes))
            return [node]
        node = etree.Element(_m("sSup"))
        node.append(self._wrap_container("e", base_nodes))
        node.append(self._wrap_container("sup", sup_nodes or []))
        return [node]

    def _parse_primary(self, stop_tokens: tuple[str, ...] = ()) -> list[etree._Element]:
        had_space = self._skip_spaces()
        if self.pos >= self.length:
            return []

        ch = self.src[self.pos]
        if ch == "{":
            inner = self._read_braced()
            parsed = _LatexOmmlParser(inner, self.style).parse_to_elements()
            # Keep grouped runs sequentially inside a temporary delimiter-less container if scripted later
            if len(parsed) == 1:
                return parsed
            return parsed

        if ch == "\\":
            res = self._parse_command()
            return [res] if isinstance(res, etree._Element) else res

        if ch == "}":
            return []

        # Collect plain non-script characters or single char before script
        start = self.pos
        if ch.isalnum() or ch in ".,:;+-=<>/()[]|!*":
            # Read one alphanumeric/punctuation token, but stop right before any single-char script base
            if ch.isalpha() or ch in ")]|":
                self.pos += 1
                return [_omml_run(ch, self.style)]
            if ch.isdigit():
                while self.pos < self.length and (self.src[self.pos].isdigit() or (self.src[self.pos] in ".," and self.pos + 1 < self.length and self.src[self.pos + 1].isdigit())):
                    self.pos += 1
                # If immediately followed by ^ or _ on the last digit (impossible for multi-digit usually), keep whole number
                return [_omml_run(self.src[start:self.pos], self.style)]
            # Relational or binary operator: preserve thin spacing for readability
            self.pos += 1
            op_txt = f" {ch} " if (ch in "=<>+-" and (had_space or (self.pos < self.length and self.src[self.pos] == " "))) else ch
            return [_omml_run(op_txt, self.style)]

        self.pos += 1
        return [_omml_run(ch, self.style)]

    def _parse_command(self) -> etree._Element | list[etree._Element]:
        assert self.src[self.pos] == "\\"
        self.pos += 1
        if self.pos >= self.length:
            return _omml_run("\\", self.style)

        nxt = self.src[self.pos]
        if not nxt.isalpha():
            self.pos += 1
            if nxt in ("{", "}", "_", "%", "&", "#"):
                return _omml_run(nxt, self.style)
            if nxt in (",", ";", " "):
                return _omml_run(" ", self.style, upright=True)
            if nxt == "\\":
                return _omml_run("  ", self.style, upright=True)
            return _omml_run(nxt, self.style)

        start = self.pos
        while self.pos < self.length and self.src[self.pos].isalpha():
            self.pos += 1
        cmd = self.src[start:self.pos]

        if cmd == "frac":
            num_str = self._read_braced()
            den_str = self._read_braced()
            frac = etree.Element(_m("f"))
            num_el = etree.SubElement(frac, _m("num"))
            for n in _LatexOmmlParser(num_str, self.style).parse_to_elements():
                num_el.append(n)
            den_el = etree.SubElement(frac, _m("den"))
            for n in _LatexOmmlParser(den_str, self.style).parse_to_elements():
                den_el.append(n)
            return frac

        if cmd in ("bar", "overline"):
            inner = self._read_braced()
            bar = etree.Element(_m("bar"))
            barPr = etree.SubElement(bar, _m("barPr"))
            pos = etree.SubElement(barPr, _m("pos"))
            pos.set(_m("val"), "top")
            e = etree.SubElement(bar, _m("e"))
            for n in _LatexOmmlParser(inner, self.style).parse_to_elements():
                e.append(n)
            return bar

        if cmd in ("text", "mathrm", "mathbf"):
            raw = self._read_braced()
            raw_clean = _clean_plain_math_text(raw)
            bold = cmd == "mathbf"
            return _omml_run(raw_clean, self.style, upright=True, bold=bold)

        if cmd in ("min", "max"):
            return _omml_run(cmd, self.style, upright=True)

        if cmd == "left":
            self._skip_spaces()
            delim = self._consume_delim()
            inner_nodes = self.parse_to_elements(stop_tokens=(r"\right",))
            if self.src.startswith(r"\right", self.pos):
                self.pos += len(r"\right")
                self._skip_spaces()
                end_delim = self._consume_delim()
            else:
                end_delim = ""
            d = etree.Element(_m("d"))
            dPr = etree.SubElement(d, _m("dPr"))
            beg = etree.SubElement(dPr, _m("begChr"))
            beg.set(_m("val"), delim if delim != "." else "")
            end = etree.SubElement(dPr, _m("endChr"))
            end.set(_m("val"), end_delim if end_delim != "." else "")
            e = etree.SubElement(d, _m("e"))
            for n in inner_nodes:
                e.append(n)
            return d

        if cmd == "begin":
            env = self._read_braced()
            if env == "cases":
                end_tag = r"\end{cases}"
                end_idx = self.src.find(end_tag, self.pos)
                body = self.src[self.pos:end_idx] if end_idx != -1 else self.src[self.pos:]
                self.pos = (end_idx + len(end_tag)) if end_idx != -1 else self.length
                return self._build_cases(body)
            return _omml_run(env, self.style, upright=True)

        if cmd == "sum":
            sub_nodes: list[etree._Element] = []
            sup_nodes: list[etree._Element] = []
            while True:
                save = self.pos
                self._skip_spaces()
                if self.pos < self.length and self.src[self.pos] == "_" and not sub_nodes:
                    self.pos += 1
                    sub_nodes = self._read_script_arg()
                elif self.pos < self.length and self.src[self.pos] == "^" and not sup_nodes:
                    self.pos += 1
                    sup_nodes = self._read_script_arg()
                else:
                    self.pos = save
                    break
            body_nodes = self.parse_to_elements(stop_tokens=("+", "=", ")", "]", ","))
            nary = etree.Element(_m("nary"))
            naryPr = etree.SubElement(nary, _m("naryPr"))
            chr_el = etree.SubElement(naryPr, _m("chr"))
            chr_el.set(_m("val"), "∑")
            lim_el = etree.SubElement(naryPr, _m("limLoc"))
            lim_el.set(_m("val"), "undOvr")
            sub_el = etree.SubElement(nary, _m("sub"))
            for n in sub_nodes:
                sub_el.append(n)
            sup_el = etree.SubElement(nary, _m("sup"))
            for n in sup_nodes:
                sup_el.append(n)
            e_el = etree.SubElement(nary, _m("e"))
            if body_nodes:
                for n in body_nodes:
                    e_el.append(n)
            else:
                e_el.append(_omml_run("", self.style))
            return nary

        if cmd in _SYMBOL_COMMANDS:
            sym = _SYMBOL_COMMANDS[cmd]
            # Spaced relational/logical operators for clean Word typography
            if cmd in ("ge", "le", "approx", "sim", "pm", "cdot", "times", "land", "lor", "cap", "cup", "in", "rightarrow", "to", "implies"):
                return _omml_run(f" {sym} ", self.style)
            return _omml_run(sym, self.style)

        return _omml_run(cmd, self.style)

    def _consume_delim(self) -> str:
        if self.pos >= self.length:
            return ""
        if self.src.startswith(r"\{", self.pos):
            self.pos += 2
            return "{"
        if self.src.startswith(r"\}", self.pos):
            self.pos += 2
            return "}"
        c = self.src[self.pos]
        self.pos += 1
        return c

    def _build_cases(self, body: str) -> etree._Element:
        d = etree.Element(_m("d"))
        dPr = etree.SubElement(d, _m("dPr"))
        beg = etree.SubElement(dPr, _m("begChr"))
        beg.set(_m("val"), "{")
        end = etree.SubElement(dPr, _m("endChr"))
        end.set(_m("val"), "")
        e_wrap = etree.SubElement(d, _m("e"))
        m_el = etree.SubElement(e_wrap, _m("m"))
        mPr = etree.SubElement(m_el, _m("mPr"))
        plcHide = etree.SubElement(mPr, _m("plcHide"))
        plcHide.set(_m("val"), "on")
        mcs = etree.SubElement(mPr, _m("mcs"))
        mc = etree.SubElement(mcs, _m("mc"))
        mcPr = etree.SubElement(mc, _m("mcPr"))
        cnt = etree.SubElement(mcPr, _m("count"))
        cnt.set(_m("val"), "2")
        jc = etree.SubElement(mcPr, _m("mcJc"))
        jc.set(_m("val"), "left")

        rows = [r.strip() for r in body.split(r"\\") if r.strip()]
        for row_str in rows:
            mr = etree.SubElement(m_el, _m("mr"))
            cols = row_str.split("&", 1)
            if len(cols) == 1:
                cols.append("")
            for col_str in cols:
                cell_e = etree.SubElement(mr, _m("e"))
                parsed = _LatexOmmlParser(col_str.strip(), self.style).parse_to_elements()
                if parsed:
                    for n in parsed:
                        cell_e.append(n)
                else:
                    cell_e.append(_omml_run("", self.style))
        return d


def _clean_plain_math_text(text: str) -> str:
    """Clean text occurring inside LaTeX \\text{...} or \\mathrm{...} commands."""
    s = text
    for pat, repl in _PLAIN_UNICODE_REPLACEMENTS:
        s = re.sub(pat, repl, s)
    return s


def clean_plain_text(s: str) -> str:
    """Strip residual LaTeX markup from plain-text segments outside math delimiters."""
    for _ in range(4):
        s = re.sub(r"\\(?:text|mathbf|mathrm|mathit)\{([^}]*)\}", r"\1", s)
        s = re.sub(r"\\bar\{([^{}]+)\}", lambda m: m.group(1) + "\u0304", s)
        s = re.sub(r"\\overline\{([^{}]+)\}", lambda m: m.group(1) + "\u0304", s)
    for pat, repl in _PLAIN_UNICODE_REPLACEMENTS:
        s = re.sub(pat, repl, s)
    return s.replace("$", "")


def build_omml_math(latex: str, style: RunStyle, *, display: bool = False) -> etree._Element:
    """Build native Word <m:oMath> (or <m:oMathPara> if display=True) from LaTeX string."""
    omath = etree.Element(_m("oMath"), nsmap=NSMAP)
    nodes = _LatexOmmlParser(latex, style).parse_to_elements()
    if nodes:
        for node in nodes:
            omath.append(node)
    else:
        omath.append(_omml_run(clean_plain_text(latex), style))

    if not display:
        return omath
    para = etree.Element(_m("oMathPara"), nsmap=NSMAP)
    paraPr = etree.SubElement(para, _m("oMathParaPr"))
    jc = etree.SubElement(paraPr, _m("jc"))
    jc.set(_m("val"), "center")
    para.append(omath)
    return para


def _is_pure_numeric_math(latex: str) -> bool:
    """Return True when $...$ wraps only a bare scalar number or percentage (better in body font)."""
    stripped = latex.strip().replace(r"\,", "")
    return bool(re.fullmatch(r"[+-]?\d[\d,\.\u2013\-]*(?:\\%|%)?", stripped))


def set_cell_background(cell, hex_color: str) -> None:
    shading_elm = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading_elm)


def set_cell_margins(cell, top: int = 80, bottom: int = 80, left: int = 100, right: int = 100) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_cell_no_wrap(cell) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(parse_xml(f'<w:noWrap {nsdecls("w")}/>'))


def set_row_cant_split(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))


def set_row_header(row) -> None:
    trPr = row._tr.get_or_add_trPr()
    trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))


def add_hyperlink(paragraph, url: str, text: str, font_size: float = 10.5, font_name: str = "Calibri") -> None:
    """Insert a genuine clickable OpenXML Word hyperlink run."""
    part = paragraph.part
    r_id = part.relate_to(
        url,
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True,
    )
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)

    new_run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), font_name)
    rFonts.set(qn("w:hAnsi"), font_name)
    rPr.append(rFonts)
    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(round(font_size * 2))))
    rPr.append(sz)
    col = OxmlElement("w:color")
    col.set(qn("w:val"), "0369A1")
    rPr.append(col)
    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    rPr.append(u)
    new_run.append(rPr)

    t = OxmlElement("w:t")
    t.text = text
    new_run.append(t)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)


def _add_styled_run(paragraph, text: str, style: RunStyle, *, bold: bool | None = None, italic: bool | None = None, superscript: bool = False) -> None:
    run = paragraph.add_run(text)
    run.font.name = style.font_name
    run.font.size = Pt(style.font_size)
    run.bold = style.bold if bold is None else bold
    run.italic = style.italic if italic is None else italic
    if superscript:
        run.font.superscript = True
    if style.color_hex:
        run.font.color.rgb = RGBColor.from_string(style.color_hex)


def add_inline_formatting(
    paragraph,
    text: str,
    base_font_size: float = 10.5,
    is_bold_base: bool = False,
    is_italic_base: bool = False,
    font_name: str = "Calibri",
    font_color: RGBColor | None = None,
) -> None:
    """Parse Markdown links, emphasis, superscripts, and native Word OMML inline math into a paragraph."""
    color_hex = str(font_color) if font_color is not None else None
    base_style = RunStyle(
        font_size=base_font_size,
        font_name=font_name,
        color_hex=color_hex,
        bold=is_bold_base,
        italic=is_italic_base,
    )

    link_pattern = re.compile(r"(\[[^\]]+\]\([^\s\)]+\))")
    token_pattern = re.compile(
        r"(\*\*.*?\*\*|\*[^*\n]+?\*|`[^`\n]+?`|\$\^\{[^\}]+\}\$|\$\^\*\$|\^\{[^\}]+\}|\$[^\$]+?\$)"
    )

    for segment in link_pattern.split(text):
        if not segment:
            continue
        lm = re.fullmatch(r"\[([^\]]+)\]\(([^\s\)]+)\)", segment)
        if lm:
            label, url = lm.group(1), lm.group(2)
            if url.startswith(("http://", "https://", "mailto:")):
                display = label if label != url else url
                add_hyperlink(paragraph, url, clean_plain_text(display), font_size=base_font_size, font_name=font_name)
            else:
                _add_styled_run(paragraph, clean_plain_text(label), base_style)
            continue

        for token in token_pattern.split(segment):
            if not token:
                continue

            if token == r"$^*$":
                _add_styled_run(paragraph, "*", base_style, superscript=True)
                continue

            sup_m = re.fullmatch(r"\$\^\{([^\}]+)\}\$", token) or re.fullmatch(r"\^\{([^\}]+)\}", token)
            if sup_m:
                sup_text = sup_m.group(1).replace(r"\dagger", "†").replace(r"\ddagger", "‡")
                _add_styled_run(paragraph, sup_text, base_style, superscript=True)
                continue

            if token.startswith("**") and token.endswith("**") and len(token) >= 4:
                inner = token[2:-2]
                add_inline_formatting(
                    paragraph,
                    inner,
                    base_font_size=base_font_size,
                    is_bold_base=True,
                    is_italic_base=is_italic_base,
                    font_name=font_name,
                    font_color=font_color,
                )
                continue

            if token.startswith("*") and token.endswith("*") and len(token) >= 2:
                inner = token[1:-1]
                if "$" in inner or "**" in inner or "^" in inner:
                    add_inline_formatting(
                        paragraph,
                        inner,
                        base_font_size=base_font_size,
                        is_bold_base=is_bold_base,
                        is_italic_base=True,
                        font_name=font_name,
                        font_color=font_color,
                    )
                else:
                    _add_styled_run(paragraph, clean_plain_text(inner), base_style, italic=True)
                continue

            if token.startswith("`") and token.endswith("`") and len(token) >= 2:
                code_style = RunStyle(
                    font_size=max(7.0, base_font_size - 0.5),
                    font_name="Consolas",
                    color_hex=color_hex or "1E293B",
                    bold=is_bold_base,
                    italic=False,
                )
                _add_styled_run(paragraph, token[1:-1], code_style)
                continue

            if token.startswith("$") and token.endswith("$") and len(token) >= 2:
                inner_math = token[1:-1].strip()
                if _is_pure_numeric_math(inner_math):
                    _add_styled_run(paragraph, clean_plain_text(inner_math), base_style)
                else:
                    omath = build_omml_math(inner_math, base_style, display=False)
                    paragraph._p.append(omath)
                continue

            _add_styled_run(paragraph, clean_plain_text(token), base_style)


def markdown_to_docx(md_path: str, docx_path: str) -> None:
    """Convert a PAGEOPH Markdown manuscript or supplement into a styled DOCX with native Word OMML equations."""
    doc = Document()
    for section in doc.sections:
        section.top_margin = Inches(0.75)
        section.bottom_margin = Inches(0.75)
        section.left_margin = Inches(0.65)
        section.right_margin = Inches(0.65)

    with open(md_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    in_code_block = False
    code_block_lines: list[str] = []
    in_table = False
    table_lines: list[str] = []

    def flush_table(table_data: list[str]) -> None:
        if not table_data:
            return
        rows = []
        for r_line in table_data:
            r_line = r_line.strip()
            if not r_line or set(r_line).issubset({"|", "-", " ", ":"}):
                continue
            cells = [c.strip() for c in r_line.strip("|").split("|")]
            rows.append(cells)
        if not rows:
            return

        n_cols = max(len(r) for r in rows)
        table = doc.add_table(rows=len(rows), cols=n_cols)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.style = "Table Grid"
        table.autofit = False

        if n_cols >= 12:
            font_sz, header_sz = 6.5, 7.0
            col_widths = [
                Inches(1.08), Inches(0.42), Inches(0.50), Inches(0.48), Inches(0.64),
                Inches(0.46), Inches(0.44), Inches(0.44), Inches(0.42), Inches(0.44),
                Inches(0.66), Inches(0.50), Inches(0.60),
            ]
            m_top, m_bot, m_left, m_right = 35, 35, 22, 22
        elif n_cols == 11:
            font_sz, header_sz = 7.0, 7.5
            col_widths = [
                Inches(0.68), Inches(0.44), Inches(0.60), Inches(0.58), Inches(0.74),
                Inches(0.56), Inches(0.48), Inches(0.48), Inches(0.48), Inches(0.72), Inches(0.90),
            ]
            m_top, m_bot, m_left, m_right = 40, 40, 26, 26
        elif n_cols >= 9:
            font_sz, header_sz = 8.0, 8.5
            col_widths = None
            m_top, m_bot, m_left, m_right = 50, 50, 36, 36
        elif n_cols >= 6:
            font_sz, header_sz = 8.5, 9.0
            col_widths = None
            m_top, m_bot, m_left, m_right = 55, 55, 50, 50
        else:
            font_sz, header_sz = 9.5, 10.0
            col_widths = None
            m_top, m_bot, m_left, m_right = 65, 65, 65, 65

        white = RGBColor(0xFF, 0xFF, 0xFF)
        for i, row in enumerate(rows):
            set_row_cant_split(table.rows[i])
            if i == 0:
                set_row_header(table.rows[i])
            for j in range(n_cols):
                cell_text = row[j] if j < len(row) else ""
                cell = table.cell(i, j)
                if col_widths and j < len(col_widths):
                    cell.width = col_widths[j]
                if n_cols >= 12 and j in (1, 2, 3, 4, 10, 11, 12):
                    set_cell_no_wrap(cell)
                elif n_cols == 11 and j in (1, 2, 3, 4, 9, 10):
                    set_cell_no_wrap(cell)
                p = cell.paragraphs[0]
                p.paragraph_format.space_before = Pt(1.5)
                p.paragraph_format.space_after = Pt(1.5)
                is_header = i == 0
                add_inline_formatting(
                    p,
                    cell_text,
                    base_font_size=header_sz if is_header else font_sz,
                    is_bold_base=is_header,
                    font_color=white if is_header else None,
                )
                set_cell_margins(cell, top=m_top, bottom=m_bot, left=m_left, right=m_right)
                if is_header:
                    set_cell_background(cell, "1E3A8A")
                elif i % 2 == 1:
                    set_cell_background(cell, "F8FAFC")

        spacer = doc.add_paragraph()
        spacer.paragraph_format.space_before = Pt(0)
        spacer.paragraph_format.space_after = Pt(4)

    for line in lines:
        raw_line = line.rstrip("\r\n")

        img_match = re.match(r"^!\[(.*?)\]\((.*?)\)", raw_line.strip())
        if img_match:
            raw_img_path = img_match.group(2)
            md_dir = os.path.dirname(os.path.abspath(md_path))
            img_path = raw_img_path if os.path.isabs(raw_img_path) else os.path.normpath(os.path.join(md_dir, raw_img_path))
            if os.path.exists(img_path):
                p_img = doc.add_paragraph()
                p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_img.paragraph_format.space_before = Pt(8)
                p_img.paragraph_format.space_after = Pt(3)
                p_img.paragraph_format.keep_with_next = True
                p_img.add_run().add_picture(img_path, width=Inches(6.5))
            continue

        if raw_line.startswith("```"):
            if in_code_block:
                in_code_block = False
                p = doc.add_paragraph()
                p.paragraph_format.space_before = Pt(4)
                p.paragraph_format.space_after = Pt(6)
                p.paragraph_format.left_indent = Inches(0.2)
                run = p.add_run("\n".join(code_block_lines))
                run.font.name = "Consolas"
                run.font.size = Pt(8.5)
                run.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
                code_block_lines = []
            else:
                if in_table:
                    flush_table(table_lines)
                    table_lines = []
                    in_table = False
                in_code_block = True
                code_block_lines = []
            continue

        if in_code_block:
            code_block_lines.append(raw_line)
            continue

        if raw_line.strip().startswith("|") and not raw_line.startswith("#"):
            in_table = True
            table_lines.append(raw_line)
            continue
        elif in_table:
            flush_table(table_lines)
            table_lines = []
            in_table = False

        if not raw_line.strip():
            continue

        if raw_line.strip() in ("---", "***", "___"):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(5)
            p.paragraph_format.space_after = Pt(5)
            run = p.add_run("―" * 50)
            run.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8)
            continue

        # Native OpenXML display equation ($$...$$)
        if raw_line.startswith("$$") and raw_line.endswith("$$") and len(raw_line) >= 4:
            math_text = raw_line[2:-2].strip()
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(6)
            eq_style = RunStyle(font_size=11.0, font_name="Cambria Math", color_hex="0F172A")
            p._p.append(build_omml_math(math_text, eq_style, display=True))
            continue

        if raw_line.startswith("# "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.space_after = Pt(6)
            p.paragraph_format.keep_with_next = True
            add_inline_formatting(p, raw_line[2:].strip(), base_font_size=17, is_bold_base=True, font_color=RGBColor(0x0F, 0x17, 0x2A))
        elif raw_line.startswith("## "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(13)
            p.paragraph_format.space_after = Pt(5)
            p.paragraph_format.keep_with_next = True
            add_inline_formatting(p, raw_line[3:].strip(), base_font_size=13.5, is_bold_base=True, font_color=RGBColor(0x1E, 0x3A, 0x8A))
        elif raw_line.startswith("### "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(10)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            add_inline_formatting(p, raw_line[4:].strip(), base_font_size=11.5, is_bold_base=True, font_color=RGBColor(0x03, 0x69, 0xA1))
        elif raw_line.startswith("#### "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.keep_with_next = True
            add_inline_formatting(p, raw_line[5:].strip(), base_font_size=10.5, is_bold_base=True, font_color=RGBColor(0x33, 0x41, 0x55))
        elif raw_line.startswith("> "):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(4)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.left_indent = Inches(0.3)
            add_inline_formatting(p, raw_line[2:].strip(), base_font_size=10, is_italic_base=True, font_color=RGBColor(0x33, 0x41, 0x55))
        elif raw_line.strip().startswith(("- ", "* ", "• ")):
            p = doc.add_paragraph(style="List Bullet")
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(2)
            add_inline_formatting(p, raw_line.strip()[2:].strip(), base_font_size=10.5)
        elif re.match(r"^(\d+)[\.\)]\s+(.*)", raw_line.strip()):
            m = re.match(r"^(\d+)[\.\)]\s+(.*)", raw_line.strip())
            assert m is not None
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.3)
            p.paragraph_format.first_line_indent = Inches(-0.3)
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(2)
            run_num = p.add_run(f"{m.group(1)}. ")
            run_num.font.name = "Calibri"
            run_num.font.size = Pt(10.5)
            run_num.bold = True
            add_inline_formatting(p, m.group(2), base_font_size=10.5)
        else:
            p = doc.add_paragraph()
            stripped = raw_line.strip()
            if stripped.startswith("**Table "):
                p.paragraph_format.space_before = Pt(8)
                p.paragraph_format.space_after = Pt(3)
                p.paragraph_format.keep_with_next = True
            elif stripped.startswith("**Fig."):
                p.paragraph_format.space_before = Pt(2)
                p.paragraph_format.space_after = Pt(8)
                p.paragraph_format.line_spacing = 1.12
            else:
                p.paragraph_format.space_before = Pt(2)
                p.paragraph_format.space_after = Pt(4)
                p.paragraph_format.line_spacing = 1.15
            add_inline_formatting(p, raw_line, base_font_size=10.5)

    if in_table:
        flush_table(table_lines)

    os.makedirs(os.path.dirname(os.path.abspath(docx_path)), exist_ok=True)
    doc.save(docx_path)
    print(f"Generated DOCX: {docx_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compile PAGEOPH Markdown manuscript, supplementary info, and response docs to DOCX.")
    parser.add_argument("--extra-dir", type=Path, default=None, help="Optional extra output directory for synced DOCX copies.")
    args = parser.parse_args()

    repo_pageoph = Path(__file__).resolve().parent.parent / "docs" / "PAGEOPH"
    for stem in ("REVISED_MANUSCRIPT_PAGEOPH", "SUPPLEMENTARY_INFORMATION_PAGEOPH", "RESPONSE_TO_REVIEWERS_PAGEOPH"):
        md_file = str(repo_pageoph / f"{stem}.md")
        docx_file = str(repo_pageoph / f"{stem}.docx")
        markdown_to_docx(md_file, docx_file)
        if args.extra_dir is not None:
            args.extra_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(docx_file, str(args.extra_dir / f"{stem}.docx"))
