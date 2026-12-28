"""Тесты инструментов создания файлов; группа пропускается без нужных пакетов
(ваш fluxion-test.bat уже умеет пропускать группы)."""
import pytest
from pathlib import Path

docx = pytest.importorskip("docx")
openpyxl = pytest.importorskip("openpyxl")
ezdxf = pytest.importorskip("ezdxf")

from office.docx_tool import create_docx
from office.xlsx_tool import create_xlsx
from cad.dxf_tool import create_dxf
from tools.fs_util import check_output_dir

SPEC = {"title": "Тест", "sections": [
    {"num": "1", "title": "Раздел", "paragraphs": ["абзац один", "абзац два"],
     "tables": [{"headers": ["A", "B"], "rows": [["1", "2"]]}]}]}


def test_docx_roundtrip(tmp_path):
    res = create_docx(tmp_path / "t.docx", SPEC)
    assert res["status"] == "ok" and res["tables"] == 1
    doc = docx.Document(str(tmp_path / "t.docx"))
    assert any(p.text.startswith("1 Раздел") for p in doc.paragraphs)
    assert not list(tmp_path.glob("*.part"))          # атомарность


def test_xlsx_formulas(tmp_path):
    spec = {"sheets": [{"name": "ВЗ", "headers": ["Н", "М"],
                        "rows": [["a", 1], ["b", 2], ["", "=SUM(B2:B3)"]]}]}
    res = create_xlsx(tmp_path / "t.xlsx", spec)
    assert res["status"] == "ok"
    ws = openpyxl.load_workbook(tmp_path / "t.xlsx").active
    assert str(ws["B4"].value).startswith("=SUM")     # формула живая


def test_dxf_roundtrip(tmp_path):
    spec = {"entities": [
        {"type": "line", "start": (0, 0), "end": (10, 0)},
        {"type": "circle", "center": (5, 5), "radius": 2},
        {"type": "text", "text": "Тест", "point": (0, 8)}]}
    res = create_dxf(tmp_path / "t.dxf", spec)
    assert res["status"] == "ok" and res["entities"] == 3


def test_output_dir_whitelist(tmp_path):
    ok = tmp_path / "out"
    assert check_output_dir(ok / "f.docx", [str(tmp_path)])
    with pytest.raises(PermissionError):
        check_output_dir(Path("/etc/evil.docx"), [str(tmp_path)])


@pytest.mark.skipif("not sys.platform.startswith('win')", reason="КОМПАС только на Windows")
def test_kompas_part_smoke():
    import sys
    from cad.kompas_write import kompas_part
    res = kompas_part({"kind": "sheet", "thickness": 2}, "out_test_part.m3d")
    assert res["status"] == "ok" and Path(res["path"]).exists()