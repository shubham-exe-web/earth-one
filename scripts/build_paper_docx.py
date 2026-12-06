from __future__ import annotations

import re
import os
from pathlib import Path
import docx
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.section import WD_SECTION, WD_ORIENTATION
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import nsdecls, qn

# Palette
COLOR_PRIMARY = RGBColor(30, 58, 138)      # Deep Navy #1E3A8A
COLOR_SECONDARY = RGBColor(22, 101, 52)    # Forest Green #166534
COLOR_DARK = RGBColor(31, 41, 55)          # Charcoal #1F2937
COLOR_MUTED = RGBColor(100, 116, 139)      # Slate Gray #64748B
COLOR_WHITE = RGBColor(255, 255, 255)
HEX_PRIMARY = "1E3A8A"
HEX_SECONDARY = "166534"
HEX_LIGHT_ROW = "F8FAFC"
HEX_HEADER_BORDER = "1E3A8A"
HEX_ROW_BORDER = "E2E8F0"
HEX_CODE_BG = "F1F5F9"
HEX_ABSTRACT_BG = "F8FAFC"
HEX_ABSTRACT_BORDER = "2563EB"


def set_cell_margins(cell, top=80, bottom=80, left=80, right=80):
    """Set inner padding for a table cell (in twips/dxa: 20 dxa = 1 pt)."""
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = parse_xml(
        f'<w:tcMar {nsdecls("w")}>'
        f'<w:top w:w="{top}" w:type="dxa"/>'
        f'<w:bottom w:w="{bottom}" w:type="dxa"/>'
        f'<w:left w:w="{left}" w:type="dxa"/>'
        f'<w:right w:w="{right}" w:type="dxa"/>'
        f'</w:tcMar>'
    )
    tcPr.append(tcMar)


def set_cell_shading(cell, hex_color):
    """Set background fill color for a table cell."""
    tcPr = cell._tc.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    tcPr.append(shd)


def set_table_borders(table):
    """Set clean, publication-grade borders for a table."""
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        f'<w:top w:val="single" w:sz="6" w:space="0" w:color="{HEX_PRIMARY}"/>'
        f'<w:bottom w:val="single" w:sz="8" w:space="0" w:color="{HEX_PRIMARY}"/>'
        f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="{HEX_ROW_BORDER}"/>'
        f'<w:left w:val="none"/>'
        f'<w:right w:val="none"/>'
        f'<w:insideV w:val="none"/>'
        f'</w:tblBorders>'
    )
    tblPr.append(borders)


