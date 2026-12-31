"""Спецификации документов по нормам ЕСКД: ВР (ведомость), ПЗ (записка).

`vz_xlsx_spec` — ведомость из строк спецификации (лист Excel с итогом =SUM).
`pz_spec` — пояснительная записка: текст из Draft, таблицы из расчётов и ВР.
"""
from __future__ import annotations


def vz_xlsx_spec(spec_rows: list[dict], designation: str) -> dict:
    """Ведомость по ЕСКД 2.106: строки из спецификации, итог — формула.

    spec_rows: [{obozn, name, qty, mass, note}]
    """
    headers = ["Обозначение", "Наименование", "Кол. на изд.", "Масса, кг", "Примечание"]
    rows = [[r.get("obozn", ""), r.get("name", ""), r.get("qty", ""),
             r.get("mass", ""), r.get("note", "")]
            for r in spec_rows]
    first, last = 2, len(rows) + 1
    rows.append(["", "Итого, кг", "", f"=SUM(D{first}:D{last})", ""])
    return {
        "sheets": [{
            "name": f"ВР {designation}"[:31],
            "headers": headers,
            "rows": rows,
            "widths": [22, 40, 10, 12, 24],
        }]
    }


def pz_spec(draft, calc_blocks: list[dict], spec_rows: list[dict], designation: str) -> dict:
    """ПЗ: текст из Draft (абзацы+стиль), таблицы — из расчётов и ВР (ЕСКД).

    draft — docs_gen.draft.Draft (есть sections: [(Section, blocks)]).
    calc_blocks: [{param, value, safety}] — сводка расчёта на запасы.
    """
    sections = []
    for sec, blocks in draft.sections:
        paragraphs = [t for kind, t in blocks if kind == "text"]
        tables = [t for kind, t in blocks if kind == "table"]
        if sec.num == "1":   # исходные данные — дополнены данными из спецификации
            tables = [{
                "headers": ["Обозначение", "Наименование", "Кол."],
                "rows": [[r.get("obozn", ""), r.get("name", ""), r.get("qty", "")]
                         for r in spec_rows],
            }] + tables
        if sec.num == "2" and calc_blocks:   # расчётная часть — из расчёта
            tables = [{
                "headers": ["Параметр", "Значение", "Запас"],
                "rows": [[c.get("param", ""), c.get("value", ""), c.get("safety", "")]
                         for c in calc_blocks],
            }] + tables
        sections.append({"num": sec.num, "title": sec.title,
                         "paragraphs": paragraphs, "tables": tables})
    return {"title": f"Пояснительная записка {designation}", "sections": sections}
