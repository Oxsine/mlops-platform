#!/usr/bin/env python3
"""Convert docs/ВКР_mlops-platform.md to Word (.docx) with college-style defaults."""

from __future__ import annotations

import re
import sys
from pathlib import Path

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING
from docx.shared import Cm, Pt

ROOT = Path(__file__).resolve().parents[1]
MD_PATH = ROOT / "docs" / "ВКР_mlops-platform.md"
OUT_PATH = ROOT / "docs" / "ВКР_mlops-platform.docx"

STOP_HEADING_RE = re.compile(r"^##\s+Примечание для студента\b")


def _set_run_font(run, name: str = "Times New Roman", size_pt: float = 14) -> None:
    run.font.name = name
    run.font.size = Pt(size_pt)


def configure_document_styles(doc: Document) -> None:
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(14)
    for hn in ("Heading 1", "Heading 2", "Heading 3"):
        try:
            st = doc.styles[hn]
            st.font.name = "Times New Roman"
            st.font.size = Pt(14)
        except KeyError:
            pass


def format_body_paragraph(p) -> None:
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    p.paragraph_format.first_line_indent = Cm(1.25)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)


def format_heading_paragraph(p, level: int) -> None:
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.MULTIPLE
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.first_line_indent = Cm(1.25) if level >= 2 else Cm(0)
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(12)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY


def add_runs_with_inline(p, text: str) -> None:
    if not text.strip():
        return

    pos = 0
    pattern = re.compile(r"(\*\*(.+?)\*\*|`([^`]+)`)")
    for m in pattern.finditer(text):
        if m.start() > pos:
            run = p.add_run(text[pos : m.start()])
            _set_run_font(run, size_pt=14)
        full = m.group(0)
        if full.startswith("**"):
            run = p.add_run(m.group(2))
            _set_run_font(run, size_pt=14)
            run.bold = True
        else:
            run = p.add_run(m.group(3))
            _set_run_font(run, size_pt=12)
            run.font.name = "Courier New"
        pos = m.end()
    if pos < len(text):
        run = p.add_run(text[pos:])
        _set_run_font(run, size_pt=14)


def parse_table_rows(lines: list[str], start: int) -> tuple[list[list[str]], int]:
    rows: list[list[str]] = []
    i = start
    while i < len(lines) and lines[i].strip().startswith("|"):
        raw = lines[i].strip().strip("|").split("|")
        row = [c.strip() for c in raw]
        if row and set("".join(row)) <= {"-", " "}:
            i += 1
            continue
        rows.append(row)
        i += 1
    return rows, i


def add_table(doc: Document, rows: list[list[str]]) -> None:
    if not rows:
        return
    ncols = max(len(r) for r in rows)
    tbl = doc.add_table(rows=len(rows), cols=ncols)
    tbl.style = "Table Grid"
    for ri, row in enumerate(rows):
        for ci in range(ncols):
            cell_text = row[ci] if ci < len(row) else ""
            tbl.rows[ri].cells[ci].text = cell_text
            for p in tbl.rows[ri].cells[ci].paragraphs:
                for r in p.runs:
                    _set_run_font(r, size_pt=12)
                p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE


def _list_para(doc: Document, style_name: str) -> object:
    try:
        return doc.add_paragraph(style=style_name)
    except KeyError:
        return doc.add_paragraph()


def convert(md_text: str) -> Document:
    doc = Document()
    configure_document_styles(doc)

    lines = md_text.splitlines()
    i = 0

    while i < len(lines):
        line = lines[i]
        if STOP_HEADING_RE.match(line.strip()):
            break

        stripped = line.strip()

        if stripped.startswith("|") and "|" in stripped[1:]:
            rows, ni = parse_table_rows(lines, i)
            add_table(doc, rows)
            i = ni
            doc.add_paragraph()
            continue

        if stripped == "---":
            doc.add_paragraph()
            i += 1
            continue

        if stripped.startswith("#"):
            hashes = len(stripped) - len(stripped.lstrip("#"))
            title = stripped[hashes:].strip()
            level = min(max(hashes, 1), 3)
            p = doc.add_heading(title, level=level)
            for r in p.runs:
                _set_run_font(r, size_pt=14)
            format_heading_paragraph(p, hashes)
            i += 1
            continue

        if re.match(r"^\d+\.\s", stripped):
            p = _list_para(doc, "List Number")
            add_runs_with_inline(p, re.sub(r"^\d+\.\s*", "", stripped))
            for r in p.runs:
                _set_run_font(r, size_pt=14)
            p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
            p.paragraph_format.left_indent = Cm(0.63)
            p.paragraph_format.first_line_indent = Cm(-0.63)
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            i += 1
            continue

        if stripped.startswith("– ") or stripped.startswith("- "):
            p = _list_para(doc, "List Bullet")
            add_runs_with_inline(p, stripped[2:])
            for r in p.runs:
                _set_run_font(r, size_pt=14)
            p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
            p.paragraph_format.left_indent = Cm(0.63)
            p.paragraph_format.first_line_indent = Cm(-0.63)
            p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            i += 1
            continue

        if (
            stripped.startswith("*")
            and stripped.endswith("*")
            and len(stripped) > 2
            and stripped.count("*") == 2
        ):
            p = doc.add_paragraph()
            run = p.add_run(stripped[1:-1])
            _set_run_font(run, size_pt=14)
            run.italic = True
            format_body_paragraph(p)
            i += 1
            continue

        if not stripped:
            doc.add_paragraph()
            i += 1
            continue

        p = doc.add_paragraph()
        add_runs_with_inline(p, stripped)
        for r in p.runs:
            _set_run_font(r, size_pt=14)
        format_body_paragraph(p)
        i += 1

    return doc


def main() -> int:
    md_file = MD_PATH if len(sys.argv) < 2 else Path(sys.argv[1])
    out_file = OUT_PATH if len(sys.argv) < 3 else Path(sys.argv[2])
    text = md_file.read_text(encoding="utf-8")
    doc = convert(text)
    out_file.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out_file))
    print(f"Written: {out_file}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
