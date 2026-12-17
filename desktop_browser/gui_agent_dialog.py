"""Диалог «GUI-агент» (Связь → GUI-агент…, функция Макси): задача словами,
лента событий, кнопка «Остановить» (Emergency Stop). Цикл крутится в фоне
(fluxion.gui_agent.agent_loop), UI не замирает."""
from __future__ import annotations

import asyncio
import threading

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QVBoxLayout,
)

from .i18n import tr


class GuiAgentDialog(QDialog):
    """Окно запуска GUI-агента: поле задачи, журнал событий, стоп."""

    #: модель пусть выбирает владелец диалога; событие — строка для ленты
    event_received = Signal(str)
    finished_with = Signal(str, bool)   # итоговый ответ, ok

    def __init__(self, parent=None, vision=None, window_title: str = ""):
        super().__init__(parent)
        self._vision = vision
        self._safety = None       # создаётся на запуск; стоп-файл живёт между запусками
        self._thread: threading.Thread | None = None
        self.setWindowTitle(tr("GUI-агент"))
        self.resize(640, 520)
        box = QVBoxLayout(self)
        intro = QLabel(tr(
            "Агент видит экран и работает в программах за вас: кликает, вводит, прокручивает. "
            "Опишите, что нужно сделать, словами. Деструктивные действия запрещены, всё остальное — "
            "только после проверки безопасности. Остановить можно в любой момент."))
        intro.setWordWrap(True)
        box.addWidget(intro)

        row = QHBoxLayout()
        self.task = QLineEdit()
        self.task.setPlaceholderText(tr("например: открой Блокнот и набери «протокол совещания»"))
        row.addWidget(self.task, 1)
        self.run_button = QPushButton(tr("Запустить"))
        self.run_button.clicked.connect(self._start)
        row.addWidget(self.run_button)
        box.addLayout(row)

        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setPlaceholderText(tr("Здесь появится ход работы агента…"))
        box.addWidget(self.log, 1)

        bottom = QHBoxLayout()
        self.stop_button = QPushButton(tr("Остановить"))
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self._stop)
        bottom.addWidget(self.stop_button)
        bottom.addStretch(1)
        self.status = QLabel()
        bottom.addWidget(self.status, 1)
        box.addLayout(bottom)

        self.event_received.connect(self._append_event)
        self.finished_with.connect(self._on_finished)

    # ── запуск ────────────────────────────────────────────────────────

    def _start(self) -> None:
        goal = self.task.text().strip()
        if not goal or self._thread is not None:
            return
        from fluxion.gui_agent import ActionExecutor, SafetyManager, run_gui_task
        from fluxion.gui_agent.safety_manager import stop_flag_path

        stop_flag_path().unlink(missing_ok=True)  # прошлый запуск мог оставить флаг
        safety = SafetyManager()
        self._safety = safety
        self.log.clear()
        self.run_button.setEnabled(False)
        self.stop_button.setEnabled(True)
        self.status.setText(tr("Агент работает…"))

        loop_holder: dict = {}

        def worker() -> None:
            async def run() -> GuiTaskResult:
                return await run_gui_task(
                    goal, self._vision, safety, ActionExecutor(window_title=self._window_title()),
                    max_steps=10,
                    on_event=lambda text: loop_holder["dialog"].event_received.emit(text),
                )

            result_holder: dict = {}

            def emit_result(res) -> None:
                result_holder["res"] = res

            try:
                loop = asyncio.new_event_loop()
                asyncio.set_event_loop(loop)
                result = loop.run_until_complete(run())
                loop.close()
                result_holder["res"] = result
            except Exception as exc:  # фон не должен молчать
                result_holder["res"] = None
                self.event_received.emit(tr("Ошибка агента: {exc}", exc=exc))
            self.finished_with.emit(
                (result_holder["res"].answer if result_holder.get("res") else "Не выполнено."),
                bool(result_holder.get("res") and result_holder["res"].ok),
            )

        self._thread = threading.Thread(target=worker, daemon=True, name="fluxion-gui-agent")
        self._thread.start()

    def _stop(self) -> None:
        if self._safety is not None:
            self._safety.trigger_stop()
            self.status.setText(tr("Останавливаю: агент завершит текущий шаг и выйдет."))

    # ── события ───────────────────────────────────────────────────────

    def _append_event(self, text: str) -> None:
        self.log.appendPlainText(text)

    def _on_finished(self, answer: str, ok: bool) -> None:
        self.run_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.status.setText(tr("Готово") if ok else tr("Не выполнено"))
        self.log.appendPlainText("—" * 40)
        self.log.appendPlainText(answer)

    def _window_title(self) -> str:
        return ""  # поиск элемента по всему рабочему столу

    # ── закрытие ──────────────────────────────────────────────────────

    def closeEvent(self, event) -> None:
        if self._safety is not None and self._thread is not None and self._thread.is_alive():
            self._safety.trigger_stop()  # закрыли окно посреди работы — агент доиграет шаг и выйдет
        event.accept()
