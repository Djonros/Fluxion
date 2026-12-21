"""Planner/assessor в цикле: план виден, «готово» проверяется по экрану."""
from __future__ import annotations

import asyncio

import pytest

from fluxion.gui_agent import agent_loop
from fluxion.gui_agent.action_executor import ExecutionResult
from fluxion.gui_agent.agent_loop import run_gui_task
from fluxion.gui_agent.safety_manager import SafetyManager
from fluxion.gui_agent.screen_capture import Screenshot
from fluxion.gui_agent.vision_engine import ScriptedVisionBackend


class _Executor:
    """Не трогает рабочий стол: действия «исполняются» в памяти."""

    def click_element(self, element_name, shot=None, x=None, y=None, clicks=1):
        return ExecutionResult(True, "uiautomation", f"«{element_name}» нажата")

    def type_text(self, text):
        return ExecutionResult(True, "keyboard", f"введено: {text}")

    def press_key(self, key):
        return ExecutionResult(True, "keyboard", f"нажата: {key}")

    def scroll(self, direction="down", amount=3):
        return ExecutionResult(True, "keyboard", f"прокрутка: {direction}")


def _shot() -> Screenshot:
    return Screenshot(jpeg=b"", data_url="", width=64, height=40,
                      scale=1.0, took_ms=1.0)


@pytest.fixture(autouse=True)
def _no_pause(monkeypatch):
    monkeypatch.setattr(agent_loop, "THINK_PAUSE_S", 0)


def test_planner_event_and_plan_reaches_executor():
    vision = ScriptedVisionBackend(
        [
            {"thought": "открываю", "action": "click", "target_element": "Файл",
             "plan_step": 1},
            {"thought": "готово", "action": "done", "note": "документ создан",
             "plan_step": 2},
        ],
        plan=["Открыть меню «Файл»", "Создать документ"],
    )
    events = []
    result = asyncio.run(run_gui_task(
        "создать документ", vision, SafetyManager(), _Executor(),
        max_steps=5, capture_fn=_shot, on_event=events.append))

    assert result.ok
    assert result.plan == ["Открыть меню «Файл»", "Создать документ"]
    created = [event for event in events if event.kind == "plan_created"]
    assert len(created) == 1
    assert [step["status"] for step in created[0].data["steps"]] == ["pending", "pending"]

    updates = [event for event in events if event.kind == "plan_updated"]
    assert updates
    assert any(event.data["steps"][0]["status"] == "active" for event in updates)
    assert all(step["status"] == "done" for step in updates[-1].data["steps"])
    assert result.answer == "документ создан"


def test_assessor_rejects_premature_done_and_loop_continues():
    vision = ScriptedVisionBackend(
        [
            {"thought": "думаю, что готово", "action": "done", "note": "готово"},
            {"thought": "действительно готово", "action": "done", "note": "поле заполнено"},
        ],
        assessments=[
            {"done": False, "reason": "поле на экране всё ещё пустое",
             "missing": ["текст в поле"]},
            {"done": True, "reason": "текст виден в поле"},
        ],
    )
    events = []
    result = asyncio.run(run_gui_task(
        "заполнить поле", vision, SafetyManager(), _Executor(),
        max_steps=4, capture_fn=_shot, on_event=events.append))

    assert result.ok
    assert result.answer == "поле заполнено"
    rejected = [event for event in events if event.kind == "assessment_rejected"]
    assert len(rejected) == 1
    assert "поле на экране всё ещё пустое" in str(rejected[0])
    assert any(event.kind == "assessment" and event.data["done"] for event in events)


def test_assessor_error_does_not_trap_the_task():
    class BrokenAssessor(ScriptedVisionBackend):
        def assess(self, *args, **kwargs):
            raise RuntimeError("оценщик недоступен")

    events = []
    result = asyncio.run(run_gui_task(
        "просто закончить", BrokenAssessor([
            {"thought": "готово", "action": "done", "note": "сделано"}]),
        SafetyManager(), _Executor(), max_steps=2, capture_fn=_shot,
        on_event=events.append))

    assert result.ok
    assert any(event.kind == "assessment_skipped" for event in events)


def test_planner_error_does_not_block_the_task():
    class BrokenPlanner(ScriptedVisionBackend):
        def plan(self, *args, **kwargs):
            raise RuntimeError("планировщик недоступен")

    events = []
    result = asyncio.run(run_gui_task(
        "просто закончить", BrokenPlanner([
            {"thought": "готово", "action": "done", "note": "сделано"}]),
        SafetyManager(), _Executor(), max_steps=2, capture_fn=_shot,
        on_event=events.append))

    assert result.ok
    assert result.plan == []
    assert not any(event.kind == "plan_created" for event in events)
    assert any("План не составлен" in str(event) for event in events)


def test_loop_guard_stops_third_identical_click():
    click = {"thought": "жму «Файл»", "action": "click", "target_element": "Файл"}
    vision = ScriptedVisionBackend([click, dict(click), dict(click),
                                    {"thought": "готово", "action": "done"}])
    events = []
    result = asyncio.run(run_gui_task(
        "открыть меню", vision, SafetyManager(), _Executor(),
        max_steps=6, capture_fn=_shot, on_event=events.append))

    assert not result.ok
    assert "цикл" in result.answer.lower()
    assert result.steps_used == 2          # третье повторение уже не исполнялось
    detected = [event for event in events if event.kind == "loop_detected"]
    assert len(detected) == 1
    assert detected[0].data["repeats"] == 3


def test_loop_guard_allows_repeated_click_when_screen_changes():
    click = {"thought": "жму «Далее»", "action": "click", "target_element": "Далее"}
    vision = ScriptedVisionBackend([click, dict(click), dict(click),
                                    {"thought": "готово", "action": "done"}])
    calls = {"n": 0}

    def changing_frame():
        calls["n"] += 1
        return Screenshot(jpeg=f"frame-{calls['n']}".encode(), data_url="",
                          width=64, height=40, scale=1.0, took_ms=1.0)

    events = []
    result = asyncio.run(run_gui_task(
        "пройти мастер", vision, SafetyManager(), _Executor(),
        max_steps=6, capture_fn=changing_frame, on_event=events.append))

    assert result.ok
    assert result.steps_used == 3
    assert not any(event.kind == "loop_detected" for event in events)
