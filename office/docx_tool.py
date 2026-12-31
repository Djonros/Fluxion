"""Создание DOCX по спецификации: пояснительные записки, служебные документы.

Спека:
    {"title": "Пояснительная записка АБВГ.2026",
     "sections": [
         {"num": "1", "title": "Общие сведения",
          "paragraphs": ["текст…", "текст…"],
          "tables": [{"headers": ["A", "B"], "rows": [["1", "2"]]}]}]}

Запись атомарная (через .part), путь проверяется whitelist'ом.
"""
from __future__ import annotations

from pathlib import Path

from docx import Document
from docx.shared import Pt

from tools.fs_util import atomic_write_bytes


def _add_table(doc: Document, table_spec: dict) -> None:
    headers = table_spec.get("headers") or []
    rows = table_spec.get("rows") or []
    if not headers and not rows:
        return
    cols = len(headers) or max((len(r) for r in rows), default=1)
    table = doc.add_table(rows=1 + len(rows), cols=cols)
    table.style = "Table Grid"
    for j, text in enumerate(headers):
        cell = table.rows[0].cells[j]
        cell.text = str(text)
        for run in cell.paragraphs[0].runs:
            run.font.bold = True
        if not cell.paragraphs[0].runs and text:
            cell.paragraphs[0].runs[0].font.bold = True
    for i, row in enumerate(rows, start=1):
        for j in range(cols):
            value = row[j] if j < len(row) else ""
            table.rows[i].cells[j].text = str(value)
    doc.add_paragraph()


def build_docx_bytes(spec: dict) -> bytes:
    """Собирает DOCX в памяти по спеке; без записи на диск (для тестов/агента)."""
    doc = Document()
    title = str(spec.get("title") or "").strip()
    if title:
        heading = doc.add_heading(title, level=0)
        for run in heading.runs:
            run.font.size = Pt(16)
    for section in spec.get("sections") or []:
        num = str(section.get("num") or "").strip()
        sec_title = str(section.get("title") or "").strip()
        heading_text = f"{num} {sec_title}".strip()
        if heading_text:
            doc.add_heading(heading_text, level=1)
        for paragraph in section.get("paragraphs") or []:
            doc.add_paragraph(str(paragraph))
        for table_spec in section.get("tables") or []:
            _add_table(doc, table_spec)
    import io

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def create_docx(path: str | Path, spec: dict, allowed: list[str] | tuple[str, ...] | None = None) -> dict:
    """Создаёт DOCX по спеке; возвращает {"status", "path", "sections", "tables"}."""
    data = build_docx_bytes(spec)
    target = atomic_write_bytes(path, data, allowed)
    sections = len(spec.get("sections") or [])
    tables = sum(len(s.get("tables") or []) for s in spec.get("sections") or [])
    return {"status": "ok", "path": str(target), "sections": sections, "tables": tables}
