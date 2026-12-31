"""Создание XLSX по спецификации: ведомости, таблицы расчётов, формулы.

Спека:
    {"sheets": [
        {"name": "ВР АБВГ.2026",
         "headers": ["Обозначение", "Наименование", "Кол.", "Масса, кг"],
         "rows": [["АБВГ.301214.001", "Пластина", 2, 0.4], ["", "Итого, кг", "", "=SUM(D2:D3)"]],
         "widths": [22, 40, 10, 12]}]}

Формулы задаются текстом со знаком "=" — openpyxl сохраняет их как формулы.
Запись атомарная, путь проверяется whitelist'ом.
"""
from __future__ import annotations

from pathlib import Path

import openpyxl
from openpyxl.utils import get_column_letter

from tools.fs_util import atomic_write_bytes


def build_xlsx_bytes(spec: dict) -> bytes:
    """Собирает XLSX в памяти по спеке; без записи на диск."""
    wb = openpyxl.Workbook()
    default = wb.active
    sheets = spec.get("sheets") or []
    if not sheets:
        sheets = [{"name": "Лист1", "headers": [], "rows": []}]
    for index, sheet_spec in enumerate(sheets):
        ws = wb.active if index == 0 else wb.create_sheet()
        ws.title = str(sheet_spec.get("name") or f"Лист{index + 1}")[:31]
        headers = sheet_spec.get("headers") or []
        for j, text in enumerate(headers, start=1):
            cell = ws.cell(row=1, column=j, value=text)
            cell.font = openpyxl.styles.Font(bold=True)
        for i, row in enumerate(sheet_spec.get("rows") or [], start=2):
            for j, value in enumerate(row, start=1):
                ws.cell(row=i, column=j, value=value)
        widths = sheet_spec.get("widths") or []
        for j, width in enumerate(widths, start=1):
            ws.column_dimensions[get_column_letter(j)].width = float(width)
    if default in wb.sheetnames and len(wb.sheetnames) > 1 and default.title == "Sheet":
        del wb[default.title]
    if spec.get("style") == "summary":
        from docs_gen.summary import apply_summary_style

        apply_summary_style(wb)
    import io

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def create_xlsx(path: str | Path, spec: dict, allowed: list[str] | tuple[str, ...] | None = None) -> dict:
    """Создаёт XLSX по спеке; возвращает {"status", "path", "sheets", "rows"}."""
    data = build_xlsx_bytes(spec)
    target = atomic_write_bytes(path, data, allowed)
    sheets = spec.get("sheets") or []
    rows = sum(len(s.get("rows") or []) for s in sheets)
    return {"status": "ok", "path": str(target), "sheets": len(sheets), "rows": rows}
