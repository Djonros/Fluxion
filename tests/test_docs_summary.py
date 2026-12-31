"""Сводная ведомость (docs_gen/summary.py): стиль образца, слияние по обозначениям."""
import pytest
from pathlib import Path

openpyxl = pytest.importorskip("openpyxl")

from docs_gen.summary import (
    _HEADERS,
    apply_summary_style,
    rows_from_xlsx,
    summary_spec,
)
from office.xlsx_tool import create_xlsx

ROWS = [
    {"obozn": "АБВГ.2800023", "name": "Настил боковой №11", "qty": 1,
     "mass": 23.655577, "material": "Лист чечевица-3 Ст3пс ГОСТ 8568-77"},
    {"obozn": "АБВГ.2800022", "name": "Настил боковой №10", "qty": 2,
     "mass": 25.840944, "material": "Лист чечевица-3 Ст3пс ГОСТ 8568-77"},
    {"obozn": "АБВГ.2800023", "name": "Настил боковой №11", "qty": 1,
     "mass": 23.655577, "material": "Лист чечевица-3 Ст3пс ГОСТ 8568-77"},
]


def test_summary_style_matches_sample(tmp_path):
    """Шапка 2F5496/белый bold, первая строка D6E4F0, рамки, ширины — как в образце."""
    res = create_xlsx(tmp_path / "s.xlsx", summary_spec(ROWS, "АБВГ.2800001"), allowed=[str(tmp_path)])
    assert res["status"] == "ok"
    ws = openpyxl.load_workbook(tmp_path / "s.xlsx").active
    header = ws["A1"]
    assert header.value == "Позиция" and header.font.bold and header.font.size == 10
    assert header.font.color.rgb == "00FFFFFF" or header.font.color.rgb == "FFFFFFFF"
    assert header.fill.fgColor.rgb in ("002F5496", "FF2F5496")
    assert ws["B2"].fill.fgColor.rgb in ("00D6E4F0", "FFD6E4F0")
    assert ws["B3"].fill.patternType is None
    assert ws["C2"].border.top.style == "thin"
    assert ws.max_column == 8 and ws["H1"].value == "Гибка"
    # количество просуммировано по одинаковому обозначению (1+1=2), масса — на штуку
    assert ws["D2"].value == 2 and ws["E2"].value == 23.655577
    # массы с 2 знаками
    assert ws["E2"].number_format == "0.00"


def test_summary_positions_are_sequential(tmp_path):
    """«Позиция» пуста, как в образце; уникальных строк после слияния — две."""
    res = create_xlsx(tmp_path / "s.xlsx", summary_spec(ROWS, "АБВГ.2800001"),
                      allowed=[str(tmp_path)])
    assert res["status"] == "ok"
    ws = openpyxl.load_workbook(tmp_path / "s.xlsx").active
    positions = [ws.cell(row=r, column=1).value for r in range(2, ws.max_row + 1)]
    assert positions == [None, None]
    assert ws.max_row == 3  # шапка + 2 уникальные позиции


def test_rows_from_xlsx_vz_format(tmp_path):
    """Читает ведомость формата vz_xlsx_spec, пропуская строку «Итого, кг»."""
    from docs_gen.specs import vz_xlsx_spec
    from office.xlsx_tool import create_xlsx as _cx

    vz = vz_xlsx_spec([
        {"obozn": "АБВГ.301214.001", "name": "Пластина", "qty": 2, "mass": 0.4},
        {"obozn": "АБВГ.303511.002", "name": "Кососшиватель", "qty": 4, "mass": 1.2},
    ], "АБВГ.2026")
    _cx(tmp_path / "vz.xlsx", vz, allowed=[str(tmp_path)])
    rows = rows_from_xlsx(tmp_path / "vz.xlsx")
    assert len(rows) == 2  # «Итого, кг» отброшена
    assert rows[0]["obozn"] == "АБВГ.301214.001" and rows[0]["qty"] == 2


def test_rows_from_xlsx_summary_format(tmp_path):
    """Читает ведомость в формате самого образца (8 колонок)."""
    create_xlsx(tmp_path / "s1.xlsx", summary_spec(ROWS, "АБВГ.2800001"), allowed=[str(tmp_path)])
    rows = rows_from_xlsx(tmp_path / "s1.xlsx")
    assert len(rows) == 2
    assert rows[0]["material"].startswith("Лист чечевица")
    merged = summary_spec(rows, "X")
    merged_rows = merged["sheets"][0]["rows"]
    assert merged_rows[0][3] == 2  # кол-во снова просуммировалось


def test_sample_file_parses(tmp_path):
    """Сам образец пользователя разбирается rows_from_xlsx без потерь строк."""
    sample = Path(r"C:\Users\PC\AppData\Local\Temp\ved.xlsx")
    if not sample.exists():
        pytest.skip("образец не сохранён во TEMP")
    rows = rows_from_xlsx(sample)
    assert len(rows) == 25
    assert rows[0]["obozn"] == "723170.2800001"
    assert rows[0]["qty"] == 1 and abs(rows[0]["mass"] - 1137.46035) < 1e-6
