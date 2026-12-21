"""Одобрения, пауза и остановка GUI-агента (модель управления из NOCA).

Экран не нужен: кадр подменяется, исполнитель только записывает действия.
"""
from __future__ import annotations

import asyncio
import threading
import time

import pytest

from fluxion.gui_agent import (
    ActionExecutor,
    AgentControl,
    AgentEvent,
    ApprovalRequest,
    GuiAction,
    SafetyManager,
    Screenshot,
    ScriptedVisionBackend,
    run_gui_task,
)
from fluxion.gui_agent.action_executor import ExecutionResult


SHOT = Screenshot(jpeg=b"\xff\xd8fake", data_url="data:image/jpeg;base64,xx",
                  width=100, height=60, scale=1.0, took_ms=2.0)


class _FakeExecutor(ActionExecutor):
    """Не трогает настоящий экран: только пишет, что сделал бы."""

    def __init__(self):
        super().__init__()
        self.done: list[tuple] = []

    def click_element(self, element_name, shot=None, x=None, y=None, clicks=1):
        self.done.append(("click", element_name))
        return ExecutionResult(True, "uiautomation", f"«{element_name}» нажата")

    def type_text(self, text):
        self.done.append(("type", text))
        return ExecutionResult(True, "keyboard", f"введено: {text}")

    def press_key(self, key):
        self.done.append(("key", key))
        return ExecutionResult(True, "keyboard", f"нажато {key}")


def _run(vision, executor, **kwargs):
    return asyncio.run(run_gui_task(
        "тест", vision, SafetyManager(), executor, max_steps=6,
        capture_fn=lambda: SHOT, **kwargs))


def test_approval_is_asked_before_action_and_carries_exact_action():
    executor = _FakeExecutor()
    vision = ScriptedVisionBackend([
        {"thought": "нажму", "action": "click", "target_element": "Сохранить", "x": 10, "y": 20},
        {"thought": "готово", "action": "done", "note": "ок"},
    ])
    seen: list[ApprovalRequest] = []

    def on_approval(request: ApprovalRequest) -> None:
        assert executor.done == []            # действие ещё не выполнено
        seen.append(request)
        request.resolve(True)

    result = _run(vision, executor, on_approval=on_approval)

    assert result.ok
    assert len(seen) == 1
    assert seen[0].action.action == "click"
    assert seen[0].action.target_element == "Сохранить"
    assert executor.done == [("click", "Сохранить")]


def test_denied_action_is_not_executed_and_reason_reaches_history():
    executor = _FakeExecutor()
    vision = ScriptedVisionBackend([
        {"thought": "нажму", "action": "click", "target_element": "Уведомления"},
        {"thought": "готово", "action": "done", "note": "ок"},
    ])
    events: list = []

    def on_approval(request: ApprovalRequest) -> None:
        request.resolve(False, "не тот элемент")

    result = _run(vision, executor, on_approval=on_approval, on_event=events.append)

    assert executor.done == []
    assert any("Отклонено" in step for step in result.steps)
    assert any("не тот элемент" in step for step in result.steps)
    assert any(getattr(e, "kind", "") == "approval_denied" for e in events)


def test_auto_approve_skips_the_question_but_not_safety():
    executor = _FakeExecutor()
    vision = ScriptedVisionBackend([
        {"thought": "нажму", "action": "click", "target_element": "ОК"},
        {"thought": "готово", "action": "done", "note": "ок"},
    ])
    control = AgentControl()
    control.auto_approve = True
    asked: list = []

    result = _run(vision, executor, control=control,
                  on_approval=lambda request: asked.append(request))

    assert result.ok and asked == []
    assert executor.done == [("click", "ОК")]


def test_without_approval_callback_actions_run_as_before():
    executor = _FakeExecutor()
    vision = ScriptedVisionBackend([
        {"thought": "нажму", "action": "click", "target_element": "ОК"},
        {"thought": "готово", "action": "done", "note": "ок"},
    ])
    result = _run(vision, executor)
    assert result.ok and executor.done == [("click", "ОК")]


