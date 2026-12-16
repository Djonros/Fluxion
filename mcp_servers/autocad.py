"""MCP-сервер AutoCAD: открыть чертёж (DWG/DXF), сводка, проверка по ЕСКД.

Чтение чертежа — через cad.acad.open_drawing (AutoCAD через COM или
бесплатный ODA File Converter), проверка — cad.acad_check.check
(основная надпись, масштабы, шрифты, слои, размеры).
"""
from __future__ import annotations

from pathlib import Path

from .base import Tool, ToolError, serve

NAME = "autocad"
VERSION = "1.0.0"


def _drawing(path: str):
    from cad.acad import DrawingError, open_drawing

    file = Path(path.strip().strip('"'))
    if not file.is_file():
        raise ToolError(f"файла нет: {file}")
    try:
        return open_drawing(str(file), log=lambda *a: None)
    except DrawingError as exc:
        raise ToolError(str(exc)) from exc


def acad_info(path: str) -> str:
    """Сводка чертежа DWG/DXF: листы, слои, количество объектов и текстов."""
    drawing = _drawing(path)
    layers = ", ".join(layer.name for layer in drawing.layers[:15])
    space = drawing.in_space(None) if hasattr(drawing, "in_space") else []
    texts = drawing.texts()
    lines = [
        f"Чертёж: {drawing.title or Path(path).name}",
        f"Сущностей в модели: {len(space)}, текстов: {len(texts)}",
        f"Слои ({len(drawing.layers)}): {layers}" + ("…" if len(drawing.layers) > 15 else ""),
    ]
    sheets = getattr(drawing, "sheets", None)
    if sheets:
        lines.append(f"Листы: {len(sheets)}")
    sample = [t.text for t in texts[:10]]
    if sample:
        lines.append("Тексты (первые 10): " + " | ".join(sample))
    return "\n".join(lines)


def acad_texts(path: str, limit: int = 40) -> str:
    """Все тексты чертежа (пространство модели и листов) списком."""
    drawing = _drawing(path)
    texts = drawing.texts()
    if not texts:
        return "Текстов в чертеже нет"
    rows = [f"{t.x:.1f}, {t.y:.1f}: {t.text}" for t in texts[: max(1, min(int(limit), 200))]]
    head = f"Текстов: {len(texts)}" + (f", показано {len(rows)}" if len(texts) > len(rows) else "")
    return "\n".join([head, *rows])


def acad_check(path: str) -> str:
    """Проверить чертёж по ЕСКД: надпись, масштабы, шрифты, размеры, слои."""
    from cad.acad_check import check, summary_text, warnings_text

    drawing = _drawing(path)
    result = check(drawing)
    text = summary_text(result, Path(path))
    remarks = warnings_text(result)
    return text + ("\n\n" + remarks if remarks and remarks.strip() else "\nПроблем не найдено.")


TOOLS = [
    Tool("acad_info", "Сводка чертежа DWG/DXF: листы, слои, объекты, тексты", acad_info,
         {"type": "object", "properties": {
             "path": {"type": "string", "description": "путь к DWG или DXF"}},
          "required": ["path"]}, read_only=True),
    Tool("acad_texts", "Все тексты чертежа с координатами", acad_texts,
         {"type": "object", "properties": {
             "path": {"type": "string", "description": "путь к DWG или DXF"},
             "limit": {"type": "integer", "description": "сколько текстов, по умолчанию 40"}},
          "required": ["path"]}, read_only=True),
    Tool("acad_check", "Проверка чертежа по ЕСКД: основная надпись, масштабы, шрифты, размеры", acad_check,
         {"type": "object", "properties": {
             "path": {"type": "string", "description": "путь к DWG или DXF"}},
          "required": ["path"]}),
]


def main() -> None:
    serve(NAME, VERSION, TOOLS)


if __name__ == "__main__":
    main()
