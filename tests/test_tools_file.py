"""Конструктор документов: создание файлов (DOCX, XLSX, DXF) и whitelist папок.

Группа tools_file в fluxion-test.bat пропускается без нужных зависимостей
(python-docx, openpyxl, ezdxf).
"""
import sys

import pytest
from pathlib import Path

docx = pytest.importorskip("docx")
openpyxl = pytest.importorskip("openpyxl")
ezdxf = pytest.importorskip("ezdxf")

from office.docx_tool import create_docx
from office.xlsx_tool import create_xlsx
from cad.dxf_tool import create_dxf
from tools.fs_util import check_output_dir

SPEC = {"title": "Записка", "sections": [
    {"num": "1", "title": "Общие", "paragraphs": ["Первый абзац", "Второй абзац"],
     "tables": [{"headers": ["A", "B"], "rows": [["1", "2"]]}]}]}


def test_docx_roundtrip(tmp_path):
    res = create_docx(tmp_path / "t.docx", SPEC, allowed=[str(tmp_path)])
    assert res["status"] == "ok" and res["tables"] == 1
    doc = docx.Document(str(tmp_path / "t.docx"))
    assert any(p.text.startswith("1 Общие") for p in doc.paragraphs)
    assert not list(tmp_path.glob("*.part"))          # атомарность


def test_docx_title_and_table(tmp_path):
    res = create_docx(tmp_path / "t.docx", SPEC, allowed=[str(tmp_path)])
    doc = docx.Document(str(tmp_path / "t.docx"))
    assert doc.paragraphs[0].text == "Записка"
    assert len(doc.tables) == 1
    assert doc.tables[0].rows[0].cells[0].text == "A"


def test_xlsx_formulas(tmp_path):
    spec = {"sheets": [{"name": "ВР", "headers": ["Имя", "Кол."],
                        "rows": [["a", 1], ["b", 2], ["", "=SUM(B2:B3)"]]}]}
    res = create_xlsx(tmp_path / "t.xlsx", spec, allowed=[str(tmp_path)])
    assert res["status"] == "ok"
    ws = openpyxl.load_workbook(tmp_path / "t.xlsx").active
    assert str(ws["B4"].value).startswith("=SUM")     # формула живёт
    assert ws["A1"].value == "Имя" and ws["A2"].value == "a"


def test_xlsx_widths_and_second_sheet(tmp_path):
    spec = {"sheets": [
        {"name": "Первый", "headers": ["Обозначение", "Наименование"],
         "rows": [["АБВГ.001", "Пластина"]], "widths": [22, 40]},
        {"name": "Второй", "headers": ["X"], "rows": [[1]]}]}
    res = create_xlsx(tmp_path / "t.xlsx", spec, allowed=[str(tmp_path)])
    wb = openpyxl.load_workbook(tmp_path / "t.xlsx")
    assert wb.sheetnames == ["Первый", "Второй"]
    assert wb["Первый"].column_dimensions["A"].width == 22


def test_dxf_roundtrip(tmp_path):
    spec = {"entities": [
        {"type": "line", "start": (0, 0), "end": (10, 0)},
        {"type": "circle", "center": (5, 5), "radius": 2},
        {"type": "text", "text": "Метка", "point": (0, 8)}]}
    res = create_dxf(tmp_path / "t.dxf", spec, allowed=[str(tmp_path)])
    assert res["status"] == "ok" and res["entities"] == 3
    doc = ezdxf.readfile(str(tmp_path / "t.dxf"))
    assert len(list(doc.modelspace())) == 3


def test_output_dir_whitelist(tmp_path):
    ok = tmp_path / "out"
    assert check_output_dir(ok / "f.docx", [str(tmp_path)])
    with pytest.raises(PermissionError):
        check_output_dir(Path("/etc/evil.docx"), [str(tmp_path)])


def test_output_dir_env_vars(tmp_path):
    """Переменные окружения (%VAR%) и ~ в whitelist раскрываются."""
    import os

    os.environ["FLUXION_TEST_OUT"] = str(tmp_path)
    try:
        assert check_output_dir(tmp_path / "x.docx", ["%FLUXION_TEST_OUT%"])
        with pytest.raises(PermissionError):
            check_output_dir(tmp_path / "y.docx", ["%FLUXION_MISSING_VAR%/out"])
    finally:
        del os.environ["FLUXION_TEST_OUT"]


def test_output_dirs_from_settings(tmp_path):
    """tools.output_dirs из config.yaml попадает в whitelist (этап 2)."""
    from core.config import Settings
    from tools.fs_util import check_output_dir, output_dirs_from_settings

    (tmp_path / "config.yaml").write_text(
        "tools:\n  output_dirs:\n    - \"" + str(tmp_path).replace("\\", "/") + "\"\n",
        encoding="utf-8",
    )
    settings = Settings.load(str(tmp_path / "config.yaml"))
    assert [Path(d).resolve() for d in output_dirs_from_settings(settings)] == [tmp_path.resolve()]
    # запись в разрешённый корень проходит, вне его — нет
    assert check_output_dir(tmp_path / "doc.docx", output_dirs_from_settings(settings))
    with pytest.raises(PermissionError):
        check_output_dir(tmp_path.parent / "elsewhere.docx",
                         output_dirs_from_settings(settings))


def test_output_dir_parent_inside_whitelist(tmp_path):
    """Файл во вложенной папке разрешённого корня — ок, папка создаётся при записи."""
    from office.xlsx_tool import create_xlsx as _cx

    deep = tmp_path / "a" / "b" / "t.xlsx"
    res = _cx(deep, {"sheets": [{"name": "Л", "headers": ["X"], "rows": [[1]]}]},
              allowed=[str(tmp_path)])
    assert res["status"] == "ok" and deep.exists()


@pytest.mark.skipif(not sys.platform.startswith("win"), reason="Проверка только на Windows")
def test_kompas_part_smoke(tmp_path):
    """Этап 4: kompas_write → build_part валидной спеки (коробка из cad/spec).

    Запускается только при установленном КОМПАС-3D: без него — skip
    (win32com может быть, а КОМПАС нет — ошибка соединения не считается провалом).
    """
    pytest.importorskip("win32com.client")
    kompas_write = pytest.importorskip("cad.kompas_write")
    from cad.kompas import KompasError

    # валидная последовательность: эскиз прямоугольника на XOY + выдавливание 2 мм
    spec = {
        "name": "Деталь-смок",
        "ops": [
            {"op": "sketch", "plane": "XOY",
             "shapes": [{"rect": {"cx": 30, "cy": 20, "w": 60, "h": 40}}]},
            {"op": "extrude", "depth": 2},
        ],
    }
    try:
        res = kompas_write.kompas_part(spec, tmp_path / "smoke.m3d", allowed=[str(tmp_path)])
    except KompasError as exc:
        pytest.skip(f"КОМПАС-3D недоступен: {exc}")
    assert res["status"] == "ok" and Path(res["path"]).exists()
