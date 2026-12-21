"""Окно GUI-агента: живой кадр, карточка одобрения, лента шагов.

Без запуска модели: сигналы и слоты проверяются напрямую, как их шлёт цикл.
"""
from __future__ import annotations

import io

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication
from PIL import Image

from cli.theme import DARK
from desktop_browser.gui_agent_dialog import GuiAgentDialog
from fluxion.gui_agent import AgentEvent, ApprovalRequest, GuiAction, Screenshot


@pytest.fixture(scope="module")
def app():
    return QApplication.instance() or QApplication([])


def _shot() -> Screenshot:
    image = Image.new("RGB", (64, 40), "#204060")
    buffer = io.BytesIO()
    image.save(buffer, format="JPEG", quality=80)
    return Screenshot(jpeg=buffer.getvalue(), data_url="", width=64, height=40,
                      scale=1.0, took_ms=3.0)


def _dialog(app) -> GuiAgentDialog:
    dialog = GuiAgentDialog(vision=object(), theme=DARK)
    dialog.show()
    app.processEvents()
    return dialog


def test_screenshot_signal_reaches_the_screen_label(app):
    dialog = _dialog(app)
    dialog.screenshot_taken.emit(1, _shot())     # именно сигнал, а не прямой вызов
    app.processEvents()
    assert dialog._pixmap is not None
    assert dialog.screen.pixmap() is not None
    assert "Шаг 1" in dialog.screen_caption.text()
    dialog.close()


def test_step_hint_disappears_after_first_action(app):
    dialog = _dialog(app)
    assert dialog._hint_item is not None
    dialog._on_event(AgentEvent("Шаг 1/5: Клик по «ОК»", kind="action_started",
                                step=1, description="Клик по «ОК»"))
    assert dialog._hint_item is None
    assert dialog.step_list.count() == 1
    assert "Клик по «ОК»" in dialog.step_list.item(0).text()
    dialog.close()


def test_approval_card_shows_and_accepts(app):
    dialog = _dialog(app)
    dialog._running = True
    action = GuiAction(thought="ввожу", action="type", target_element="Поле",
                       text_to_type="Протокол совещания")
    request = ApprovalRequest(action=action, step=3, shot=_shot())
    dialog._on_event(AgentEvent("Шаг 3: жду одобрения", kind="approval_requested",
                                step=3, description="Ввожу «Протокол совещания»"))
    dialog._on_approval(request)
    app.processEvents()

    assert dialog.approval_card.isVisible()
    assert "Протокол совещания" in dialog.approval_detail.text()
    assert dialog.status_pill.text() == "Ждёт одобрения"

    dialog.approve_button.click()
    app.processEvents()
    assert request.approved
    assert not dialog.approval_card.isVisible()
    assert dialog._pending is None
    dialog._running = False
    dialog.close()


def test_deny_passes_reason_to_the_loop(app):
    dialog = _dialog(app)
    dialog._running = True
    action = GuiAction(thought="клик", action="click", target_element="Не туда")
    request = ApprovalRequest(action=action, step=2)
    dialog._on_approval(request)
    dialog.reason.setText("не тот элемент")
    dialog.deny_button.click()
    app.processEvents()
    assert request.resolved and not request.approved
    assert request.reason == "не тот элемент"
    dialog._running = False
    dialog.close()


def test_preflight_failure_blocks_run_until_model_is_ready(app):
    from types import SimpleNamespace

    dialog = _dialog(app)
    dialog._on_preflight(SimpleNamespace(
        ok=False, detail="Модель qwen2.5vl:7b не найдена. Скачайте: ollama pull qwen2.5vl:7b",
        model="qwen2.5vl:7b", host="http://localhost:11434", available=()))

    assert dialog._model_state == "unavailable"
    assert not dialog.run_button.isEnabled()
    assert "ollama pull qwen2.5vl:7b" in dialog.model_text.text()
    assert dialog.recheck_button.isVisible()

    dialog._on_preflight(SimpleNamespace(
        ok=True, detail="Модель qwen2.5vl:7b готова",
        model="qwen2.5vl:7b", host="http://localhost:11434",
        available=("qwen2.5vl:7b",)))
    assert dialog._model_state == "ok"
    assert dialog.run_button.isEnabled()
    assert not dialog.recheck_button.isVisible()
    dialog.close()


def test_plan_tab_shows_steps_and_their_statuses(app):
    dialog = _dialog(app)
    steps = [
        {"number": 1, "text": "Открыть Блокнот", "status": "done"},
        {"number": 2, "text": "Набрать текст", "status": "active"},
        {"number": 3, "text": "Сохранить файл", "status": "pending"},
    ]
    dialog._on_event(AgentEvent("План готов: 3 шага", kind="plan_created",
                                step=0, steps=steps))
    app.processEvents()

    assert dialog.tabs.currentWidget() is dialog.plan_list
    assert dialog.plan_list.count() == 3
    rows = [dialog.plan_list.item(index).text() for index in range(3)]
    assert rows[0].startswith("✓ 1.")
    assert rows[1].startswith("▶ 2.")
    assert rows[2].startswith("○ 3.")

    done_steps = [dict(step, status="done") for step in steps]
    dialog._on_event(AgentEvent("План выполнен.", kind="plan_updated",
                                step=3, steps=done_steps))
    app.processEvents()
    assert all(dialog.plan_list.item(index).text().startswith("✓")
               for index in range(3))
    dialog.close()


def test_assessment_rejection_is_visible_in_status_and_log(app):
    dialog = _dialog(app)
    dialog._on_event(AgentEvent(
        "Оценщик не подтвердил результат: поле пустое",
        kind="assessment_rejected", step=3, reason="поле пустое",
        missing=["текст в поле"]))
    app.processEvents()

    assert dialog.status_pill.text() == "Продолжаю"
    log = dialog.log.toPlainText()
    assert "Оценщик не подтвердил" in log
    assert "поле пустое" in log
    dialog.close()
