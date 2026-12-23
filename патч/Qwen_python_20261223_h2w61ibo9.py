"""Захват экрана БЕЗ собственного окна агента (убирает «зеркало»)."""
from __future__ import annotations

import ctypes


def grab_without_self(own_hwnd: int | None, grab_fn):
    """grab_fn() -> str (base64). Скрывает окно агента на время захвата."""
    user32 = getattr(ctypes, "windll", None) and ctypes.windll.user32
    hidden = False
    if own_hwnd and user32:
        user32.ShowWindow(own_hwnd, 0)   # SW_HIDE
        hidden = True
    try:
        return grab_fn()
    finally:
        if hidden:
            user32.ShowWindow(own_hwnd, 5)  # SW_SHOW