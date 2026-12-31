"""Файловая обвязка инструментов-конструкторов: безопасная запись в whitelist.

`check_output_dir` пропускает путь, только если его папка (или сама папка
создаваемого файла) входит в белый список `tools.output_dirs` из config.yaml.
Переменные окружения (%LOCALAPPDATA%) и `~` в списке раскрываются.
"""
from __future__ import annotations

import os
from pathlib import Path

DEFAULT_OUTPUT_DIRS = (".", "%LOCALAPPDATA%/Fluxion/out")


def output_dirs_from_settings(settings=None) -> list[str]:
    """Whitelist из Settings (core/config.py); без настроек — дефолт."""
    if settings is None:
        try:
            from core.config import Settings

            settings = Settings.load()
        except Exception:
            return list(DEFAULT_OUTPUT_DIRS)
    tools = getattr(settings, "tools", None)
    dirs = getattr(tools, "output_dirs", None) if tools is not None else None
    return list(dirs) if dirs else list(DEFAULT_OUTPUT_DIRS)


def resolve_roots(allowed: list[str] | tuple[str, ...]) -> list[Path]:
    """Раскрывает переменные окружения и ~ в каждом корне whitelist."""
    roots = [Path(os.path.expandvars(a)).expanduser().resolve() for a in allowed]
    # Windows: регистр диска и имени не важен для сравнения, но resolve уже нормализует
    return roots


def _is_within(path: Path, root: Path) -> bool:
    """path лежит внутри root (или совпадает с ним)."""
    try:
        path.relative_to(root)
        return True
    except ValueError:
        return False


def check_output_dir(path: str | Path, allowed: list[str] | tuple[str, ...] | None = None) -> Path:
    """Проверяет, что *path* разрешён к записи, и возвращает его как Path.

    *path* — путь создаваемого файла или папки. Разрешено, если он лежит
    внутри одного из корней whitelist (по умолчанию DEFAULT_OUTPUT_DIRS).
    Иначе — PermissionError: инструменты не пишут куда попало.
    """
    if allowed is None:
        allowed = DEFAULT_OUTPUT_DIRS
    target = Path(os.path.expandvars(str(path))).expanduser().resolve()
    for root in resolve_roots(list(allowed)):
        if _is_within(target, root):
            return target
    raise PermissionError(
        f"Путь вне разрешённых папок: {target}. Разрешённые корни: "
        + ", ".join(str(r) for r in resolve_roots(list(allowed)))
    )


def atomic_write_bytes(path: str | Path, data: bytes, allowed: list[str] | tuple[str, ...] | None = None) -> Path:
    """Атомарная запись: сначала <name>.part, затем rename поверх цели."""
    target = check_output_dir(path, allowed)
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_suffix(target.suffix + ".part")
    part.write_bytes(data)
    os.replace(part, target)
    return target