def format_math_text(text: str) -> str:
    """Clean LaTeX math markup for clean Word rendering."""
    s = text
    s = s.replace(r'\bigl(', '(').replace(r'\bigr)', ')').replace(r'\bigl', '').replace(r'\bigr', '')
    s = re.sub(r'\\widehat\{?\\text\{([^}]+)\}\}?_\{([^}]+)\}', r'\1̂_{\2}', s)
    s = re.sub(r'\\widehat\{?([A-Za-z0-9]+)\}?_\{([^}]+)\}', r'\1̂_{\2}', s)
    s = re.sub(r'\\widehat\{([^}]+)\}', r'\1̂', s)
    s = re.sub(r'\\text\{([^}]+)\}', r'\1', s)
    s = re.sub(r'\\mathbf\{([^}]+)\}', r'\1', s)
    s = re.sub(r'\\mathcal\{([^}]+)\}', r'\1', s)
    s = re.sub(r'\\operatorname\{([^}]+)\}', r'\1', s)
    s = re.sub(r'\\mathbb\{I\}', r'1', s)
    s = re.sub(r'\\mathbb\{([^}]+)\}', r'\1', s)
    s = s.replace(r'\tilde{O}', 'Õ').replace(r'\hat{y}', 'ŷ').replace(r'\bar{r}', 'r̄')
    s = re.sub(r'\\tilde\{([^}]+)\}', r'\1̃', s)
    s = re.sub(r'\\hat\{([^}]+)\}', r'\1̂', s)
    s = s.replace(r'\begin{cases}', '{ ').replace(r'\end{cases}', ' }').replace(r'\begin{bmatrix}', '[ ').replace(r'\end{bmatrix}', ' ]').replace(r'\\', '; ')
    s = s.replace('&', ' ')
    s = s.replace(r'\left', '').replace(r'\right', '').replace(r'\!', '')
    s = s.replace(r'\qquad', '  ').replace(r'\quad', ' ')
    s = s.replace(r'\vert{}', '|').replace(r'\vert', '|')
    s = s.replace(r'\lvert', '|').replace(r'\rvert', '|')
    s = s.replace(r'\ge', '≥').replace(r'\le', '≤').replace(r'\approx', '≈').replace(r'\sim', '~')
    s = s.replace(r'\Delta', 'Δ').replace(r'\sigma', 'σ').replace(r'\tau', 'τ')
    s = s.replace(r'\theta', 'θ').replace(r'\kappa', 'κ').replace(r'\beta', 'β')
    s = s.replace(r'\lambda', 'λ').replace(r'\alpha', 'α').replace(r'\mu', 'μ').replace(r'\rho', 'ρ')
    s = s.replace(r'\times', '×').replace(r'\cdot', '·').replace(r'\pm', '±')
    s = s.replace(r'\to', '→').replace(r'\in', '∈').replace(r'\land', '∧')
    s = s.replace(r'\%', '%').replace(r'\{', '{').replace(r'\}', '}')
    s = s.replace(r'\circ', '°').replace(r'\dots', '…').replace(r'\sum', '∑')
    s = s.replace(r'\epsilon', 'ε').replace(r'\partial', '∂').replace(r'\_', '_')
    s = s.replace(r'\^°', '°').replace('^°', '°').replace('^\\circ', '°')
    s = s.replace(r'\;', ' ').replace(r'\,', ' ')
    for cmd in (r'\exp', r'\min', r'\max', r'\cos', r'\sin', r'\log'):
        s = s.replace(cmd, cmd[1:])
    while r'\frac{' in s:
        idx = s.find(r'\frac{')
        def _extract_brace(text_str: str, start: int) -> tuple[str, int] | None:
            if start >= len(text_str) or text_str[start] != '{':
                return None
            depth = 0
            for pos in range(start, len(text_str)):
                if text_str[pos] == '{':
                    depth += 1
                elif text_str[pos] == '}':
                    depth -= 1
                    if depth == 0:
                        return text_str[start + 1:pos], pos + 1
            return None
        num = _extract_brace(s, idx + 5)
        if not num:
            break
        den = _extract_brace(s, num[1])
        if not den:
            break
        def _wrap_term(term: str) -> str:
            t = term.strip()
            if any(op in t for op in (' + ', ' - ', ' · ', ' / ', '·')) or (
                t.startswith('-') and ' ' in t
            ):
                if not (t.startswith('(') and t.endswith(')')):
                    return f"({t})"
            return t

        s = s[:idx] + f"{_wrap_term(num[0])} / {_wrap_term(den[0])}" + s[den[1]:]
    s = s.replace('^0', '⁰').replace('_2', '₂').replace('^2', '²').replace('^3', '³')
    s = s.replace('CO2', 'CO₂').replace('CO2e', 'CO₂e')
    s = s.replace('$', '')
    return s


def add_math_runs(paragraph, math_str: str, font_size=None, color=COLOR_DARK, bold=False, italic=True):
    """Render math string into native Word runs with nested subscript/superscript formatting and zero raw braces."""
    s = format_math_text(math_str)
    # Flatten nested subscripts like A_{loss, z} -> A_loss,z so regex splits cleanly
    s = re.sub(r'_\{([^{}]*)\{([^{}]*)\}([^{}]*)\}', r'_\1\2\3', s)
    s = re.sub(r'_\{([^{}]+)\}', lambda m: '_' + m.group(1).replace('_', ''), s)
    s = re.sub(r'\^\{([^{}]+)\}', lambda m: '^' + m.group(1), s)
    parts = re.split(r'(_[A-Za-z0-9,.\-]+|\^[A-Za-z0-9,.\-°]+)', s)
    for part in parts:
        if not part:
            continue
        r = paragraph.add_run()
        r.font.name = 'Cambria Math'
        r.italic = italic
        r.bold = bold
        r.font.color.rgb = color
        if font_size is not None:
            r.font.size = font_size
        if part.startswith('_'):
            r.font.subscript = True
            r.text = part[1:].replace('{', '').replace('}', '').replace('_', '')
        elif part.startswith('^'):
            r.font.superscript = True
            r.text = part[1:].replace('{', '').replace('}', '')
        else:
            r.text = part.replace('{', '').replace('}', '').replace('_', ' ')


