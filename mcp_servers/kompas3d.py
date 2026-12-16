"""MCP-сервер КОМПАС-3D: построение детали по описанию, масса, проверка детали.

Работает через готовые модули Fluxion (cad.kompas — COM API5): строит деталь
из структурированного описания (тип, размеры), сохраняет файл детали,
возвращает массу и габариты. КОМПАС-3D должен быть установлен.
"""
from __future__ import annotations

import os

from .base import Tool, ToolError, serve

NAME = "kompas3d"
VERSION = "1.0.0"


def _spec(name: str, kind: str, d1: float, d2: float, h: float, angle: float,
          thickness: float, side: float, save_dir: str) -> dict:
    """Словарь spec для cad.kompas.build_part из плоских аргументов."""
    spec = {"name": name.strip() or "Деталь"}
    kind = kind.strip().lower()
    simple = {
        "плита": "plate", "plate": "plate",
        "цилиндр": "cylinder", "cylinder": "cylinder",
        "труба": "tube", "tube": "tube",
        "лист": "sheet_metal", "sheet metal": "sheet_metal", "деталь из листа": "sheet_metal",
    }
    if kind not in simple:
        raise ToolError(f"тип «{kind}» не поддержан; доступные: плита, цилиндр, труба, лист")
    spec["type"] = simple[kind]
    if simple[kind] in ("plate", "sheet_metal"):
        if side <= 0 or thickness <= 0:
            raise ToolError("нужны сторона (сторона плиты) и толщина")
        spec["length"], spec["width"], spec["thickness"] = float(side), float(side), float(thickness)
        spec["shape"] = "rectangle"
    elif simple[kind] == "cylinder":
        if d1 <= 0 or h <= 0:
            raise ToolError("нужны диаметр и высота")
        spec["diameter"], spec["height"] = float(d1), float(h)
    else:  # tube
        if d1 <= 0 or d2 <= 0 or h <= 0:
            raise ToolError("нужны наружный диаметр, внутренний диаметр и высота")
        spec["outer"], spec["inner"], spec["height"] = float(d1), float(d2), float(h)
    if angle and simple[kind] == "sheet_metal":
        spec["bend_angle"] = float(angle)
    folder = save_dir.strip() or os.path.expanduser("~")
    spec["save_path"] = os.path.join(folder, "Деталь.m3d")
    return spec


def kompas_build(kind: str = "плита", name: str = "Деталь", d1: float = 0.0, d2: float = 0.0,
                 h: float = 0.0, angle: float = 0.0, thickness: float = 0.0,
                 side: float = 100.0, save_dir: str = "") -> str:
    """Построить простую деталь в КОМПАС-3D и сохранить файл .m3d."""
    from cad.kompas import KompasError, build_part

    spec = _spec(name, kind, d1, d2, h, angle, thickness, side, save_dir)
    try:
        result = build_part(spec, save_path=spec["save_path"], log=lambda *a: None)
    except KompasError as exc:
        raise ToolError(f"КОМПАС: {exc}") from exc
    except Exception as exc:
        raise ToolError(f"КОМПАС не смог построить деталь: {exc}") from exc
    parts = [f"Деталь построена: {spec['name']} ({spec['type']})",
             f"Файл: {spec['save_path']}"]
    if getattr(result, "mass", None):
        parts.append(f"Масса: {result.mass_text()}")
    if getattr(result, "volume", None):
        parts.append(f"Объём: {result.volume:.0f} мм³")
    return "\n".join(parts)


def kompas_mass(path: str) -> str:
    """Масса и габариты существующей детали .m3d (КОМПАС считает сам)."""
    from pathlib import Path

    from cad.kompas import KompasError, connect

    file = Path(path.strip().strip('"'))
    if not file.is_file():
        raise ToolError(f"файла нет: {file}")
    try:
        kompas, _c = connect()
    except KompasError as exc:
        raise ToolError(f"КОМПАС: {exc}") from exc
    try:
        doc = kompas.DocumentOpen(str(file))
        part = doc.PartComponent(True) if hasattr(doc, "PartComponent") else None
        if part is None:
            raise ToolError("это не деталь .m3d — масса считается только для деталей")
        mass = float(part.Mass()) / 1000.0  # г → кг (если свойства материала заданы)
        volume = float(part.Volume()) / 1000.0
        kompas.DocumentClose(doc, False)
    except ToolError:
        raise
    except Exception as exc:
        raise ToolError(f"КОМПАС не смог прочитать деталь: {exc}") from exc
    return f"Файл: {file.name}\nМасса: {mass:.3f} кг\nОбъём: {volume:.1f} см³"


TOOLS = [
    Tool("kompas_build", "Построить простую деталь в КОМПАС-3D по описанию и сохранить .m3d", kompas_build,
         {"type": "object", "properties": {
             "kind": {"type": "string", "enum": ["плита", "цилиндр", "труба", "лист"], "description": "тип детали"},
             "name": {"type": "string", "description": "наименование"},
             "side": {"type": "number", "description": "сторона плиты, мм"},
             "thickness": {"type": "number", "description": "толщина, мм"},
             "d1": {"type": "number", "description": "диаметр или наружный диаметр, мм"},
             "d2": {"type": "number", "description": "внутренний диаметр трубы, мм"},
             "h": {"type": "number", "description": "высота, мм"},
             "angle": {"type": "number", "description": "угол гиба листа, градусы"},
             "save_dir": {"type": "string", "description": "куда сохранить (по умолчанию — домашняя папка)"}},
          "required": []}),
    Tool("kompas_mass", "Масса и объём детали .m3d через КОМПАС-3D", kompas_mass,
         {"type": "object", "properties": {
             "path": {"type": "string", "description": "путь к файлу .m3d"}},
          "required": ["path"]}),
]


def main() -> None:
    serve(NAME, VERSION, TOOLS)


if __name__ == "__main__":
    main()
