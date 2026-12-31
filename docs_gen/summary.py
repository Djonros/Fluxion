"""Сводная ведомость проекта: одна Excel-таблица из спецификаций.

Формат снят с образца пользователя (723170.2800001_сводная_ведомость.xlsx):
  - колонки: Позиция | Обозначение | Наименование | Кол-во | Масса, кг |
             Материал | Длина сортамента | Гибка
  - шапка: жирный белый текст на синем 2F5496, тонкие рамки
  - первая строка данных выделена D6E4F0, остальные без заливки
  - ширины: [8, 25, 40, 12, 12, 25, 12, 8]; имя листа — обозначение изделия

Строки собираются из xlsx-ведомостей (созданных create_xlsx/vz_xlsx_spec:
заголовки «Обозначение|Наименование|Кол. на изд.|Масса, кг|Примечание») или
из готовых dict-строк. Одинаковые обозначения суммируются по количеству
(масса — средняя на штуку; в образце масса указана на одну штуку).
"""
from __future__ import annotations

from pathlib import Path

import openpyxl
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

_HEADERS = ["Позиция", "Обозначение", "Наименование", "Кол-во",
            "Масса, кг", "Материал", "Длина сортамента", "Гибка"]
_WIDTHS = [8, 25, 40, 12, 12, 25, 12, 8]
_HEADER_FILL = PatternFill("solid", fgColor="2F5496")
_HEADER_FONT = Font(bold=True, size=10, color="FFFFFF")
_HIGHLIGHT_FILL = PatternFill("solid", fgColor="D6E4F0")
_THIN = Side(style="thin")
_BORDER = Border(top=_THIN, bottom=_THIN, left=_THIN, right=_THIN)
_CENTER = Alignment(horizontal="center", vertical="center", wrap_text=True)
_LEFT = Alignment(horizontal="left", vertical="center", wrap_text=True)

_LEFT_COLS = {2, 5, 6, 7, 8}  # C,F,G,H — слева; остальные по центру (как в образце)


def _merge_rows(rows: list[dict]) -> list[dict]:
    """Складывает одинаковые обозначения: кол-во суммируется, масса — ср. на шт."""
    merged: dict[str, dict] = {}
    order: list[str] = []
    for row in rows:
        key = str(row.get("obozn", "")) or f"#{len(order)}"
        if key in merged:
            acc = merged[key]
            old_qty = acc["qty"]
            new_qty = old_qty + row["qty"]
            # средняя масса на штуку, взвешенная по количеству
            acc["mass"] = (acc["mass"] * old_qty + row["mass"] * row["qty"]) / new_qty if new_qty else row["mass"]
            acc["qty"] = new_qty
        else:
            merged[key] = dict(row)
            order.append(key)
    return [merged[k] for k in order]


def rows_from_xlsx(path: str | Path) -> list[dict]:
    """Читает строки из ведомости: словари {obozn, name, qty, mass, material...}.

    Понимает формат vz_xlsx_spec (шапка «Обозначение/Наименование/Кол. на
    изд./Масса, кг/Примечание», строка «Итого, кг» пропускается) и формат
    образца («Позиция/Обозначение/…»), включая колонки Материал/Длина/Гибка.
    """
    wb = openpyxl.load_workbook(path, data_only=True)
    result: list[dict] = []
    for ws in wb.worksheets:
        headers: dict[int, str] = {}
        for cell in next(ws.iter_rows(min_row=1, max_row=1)):
            if cell.value is not None:
                headers[cell.column] = str(cell.value).strip().lower()
        if not headers:
            continue
        for row in ws.iter_rows(min_row=2):
            values = {col: cell.value for col, cell in zip(sorted(headers), row[:len(headers)])}
            mapped: dict = {}
            for col, header in headers.items():
                value = values.get(col)
                if header in ("обозначение",):
                    mapped["obozn"] = str(value or "").strip()
                elif header.startswith("наименован"):
                    mapped["name"] = str(value or "").strip()
                elif header in ("кол-во", "кол. на изд."):
                    mapped["qty"] = value
                elif header.startswith("масса"):
                    mapped["mass"] = value
                elif header == "материал":
                    mapped["material"] = str(value or "").strip()
                elif "сортамент" in header:
                    mapped["stock_length"] = value
                elif header == "гибка":
                    mapped["bending"] = str(value or "").strip()
            if not mapped.get("obozn") and not mapped.get("name"):
                continue
            if "итого" in str(mapped.get("name", "")).lower():
                continue  # строка итога из vz_xlsx_spec не переносится
            mapped["qty"] = int(mapped["qty"] or 1)
            mapped["mass"] = float(mapped["mass"] or 0.0)
            result.append(mapped)
    return result


def summary_spec(rows: list[dict], designation: str) -> dict:
    """Спека для create_xlsx со стилем образца (стиль применяется в build).

    Колонка «Позиция» остаётся пустой, как в образце пользователя
    (заполняется вручную при комплектовании); порядок строк сохраняется.
    """
    merged = _merge_rows(rows)
    return {
        "sheets": [{
            "name": designation[:31],
            "headers": _HEADERS,
            "rows": [[
                None, r.get("obozn", ""), r.get("name", ""), r.get("qty", ""),
                r.get("mass", ""), r.get("material", ""),
                r.get("stock_length", ""), r.get("bending", ""),
            ] for r in merged],
            "widths": _WIDTHS,
        }],
        "style": "summary",
    }


def apply_summary_style(wb) -> None:
    """Оформляет книгу в стиле образца: шапка синяя, первая строка D6E4F0."""
    ws = wb.active
    for cell in ws[1]:
        cell.fill = _HEADER_FILL
        cell.font = _HEADER_FONT
        cell.alignment = _CENTER
        cell.border = _BORDER
    for row_idx in range(2, ws.max_row + 1):
        for col_idx in range(1, len(_HEADERS) + 1):
            cell = ws.cell(row=row_idx, column=col_idx)
            cell.border = _BORDER
            cell.alignment = _LEFT if col_idx in _LEFT_COLS else _CENTER
            if row_idx == 2:
                cell.fill = _HIGHLIGHT_FILL
            if col_idx == 5 and isinstance(cell.value, float):
                cell.number_format = "0.00"
    for j, width in enumerate(_WIDTHS, start=1):
        ws.column_dimensions[get_column_letter(j)].width = width
    ws.row_dimensions[1].height = 28
