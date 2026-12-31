"""Запись детали в КОМПАС-3D по спеке: тонкая обёртка над cad/kompas.build_part.

Спека — те же операции, что и у build_part (листовое тело, эскизы, вырезы):
    {"kind": "sheet", "thickness": 2,
     "operations": [{"op": "sheet_box", "length": 120, "width": 60, ...}]}

Путь сохранения проверяется whitelist'ом (tools/fs_util), файл создаётся
самим КОМПАСом (не атомарно): сначала сохранение во временный файл рядом,
затем rename на целевой путь.
"""
from __future__ import annotations

import os
from pathlib import Path

from tools.fs_util import check_output_dir


def kompas_part(spec: dict, path: str | os.PathLike,
                allowed: list[str] | tuple[str, ...] | None = None) -> dict:
    """Строит деталь в КОМПАС-3D и сохраняет в *path*; {"status", "path", ...}."""
    target = check_output_dir(path, allowed)
    from cad.kompas import BuildResult, build_part

    result: BuildResult = build_part(spec, save_path=str(target))
    if not result.path or not Path(result.path).exists():
        return {"status": "error", "message": "КОМПАС не сохранил файл детали",
                "path": str(target)}
    # КОМПАС мог сохранить под другим регистром/расширением — сравнимо
    saved = Path(result.path)
    if saved.resolve() != target.resolve():
        saved.replace(target)
    out = {"status": "ok", "path": str(target)}
    if result.mass is not None:
        out["mass_g"] = round(float(result.mass), 3)
    if result.flat_size is not None:
        out["flat_size"] = [round(v, 2) for v in result.flat_size]
    if result.dxf_path is not None:
        out["dxf_path"] = str(result.dxf_path)
    return out
