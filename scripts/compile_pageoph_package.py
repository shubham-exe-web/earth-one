"""Compile PAGEOPH Markdown manuscript, supplementary info, and response docs to Word DOCX.

Features:
- Landscape / portrait section switching via `<!-- landscape -->` and `<!-- portrait -->`
- Readable 9.0–10.0 pt tables with exact OpenXML fixed column widths (`w:tblW`, `w:tblGrid`, `w:tcW`),
  repeated header rows (`w:tblHeader`), `<br>` multi-line cell support, and zero `w:noWrap` overlaps
- Ordinary-text rendering inside narrow table cells and for unary inequalities / half-open intervals
  so Microsoft Word never emits red `¿` missing-operand or mismatched-delimiter placeholders
- Native OpenXML OMML (`m:oMath` / `m:oMathPara`) equations in body prose and display formulas
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
from dataclasses import dataclass
from pathlib import Path

from docx import Document
from docx.enum.section import WD_ORIENT, WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor
from lxml import etree

WORD_MAIN_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
WORD_MATH_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
XML_NS = "http://www.w3.org/XML/namespace"
XML_SPACE_ATTR = "{http://www.w3.org/XML/1998/namespace}space"
NSMAP = {"m": WORD_MATH_NS, "w": WORD_MAIN_NS}

_SYMBOL_COMMANDS: dict[str, str] = {
    "Delta": "Δ",
    "Omega": "Ω",
    "sigma": "σ",
    "theta": "θ",
    "pi": "π",
    "rho": "ρ",
    "chi": "χ",
    "beta": "β",
    "alpha": "α",
    "ge": "≥",
    "geq": "≥",
    "le": "≤",
    "leq": "≤",
    "neq": "≠",
    "approx": "≈",
    "sim": "~",
    "pm": "±",
    "cdot": "·",
    "circ": "°",
    "times": "×",
    "lvert": "|",
    "rvert": "|",
    "mid": "|",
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
    (r"\\\{", "{"),
    (r"\\\}", "}"),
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
    (r"\\chi", "χ"),
    (r"\\beta", "β"),
    (r"\\alpha", "α"),
    (r"\\geq", "≥"),
    (r"\\ge\b", "≥"),
    (r"\\leq", "≤"),
    (r"\\le\b", "≤"),
    (r"\\neq", "≠"),
    (r"\\approx", "≈"),
    (r"\\sim", "~"),
    (r"\\pm", "±"),
    (r"\\cdot", "·"),
    (r"\\circ", "°"),
    (r"\\times", "×"),
    (r"\\lvert", "|"),
    (r"\\rvert", "|"),
    (r"\\mid\b", " | "),
    (r"\\land", "∧"),
    (r"\\lor", "∨"),
    (r"\\neg", "¬"),
    (r"\\cap", "∩"),
    (r"\\cup", "∪"),
    (r"\\in\b", "∈"),
    (r"\\rightarrow", "→"),
    (r"\\to\b", "→"),
    (r"\\implies", "⟹"),
    (r"\\ddagger", "‡"),
    (r"\\dagger", "†"),
    (r"\\min\b", "min"),
    (r"\\max\b", "max"),
    (r"\\log\b", "log"),
    (r"\\ln\b", "ln"),
    (r"\\exp\b", "exp"),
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
    sz_val = str(max(16, int(round(style.font_size * 2))))
    sz = etree.SubElement(rPr, _w("sz"))
    sz.set(_w("val"), sz_val)
    szCs = etree.SubElement(rPr, _w("szCs"))
    szCs.set(_w("val"), sz_val)
    if style.color_hex:
        col = etree.SubElement(rPr, _w("color"))
        col.set(_w("val"), style.color_hex)
    return rPr


def _omml_run(text: str, style: RunStyle, *, upright: bool = False, bold: bool = False) -> etree._Element:
    """Create a pure ISO-29500 OpenXML <m:r> math run compatible with both Word and LibreOffice."""
    run = etree.Element(_m("r"))
    if upright or bold:
        mrPr = etree.SubElement(run, _m("rPr"))
        if upright:
            etree.SubElement(mrPr, _m("nor"))
        elif bold:
            sty = etree.SubElement(mrPr, _m("sty"))
            sty.set(_m("val"), "b")
    t = etree.SubElement(run, _m("t"))
    if text.startswith(" ") or text.endswith(" ") or "  " in text:
        t.set(XML_SPACE_ATTR, "preserve")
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
                    content = self.src[start : self.pos]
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
            return _LatexOmmlParser(inner, self.style).parse_to_elements()

        if ch == "\\":
            res = self._parse_command()
            return [res] if isinstance(res, etree._Element) else res

        if ch == "}":
            return []

        start = self.pos
        if ch.isalnum() or ch in ".,:;+-=<>/()[]|!*":
            if ch.isalpha() or ch in ")]|":
                self.pos += 1
                return [_omml_run(ch, self.style)]
            if ch.isdigit():
                while self.pos < self.length and (
                    self.src[self.pos].isdigit()
                    or (self.src[self.pos] in ".," and self.pos + 1 < self.length and self.src[self.pos + 1].isdigit())
                ):
                    self.pos += 1
                return [_omml_run(self.src[start : self.pos], self.style)]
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
        cmd = self.src[start : self.pos]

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

        if cmd == "sqrt":
            rad_str = self._read_braced()
            rad = etree.Element(_m("rad"))
            radPr = etree.SubElement(rad, _m("radPr"))
            degHide = etree.SubElement(radPr, _m("degHide"))
            degHide.set(_m("val"), "on")
            etree.SubElement(rad, _m("deg"))
            e_el = etree.SubElement(rad, _m("e"))
            for n in _LatexOmmlParser(rad_str, self.style).parse_to_elements():
                e_el.append(n)
            return rad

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

        if cmd in ("min", "max", "log", "ln", "exp"):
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
                body = self.src[self.pos : end_idx] if end_idx != -1 else self.src[self.pos :]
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
            if cmd in ("ge", "geq", "le", "leq", "neq", "approx", "sim", "pm", "cdot", "times", "land", "lor", "cap", "cup", "in", "rightarrow", "to", "implies"):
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
    s = text
    for pat, repl in _PLAIN_UNICODE_REPLACEMENTS:
        s = re.sub(pat, repl, s)
    return s


def clean_plain_text(s: str) -> str:
    """Strip residual LaTeX markup from plain-text segments outside math delimiters."""
    for _ in range(4):
        s = re.sub(r"\\(?:text|mathbf|mathrm|mathit|mathbb)\{([^}]*)\}", r"\1", s)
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


def _has_mismatched_brackets_or_unary_relop(latex: str) -> bool:
    """Detect constructs where Word OMML renders red `¿` placeholders (unary `>`, `<`, `\\le`, or `[a, b)`)."""
    s = latex.strip()
    if not s:
        return True
    # Leading relational/binary operator without LHS operand (e.g. `> 60`, `\\le 24`, `+27.7\\%`, `\\to 0.25`)
    if re.match(r"^(?:[<>=\+\-]|\\(?:le|leq|ge|geq|approx|sim|pm|to|rightarrow|times)\b)", s):
        return True
    # Trailing relational/binary operator without RHS operand
    if re.search(r"(?:[<>=\+\-]|\\(?:le|leq|ge|geq|approx|sim|pm|to|rightarrow|times))\s*$", s):
        return True
    # Mismatched parentheses / square brackets (e.g. half-open intervals `[0.20, 0.30)` or `[t-72, t)`)
    stack: list[str] = []
    pairs = {")": "(", "]": "["}
    i = 0
    while i < len(s):
        if s[i] == "\\":
            i += 2
            continue
        ch = s[i]
        if ch in "([":
            stack.append(ch)
        elif ch in ")]":
            if not stack or stack[-1] != pairs[ch]:
                return True
            stack.pop()
        i += 1
    if stack:
        return True
    return False


def _should_use_plain_runs(latex: str, *, in_table: bool = False) -> bool:
    """Render all 1D inline math as native Word text + sub/superscript runs so zero viewers drop inline formulas."""
    if not re.search(r"\\(?:frac|sum|sqrt|begin)\b", latex):
        return True
    if _has_mismatched_brackets_or_unary_relop(latex):
        return True
    return False


def _add_styled_run(
    paragraph,
    text: str,
    style: RunStyle,
    *,
    bold: bool | None = None,
    italic: bool | None = None,
    superscript: bool = False,
    subscript: bool = False,
) -> None:
    if not text:
        return
    run = paragraph.add_run(text)
    run.font.name = style.font_name
    run.font.size = Pt(style.font_size)
    run.bold = style.bold if bold is None else bold
    run.italic = style.italic if italic is None else italic
    if superscript:
        run.font.superscript = True
    elif subscript:
        run.font.subscript = True
    if style.color_hex:
        run.font.color.rgb = RGBColor.from_string(style.color_hex)


def render_latex_as_plain_runs(paragraph, latex: str, style: RunStyle) -> None:
    """Render inline math cleanly as native Word Calibri text + real subscript/superscript runs (zero `<m:oMath>`)."""
    s = latex.strip()
    s = re.sub(r"\\(?:left|right)\s*([\(\)\[\]\|])", r"\1", s)
    s = re.sub(r"\\(?:left|right)\s*\\\.", "", s)
    s = re.sub(r"\\bar\{([^{}]+)\}", lambda m: clean_plain_text(m.group(1)) + "\u0304", s)
    s = re.sub(r"\\overline\{([^{}]+)\}", lambda m: clean_plain_text(m.group(1)) + "\u0304", s)

    i = 0
    buf: list[str] = []

    def flush_buf() -> None:
        if buf:
            txt = clean_plain_text("".join(buf))
            txt = txt.replace("{", "").replace("}", "")
            _add_styled_run(paragraph, txt, style)
            buf.clear()

    def read_script(pos: int) -> tuple[str, int]:
        while pos < len(s) and s[pos].isspace():
            pos += 1
        if pos >= len(s):
            return "", pos
        if s[pos] == "{":
            depth = 1
            pos += 1
            st = pos
            while pos < len(s) and depth > 0:
                if s[pos] == "\\":
                    pos += 2
                    continue
                if s[pos] == "{":
                    depth += 1
                elif s[pos] == "}":
                    depth -= 1
                    if depth == 0:
                        return s[st:pos], pos + 1
                pos += 1
            return s[st:], pos
        if s[pos] == "\\":
            st = pos
            pos += 1
            while pos < len(s) and s[pos].isalpha():
                pos += 1
            return s[st:pos], pos
        return s[pos], pos + 1

    while i < len(s):
        ch = s[i]
        if ch in ("_", "^") and (i == 0 or s[i - 1] != "\\"):
            flush_buf()
            is_sup = ch == "^"
            raw_arg, i = read_script(i + 1)
            arg_txt = clean_plain_text(raw_arg).replace("{", "").replace("}", "")
            if arg_txt == "∘" or arg_txt == "°":
                _add_styled_run(paragraph, "°", style)
            else:
                _add_styled_run(paragraph, arg_txt, style, superscript=is_sup, subscript=not is_sup)
            continue
        buf.append(ch)
        i += 1
    flush_buf()


def set_cell_background(cell, hex_color: str) -> None:
    shading_elm = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    cell._tc.get_or_add_tcPr().append(shading_elm)


def set_cell_margins(cell, top: int = 55, bottom: int = 55, left: int = 75, right: int = 75) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for side, val in [("top", top), ("bottom", bottom), ("left", left), ("right", right)]:
        node = OxmlElement(f"w:{side}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def set_cell_exact_width_dxa(cell, width_dxa: int) -> None:
    tcPr = cell._tc.get_or_add_tcPr()
    for existing in tcPr.findall(qn("w:tcW")):
        tcPr.remove(existing)
    tcW = OxmlElement("w:tcW")
    tcW.set(qn("w:w"), str(width_dxa))
    tcW.set(qn("w:type"), "dxa")
    tcPr.append(tcW)


def set_table_fixed_grid(table, col_widths_dxa: list[int]) -> None:
    tbl = table._tbl
    tblPr = tbl.tblPr
    for tag in ("w:tblW", "w:tblLayout"):
        for ex in tblPr.findall(qn(tag)):
            tblPr.remove(ex)
    tblW = OxmlElement("w:tblW")
    tblW.set(qn("w:w"), str(sum(col_widths_dxa)))
    tblW.set(qn("w:type"), "dxa")
    tblPr.append(tblW)

    tblLayout = OxmlElement("w:tblLayout")
    tblLayout.set(qn("w:type"), "fixed")
    tblPr.append(tblLayout)

    for ex_grid in tbl.findall(qn("w:tblGrid")):
        tbl.remove(ex_grid)
    tblGrid = OxmlElement("w:tblGrid")
    for w_dxa in col_widths_dxa:
        gc = OxmlElement("w:gridCol")
        gc.set(qn("w:w"), str(w_dxa))
        tblGrid.append(gc)
    tblPr.addnext(tblGrid)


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


def add_inline_formatting(
    paragraph,
    text: str,
    base_font_size: float = 10.5,
    is_bold_base: bool = False,
    is_italic_base: bool = False,
    font_name: str = "Calibri",
    font_color: RGBColor | None = None,
    in_table: bool = False,
) -> None:
    """Parse Markdown links, emphasis, superscripts, and clean math into a paragraph."""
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
                    in_table=in_table,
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
                        in_table=in_table,
                    )
                else:
                    _add_styled_run(paragraph, clean_plain_text(inner), base_style, italic=True)
                continue

            if token.startswith("`") and token.endswith("`") and len(token) >= 2:
                code_style = RunStyle(
                    font_size=max(8.5, base_font_size - 0.5),
                    font_name="Consolas",
                    color_hex=color_hex or "1E293B",
                    bold=is_bold_base,
                    italic=False,
                )
                _add_styled_run(paragraph, token[1:-1], code_style)
                continue

            if token.startswith("$") and token.endswith("$") and len(token) >= 2:
                inner_math = token[1:-1].strip()
                if _should_use_plain_runs(inner_math, in_table=in_table):
                    render_latex_as_plain_runs(paragraph, inner_math, base_style)
                else:
                    omath = build_omml_math(inner_math, base_style, display=False)
                    paragraph._p.append(omath)
                continue

            _add_styled_run(paragraph, clean_plain_text(token), base_style)


def _visible_cell_line_len(cell_str: str) -> int:
    """Estimate visible character width of the longest `<br>`-separated line in a cell."""
    plain = re.sub(r"\*\*|\*", "", cell_str)
    plain = clean_plain_text(plain).replace("{", "").replace("}", "")
    parts = [p.strip() for p in re.split(r"<br\s*/?>", plain, flags=re.IGNORECASE)]
    return max((len(p) for p in parts), default=4)


def _max_unbreakable_token_len(cell_str: str) -> int:
    """Return length of longest non-wrapping token (allowing breaks at spaces, `/`, `-`, and `_` on >16-char IDs)."""
    plain = re.sub(r"\*\*|\*", "", cell_str)
    plain = clean_plain_text(plain).replace("{", "").replace("}", "")
    max_tok = 3
    for line in re.split(r"<br\s*/?>", plain, flags=re.IGNORECASE):
        for tok in re.split(r"[\s/\-]+", line.strip()):
            if len(tok) > 16 and "_" in tok:
                # Long underscore IDs get zero-width break opportunities after `_`
                parts = [p + "_" for p in tok.split("_")[:-1]] + [tok.split("_")[-1]]
                max_tok = max(max_tok, *(len(p) for p in parts))
            else:
                max_tok = max(max_tok, len(tok))
    return max_tok


def _compute_proportional_widths_dxa(rows: list[list[str]], n_cols: int, avail_inches: float, font_sz: float = 9.0) -> list[int]:
    """Compute balanced fixed column widths in dxa summing strictly to `avail_inches * 1440` with token-fit floors."""
    total_dxa = int(round(avail_inches * 1440))
    base_min_in = 0.62 if n_cols <= 9 else 0.56
    base_min_dxa = int(round(base_min_in * 1440))

    col_floors_dxa = []
    weights = []
    for j in range(n_cols):
        hdr_len = _visible_cell_line_len(rows[0][j]) if j < len(rows[0]) else 6
        body_lens = sorted(_visible_cell_line_len(r[j]) for r in rows[1:] if j < len(r))
        p90_body = body_lens[int(0.85 * (len(body_lens) - 1))] if body_lens else 6
        max_body = body_lens[-1] if body_lens else 6
        eff = max(min(hdr_len, 22), 0.65 * p90_body + 0.35 * min(max_body, 48), 5.0)
        weights.append(eff ** 0.72)

        # Compute unbreakable token floor in dxa (1 pt = 20 dxa; ~0.55 * font_sz pt per char + 8 pt cell margins)
        max_tok = max((_max_unbreakable_token_len(r[j]) for r in rows if j < len(r)), default=5)
        # Also keep compact CI lines (<=22 chars containing ' to ') on a single line when table has <=9 columns
        max_ci_line = 0
        if n_cols <= 9:
            for r in rows[1:]:
                if j < len(r):
                    for sl in re.split(r"<br\s*/?>", clean_plain_text(re.sub(r"\*\*|\*", "", r[j]))):
                        sl_s = sl.strip()
                        if " to " in sl_s and len(sl_s) <= 23:
                            max_ci_line = max(max_ci_line, len(sl_s))
        target_chars = max(min(max_tok, 18), max_ci_line)
        tok_pt = target_chars * 0.54 * font_sz + 8.5
        col_floors_dxa.append(max(base_min_dxa, int(round(tok_pt * 20))))

    if sum(col_floors_dxa) > total_dxa * 0.92:
        scale = (total_dxa * 0.90) / sum(col_floors_dxa)
        col_floors_dxa = [int(round(f * scale)) for f in col_floors_dxa]

    w_sum = sum(weights)
    raw_dxa = [max(col_floors_dxa[j], int(round(total_dxa * weights[j] / w_sum))) for j in range(n_cols)]
    diff = total_dxa - sum(raw_dxa)
    if diff != 0:
        adjustable = [j for j in range(n_cols) if raw_dxa[j] > col_floors_dxa[j] or diff > 0]
        if not adjustable:
            adjustable = list(range(n_cols))
        adj_w_sum = sum(weights[j] for j in adjustable) or 1.0
        for j in adjustable:
            delta = int(round(diff * weights[j] / adj_w_sum))
            raw_dxa[j] = max(col_floors_dxa[j], raw_dxa[j] + delta) if diff < 0 else raw_dxa[j] + delta
        # Distribute any tiny rounding remainder to the widest column
        widest_j = max(range(n_cols), key=lambda k: raw_dxa[k])
        raw_dxa[widest_j] += total_dxa - sum(raw_dxa)
    return raw_dxa


def _add_page_number_footer(sec) -> None:
    """Add centered automatic 'Page X of Y' numbering to section footer."""
    sec.footer_distance = Inches(0.35)
    footer = sec.footer
    footer.is_linked_to_previous = False
    p = footer.paragraphs[0] if footer.paragraphs else footer.add_paragraph()
    p.text = ""
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

    def _add_run(txt: str):
        r = p.add_run(txt)
        r.font.name = "Calibri"
        r.font.size = Pt(9.0)
        r.font.color.rgb = RGBColor(0x64, 0x74, 0x8B)
        return r

    def _add_field(field_name: str):
        r_begin = _add_run("")
        fld_begin = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="begin"/>')
        r_begin._r.append(fld_begin)
        r_instr = _add_run("")
        instr = parse_xml(f'<w:instrText {nsdecls("w")} xml:space="preserve"> {field_name} </w:instrText>')
        r_instr._r.append(instr)
        r_sep = _add_run("")
        fld_sep = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="separate"/>')
        r_sep._r.append(fld_sep)
        _add_run("1")
        r_end = _add_run("")
        fld_end = parse_xml(f'<w:fldChar {nsdecls("w")} w:fldCharType="end"/>')
        r_end._r.append(fld_end)

    _add_run("Page ")
    _add_field("PAGE")
    _add_run(" of ")
    _add_field("NUMPAGES")


def _configure_section(sec, *, landscape: bool) -> None:
    if landscape:
        sec.orientation = WD_ORIENT.LANDSCAPE
        sec.page_width = Inches(11.0)
        sec.page_height = Inches(8.5)
        sec.top_margin = Inches(0.60)
        sec.bottom_margin = Inches(0.60)
        sec.left_margin = Inches(0.60)
        sec.right_margin = Inches(0.60)
    else:
        sec.orientation = WD_ORIENT.PORTRAIT
        sec.page_width = Inches(8.5)
        sec.page_height = Inches(11.0)
        sec.top_margin = Inches(0.75)
        sec.bottom_margin = Inches(0.75)
        sec.left_margin = Inches(0.65)
        sec.right_margin = Inches(0.65)
    _add_page_number_footer(sec)


def markdown_to_docx(md_path: str, docx_path: str) -> None:
    """Convert a PAGEOPH Markdown manuscript or supplement into a styled DOCX."""
    doc = Document()
    current_landscape = False
    _configure_section(doc.sections[0], landscape=False)
    has_content_in_section = False

    with open(md_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    in_code_block = False
    code_block_lines: list[str] = []
    in_table = False
    table_lines: list[str] = []

    def get_avail_width_in() -> float:
        return 9.80 if current_landscape else 7.20

    def switch_orientation(want_landscape: bool) -> None:
        nonlocal current_landscape, has_content_in_section
        if want_landscape == current_landscape:
            return
        if not has_content_in_section and len(doc.paragraphs) == 0 and len(doc.tables) == 0:
            _configure_section(doc.sections[-1], landscape=want_landscape)
        else:
            new_sec = doc.add_section(WD_SECTION.NEW_PAGE)
            _configure_section(new_sec, landscape=want_landscape)
        current_landscape = want_landscape
        has_content_in_section = False

    def flush_table(table_data: list[str]) -> None:
        nonlocal has_content_in_section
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
        avail_in = get_avail_width_in()

        # Strictly readable 9.0 to 10.0 pt font across all tables
        if n_cols >= 8:
            font_sz, header_sz = 9.0, 9.5
            m_top, m_bot, m_left, m_right = 50, 50, 55, 55
        elif n_cols >= 6:
            font_sz, header_sz = 9.2, 9.5
            m_top, m_bot, m_left, m_right = 55, 55, 65, 65
        else:
            font_sz, header_sz = 9.5, 10.0
            m_top, m_bot, m_left, m_right = 60, 60, 75, 75

        col_widths_dxa = _compute_proportional_widths_dxa(rows, n_cols, avail_in, font_sz=header_sz)

        table = doc.add_table(rows=len(rows), cols=n_cols)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.style = "Table Grid"
        table.autofit = False
        set_table_fixed_grid(table, col_widths_dxa)

        white = RGBColor(0xFF, 0xFF, 0xFF)
        for i, row in enumerate(rows):
            is_header = i == 0
            if is_header:
                set_row_header(table.rows[i])
                set_row_cant_split(table.rows[i])
            else:
                # Allow very long multi-sentence specification rows (>260 chars) to break if needed; keep compact rows intact
                row_char_max = max((len(c) for c in row), default=0)
                if row_char_max <= 180:
                    set_row_cant_split(table.rows[i])

            for j in range(n_cols):
                cell_text = row[j] if j < len(row) else ""
                cell = table.cell(i, j)
                set_cell_exact_width_dxa(cell, col_widths_dxa[j])

                sub_lines = [s.strip() for s in re.split(r"<br\s*/?>", cell_text, flags=re.IGNORECASE)]
                for idx_sl, sl in enumerate(sub_lines):
                    # Insert clean zero-width break opportunities after underscores in >16-char product/regime IDs
                    sl = re.sub(r"\b([A-Za-z0-9]+(?:_[A-Za-z0-9]+){2,})\b", lambda m: m.group(1).replace("_", "_\u200b") if len(m.group(1)) > 16 else m.group(1), sl)
                    p = cell.paragraphs[0] if idx_sl == 0 else cell.add_paragraph()
                    p.paragraph_format.space_before = Pt(1.5 if idx_sl == 0 else 0.5)
                    p.paragraph_format.space_after = Pt(1.5 if idx_sl == len(sub_lines) - 1 else 0.5)
                    p.paragraph_format.line_spacing = 1.08
                    # Render secondary stacked CI lines slightly muted/compact if >=2 lines in body
                    line_fsz = header_sz if is_header else (font_sz - 0.3 if idx_sl > 0 and font_sz >= 9.3 else font_sz)
                    add_inline_formatting(
                        p,
                        sl,
                        base_font_size=line_fsz,
                        is_bold_base=is_header,
                        font_color=white if is_header else None,
                        in_table=True,
                    )
                set_cell_margins(cell, top=m_top, bottom=m_bot, left=m_left, right=m_right)
                if is_header:
                    set_cell_background(cell, "1E3A8A")
                elif i % 2 == 1:
                    set_cell_background(cell, "F8FAFC")

        spacer = doc.add_paragraph()
        spacer.paragraph_format.space_before = Pt(0)
        spacer.paragraph_format.space_after = Pt(4)
        has_content_in_section = True

    for line in lines:
        raw_line = line.rstrip("\r\n")
        stripped_cmd = raw_line.strip().lower()

        if stripped_cmd in ("<!-- landscape -->", "<!-- portrait -->"):
            if in_table:
                flush_table(table_lines)
                table_lines = []
                in_table = False
            switch_orientation(stripped_cmd == "<!-- landscape -->")
            continue

        img_match = re.match(r"^!\[(.*?)\]\((.*?)\)", raw_line.strip())
        if img_match:
            if in_table:
                flush_table(table_lines)
                table_lines = []
                in_table = False
            raw_img_path = img_match.group(2)
            md_dir = os.path.dirname(os.path.abspath(md_path))
            img_path = raw_img_path if os.path.isabs(raw_img_path) else os.path.normpath(os.path.join(md_dir, raw_img_path))
            if os.path.exists(img_path):
                p_img = doc.add_paragraph()
                p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
                p_img.paragraph_format.space_before = Pt(8)
                p_img.paragraph_format.space_after = Pt(3)
                p_img.paragraph_format.keep_with_next = True
                pic_w = Inches(7.8) if current_landscape else Inches(6.5)
                p_img.add_run().add_picture(img_path, width=pic_w)
                has_content_in_section = True
            continue

        if raw_line.startswith("```"):
            if in_code_block:
                in_code_block = False
                p = doc.add_paragraph()
                p.paragraph_format.space_before = Pt(3)
                p.paragraph_format.space_after = Pt(4)
                p.paragraph_format.line_spacing = 1.0
                p.paragraph_format.left_indent = Inches(0.2)
                p.paragraph_format.keep_together = True
                run = p.add_run("\n".join(code_block_lines))
                run.font.name = "Consolas"
                run.font.size = Pt(8.5)
                run.font.color.rgb = RGBColor(0x1E, 0x29, 0x3B)
                code_block_lines = []
                has_content_in_section = True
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
            run = p.add_run("―" * (65 if current_landscape else 50))
            run.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8)
            has_content_in_section = True
            continue

        if raw_line.startswith("$$") and raw_line.endswith("$$") and len(raw_line) >= 4:
            math_text = raw_line[2:-2].strip()
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(6)
            eq_style = RunStyle(font_size=11.0, font_name="Cambria Math", color_hex="0F172A")
            p._p.append(build_omml_math(math_text, eq_style, display=True))
            has_content_in_section = True
            continue

        has_content_in_section = True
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
            if stripped.startswith(("**Table ", "**Panel ")):
                p.paragraph_format.space_before = Pt(7)
                p.paragraph_format.space_after = Pt(2.5)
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
