"""Диалог «GUI-агент» (Связь → GUI-агент…, функция Макси).

Задача словами, живой экран агента, план, лента шагов и журнал, пауза/продолжение,
остановка и — по образцу NOCA — одобрение каждого изменяющего действия.
Перед запуском окно проверяет Ollama и vision-модель: без модели кнопка
«Запустить» заблокирована, а причина и команда скачивания видны в шапке.
Цикл крутится в фоне (fluxion.gui_agent.agent_loop), UI не замирает;
одобрения приходят в окно и не блокируют просмотр экрана и журнала.
"""
from __future__ import annotations

import asyncio
import threading
import time
from types import SimpleNamespace

from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QPixmap
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QSizePolicy,
    QSpinBox,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from .i18n import tr


class GuiAgentDialog(QDialog):
    """Окно запуска GUI-агента: задача, экран, шаги, одобрения, стоп."""

    #: событие цикла (AgentEvent — строка с полями kind/step/data)
    event_received = Signal(object)
    #: (номер шага, Screenshot) — что увидела модель
    screenshot_taken = Signal(int, object)
    #: ApprovalRequest — действие ждёт решения человека
    approval_needed = Signal(object)
    #: ModelStatus — итог проверки Ollama и vision-модели
    preflight_done = Signal(object)
    finished_with = Signal(str, bool, bool)   # итоговый ответ, ok, stopped

    def __init__(self, parent=None, vision=None, window_title: str = "", theme=None):
        super().__init__(parent)
        self._vision = vision
        self._window_title_value = window_title
        self._theme = theme
        self._c = self._palette()
        self._safety = None       # создаётся на запуск; стоп-файл живёт между запусками
        self._control = None
        self._thread: threading.Thread | None = None
        self._pending = None      # ApprovalRequest, ждущий кнопки
        self._running = False
        self._close_when_done = False
        self._pixmap: QPixmap | None = None
        self._step_items: dict[int, QListWidgetItem] = {}
        self._hint_item: QListWidgetItem | None = None
        self._plan_steps: list[dict] = []
        self._model_status = None
        self._model_state = "unknown"   # unknown | checking | ok | unavailable | no_vision
        self._preflight_thread: threading.Thread | None = None
        self._started_at = 0.0

        self.setWindowTitle(tr("GUI-агент"))
        self.resize(1040, 720)
        self.setMinimumSize(900, 600)
        self._build()
        self._apply_style()

        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._tick)

        self.event_received.connect(self._on_event)
        self.screenshot_taken.connect(self._on_screenshot)
        self.approval_needed.connect(self._on_approval)
        self.preflight_done.connect(self._on_preflight)
        self.finished_with.connect(self._on_finished)

        if self._vision is None:
            self._model_state = "no_vision"
        self._set_status(tr("Проверяю модель…") if self._vision is not None
                         else tr("Модель не подключена"),
                         self._c["text2"] if self._vision is not None else self._c["err"])
        self._check_model_async()

    # ── внешний вид ───────────────────────────────────────────────────

    def _palette(self) -> dict[str, str]:
        """Цвета в тон окну Fluxion (тёмная и светлая темы)."""
        dark = getattr(self._theme, "name", "dark") != "light"
        return {
            "bg1": "#0F1520" if dark else "#FFFFFF",
            "bg2": "#151D2C" if dark else "#F1F5F9",
            "border": "#1E293B" if dark else "#E2E8F0",
            "text1": "#E6EAF2" if dark else "#0F172A",
            "text2": "#94A3B8" if dark else "#64748B",
            "accent": "#00E5FF",
            "primary": "#7B2FFF",
            "ok": "#B4FF39" if dark else "#2E7D00",
            "warn": "#F1C40F" if dark else "#B7950B",
            "err": "#FF5C5C" if dark else "#C0392B",
            "screen": "#05070C",
        }

    def _build(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 14, 16, 14)
        root.setSpacing(10)

        # шапка
        header = QHBoxLayout()
        titles = QVBoxLayout()
        titles.setSpacing(2)
        title = QLabel(tr("GUI-агент"))
        title.setObjectName("pageTitle")
        subtitle = QLabel(tr("Локальная модель видит экран. Каждое действие — только с вашего одобрения."))
        subtitle.setObjectName("subtitle")
        subtitle.setWordWrap(True)
        titles.addWidget(title)
        titles.addWidget(subtitle)
        header.addLayout(titles, 1)
        self.status_pill = QLabel(tr("Готов"))
        self.status_pill.setObjectName("statusPill")
        self.status_pill.setAlignment(Qt.AlignCenter)
        header.addWidget(self.status_pill, 0, Qt.AlignTop)
        self.elapsed = QLabel("00:00")
        self.elapsed.setObjectName("caption")
        header.addWidget(self.elapsed, 0, Qt.AlignTop)
        root.addLayout(header)

        # задача: многострочный ввод (Enter = запуск, Shift+Enter = новая строка)
        task_row = QHBoxLayout()
        task_column = QVBoxLayout()
        self.task = QPlainTextEdit()
        self.task.setObjectName("taskInput")
        self.task.setPlaceholderText(tr(
            "Опишите задачу словами. Enter — запустить, Shift+Enter — новая строка.\n"
            "например: открой Блокнот и набери «протокол совещания»"))
        self.task.setFixedHeight(64)
        self.task.installEventFilter(self)
        task_column.addWidget(self.task)
        task_options = QHBoxLayout()
        task_options.setContentsMargins(0, 0, 0, 0)
        steps_label = QLabel(tr("Максимум шагов:"))
        steps_label.setObjectName("caption")
        task_options.addWidget(steps_label)
        self.steps_spin = QSpinBox()
        self.steps_spin.setRange(5, 50)
        self.steps_spin.setValue(10)
        self.steps_spin.setFixedWidth(76)
        self.steps_spin.setToolTip(tr("Сколько действий агент может сделать; при исчерпании он остановится с итогом."))
        task_options.addWidget(self.steps_spin)
        task_options.addSpacing(14)
        self.auto_approve = QCheckBox(tr("Автоодобрение до конца задачи"))
        self.auto_approve.setToolTip(tr(
            "Разрешать действия без вопроса до конца этой задачи. Запреты на удаление, "
            "форматирование и опасные команды продолжают действовать."))
        task_options.addWidget(self.auto_approve)
        task_options.addStretch(1)
        self.run_button = QPushButton(tr("Запустить"))
        self.run_button.setObjectName("sendButton")
        self.run_button.setMinimumWidth(130)
        self.run_button.clicked.connect(self._start)
        self.run_button.setEnabled(self._vision is not None)
        task_options.addWidget(self.run_button)
        task_column.addLayout(task_options)
        task_row.addLayout(task_column, 1)
        root.addLayout(task_row)

        root.addStretch(0)

        # состояние модели: компактная строка внизу окна (не мешает работе, видна всегда)
        self.model_card = QFrame()
        self.model_card.setObjectName("modelCard")
        model_row = QHBoxLayout(self.model_card)
        model_row.setContentsMargins(12, 6, 12, 6)
        model_row.setSpacing(8)
        self.model_icon = QLabel("●")
        self.model_icon.setObjectName("modelIcon")
        model_row.addWidget(self.model_icon)
        self.model_text = QLabel(tr("Проверяю локальную модель зрения…"))
        self.model_text.setObjectName("modelText")
        model_row.addWidget(self.model_text, 1)
        self.recheck_button = QPushButton(tr("Проверить снова"))
        self.recheck_button.setObjectName("iconButton")
        self.recheck_button.setVisible(False)
        self.recheck_button.clicked.connect(self._check_model_async)
        model_row.addWidget(self.recheck_button)

        # экран + план/шаги/журнал
        splitter = QSplitter(Qt.Horizontal)
        splitter.setChildrenCollapsible(False)

        screen_frame = QFrame()
        screen_frame.setObjectName("screenFrame")
        screen_box = QVBoxLayout(screen_frame)
        screen_box.setContentsMargins(10, 10, 10, 10)
        screen_box.setSpacing(6)
        screen_top = QHBoxLayout()
        screen_title = QLabel(tr("Экран агента"))
        screen_title.setObjectName("sectionTitle")
        screen_top.addWidget(screen_title)
        screen_top.addStretch(1)
        self.screen_caption = QLabel("")
        self.screen_caption.setObjectName("caption")
        screen_top.addWidget(self.screen_caption)
        screen_box.addLayout(screen_top)
        self.screen = QLabel(tr("Здесь появится то, что видит агент…"))
        self.screen.setObjectName("screenView")
        self.screen.setAlignment(Qt.AlignCenter)
        self.screen.setMinimumSize(420, 250)
        self.screen.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.screen.setWordWrap(True)
        screen_box.addWidget(self.screen, 1)
        self.current_action = QLabel(tr("Пока ничего не происходит."))
        self.current_action.setObjectName("hint")
        self.current_action.setWordWrap(True)
        screen_box.addWidget(self.current_action)
        splitter.addWidget(screen_frame)

        side = QWidget()
        side_box = QVBoxLayout(side)
        side_box.setContentsMargins(0, 0, 0, 0)
        side_box.setSpacing(8)
        self.tabs = QTabWidget()
        self.step_list = QListWidget()
        self.step_list.setObjectName("stepList")
        self.step_list.setSelectionMode(QAbstractItemView.NoSelection)
        self.step_list.setFocusPolicy(Qt.NoFocus)
        self.step_list.setAlternatingRowColors(False)
        self.step_list.setWordWrap(True)
        self.step_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.tabs.addTab(self.step_list, tr("Действия"))
        self.plan_list = QListWidget()
        self.plan_list.setObjectName("planList")
        self.plan_list.setSelectionMode(QAbstractItemView.NoSelection)
        self.plan_list.setFocusPolicy(Qt.NoFocus)
        self.plan_list.setWordWrap(True)
        self.plan_list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.tabs.addTab(self.plan_list, tr("План"))
        self.log = QPlainTextEdit()
        self.log.setObjectName("eventLog")
        self.log.setReadOnly(True)
        self.log.setPlaceholderText(tr("Здесь появится ход работы агента…"))
        self.tabs.addTab(self.log, tr("Журнал"))
        side_box.addWidget(self.tabs, 1)

        self.approval_card = QFrame()
        self.approval_card.setObjectName("approvalCard")
        card = QVBoxLayout(self.approval_card)
        card.setContentsMargins(12, 10, 12, 10)
        card.setSpacing(6)
        card_top = QHBoxLayout()
        self.approval_title = QLabel(tr("Нужно ваше одобрение"))
        self.approval_title.setObjectName("approvalTitle")
        card_top.addWidget(self.approval_title)
        card_top.addStretch(1)
        self.approval_step = QLabel("")
        self.approval_step.setObjectName("caption")
        card_top.addWidget(self.approval_step)
        card.addLayout(card_top)
        self.approval_action = QLabel("")
        self.approval_action.setWordWrap(True)
        card.addWidget(self.approval_action)
        self.approval_detail = QLabel("")
        self.approval_detail.setObjectName("approvalDetail")
        self.approval_detail.setWordWrap(True)
        card.addWidget(self.approval_detail)
        self.reason = QLineEdit()
        self.reason.setPlaceholderText(tr("Причина отказа (необязательно)"))
        card.addWidget(self.reason)
        buttons = QHBoxLayout()
        hint = QLabel(tr("Одобрение — только на это действие."))
        hint.setObjectName("caption")
        hint.setWordWrap(True)
        buttons.addWidget(hint, 1)
        self.deny_button = QPushButton(tr("Отклонить"))
        self.deny_button.setObjectName("stopButton")
        self.deny_button.clicked.connect(self._deny)
        buttons.addWidget(self.deny_button)
        self.approve_button = QPushButton(tr("Разрешить"))
        self.approve_button.setObjectName("sendButton")
        self.approve_button.setDefault(True)
        self.approve_button.clicked.connect(self._approve)
        buttons.addWidget(self.approve_button)
        card.addLayout(buttons)
        self.approval_card.setVisible(False)
        side_box.addWidget(self.approval_card)
        splitter.addWidget(side)
        splitter.setStretchFactor(0, 3)
        splitter.setStretchFactor(1, 2)
        splitter.setSizes([620, 400])
        root.addWidget(splitter, 1)

        # нижняя панель: управление + статус модели внизу окна
        bottom = QHBoxLayout()
        self.pause_button = QPushButton(tr("Пауза"))
        self.pause_button.setEnabled(False)
        self.pause_button.clicked.connect(self._toggle_pause)
        bottom.addWidget(self.pause_button)
        self.stop_button = QPushButton(tr("Остановить"))
        self.stop_button.setObjectName("stopButton")
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self._stop)
        bottom.addWidget(self.stop_button)
        bottom.addSpacing(12)
        self.progress = QProgressBar()
        self.progress.setRange(0, 10)
        self.progress.setValue(0)
        self.progress.setTextVisible(False)
        self.progress.setFixedWidth(160)
        bottom.addWidget(self.progress)
        self.progress_label = QLabel(tr("0 / 10"))
        self.progress_label.setObjectName("caption")
        bottom.addWidget(self.progress_label)
        bottom.addStretch(1)
        bottom.addWidget(self.model_card)
        root.addLayout(bottom)

        self._reset_view()

    def _apply_style(self) -> None:
        c = self._c
        self.setStyleSheet(f"""
            QFrame#screenFrame {{ background: {c['bg1']}; border: 1px solid {c['border']}; border-radius: 8px; }}
            QLabel#sectionTitle {{ color: {c['text1']}; font-weight: 600; }}
            QLabel#screenView {{ background: {c['screen']}; border: 1px solid {c['border']};
                                 border-radius: 6px; color: {c['text2']}; }}
            QLabel#caption, QLabel#hint {{ color: {c['text2']}; font-size: 12px; }}
            QLabel#statusPill {{ border: 1px solid {c['border']}; border-radius: 11px;
                                 padding: 3px 10px; color: {c['text2']}; font-weight: 600; }}
            QFrame#approvalCard {{ background: {c['bg2']}; border: 1px solid {c['warn']};
                                   border-radius: 8px; }}
            QLabel#approvalTitle {{ color: {c['warn']}; font-weight: 700; }}
            QLabel#approvalDetail {{ color: {c['text2']}; font-size: 12px; }}
            QFrame#modelCard {{ background: {c['bg2']}; border: 1px solid {c['border']};
                                border-radius: 6px; }}
            QLabel#modelText {{ color: {c['text1']}; font-size: 12px; }}
            QLabel#modelIcon {{ color: {c['text2']}; font-size: 13px; }}
            QListWidget#stepList, QListWidget#planList {{ background: {c['bg1']};
                                    border: 1px solid {c['border']}; border-radius: 6px; padding: 4px; }}
            QPlainTextEdit#eventLog {{ background: {c['bg1']}; border: 1px solid {c['border']};
                                       border-radius: 6px; font-family: "JetBrains Mono", Consolas, monospace;
                                       font-size: 12px; }}
        """)

    def _set_status(self, text: str, color: str) -> None:
        self.status_pill.setText(text)
        self.status_pill.setStyleSheet(
            f"QLabel#statusPill {{ color: {color}; border: 1px solid {color};"
            f" border-radius: 11px; padding: 3px 10px; font-weight: 600; }}")

    # ── preflight модели ──────────────────────────────────────────────

    def _set_model_banner(self, state: str, text: str) -> None:
        """Короткая строка о модели: зелёная — можно запускать, красная — нет."""
        color = {"ok": self._c["ok"], "err": self._c["err"],
                 "checking": self._c["warn"]}.get(state, self._c["text2"])
        self.model_card.setVisible(True)
        self.model_card.setStyleSheet(
            f"QFrame#modelCard {{ background: {self._c['bg2']};"
            f" border: 1px solid {color}; border-radius: 6px; }}")
        self.model_icon.setStyleSheet(f"color: {color};")
        self.model_text.setText(text)

    def _check_model_async(self) -> None:
        """Проверить Ollama/модель в фоне: окно не замирает на таймауте HTTP."""
        if self._running:
            return
        if self._preflight_thread is not None and self._preflight_thread.is_alive():
            return
        vision = self._vision
        if vision is None:
            self._model_state = "no_vision"
            self._set_model_banner("err", tr("Модель зрения не подключена."))
            self.run_button.setEnabled(False)
            self._set_status(tr("Модель не подключена"), self._c["err"])
            return
        check = getattr(vision, "check", None)
        if not callable(check):
            # сторонний backend без preflight: не блокируем работу
            self._model_state = "ok"
            self.model_card.setVisible(False)
            self.run_button.setEnabled(True)
            self._set_status(tr("Готов"), self._c["text2"])
            return

        self._model_state = "checking"
        self._model_status = None
        self.recheck_button.setVisible(False)
        self.run_button.setEnabled(False)
        self._set_model_banner("checking", tr("Проверяю Ollama и модель зрения…"))
        self._set_status(tr("Проверяю модель…"), self._c["text2"])
        failed_prefix = tr("Проверка модели не удалась: {error}")

        def worker() -> None:
            try:
                status = check()
            except Exception as exc:
                status = SimpleNamespace(ok=False, host="", model="",
                                         detail=failed_prefix.format(error=exc))
            try:
                self.preflight_done.emit(status)
            except RuntimeError:
                pass  # окно закрыли, пока шла проверка

        self._preflight_thread = threading.Thread(
            target=worker, daemon=True, name="fluxion-gui-agent-preflight")
        self._preflight_thread.start()

    def _on_preflight(self, status) -> None:
        """Пришёл итог проверки: включить или объяснимо заблокировать запуск."""
        self._preflight_thread = None
        self._model_status = status
        ok = bool(getattr(status, "ok", False))
        detail = str(getattr(status, "detail", "") or tr("Модель не готова."))
        self.recheck_button.setVisible(not ok)
        if ok:
            self._model_state = "ok"
            self._set_model_banner("ok", detail)
            self.run_button.setEnabled(not self._running)
            self._set_status(tr("Готов"), self._c["ok"])
        else:
            self._model_state = "unavailable"
            self._set_model_banner(
                "err", detail + "\n" + tr("Запуск заблокирован, пока модель не готова."))
            self.run_button.setEnabled(False)
            self._set_status(tr("Модель не готова"), self._c["err"])

    # ── запуск и управление ───────────────────────────────────────────

    def _start(self) -> None:
        goal = self.task.toPlainText().strip()
        if not goal or self._running:
            return
        if self._vision is None:
            QMessageBox.warning(self, tr("GUI-агент"), tr("Модель зрения не подключена."))
            return
        if self._model_state in ("checking", "unknown"):
            return  # кнопка и так заблокирована, статус в шапке уже объясняет почему
        if self._model_state == "unavailable":
            detail = str(getattr(self._model_status, "detail", "") or
                         tr("Локальная модель зрения не готова."))
            QMessageBox.warning(self, tr("Модель не готова"), detail)
            return
        try:
            from fluxion.gui_agent import ActionExecutor, AgentControl, SafetyManager, run_gui_task
            from fluxion.gui_agent.safety_manager import stop_flag_path
        except Exception as exc:  # сборка без зависимостей агента — сказать, а не падать
            QMessageBox.critical(self, tr("GUI-агент"),
                                 tr("Не удалось запустить агента: {error}", error=str(exc)))
            return

        stop_flag_path().unlink(missing_ok=True)  # прошлый запуск мог оставить флаг
        safety = SafetyManager()
        control = AgentControl()
        control.auto_approve = self.auto_approve.isChecked()
        self._safety = safety
        self._control = control
        self._running = True
        self._close_when_done = False
        self._started_at = time.monotonic()
        max_steps = self.steps_spin.value()
        executor = ActionExecutor(window_title=self._window_title())
        vision = self._vision

        self._reset_view()
        self._set_status(tr("Работает"), self._c["ok"])
        self.task.setEnabled(False)
        self.steps_spin.setEnabled(False)
        self.run_button.setEnabled(False)
        self.recheck_button.setEnabled(False)
        self.auto_approve.setEnabled(False)
        self.pause_button.setEnabled(True)
        self.pause_button.setText(tr("Пауза"))
        self.stop_button.setEnabled(True)
        self.progress.setRange(0, max_steps)
        self.progress.setValue(0)
        self.progress_label.setText(tr("0 / {max}", max=max_steps))
        self._timer.start()

        def worker() -> None:
            try:
                # захват без «зеркала»: окно агента скрывается на время скриншота
                from fluxion.gui_agent.screen_mirror import grab_without_self
                from fluxion.gui_agent.screen_capture import capture as capture_screen

                hwnd = int(self.winId()) if hasattr(self, "winId") else None

                def capture_no_mirror() -> object:
                    return grab_without_self(hwnd, capture_screen)

                result = asyncio.run(run_gui_task(
                    goal, vision, safety, executor,
                    max_steps=max_steps,
                    on_event=self.event_received.emit,
                    control=control,
                    on_approval=self.approval_needed.emit,
                    on_screenshot=self.screenshot_taken.emit,
                    capture_fn=capture_no_mirror,
                ))
            except Exception as exc:  # фон не должен молчать
                self.event_received.emit(
                    _event(tr("Ошибка агента: {exc}", exc=exc), "error"))
                self.finished_with.emit(tr("Не выполнено."), False, False)
                return
            self.finished_with.emit(result.answer, result.ok, result.stopped)

        self._thread = threading.Thread(target=worker, daemon=True, name="fluxion-gui-agent")
        self._thread.start()

    def _toggle_pause(self) -> None:
        if self._control is None or not self._running or self._pending is not None:
            return
        if self._control.paused():
            self._control.resume()
            self.pause_button.setText(tr("Пауза"))
            self._set_status(tr("Работает"), self._c["ok"])
        else:
            self._control.pause()
            self.pause_button.setText(tr("Продолжить"))
            self._set_status(tr("Пауза"), self._c["warn"])

    def _stop(self) -> None:
        if not self._running:
            return
        if self._control is not None:
            self._control.stop()
        if self._safety is not None:
            self._safety.trigger_stop()
        if self._pending is not None:
            self._pending.resolve(False, tr("Остановлено пользователем"))
            self._pending = None
        self._hide_approval()
        self.pause_button.setEnabled(False)
        self.stop_button.setEnabled(False)
        self._set_status(tr("Останавливаю…"), self._c["warn"])
        self.current_action.setText(tr("Агент завершит текущий запрос к модели и выйдет."))

    # ── события из фонового потока ────────────────────────────────────

    def _on_event(self, event) -> None:
        text = str(event)
        kind = getattr(event, "kind", "info")
        step = int(getattr(event, "step", 0) or 0)
        data = getattr(event, "data", {}) or {}
        max_steps = self.steps_spin.value()

        if kind == "action_started":
            if self.tabs.currentWidget() is self.plan_list:
                self.tabs.setCurrentWidget(self.step_list)
            self._add_step_item(step, data.get("description", text))
            self.current_action.setText(text)
            self.progress.setValue(max(0, step - 1))
        elif kind == "action_finished":
            self._finish_step_item(step, data, text)
            self.progress.setValue(step)
            self.progress_label.setText(tr("{step} / {max}", step=step, max=max_steps))
            self.current_action.setText(text.lstrip("✓✖ "))
        elif kind == "approval_requested":
            if self.tabs.currentWidget() is self.plan_list:
                self.tabs.setCurrentWidget(self.step_list)
            description = data.get("description", "")
            self._add_step_item(step, description)
            self._set_step_item(step, f"⏳ {step}. {description} — {tr('ждёт одобрения')}",
                                self._c["warn"])
            self.current_action.setText(text)
            self._set_status(tr("Ждёт одобрения"), self._c["warn"])
            self.pause_button.setEnabled(False)
        elif kind == "approval_resolved":
            description = data.get("description", "")
            if description and data.get("approved"):
                self._set_step_item(step, f"…  {step}. {description}", self._c["text2"])
            self.pause_button.setEnabled(True)
            self._set_status(tr("Работает"), self._c["ok"])
        elif kind == "approval_denied":
            self._add_note_item(step, data.get("description", ""), data.get("reason", ""), "✋", self._c["warn"])
        elif kind == "blocked":
            self._add_note_item(step, data.get("description", ""), text, "⛔", self._c["err"])
        elif kind == "paused":
            self._set_status(tr("Пауза"), self._c["warn"])
            self.pause_button.setText(tr("Продолжить"))
        elif kind == "resumed":
            self._set_status(tr("Работает"), self._c["ok"])
            self.pause_button.setText(tr("Пауза"))
        elif kind == "plan_created":
            self._render_plan(data.get("steps") or [])
            self.tabs.setCurrentWidget(self.plan_list)
            self._set_status(tr("План готов"), self._c["accent"])
            self.current_action.setText(text)
        elif kind == "plan_updated":
            self._render_plan(data.get("steps") or [])
            self.current_action.setText(text)
        elif kind == "assessing":
            self._set_status(tr("Проверяю результат…"), self._c["accent"])
            self.current_action.setText(text)
        elif kind == "assessment":
            if data.get("done"):
                self._set_status(tr("Результат подтверждён"), self._c["ok"])
            else:
                self._set_status(tr("Ещё не готово"), self._c["warn"])
            self.current_action.setText(text)
        elif kind == "assessment_rejected":
            self._set_status(tr("Продолжаю"), self._c["warn"])
            self.current_action.setText(text)
        elif kind == "assessment_skipped":
            self.current_action.setText(text)
        elif kind == "loop_detected":
            self._set_status(tr("Похоже на цикл"), self._c["warn"])
            self._add_note_item(step, data.get("description", ""), text,
                                "🔁", self._c["warn"])
            self.current_action.setText(text)
        elif kind == "finished":
            self._set_status(tr("Готово"), self._c["ok"])
        elif kind in ("failed", "error", "stopped"):
            self._set_status(tr("Не выполнено"), self._c["err"])
        self._append_log(text)

    def _on_screenshot(self, step: int, shot) -> None:
        try:
            pixmap = QPixmap()
            if not pixmap.loadFromData(shot.jpeg, "JPEG"):
                return
        except Exception:
            return
        self._pixmap = pixmap
        self._render_screen()
        self.screen_caption.setText(tr("Шаг {step} · {w}×{h}", step=step, w=shot.width, h=shot.height))

    def _on_approval(self, request) -> None:
        if not self._running:
            request.resolve(False, tr("Окно закрыто"))
            return
        self._pending = request
        action = request.action
        try:
            from fluxion.gui_agent.agent_loop import describe_action

            description = describe_action(action)
        except Exception:
            description = action.action

        self.approval_step.setText(tr("Шаг {step}", step=request.step))
        self.approval_action.setText(tr("Действие: {action}", action=description))
        self.approval_detail.setText(self._approval_details(action))
        self.reason.clear()
        self.reason.setEnabled(True)
        self.approval_card.setVisible(True)
        self.approve_button.setDefault(True)
        self._set_status(tr("Ждёт одобрения"), self._c["warn"])
        self.pause_button.setEnabled(False)
        self.approve_button.setFocus()

    def _on_finished(self, answer: str, ok: bool, stopped: bool) -> None:
        self._running = False
        self._timer.stop()
        self.task.setEnabled(True)
        self.steps_spin.setEnabled(True)
        self.run_button.setEnabled(self._vision is not None and self._model_state == "ok")
        self.recheck_button.setEnabled(True)
        self.auto_approve.setEnabled(True)
        self.auto_approve.setChecked(False)
        self.pause_button.setEnabled(False)
        self.pause_button.setText(tr("Пауза"))
        self.stop_button.setEnabled(False)
        self._hide_approval()
        if stopped:
            self._set_status(tr("Остановлено"), self._c["warn"])
        else:
            self._set_status(tr("Готово") if ok else tr("Не выполнено"),
                             self._c["ok"] if ok else self._c["err"])
        self.current_action.setText(answer)
        self._append_log("—" * 40)
        self._append_log(answer)
        if self._safety is not None:
            self._safety.clear_stop()
        self._thread = None
        if self._close_when_done:
            QTimer.singleShot(0, self.close)

    # ── одобрение ─────────────────────────────────────────────────────

    def _approve(self) -> None:
        request = self._pending
        if request is None:
            return
        self._pending = None
        request.resolve(True)
        self._hide_approval()
        self.pause_button.setEnabled(True)
        self._set_status(tr("Работает"), self._c["ok"])
        self._append_log(tr("Вы одобрили действие."))

    def _deny(self) -> None:
        request = self._pending
        if request is None:
            return
        reason = self.reason.text().strip()
        self._pending = None
        request.resolve(False, reason)
        self._hide_approval()
        self.pause_button.setEnabled(True)
        self._set_status(tr("Работает"), self._c["ok"])
        self._append_log(tr("Вы отклонили действие: {reason}", reason=reason or tr("без причины")))

    def _hide_approval(self) -> None:
        self.approval_card.setVisible(False)
        self.approve_button.setDefault(False)
        self.reason.clear()

    # ── телефон: статус, стоп, одобрение (phone/agents.py, AgentBridge) ──
    #
    # Методы зовутся из потока phone-сервера: resolve() у ApprovalRequest
    # потокобезопасен (lock + Event), ленты читаются в один вызов. Решение
    # с телефона равносильно нажатию «Да»/«Отклонить» в окне: окно при этом
    # обновит ленту по событию resolve (pending уйдёт в _on_approval-путь).

    def phone_status(self) -> dict:
        """GET /v1/agents: что агент делает и ждёт ли он одобрения."""
        pending = self._pending
        steps = len(self._step_items)
        plan = self._plan_steps or []
        return {
            "available": True,
            "running": bool(self._running),
            "paused": bool(self._control is not None and self._control.paused()),
            "goal": self.task.toPlainText().strip(),
            "step": steps,
            "steps_total": len(plan) or None,
            "pending_approval": None if pending is None else {
                "action_id": str(id(pending)),
                "step": pending.step,
                "action": pending.action.action,
                "target": pending.action.target_element,
                "text_to_type": (pending.action.text_to_type or "")[:200],
                "details": self._approval_details(pending.action),
            },
        }

    def phone_stop(self) -> dict:
        """POST /v1/agents/stop: то же, что кнопка «Остановить» в окне."""
        if not self._running:
            return {"available": True, "stopped": False, "reason": "Агент не запущен"}
        self._stop()
        return {"available": True, "stopped": True}

    def phone_approve(self, action_id: str, approve: bool, reason: str = "") -> dict:
        """POST /v1/agents/approve: «Да»/«Отклонить» для ждущего действия."""
        pending = self._pending
        if pending is None:
            return {"available": True, "resolved": False,
                    "reason": "Нет действия, ждущего одобрения"}
        if action_id and str(action_id) != str(id(pending)):
            return {"available": True, "resolved": False,
                    "reason": "Действие устарело — на телефоне пришёл старый статус"}
        resolved = pending.resolve(approve, reason)
        if not resolved:
            return {"available": True, "resolved": False, "reason": "Действие уже решено"}
        self._pending = None
        self._hide_approval()
        if approve:
            self._set_status(tr("Работает"), self._c["ok"])
            self._append_log(tr("Действие одобрено с телефона."))
            self.pause_button.setEnabled(True)
        else:
            self._set_status(tr("Работает"), self._c["ok"])
            self._append_log(tr("Действие отклонено с телефона: {reason}",
                                reason=reason or tr("без причины")))
            self.pause_button.setEnabled(True)
        return {"available": True, "resolved": True, "approved": approve}

    def _approval_details(self, action) -> str:
        """Аргументы действия простыми словами — что именно одобряет человек."""
        if action.action == "click":
            target = action.target_element or tr("элемент на экране")
            coords = f" ({action.x}, {action.y})" if action.has_coordinates else ""
            what = tr("Двойной клик") if action.clicks == 2 else tr("Клик")
            return tr("{what} по «{target}»{coords}. Изменит состояние окна на экране.",
                      what=what, target=target, coords=coords)
        if action.action == "type":
            text = action.text_to_type or ""
            shown = text if len(text) <= 160 else text[:157] + "…"
            return tr("Ввод текста ({n} символов): «{content}».", n=len(text), content=shown)
        if action.action == "key":
            return tr("Нажатие клавиши: {key}.", key=action.key or "—")
        if action.action == "scroll":
            return tr("Прокрутка: {direction}.", direction=action.scroll or "down")
        return tr("Действие: {action}.", action=action.action)

    # ── план, лента шагов и журнал ────────────────────────────────────

    def _render_plan(self, steps: list[dict]) -> None:
        """Перерисовать план: ○ ждёт, ▶ сейчас, ✓ готово, ✖ не вышло."""
        self._plan_steps = [dict(item) for item in (steps or [])
                            if isinstance(item, dict)]
        self.plan_list.clear()
        if not self._plan_steps:
            hint = QListWidgetItem(tr("План появится здесь после запуска."))
            hint.setFlags(Qt.NoItemFlags)
            hint.setForeground(QBrush(QColor(self._c["text2"])))
            self.plan_list.addItem(hint)
            return
        icons = {"pending": "○", "active": "▶", "done": "✓", "failed": "✖"}
        colors = {"pending": self._c["text2"], "active": self._c["accent"],
                  "done": self._c["ok"], "failed": self._c["err"]}
        for fallback, item in enumerate(self._plan_steps, start=1):
            status = str(item.get("status") or "pending")
            number = int(item.get("number") or fallback)
            text = str(item.get("text") or "")
            row = QListWidgetItem(f"{icons.get(status, '○')} {number}. {text}")
            row.setForeground(QBrush(QColor(colors.get(status, self._c["text2"]))))
            if status == "active":
                font = row.font()
                font.setBold(True)
                row.setFont(font)
            self.plan_list.addItem(row)

    def _drop_hint(self) -> None:
        """Убрать «Шаги появятся здесь…», когда пришёл первый настоящий шаг."""
        if self._hint_item is None:
            return
        row = self.step_list.row(self._hint_item)
        if row >= 0:
            self.step_list.takeItem(row)
        self._hint_item = None

    def _set_step_item(self, step: int, text: str, color: str) -> None:
        """Создать или обновить строку шага (шаг живёт от запроса до результата)."""
        item = self._step_items.get(step)
        if item is None:
            self._drop_hint()
            item = QListWidgetItem(text)
            self.step_list.addItem(item)
            self._step_items[step] = item
        else:
            item.setText(text)
        item.setForeground(QBrush(QColor(color)))
        self._scroll_steps()

    def _add_step_item(self, step: int, description: str) -> None:
        if step in self._step_items:
            return
        self._set_step_item(step, f"…  {step}. {description}", self._c["text2"])

    def _finish_step_item(self, step: int, data: dict, fallback: str) -> None:
        description = data.get("description", "") or fallback
        ok = bool(data.get("ok"))
        detail = data.get("detail", "")
        icon = "✓" if ok else "✖"
        self._set_step_item(
            step,
            f"{icon} {step}. {description}" + (f" — {detail}" if detail else ""),
            self._c["ok"] if ok else self._c["err"])

    def _add_note_item(self, step: int, description: str, detail: str, icon: str, color: str) -> None:
        self._set_step_item(
            step,
            f"{icon} {step}. {description}" + (f" — {detail}" if detail else ""),
            color)

    def _append_log(self, text: str) -> None:
        bar = self.log.verticalScrollBar()
        at_bottom = bar.value() >= bar.maximum() - 4
        self.log.appendPlainText(f"{time.strftime('%H:%M:%S')}  {text}")
        if at_bottom:
            bar.setValue(bar.maximum())

    def _scroll_steps(self) -> None:
        bar = self.step_list.verticalScrollBar()
        if bar.value() >= bar.maximum() - 4:
            self.step_list.scrollToBottom()

    # ── экран ─────────────────────────────────────────────────────────

    def _render_screen(self) -> None:
        if self._pixmap is None:
            return
        area = self.screen.size()
        if area.width() < 40 or area.height() < 40:
            return
        self.screen.setPixmap(self._pixmap.scaled(area, Qt.KeepAspectRatio, Qt.SmoothTransformation))

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        QTimer.singleShot(0, self._render_screen)

    # ── служебное ─────────────────────────────────────────────────────

    def _reset_view(self) -> None:
        self.log.clear()
        self.step_list.clear()
        self._step_items.clear()
        self._render_plan([])
        self.tabs.setCurrentWidget(self.step_list)
        hint = QListWidgetItem(tr("Шаги появятся здесь после запуска."))
        hint.setFlags(Qt.NoItemFlags)
        hint.setForeground(QBrush(QColor(self._c["text2"])))
        self.step_list.addItem(hint)
        self._hint_item = hint
        self._pixmap = None
        self.screen.clear()
        self.screen.setText(tr("Здесь появится то, что видит агент…"))
        self.screen_caption.setText("")
        self.current_action.setText(tr("Пока ничего не происходит."))
        self.elapsed.setText("00:00")
        self.progress.setValue(0)
        self.progress_label.setText(tr("0 / {max}", max=self.steps_spin.value()))
        self._hide_approval()

    def eventFilter(self, obj, event) -> bool:  # noqa: N802 (Qt naming)
        """Поле задачи: Enter запускает агента, Shift+Enter — новая строка."""
        from PySide6.QtCore import QEvent

        if obj is self.task and event.type() == QEvent.KeyPress:
            if event.key() in (Qt.Key_Return, Qt.Key_Enter) and not event.modifiers() & Qt.ShiftModifier:
                self._start()
                return True
        return super().eventFilter(obj, event)

    def _tick(self) -> None:
        if not self._running:
            return
        seconds = int(time.monotonic() - self._started_at)
        self.elapsed.setText(f"{seconds // 60:02d}:{seconds % 60:02d}")

    def _window_title(self) -> str:
        return self._window_title_value

    # ── закрытие ──────────────────────────────────────────────────────

    def closeEvent(self, event) -> None:
        if self._running:
            answer = QMessageBox.question(
                self, tr("GUI-агент"),
                tr("Агент ещё работает. Остановить его и закрыть окно?"),
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if answer != QMessageBox.Yes:
                event.ignore()
                return
            self._close_when_done = True
            self._stop()
            event.ignore()  # закроемся, когда рабочий поток действительно завершится
            return
        event.accept()

    def reject(self) -> None:
        """Esc не должен убивать окно посреди задачи: тот же путь, что у крестика."""
        self.close()


def _event(text: str, kind: str):
    """AgentEvent без жёсткого импорта пакета (окно работает и без модели)."""
    try:
        from fluxion.gui_agent import AgentEvent

        return AgentEvent(text, kind=kind)
    except Exception:
        return text
