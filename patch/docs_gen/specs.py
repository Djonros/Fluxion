"""Спеки документов из детерминированных данных: ПЗ (текст+расчёты), ВЗ/ЗИП (таблицы из спецификации)."""
from __future__ import annotations


def vz_xlsx_spec(spec_rows: list[dict], designation: str) -> dict:
    """Ведомость ЗИП по ГОСТ 2.106: строки из спецификации, итог — формулой.

    spec_rows: [{obozn, name, qty, mass, note}]
    """
    headers = ["Обозначение", "Наименование", "Кол. уч.", "Масса, кг", "Примечание"]
    rows = [[r["obozn"], r["name"], r["qty"], r.get("mass", ""), r.get("note", "")]
            for r in spec_rows]
    first, last = 2, len(rows) + 1
    rows.append(["", "Итого, кг", "", f"=SUM(D{first}:D{last})", ""])
    return {
        "sheets": [{
            "name": f"ВЗ {designation}"[:31],
            "headers": headers,
            "rows": rows,
            "widths": [22, 40, 10, 12, 24],
        }]
    }


def pz_spec(draft, calc_blocks: list[dict], spec_rows: list[dict], designation: str) -> dict:
    """ПЗ: текст из Draft (модель+стиль), таблицы — из расчётов и спецификации (код)."""
    sections = []
    for sec, blocks in draft.sections:
        paragraphs = [t for kind, t in blocks if kind == "text"]
        tables = [t for kind, t in blocks if kind == "table"]
        if sec.num == "1":   # исходные данные — детерминированно из спецификации
            tables = [{
                "headers": ["Обозначение", "Наименование", "Кол."],
                "rows": [[r["obozn"], r["name"], r["qty"]] for r in spec_rows],
            }] + tables
        if sec.num == "2" and calc_blocks:   # расчётная часть — из калькулятора
            tables = [{
                "headers": ["Параметр", "Значение", "Запас"],
                "rows": [[c["param"], c["value"], c.get("safety", "")] for c in calc_blocks],
            }] + tables
        sections.append({"num": sec.num, "title": sec.title,
                         "paragraphs": paragraphs, "tables": tables})
    return {"title": f"Пояснительная записка {designation}", "sections": sections}