def add_formatted_runs(paragraph, text: str, default_bold=False, default_italic=False, default_color=COLOR_DARK):
    """Parse inline markdown formatting (**bold**, *italic*, links, `code`, math $...$) and add runs."""
    text = text.replace(r'\_', '_').replace(r'\*', '*')
    
    token_pattern = re.compile(
        r'(\[[^\]]+\]\([^)]+\)|\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`|\$[^$]+\$)'
    )
    tokens = token_pattern.split(text)
    
    for token in tokens:
        if not token:
            continue
        run = paragraph.add_run()
        run.font.name = 'Calibri'
        run.font.color.rgb = default_color
        run.bold = default_bold
        run.italic = default_italic
        
        if token.startswith('[') and '](' in token and token.endswith(')'):
            m = re.match(r'\[([^\]]+)\]\(([^)]+)\)', token)
            if m:
                label, url = m.groups()
                clean_label = label.strip('`')
                run.text = clean_label
                if clean_label != label:
                    run.font.name = 'Consolas'
                    run.font.size = Pt(9.0)
                run.font.color.rgb = RGBColor(37, 99, 235)
                run.underline = True
            else:
                run.text = token
        elif token.startswith('**') and token.endswith('**'):
            inner = token[2:-2]
            run.bold = True
            run.text = format_math_text(inner)
        elif token.startswith('*') and token.endswith('*'):
            inner = token[1:-1]
            run.italic = True
            run.text = format_math_text(inner)
        elif token.startswith('`') and token.endswith('`'):
            inner = token[1:-1]
            run.font.name = 'Consolas'
            run.font.size = Pt(9.0)
            run.font.color.rgb = RGBColor(15, 23, 42)
            run.text = inner
        elif token.startswith('$') and token.endswith('$'):
            inner = token[1:-1].strip()
            sup_match = re.match(r'^\^\{?([^}]+)\}?$', inner)
            if sup_match:
                run.font.superscript = True
                run.text = sup_match.group(1)
            else:
                paragraph._p.remove(run._r)
                add_math_runs(paragraph, inner, color=default_color, bold=default_bold, italic=True)
        elif token.startswith('[') and '](' in token and token.endswith(')'):
            m = re.match(r'\[([^\]]+)\]\(([^)]+)\)', token)
            if m:
                label, url = m.groups()
                run.text = label
                run.font.color.rgb = RGBColor(37, 99, 235)
                run.underline = True
            else:
                run.text = token
        else:
            run.text = format_math_text(token)


def create_styled_document(title: str, subtitle: str) -> docx.Document:
    """Initialize Document with standard 1-inch margins, styles, headers, and footers."""
    doc = docx.Document()
    
    for section in doc.sections:
        section.orientation = WD_ORIENTATION.PORTRAIT
        section.page_width = Inches(8.5)
        section.page_height = Inches(11.0)
        section.top_margin = Inches(1.0)
        section.bottom_margin = Inches(1.0)
        section.left_margin = Inches(1.0)
        section.right_margin = Inches(1.0)
        section.different_first_page_header_footer = True
        
        header = section.header
        hp = header.paragraphs[0]
        hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
        hrun = hp.add_run(f"Earth One Forest (Module 4) — {title}")
        hrun.font.name = 'Calibri'
        hrun.font.size = Pt(8.5)
        hrun.font.color.rgb = COLOR_MUTED
        
        footer = section.footer
        fp = footer.paragraphs[0]
        fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        frun = fp.add_run("Earth One Autonomous Earth Observation Collective • Pre-Print / Research Package")
        frun.font.name = 'Calibri'
        frun.font.size = Pt(8.5)
        frun.font.color.rgb = COLOR_MUTED

    normal_style = doc.styles['Normal']
    normal_style.font.name = 'Calibri'
    normal_style.font.size = Pt(10.5)
    normal_style.font.color.rgb = COLOR_DARK
    normal_style.paragraph_format.widow_control = True
    normal_style.paragraph_format.line_spacing = 1.15
    normal_style.paragraph_format.space_after = Pt(4)
    
    return doc


