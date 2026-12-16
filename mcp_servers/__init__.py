"""MCP-серверы Fluxion для сторонних программ: Битрикс24, 1С, КОМПАС-3D, AutoCAD.

Сервер — это скрипт stdio MCP (JSON-RPC 2.0, строка на сообщение). Fluxion
запускает их самим же exe с аргументом ``--mcp-server <имя>`` (см.
``run_desktop_browser.py``), поэтому пользователю не нужен отдельный Python.
"""
from __future__ import annotations

import os


def run(name: str) -> int:
    """Запустить сервер по имени; 0 — нормальное завершение."""
    if name == "bitrix24":
        from .bitrix24 import main as run_server
    elif name == "onec":
        from .onec import main as run_server
    elif name == "kompas3d":
        from .kompas3d import main as run_server
    elif name == "autocad":
        from .autocad import main as run_server
    else:
        return 2
    # stdout — только JSON-RPC: c-логи Python и предупреждения библиотек
    # отправляем в stderr, иначе клиент сломается (он их пропустит, но
    # буферизация может смешать строки).
    os.environ.setdefault("PYTHONWARNINGS", "ignore")
    run_server()
    return 0
