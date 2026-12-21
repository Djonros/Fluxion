"""Управление ходом GUI-агента: пауза, остановка и одобрение действий.

Модель взята из NOCA: изменяющее действие выполняется только после
явного «да», одобрение привязано к точному действию и его аргументам,
а отказ возвращается агенту как причина, чтобы он мог перепланировать.
"""
from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Callable

if TYPE_CHECKING:  # цикл импорта: control ← agent_loop ← control
    from .screen_capture import Screenshot
    from .vision_engine import GuiAction


@dataclass
class ApprovalRequest:
    """Одно действие, ждущее решения человека.

    Создаётся в фоновом потоке агента, показывается в окне; кнопка окна
    вызывает :meth:`resolve` из GUI-потока. ``wait`` крутится в рабочем
    потоке и просыпается, как только решение принято или агента остановили.
    """

    action: "GuiAction"
    step: int
    shot: "Screenshot | None" = None
    approved: bool = False
    reason: str = ""
    _resolved: bool = field(default=False, init=False, repr=False)
    _done: threading.Event = field(default_factory=threading.Event, init=False, repr=False)
    _lock: threading.Lock = field(default_factory=threading.Lock, init=False, repr=False)

    @property
    def resolved(self) -> bool:
        """Решение уже принято (повторный клик по кнопке ничего не меняет)."""
        with self._lock:
            return self._resolved

    def resolve(self, approved: bool, reason: str = "") -> bool:
        """Принять решение; True — если это первый ответ, False — запоздалый."""
        with self._lock:
            if self._resolved:
                return False
            self.approved = bool(approved)
            self.reason = (reason or "").strip()
            self._resolved = True
            self._done.set()
            return True

    def wait(self, cancelled: Callable[[], bool] | None = None,
             poll: float = 0.2) -> bool:
        """Дождаться решения в рабочем потоке.

        ``cancelled`` проверяется каждые *poll* секунд: остановка задачи
        не должна ждать, пока человек закроет карточку одобрения.
        """
        while not self._done.wait(poll):
            if cancelled is not None and cancelled():
                self.resolve(False, "Остановлено")
        return self.approved


class AgentControl:
    """Пауза, остановка и режим автоодобрения одной задачи.

    ``auto_approve`` — аналог ``--approve-tools`` из NOCA: действует до
    конца задачи и сбрасывается вместе с ней. Запреты SafetyManager
    (удаление, форматирование, опасные команды) он не отменяет.
    """

    def __init__(self) -> None:
        self._paused = threading.Event()
        self._stopped = threading.Event()
        self.auto_approve = False

    # ── пауза ─────────────────────────────────────────────────────────
    def pause(self) -> None:
        self._paused.set()

    def resume(self) -> None:
        self._paused.clear()

    def paused(self) -> bool:
        return self._paused.is_set() and not self.stopped()

    def wait_until_resumed(self) -> bool:
        """Блокируется, пока пауза не снята; False — если задачу остановили."""
        while self.paused():
            time.sleep(0.1)
        return not self.stopped()

    # ── остановка ─────────────────────────────────────────────────────
    def stop(self) -> None:
        self._stopped.set()
        self._paused.clear()  # остановка сильнее паузы

    def stopped(self) -> bool:
        return self._stopped.is_set()


__all__ = ["AgentControl", "ApprovalRequest"]