def render_markdown_table(doc: docx.Document, table_lines: list[str]):
    """Convert raw markdown table lines into a beautifully formatted Word table."""
    if len(table_lines) < 2:
        return
        
    def split_row(line):
        parts = [c.strip() for c in line.split("|")]
        if len(parts) >= 2 and parts[0] == "" and parts[-1] == "":
            return parts[1:-1]
        return [p for p in parts if p]

    header_cells = split_row(table_lines[0])
    num_cols = len(header_cells)
    if num_cols == 0:
        return

    data_row_start = 1
    col_alignments = []
    if len(table_lines) > 1 and re.match(r'^[|:\-\s]+$', table_lines[1]):
        data_row_start = 2
        align_tokens = split_row(table_lines[1])
        for tok in align_tokens:
            if tok.startswith(":") and tok.endswith(":"):
                col_alignments.append(WD_ALIGN_PARAGRAPH.CENTER)
            elif tok.endswith(":"):
                col_alignments.append(WD_ALIGN_PARAGRAPH.RIGHT)
            else:
                col_alignments.append(WD_ALIGN_PARAGRAPH.LEFT)
    while len(col_alignments) < num_cols:
        col_alignments.append(WD_ALIGN_PARAGRAPH.LEFT)

    data_rows = []
    for line in table_lines[data_row_start:]:
        r = split_row(line)
        if len(r) == 0:
            continue
        if len(r) < num_cols:
            r = r + [""] * (num_cols - len(r))
        elif len(r) > num_cols:
            r = r[:num_cols]
        data_rows.append(r)

    current_sec = doc.sections[-1]
    is_landscape = (current_sec.orientation == WD_ORIENTATION.LANDSCAPE)
    avail_width_in = current_sec.page_width.inches - current_sec.left_margin.inches - current_sec.right_margin.inches

    switched_to_landscape = False
    if (not is_landscape) and num_cols >= 12:
        sec = doc.add_section(WD_SECTION.NEW_PAGE)
        sec.orientation = WD_ORIENTATION.LANDSCAPE
        sec.page_width = Inches(11.0)
        sec.page_height = Inches(8.5)
        sec.top_margin = Inches(0.8)
        sec.bottom_margin = Inches(0.8)
        sec.left_margin = Inches(0.8)
        sec.right_margin = Inches(0.8)
        sec.header.is_linked_to_previous = True
        sec.footer.is_linked_to_previous = True
        avail_width_in = 9.4
        switched_to_landscape = True

    if header_cells and header_cells[0] == "Reference Name" and num_cols == 7:
        col_weights = [2.2, 2.8, 1.0, 1.8, 1.0, 1.0, 4.2]
    elif header_cells and header_cells[0] == "Test File" and num_cols == 4:
        col_weights = [2.5, 0.8, 3.3, 0.9]
    else:
        col_weights = []
        for col_idx in range(num_cols):
            h_text = header_cells[col_idx]
            h_len = len(h_text)
            d_lens = [len(r[col_idx]) for r in data_rows] if data_rows else [h_len]
            max_d = max(d_lens) if d_lens else h_len
            avg_d = sum(d_lens) / max(len(d_lens), 1)
            eff = max(h_len * 0.75, avg_d * 0.85, max_d * 0.5, 4.0)
            if col_idx == 0 and h_text == "Tile ID":
                eff *= 1.45
            col_weights.append(eff ** 0.75)

    tot_weight = sum(col_weights)
    if header_cells and header_cells[0] == "Test File" and num_cols == 4:
        col_widths = [Inches(avail_width_in * (w / tot_weight)) for w in col_weights]
        col_widths[0] = Inches(2.5)
        rem = avail_width_in - 2.5
        rem_w = sum(col_weights[1:])
        for j in range(1, num_cols):
            col_widths[j] = Inches(rem * (col_weights[j] / rem_w))
    else:
        col_widths = [Inches(avail_width_in * (w / tot_weight)) for w in col_weights]

    if header_cells and header_cells[0] == "Component":
        pad_v, pad_h = 40, 30
        data_font_size = Pt(7.5)
        hdr_font_size = Pt(8.0)
    elif num_cols <= 5:
        pad_v, pad_h = 100, 120
        data_font_size = Pt(9.0)
        hdr_font_size = Pt(9.5)
    elif num_cols <= 8:
        pad_v, pad_h = 60, 70
        data_font_size = Pt(8.0)
        hdr_font_size = Pt(8.0) if num_cols >= 7 else Pt(8.5)
    else:
        pad_v, pad_h = 40, 50
        data_font_size = Pt(7.0)
        hdr_font_size = Pt(7.5)

    total_rows = 1 + len(data_rows)
    table = doc.add_table(rows=total_rows, cols=num_cols)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table)

    tblPr = table._tbl.tblPr
    tblW_dxa = int(avail_width_in * 1440)
    tblW = parse_xml(f'<w:tblW {nsdecls("w")} w:w="{tblW_dxa}" w:type="dxa"/>')
    tblPr.append(tblW)
    tblPr.append(parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>'))

    # 1. Header
    hdr_row = table.rows[0]
    trPr = hdr_row._tr.get_or_add_trPr()
    trPr.append(parse_xml(f'<w:tblHeader {nsdecls("w")}/>'))
    trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))

    for col_idx, text in enumerate(header_cells):
        cell = hdr_row.cells[col_idx]
        cell.width = col_widths[col_idx]
        set_cell_shading(cell, HEX_PRIMARY)
        set_cell_margins(cell, top=pad_v + 30, bottom=pad_v + 30, left=pad_h, right=pad_h)
        p = cell.paragraphs[0]
        p.alignment = col_alignments[col_idx]
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.keep_with_next = True
        add_formatted_runs(p, text, default_bold=True, default_color=COLOR_WHITE)
        for r in p.runs:
            r.font.size = hdr_font_size
            r.font.color.rgb = COLOR_WHITE

    # 2. Rows
    for row_idx, row_data in enumerate(data_rows, start=1):
        row = table.rows[row_idx]
        rPr = row._tr.get_or_add_trPr()
        rPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
        
        is_even = (row_idx % 2 == 0)
        shading_hex = HEX_LIGHT_ROW if is_even else "FFFFFF"

        for col_idx, cell_value in enumerate(row_data):
            cell = row.cells[col_idx]
            cell.width = col_widths[col_idx]
            if is_even:
                set_cell_shading(cell, shading_hex)
            set_cell_margins(cell, top=pad_v, bottom=pad_v, left=pad_h, right=pad_h)
            p = cell.paragraphs[0]
            p.alignment = col_alignments[col_idx]
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.02
            p.paragraph_format.keep_with_next = False
            
            clean_cell = cell_value.replace(r'\_', '_').replace(r'\*', '*')
            add_formatted_runs(p, clean_cell, default_color=COLOR_DARK)
            for r in p.runs:
                if col_idx == 0 and header_cells[0] in ("Tile ID", "Test File"):
                    r.font.size = Pt(7.5)
                else:
                    r.font.size = data_font_size

    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_after = Pt(2)

    if switched_to_landscape:
        sec = doc.add_section(WD_SECTION.NEW_PAGE)
        sec.orientation = WD_ORIENTATION.PORTRAIT
        sec.page_width = Inches(8.5)
        sec.page_height = Inches(11.0)
        sec.top_margin = Inches(1.0)
        sec.bottom_margin = Inches(1.0)
        sec.left_margin = Inches(1.0)
        sec.right_margin = Inches(1.0)
        sec.header.is_linked_to_previous = True
        sec.footer.is_linked_to_previous = True


