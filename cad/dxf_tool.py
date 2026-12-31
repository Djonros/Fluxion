"""Создание DXF по спеке примитивов (через ezdxf): контуры, развёртки, разметка.

Спека:
    {"entities": [
        {"type": "line",   "start": (0, 0), "end": (10, 0)},
        {"type": "circle", "center": (5, 5), "radius": 2},
        {"type": "text",   "text": "Метка", "point": (0, 8), "height": 3.5}]}

Запись атомарная, путь проверяется whitelist'ом.
"""
from __future__ import annotations

from pathlib import Path

import ezdxf

from tools.fs_util import atomic_write_bytes


def build_dxf_bytes(spec: dict) -> bytes:
    """Собирает DXF в памяти по спеке; без записи на диск."""
    doc = ezdxf.new("R2010")
    msp = doc.modelspace()
    entities = spec.get("entities") or []
    for entity in entities:
        kind = str(entity.get("type") or "").lower()
        if kind == "line":
            msp.add_line(entity["start"], entity["end"])
        elif kind == "circle":
            msp.add_circle(entity["center"], float(entity["radius"]))
        elif kind == "text":
            msp.add_text(
                str(entity.get("text") or ""),
                dxfattribs={"insert": entity["point"], "height": float(entity.get("height", 2.5))},
            )
        elif kind == "polyline":
            points = entity.get("points") or []
            if len(points) >= 2:
                msp.add_lwpolyline(points)
        elif kind == "arc":
            msp.add_arc(
                entity["center"], float(entity["radius"]),
                float(entity.get("start_angle", 0)), float(entity.get("end_angle", 360)),
            )
    import io

    buf = io.StringIO()
    doc.write(buf)
    return buf.getvalue().encode("utf-8")


def create_dxf(path: str | Path, spec: dict, allowed: list[str] | tuple[str, ...] | None = None) -> dict:
    """Создаёт DXF по спеке; возвращает {"status", "path", "entities"}."""
    data = build_dxf_bytes(spec)
    target = atomic_write_bytes(path, data, allowed)
    return {"status": "ok", "path": str(target), "entities": len(spec.get("entities") or [])}
