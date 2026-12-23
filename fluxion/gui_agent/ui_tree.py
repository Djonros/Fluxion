"""Граундинг GUI-агента по дереву доступности Windows (UI Automation).

Модель выбирает элементы ТОЛЬКО из реального списка контролов активного
окна — это устраняет ошибки вида «элемент не найден» из-за выдуманных имён.
Основной путь клика (ActionExecutor.click_element) получает точное имя из
этого списка; нечёткий поиск ловит опечатки и склонения.
"""
from __future__ import annotations

import difflib
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)

try:  # uiautomation — опциональная зависимость (только Windows)
    import uiautomation as auto
except Exception:  # pragma: no cover
    auto = None

MAX_ELEMENTS = 120   # потолок элементов в промпте (экономия токенов)
DEFAULT_DEPTH = 4    # глубина обхода дерева


@dataclass(frozen=True)
class UIElement:
    control_type: str
    name: str


def available() -> bool:
    return auto is not None


def foreground_window():
    """Активное окно (WindowControl) или None."""
    if auto is None:
        return None
    try:
        return auto.GetForegroundControl()
    except Exception as exc:
        logger.warning("foreground_window failed: %s", exc)
        return None


def foreground_elements(max_depth: int = DEFAULT_DEPTH,
                        max_elements: int = MAX_ELEMENTS) -> list[UIElement]:
    """Имена реальных контролов активного окна (для граундинга в промпте)."""
    win = foreground_window()
    if win is None:
        return []
    out: list[UIElement] = []

    def walk(ctrl, depth: int) -> None:
        if depth > max_depth or len(out) >= max_elements:
            return
        try:
            name = (ctrl.Name or "").strip()
            if name:
                out.append(UIElement(ctrl.ControlTypeName, name))
            for child in ctrl.GetChildren():
                walk(child, depth + 1)
        except Exception:
            return  # ветка недоступна — пропускаем

    try:
        walk(win, 0)
    except Exception as exc:
        logger.warning("tree walk failed: %s", exc)

    seen: set[tuple[str, str]] = set()
    uniq: list[UIElement] = []
    for e in out:
        key = (e.control_type, e.name)
        if key not in seen:
            seen.add(key)
            uniq.append(e)
    return uniq


def element_lines(elements: list[UIElement]) -> list[str]:
    return [f"{e.control_type}: {e.name}" for e in elements]


def find_control(window, wanted: str, cutoff: float = 0.6):
    """Ищет контрол по точному имени, иначе — нечётко (difflib).

    Returns: (control | None, matched_name | None, candidates)
    """
    if auto is None or window is None or not wanted:
        return None, None, []
    wanted = wanted.strip()
    try:
        exact = window.Control(searchDepth=6, Name=wanted)
        if exact.Exists(maxSearchSeconds=1):
            return exact, wanted, []
    except Exception as exc:
        logger.debug("exact search failed: %s", exc)

    names: list[str] = []

    def collect(ctrl, depth: int) -> None:
        if depth > 5 or len(names) >= MAX_ELEMENTS:
            return
        try:
            n = (ctrl.Name or "").strip()
            if n:
                names.append(n)
            for ch in ctrl.GetChildren():
                collect(ch, depth + 1)
        except Exception:
            return

    collect(window, 0)
    close = difflib.get_close_matches(wanted, names, n=3, cutoff=cutoff)
    if close:
        try:
            ctrl = window.Control(searchDepth=6, Name=close[0])
            if ctrl.Exists(maxSearchSeconds=1):
                return ctrl, close[0], close[1:]
        except Exception:
            pass
    return None, None, close