def build_docx_from_markdown(md_path: Path, output_docx_path: Path, doc_title: str, doc_subtitle: str):
    """Parse structured markdown and compile into a publication-grade DOCX."""
    print(f"Reading markdown from: {md_path}")
    md_content = md_path.read_text(encoding="utf-8")
    lines = md_content.splitlines()
    
    doc = create_styled_document(doc_title, doc_subtitle)
    
    i = 0
    in_code_block = False
    code_block_lines = []
    in_table = False
    table_lines = []
    in_references = False

    def _strip_trailing_empty_paras():
        while doc.paragraphs and doc.paragraphs[-1].text.strip() == "" and len(doc.paragraphs[-1]._element.xpath(".//w:drawing")) == 0:
            el = doc.paragraphs[-1]._element
            el.getparent().remove(el)

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        if stripped.startswith("## References") or stripped.startswith("## Supplementary References"):
            in_references = True

        if stripped == "<!-- section: landscape -->":
            if in_table and table_lines:
                render_markdown_table(doc, table_lines)
                in_table = False
                table_lines = []
            if doc.sections[-1].orientation != WD_ORIENTATION.LANDSCAPE:
                _strip_trailing_empty_paras()
                sec = doc.add_section(WD_SECTION.NEW_PAGE)
                sec.orientation = WD_ORIENTATION.LANDSCAPE
                sec.page_width = Inches(11.0)
                sec.page_height = Inches(8.5)
                sec.top_margin = Inches(0.8)
                sec.bottom_margin = Inches(0.8)
                sec.left_margin = Inches(0.8)
                sec.right_margin = Inches(0.8)
                sec.header.is_linked_to_previous = True
                sec.footer.is_linked_to_previous = True
            i += 1
            continue

        if stripped == "<!-- section: portrait -->":
            if in_table and table_lines:
                render_markdown_table(doc, table_lines)
                in_table = False
                table_lines = []
            if doc.sections[-1].orientation != WD_ORIENTATION.PORTRAIT:
                _strip_trailing_empty_paras()
                sec = doc.add_section(WD_SECTION.NEW_PAGE)
                sec.orientation = WD_ORIENTATION.PORTRAIT
                sec.page_width = Inches(8.5)
                sec.page_height = Inches(11.0)
                sec.top_margin = Inches(1.0)
                sec.bottom_margin = Inches(1.0)
                sec.left_margin = Inches(1.0)
                sec.right_margin = Inches(1.0)
                sec.header.is_linked_to_previous = True
                sec.footer.is_linked_to_previous = True
            i += 1
            continue

        if stripped.startswith("```"):
            if not in_code_block:
                in_code_block = True
                code_block_lines = []
            else:
                in_code_block = False
                table = doc.add_table(rows=1, cols=1)
                table.alignment = WD_TABLE_ALIGNMENT.CENTER
                trPr = table.rows[0]._tr.get_or_add_trPr()
                trPr.append(parse_xml(f'<w:cantSplit {nsdecls("w")}/>'))
                cell = table.cell(0, 0)
                set_cell_shading(cell, HEX_CODE_BG)
                set_cell_margins(cell, top=140, bottom=140, left=180, right=180)
                
                cp = cell.paragraphs[0]
                cp.paragraph_format.space_before = Pt(2)
                cp.paragraph_format.space_after = Pt(2)
                cp.paragraph_format.line_spacing = 1.05
                crun = cp.add_run("\n".join(code_block_lines))
                crun.font.name = 'Consolas'
                crun.font.size = Pt(8.0)
                crun.font.color.rgb = RGBColor(30, 41, 59)
                
                spacer = doc.add_paragraph()
                spacer.paragraph_format.space_after = Pt(4)
                spacer.paragraph_format.line_spacing = 1.0
            i += 1
            continue
            
        if in_code_block:
            code_block_lines.append(line)
            i += 1
            continue
            
        if stripped.startswith("|") and stripped.endswith("|"):
            if not in_table:
                in_table = True
                table_lines = [line]
            else:
                table_lines.append(line)
            i += 1
            continue
        elif in_table:
            in_table = False
            render_markdown_table(doc, table_lines)
            table_lines = []
            
        if stripped in ["---", "***", "___"]:
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(6)
            pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="6" w:space="1" w:color="{HEX_ROW_BORDER}"/></w:pBdr>')
            p._p.get_or_add_pPr().append(pBdr)
            i += 1
            continue
            
        if stripped.startswith("$$") and stripped.endswith("$$") and len(stripped) > 4:
            math_text = stripped[2:-2].strip()
            p = doc.add_paragraph()
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.space_before = Pt(6)
            p.paragraph_format.space_after = Pt(6)
            add_math_runs(p, math_text, font_size=Pt(11.0), color=COLOR_PRIMARY, italic=True)
            i += 1
            continue

        if stripped.startswith("# "):
            title_text = stripped[2:].strip()
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(12)
            p.paragraph_format.space_after = Pt(6)
            run = p.add_run(title_text)
            run.font.name = 'Calibri'
            run.font.size = Pt(22)
            run.bold = True
            run.font.color.rgb = COLOR_PRIMARY
            i += 1
            continue
            
        elif stripped.startswith("## "):
            h2_text = stripped[3:].strip()
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(14)
            p.paragraph_format.space_after = Pt(4)
            p.paragraph_format.keep_with_next = True
            
            pBdr = parse_xml(f'<w:pBdr {nsdecls("w")}><w:bottom w:val="single" w:sz="8" w:space="3" w:color="{HEX_PRIMARY}"/></w:pBdr>')
            p._p.get_or_add_pPr().append(pBdr)
            
            add_formatted_runs(p, h2_text, default_bold=True, default_color=COLOR_PRIMARY)
            for r in p.runs:
                r.font.size = Pt(14)
            i += 1
            continue
            
        elif stripped.startswith("### "):
            h3_text = stripped[4:].strip()
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(11)
            p.paragraph_format.space_after = Pt(3)
            p.paragraph_format.keep_with_next = True
            add_formatted_runs(p, h3_text, default_bold=True, default_color=COLOR_SECONDARY)
            for r in p.runs:
                r.font.size = Pt(12)
            i += 1
            continue
            
        elif stripped.startswith("#### "):
            h4_text = stripped[5:].strip()
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.keep_with_next = True
            add_formatted_runs(p, h4_text, default_bold=True, default_color=COLOR_DARK)
            for r in p.runs:
                r.font.size = Pt(11)
            i += 1
            continue

        if stripped.startswith("**") and ":**" in stripped and not (stripped.startswith("**Table") or stripped.startswith("**Supplementary Table")):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(1)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.line_spacing = 1.15
            add_formatted_runs(p, stripped, default_color=COLOR_DARK)
            i += 1
            continue

        if stripped.startswith(">"):
            quote_text = stripped.lstrip("> ").strip()
            table = doc.add_table(rows=1, cols=1)
            table.alignment = WD_TABLE_ALIGNMENT.CENTER
            cell = table.cell(0, 0)
            set_cell_shading(cell, HEX_ABSTRACT_BG)
            set_cell_margins(cell, top=100, bottom=100, left=140, right=140)
            tcPr = cell._tc.get_or_add_tcPr()
            tcBorders = parse_xml(
                f'<w:tcBorders {nsdecls("w")}>'
                f'<w:left w:val="single" w:sz="18" w:space="0" w:color="{HEX_ABSTRACT_BORDER}"/>'
                f'<w:top w:val="none"/><w:right w:val="none"/><w:bottom w:val="none"/>'
                f'</w:tcBorders>'
            )
            tcPr.append(tcBorders)
            qp = cell.paragraphs[0]
            qp.paragraph_format.space_after = Pt(0)
            add_formatted_runs(qp, quote_text, default_italic=True, default_color=COLOR_DARK)
            spacer = doc.add_paragraph()
            spacer.paragraph_format.space_after = Pt(2)
            i += 1
            continue

        bullet_match = re.match(r'^(\*|-|\+)\s+(.+)$', stripped)
        num_match = re.match(r'^(\d+)\.\s+(.+)$', stripped)
        
        if bullet_match:
            item_text = bullet_match.group(2)
            p = doc.add_paragraph(style='List Bullet')
            p.paragraph_format.space_before = Pt(0.5)
            p.paragraph_format.space_after = Pt(1.5)
            p.paragraph_format.line_spacing = 1.12
            p.paragraph_format.widow_control = True
            add_formatted_runs(p, item_text)
            i += 1
            continue
        elif num_match:
            num_idx = num_match.group(1)
            item_text = num_match.group(2)
            p = doc.add_paragraph()
            p.paragraph_format.left_indent = Inches(0.30)
            p.paragraph_format.first_line_indent = Inches(-0.20)
            p.paragraph_format.space_before = Pt(0) if in_references else Pt(0.5)
            p.paragraph_format.space_after = Pt(1.5)
            p.paragraph_format.line_spacing = 1.05 if in_references else 1.12
            p.paragraph_format.widow_control = True
            nrun = p.add_run(f"{num_idx}. ")
            nrun.bold = True
            nrun.font.name = 'Calibri'
            nrun.font.color.rgb = COLOR_DARK
            add_formatted_runs(p, item_text)
            i += 1
            continue

        if stripped.startswith("**Table") or stripped.startswith("**Supplementary Table"):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(8)
            p.paragraph_format.space_after = Pt(2)
            p.paragraph_format.keep_with_next = True
            add_formatted_runs(p, stripped, default_bold=True, default_color=COLOR_PRIMARY)
            i += 1
            continue

        if stripped.startswith("**Figure") or stripped.startswith("**Fig."):
            p = doc.add_paragraph()
            p.paragraph_format.space_before = Pt(2)
            p.paragraph_format.space_after = Pt(10)
            p.paragraph_format.line_spacing = 1.15
            add_formatted_runs(p, stripped, default_color=COLOR_DARK)
            for r in p.runs:
                r.font.size = Pt(9.5)
            i += 1
            continue

        if stripped.startswith(">"):
            callout_lines = []
            while i < len(lines) and lines[i].strip().startswith(">"):
                cline = re.sub(r'^>\s*', '', lines[i].strip())
                if re.match(r'^\[!(?:WARNING|NOTE|IMPORTANT|TIP|CAUTION)\]\s*$', cline, re.IGNORECASE):
                    i += 1
                    continue
                cline = re.sub(r'^\[!(?:WARNING|NOTE|IMPORTANT|TIP|CAUTION)\]\s*', '', cline, flags=re.IGNORECASE)
                if cline:
                    callout_lines.append(cline)
                i += 1
            if callout_lines:
                p = doc.add_paragraph()
                p.paragraph_format.left_indent = Inches(0.25)
                p.paragraph_format.right_indent = Inches(0.15)
                p.paragraph_format.space_before = Pt(4)
                p.paragraph_format.space_after = Pt(6)
                p.paragraph_format.line_spacing = 1.15
                add_formatted_runs(p, " ".join(callout_lines), default_italic=True, default_color=COLOR_DARK)
            continue

        if not stripped:
            i += 1
            continue

        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(2)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.line_spacing = 1.15
        p.paragraph_format.widow_control = True
        add_formatted_runs(p, stripped)
        i += 1

    if in_table and table_lines:
        render_markdown_table(doc, table_lines)

    output_docx_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(output_docx_path))
    print(f"✅ Generated: {output_docx_path} ({output_docx_path.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    repo_root = Path("/Users/shubhamsharma/Earth-One")
    docs_dir = repo_root / "docs"
    
    # 1. Manuscript
    ms_md = docs_dir / "PAPER_4_1_MANUSCRIPT.md"
    ms_docx = docs_dir / "PAPER_4_1_MANUSCRIPT.docx"
    build_docx_from_markdown(
        md_path=ms_md,
        output_docx_path=ms_docx,
        doc_title="Manuscript",
        doc_subtitle="Global Multimodal Forest Disturbance Assessment and Autonomous Attribution"
    )
    
    # 2. Supplementary Information
    si_md = docs_dir / "PAPER_4_1_SUPPLEMENTARY_INFORMATION.md"
    si_docx = docs_dir / "PAPER_4_1_SUPPLEMENTARY_INFORMATION.docx"
    build_docx_from_markdown(
        md_path=si_md,
        output_docx_path=si_docx,
        doc_title="Supplementary Information",
        doc_subtitle="Extended Notes, Mathematical Derivations, and Comprehensive Audit Ledgers"
    )