def test_key_action_presses_key():
    executor = _FakeExecutor()
    vision = ScriptedVisionBackend([
        {"thought": "подтвержу", "action": "key", "key": "enter"},
        {"thought": "готово", "action": "done", "note": "ок"},
    ])
    result = _run(vision, executor, control=_auto())
    assert result.ok and ("key", "enter") in executor.done


def test_dangerous_key_is_blocked_even_with_auto_approve():
    executor = _FakeExecutor()
    vision = ScriptedVisionBackend([
        {"thought": "закрою", "action": "key", "key": "alt+f4"},
    ])
    result = _run(vision, executor, control=_auto())
    assert not result.ok
    assert executor.done == []
    assert "заблокировано" in result.answer.lower()


def test_pause_waits_for_resume():
    executor = _FakeExecutor()
    vision = ScriptedVisionBackend([
        {"thought": "нажму", "action": "click", "target_element": "ОК"},
        {"thought": "готово", "action": "done", "note": "ок"},
    ])
    control = AgentControl()
    control.pause()
    events: list = []
    results: dict = {}

    def worker():
        results["result"] = asyncio.run(run_gui_task(
            "тест", vision, SafetyManager(), executor, max_steps=4,
            on_event=events.append, control=control, capture_fn=lambda: SHOT))

    thread = threading.Thread(target=worker)
    thread.start()
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline and not any(getattr(e, "kind", "") == "paused" for e in events):
        time.sleep(0.02)
    assert any(getattr(e, "kind", "") == "paused" for e in events)
    assert executor.done == []               # на паузе ничего не выполняется
    control.resume()
    thread.join(10)
    assert not thread.is_alive()
    assert results["result"].ok
    assert executor.done == [("click", "ОК")]


def test_stop_wakes_pending_approval():
    executor = _FakeExecutor()
    vision = ScriptedVisionBackend([
        {"thought": "нажму", "action": "click", "target_element": "ОК"},
    ])
    control = AgentControl()
    holder: dict = {}

    def on_approval(request: ApprovalRequest) -> None:
        holder["request"] = request

    def worker():
        holder["result"] = asyncio.run(run_gui_task(
            "тест", vision, SafetyManager(), executor, max_steps=4,
            control=control, on_approval=on_approval, capture_fn=lambda: SHOT))

    thread = threading.Thread(target=worker)
    thread.start()
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline and "request" not in holder:
        time.sleep(0.02)
    assert "request" in holder
    control.stop()
    thread.join(10)
    assert not thread.is_alive()
    assert holder["result"].stopped
    assert executor.done == []


def test_event_is_string_and_has_kind():
    event = AgentEvent("Клик по «ОК»", kind="action_finished", step=2, ok=True)
    assert isinstance(event, str)
    assert "Клик" in event
    assert event.kind == "action_finished" and event.step == 2 and event.data["ok"] is True


def test_screenshot_callback_gets_step_and_frame():
    seen: list = []
    vision = ScriptedVisionBackend([
        {"thought": "нажму", "action": "click", "target_element": "ОК"},
        {"thought": "готово", "action": "done", "note": "ок"},
    ])
    _run(vision, _FakeExecutor(), control=_auto(),
         on_screenshot=lambda step, shot: seen.append((step, shot)))
    assert [step for step, _shot in seen] == [1, 2]
    assert all(isinstance(shot, Screenshot) for _step, shot in seen)


def _auto() -> AgentControl:
    control = AgentControl()
    control.auto_approve = True
    return control


def test_approval_request_resolve_is_idempotent():
    action = GuiAction(thought="x", action="click", target_element="ОК")
    request = ApprovalRequest(action=action, step=1)
    assert request.resolve(True)
    assert not request.resolve(False, "поздно")
    assert request.approved and request.reason == ""


@pytest.mark.parametrize("key", ["alt+f4", "ctrl+alt+delete", "win+l"])
def test_safety_blocks_dangerous_keys(key):
    safety = SafetyManager()
    assert not safety.is_action_safe("key", key=key)
    assert safety.is_action_safe("key", key="enter")
