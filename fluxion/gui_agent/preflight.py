"""Preflight модели зрения GUI-агента: Ollama запущена, модель скачана.

Проверка быстрая и без загрузки весов: ``GET /api/tags``. Окно и
``_open_gui_agent`` используют её до списания пробного запуска и до старта
задачи, чтобы «модель не скачана» не выглядело как «агент не работает».
"""
from __future__ import annotations

from dataclasses import dataclass

import httpx

DEFAULT_HOST = "http://localhost:11434"
DEFAULT_MODEL = "qwen2.5vl:7b"


@dataclass(frozen=True)
class ModelStatus:
    """Итог проверки: готова ли модель и что сказать человеку."""

    ok: bool
    host: str
    model: str
    detail: str
    available: tuple[str, ...] = ()


def _model_matches(available: str, wanted: str) -> bool:
    """``qwen2.5vl:7b`` совпадает с тегом с ``:latest`` и наоборот."""
    available = (available or "").strip()
    wanted = (wanted or "").strip()
    if not available or not wanted:
        return False
    return (available == wanted
            or available == f"{wanted}:latest"
            or wanted == f"{available}:latest"
            or available.startswith(wanted + ":")
            or wanted.startswith(available + ":"))


def check_vision_model(host: str = DEFAULT_HOST,
                       model: str = DEFAULT_MODEL,
                       timeout: float = 2.5) -> ModelStatus:
    """Проверить Ollama и наличие *model*; ничего не скачивает и не бросает."""
    base = (host or DEFAULT_HOST).rstrip("/")
    model = (model or DEFAULT_MODEL).strip()
    try:
        response = httpx.get(f"{base}/api/tags", timeout=timeout)
        response.raise_for_status()
        payload = response.json()
    except Exception as exc:  # сеть, таймаут, кривой JSON — всё в один статус
        return ModelStatus(
            ok=False, host=base, model=model,
            detail=f"Ollama не отвечает по адресу {base}: {exc}",
        )

    models = payload.get("models") if isinstance(payload, dict) else None
    names = tuple(
        str(item.get("name") or item.get("model") or "").strip()
        for item in (models or [])
        if isinstance(item, dict)
    )
    names = tuple(name for name in names if name)
    if not names:
        return ModelStatus(
            ok=False, host=base, model=model,
            detail=f"В Ollama нет ни одной модели. Скачайте: ollama pull {model}",
        )
    if any(_model_matches(name, model) for name in names):
        return ModelStatus(ok=True, host=base, model=model,
                           detail=f"Модель {model} готова", available=names)
    return ModelStatus(
        ok=False, host=base, model=model,
        detail=(f"Модель {model} не найдена в Ollama. "
                f"Скачайте: ollama pull {model}"),
        available=names,
    )


__all__ = ["DEFAULT_HOST", "DEFAULT_MODEL", "ModelStatus", "check_vision_model"]
