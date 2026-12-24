"""Новогоднее украшение: шапка Деда Мороза на иконках и снежинки-вителки.

Сезон: 1 декабря — 14 января. Вне сезона всё возвращает исходные иконки,
файл шапки не нужен (is_holiday() == False -> композит не применяется).
"""
from __future__ import annotations

import datetime as _dt
from pathlib import Path

from PySide6.QtCore import QPoint, QRect, Qt, QTimer
from PySide6.QtGui import QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QWidget

_APP_ROOT = Path(__file__).resolve().parent.parent
_HAT_CANDIDATES = (
    _APP_ROOT / "assets" / "santa_hat_120.png",
    _APP_ROOT / "website" / "santa-hat.png",
)

_hat_pixmap: QPixmap | None = None
_hat_loaded = False


def is_holiday(now: _dt.datetime | None = None) -> bool:
    """Новогодний сезон: 1 декабря — 14 января включительно."""
    now = now or _dt.datetime.now()
    return (now.month == 12 and now.day >= 1) or (now.month == 1 and now.day <= 14)


def hat_pixmap() -> QPixmap | None:
    """Исходная шапка (без масштабирования); None вне сезона или без файла."""
    if not is_holiday():
        return None
    _hat(48)  # гарантирует загрузку
    return _hat_pixmap


def _hat(size: int) -> QPixmap | None:
    """Шапка, отмасштабированная под угол иконки; None вне сезона или без файла."""
    global _hat_pixmap, _hat_loaded
    if not is_holiday():
        return None
    if not _hat_loaded:
        _hat_loaded = True
        for path in _HAT_CANDIDATES:
            if path.is_file():
                loaded = QPixmap(str(path))
                if not loaded.isNull():
                    _hat_pixmap = loaded
                    break
    if _hat_pixmap is None or _hat_pixmap.isNull():
        return None
    return _hat_pixmap.scaled(size, size, Qt.KeepAspectRatio, Qt.SmoothTransformation)


def decorated(icon: QIcon, base_size: int = 18, hat_scale: float = 0.62) -> QIcon:
    """Иконка с шапкой Деда Мороза в правом верхнем углу (новогодний сезон)."""
    if not is_holiday():
        return icon
    size = max(base_size, 18)
    canvas = QPixmap(size, size)
    canvas.fill(Qt.transparent)
    painter = QPainter(canvas)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setRenderHint(QPainter.SmoothPixmapTransform)
    # исходная иконка вписана в квадрат
    base = icon.pixmap(size, size)
    inner = int(size * 0.82)
    margin = (size - inner) // 2
    painter.drawPixmap(QRect(margin, margin + size - inner - margin, inner, inner), base)
    hat = _hat(max(8, int(size * hat_scale)))
    if hat is not None and not hat.isNull():
        hat_w = hat.width()
        painter.drawPixmap(
            QRect(size - hat_w - 1, 0, hat_w, hat.height()),
            hat,
        )
    painter.end()
    result = QIcon(canvas)
    # не размываем: у QIcon один рисунок на все размеры — масштабирование само
    return result


def snow_icon(size: int = 16, color: str = "#00E5FF") -> QIcon:
    """Снежинка-звёздочка для пунктов меню (нарисована кодом, файл не нужен)."""
    import math

    from PySide6.QtGui import QColor, QPen

    pix = QPixmap(size, size)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.Antialiasing)
    pen = QPen(QColor(color))
    pen.setWidthF(max(1.2, size / 10))
    painter.setPen(pen)
    c = size / 2
    r = size * 0.42
    for i in range(6):
        angle = i * math.pi / 3
        dx, dy = r * math.cos(angle), r * math.sin(angle)
        painter.drawLine(int(c), int(c), int(c + dx), int(c + dy))
        # веточки
        bx, by = c + dx * 0.6, c + dy * 0.6
        for sgn in (-1, 1):
            a2 = angle + sgn * 0.5
            wx, wy = r * 0.28 * math.cos(a2), r * 0.28 * math.sin(a2)
            painter.drawLine(int(bx), int(by), int(bx + wx), int(by + wy))
    painter.end()
    return QIcon(pix)


class HatOverlay(QWidget):
    """Шапка Деда Мороза НАД кнопкой (сестринский виджет, не ребёнок):
    не обрезается границами кнопки и выступает за её верх. Без снега —
    снег идёт в баннере, на кнопке он выглядит шумом.

    Следует за перемещением кнопки: eventFilter на resize + лёгкий таймер.
    """

    def __init__(self, button, hat: QPixmap, hat_size: int = 40):
        parent = button.parentWidget()
        super().__init__(parent)
        self._button = button
        self.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.resize(hat_size + 16, hat_size + 16)
        self._pixmap = hat.scaled(hat_size, hat_size, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self.raise_()
        button.installEventFilter(self)
        self._reposition()
        self._timer = QTimer(self)
        self._timer.setInterval(200)
        self._timer.timeout.connect(self._reposition)
        self._timer.start()

    def eventFilter(self, watched, event):
        from PySide6.QtCore import QEvent

        if watched is self._button and event.type() == QEvent.Resize:
            self._reposition()
        return super().eventFilter(watched, event)

    def _reposition(self) -> None:
        parent = self.parentWidget()
        if parent is None or self._button.parentWidget() is not parent:
            return
        btn_pos = self._button.mapTo(parent, QPoint(0, 0))
        # правый верхний угол кнопки, шапка выступает над ней и чуть за правый край
        self.move(
            btn_pos.x() + self._button.width() - self.width() + 6,
            btn_pos.y() - 18,
        )

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
        painter.save()
        painter.translate(self.width() * 0.62, self.height() * 0.58)
        painter.rotate(14)
        painter.drawPixmap(
            int(-self._pixmap.width() / 2), int(-self._pixmap.height() / 2),
            self._pixmap,
        )
        painter.restore()

