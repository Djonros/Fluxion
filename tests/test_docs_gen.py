"""docs_gen: ВР и ПЗ по ЕСКД, Draft → DOCX, builder в whitelist."""
import pytest
from pathlib import Path

docx = pytest.importorskip("docx")
openpyxl = pytest.importorskip("openpyxl")

from docs_gen.draft import Draft
from docs_gen.specs import pz_spec, vz_xlsx_spec
from docs_gen.builder import build_document, build_document_filename
from office.docx_tool import create_docx
from office.xlsx_tool import create_xlsx

SPEC_ROWS = [
    {"obozn": "АБВГ.301214.001", "name": "Пластина", "qty": 2, "mass": 0.4},
    {"obozn": "АБВГ.303511.002", "name": "Кососшиватель", "qty": 4, "mass": 1.2},
]


def test_vz_has_sum_formula(tmp_path):
    spec = vz_xlsx_spec(SPEC_ROWS, "АБВГ.2026")
    res = create_xlsx(tmp_path / "vz.xlsx", spec, allowed=[str(tmp_path)])
    ws = openpyxl.load_workbook(tmp_path / "vz.xlsx").active
    last = 2 + len(SPEC_ROWS)
    assert str(ws.cell(row=last, column=4).value) == f"=SUM(D2:D{last - 1})"
    assert ws.cell(row=last, column=2).value == "Итого, кг"


def test_draft_to_docx_roundtrip(tmp_path):
    draft = Draft("Пояснительная записка АБВГ.2026")
    sec1 = draft.add_section("1", "Исходные данные")
    draft.add_text(sec1, "Изделие АБВГ.2026 состоит из двух деталей.")
    draft.add_table(sec1, ["Деталь", "Кол."], [["Пластина", 2]])
    sec2 = draft.add_section("2", "Расчётная часть")
    draft.add_text(sec2, "Расчёт сварного шва показал запас 1,6.")
    spec = draft.to_docx_spec()
    res = create_docx(tmp_path / "pz.docx", spec, allowed=[str(tmp_path)])
    doc = docx.Document(str(tmp_path / "pz.docx"))
    texts = [p.text for p in doc.paragraphs]
    assert "1 Исходные данные" in texts and "2 Расчётная часть" in texts
    assert any("запас 1,6" in t for t in texts)
    assert len(doc.tables) == 1


def test_pz_spec_merges_calc_and_vz():
    draft = Draft("Пояснительная записка АБВГ.2026")
    s1 = draft.add_section("1", "Исходные данные")
    draft.add_text(s1, "Тема: рама прицепа.")
    s2 = draft.add_section("2", "Расчётная часть")
    draft.add_text(s2, "Сварной шов, катет 8 мм.")
    calc = [{"param": "Катет шва", "value": "8 мм", "safety": "1,6"}]
    spec = pz_spec(draft, calc, SPEC_ROWS, "АБВГ.2026")
    sec1 = next(s for s in spec["sections"] if s["num"] == "1")
    sec2 = next(s for s in spec["sections"] if s["num"] == "2")
    # ВР вставлена первой таблицей секции 1
    assert sec1["tables"][0]["headers"] == ["Обозначение", "Наименование", "Кол."]
    # расчёт — первой таблицей секции 2
    assert sec2["tables"][0]["headers"] == ["Параметр", "Значение", "Запас"]
    assert spec["sections"][0]["paragraphs"] == ["Тема: рама прицепа."]


def test_builder_puts_file_into_first_output_dir(tmp_path):
    class Tools:
        output_dirs = [str(tmp_path / "out")]

    class Settings:
        tools = Tools()

    spec = vz_xlsx_spec(SPEC_ROWS, "АБВГ.2026")
    res = build_document("xlsx", "ВР_АБВГ_2026.xlsx", spec, settings=Settings())
    produced = tmp_path / "out" / "ВР_АБВГ_2026.xlsx"
    assert res["status"] == "ok" and produced.exists()


def test_builder_filename_from_designation():
    assert build_document_filename("xlsx", "ВР АБВГ.2026") == "ВР_АБВГ_2026.xlsx"
    assert build_document_filename("docx", "ПЗ АБВГ.2026") == "ПЗ_АБВГ_2026.docx"
