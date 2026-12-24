"""Новогоднее украшение (desktop_browser/holiday.py) и шапка на сайте."""
from __future__ import annotations

import datetime

import pytest

from desktop_browser import holiday


@pytest.fixture(scope="module")
def qapp():
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    yield app


def test_season_boundaries():
    assert holiday.is_holiday(datetime.datetime(2026, 12, 1))  # начало
    assert holiday.is_holiday(datetime.datetime(2026, 12, 24))
    assert holiday.is_holiday(datetime.datetime(2027, 1, 14))  # конец
    assert holiday.is_holiday(datetime.datetime(2027, 1, 7))
    assert not holiday.is_holiday(datetime.datetime(2026, 11, 30))
    assert not holiday.is_holiday(datetime.datetime(2027, 1, 15))
    assert not holiday.is_holiday(datetime.datetime(2027, 7, 15))


def test_decorated_icon_has_hat_in_season(qapp):
    from PySide6.QtGui import QIcon

    base = QIcon()
    icon = holiday.decorated(base, 18)
    # в сезон иконка пересобрана (новый объект с рисунком шапки)
    assert not icon.isNull()


def test_snow_icon_drawn(qapp):
    icon = holiday.snow_icon(16)
    assert not icon.isNull()


def test_hat_asset_exists():
    """Файлы шапки на месте: для сайта и для программы."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    assert (root / "website" / "santa-hat.png").is_file()
    assert (root / "assets" / "santa_hat_120.png").is_file()
