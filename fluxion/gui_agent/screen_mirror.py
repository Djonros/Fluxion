"""Захват экрана БЕЗ собственного окна агента (убирает «зеркало»).

Когда окно GUI-агента видно на экране, оно попадает в собственный скриншот
агента («зеркало»): модель видит себя и путается. Перед захватом окно
агента скрывается (SW_HIDE), после — показывается снова (SW_SHOW).
"""
from __future__ import annotations

import ctypes


def grab_without_self(own_hwnd: int | None, grab_fn):
    """grab_fn() -> Screenshot. Скрывает окно агента на время захвата.

    Пауза 120 мс после скрытия: compositor Windows успевает перерисовать
    экран без окна, иначе в кадр попадает предыдущий кадр с зеркалом.
    """
    import time

    user32 = getattr(ctypes, "windll", None) and ctypes.windll.user32
    hidden = False
    if own_hwnd and user32:
        try:
            user32.ShowWindow(own_hwnd, 0)   # SW_HIDE
            hidden = True
            time.sleep(0.12)
        except Exception:
            hidden = False
    try:
        return grab_fn()
    finally:
        if hidden:
            try:
                user32.ShowWindow(own_hwnd, 5)  # SW_SHOW
            except Exception:
                pass
