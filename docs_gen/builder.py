"""Builder: создаёт документ по названию инструмента («ПЗ», «ВР») в whitelist.

Связывает docs_gen.specs и office/*: один вызов — готовый файл в папке из
tools.output_dirs. Используется агентом и чатом.
"""
from __future__ import annotations

from pathlib import Path

from office.docx_tool import create_docx
from office.xlsx_tool import create_xlsx
from tools.fs_util import output_dirs_from_settings


def _sanitize(name: str) -> str:
    """Имя файла из обозначения: запрещённые для Windows символы и точка → '_'."""
    for ch in '<>:"/\\|?*.':
        name = name.replace(ch, "_")
    return name.strip("_ ") or "документ"


def build_document(kind: str, path: str | Path, spec: dict,
                   settings=None) -> dict:
    """Создаёт документ *kind* ("docx" | "xlsx") по спеке в whitelist-папке.

    path может быть относительным — тогда он кладётся в первый output_dir.
    """
    allowed = output_dirs_from_settings(settings)
    kind = kind.strip().lstrip(".").lower()
    target = Path(path)
    if not target.is_absolute():
        root = Path(allowed[0]).expanduser() if allowed else Path(".")
        root.mkdir(parents=True, exist_ok=True)
        target = root / target
    if kind == "docx":
        return create_docx(target, spec, allowed=allowed)
    if kind in ("xlsx", "excel"):
        return create_xlsx(target, spec, allowed=allowed)
    raise ValueError(f"Неизвестный тип документа: {kind}")


def build_document_filename(kind: str, designation: str) -> str:
    """Имя файла по типу и обозначению: «ПЗ АБВГ.2026» → «ПЗ_АБВГ_2026.docx»."""
    ext = ".xlsx" if kind.lower() in ("xlsx", "excel", "вр") else ".docx"
    safe = _sanitize(designation).replace(" ", "_")
    return f"{safe}{ext}"
