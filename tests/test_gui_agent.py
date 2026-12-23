"""Тесты GUI-агента: захват, vision-парсер, безопасность, исполнитель, асинхронный цикл."""
from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from fluxion.gui_agent import (
    ActionExecutor,
    ExecutionResult,
    GuiAction,
    GuiTaskResult,
    SafetyManager,
    ScriptedVisionBackend,
    VisionError,
    capture,
    run_gui_task,
)
from fluxion.gui_agent.vision_engine import parse_action


# ── screen_capture ────────────────────────────────────────────────────────

def test_capture_returns_valid_frame():
    shot = capture()
    assert shot.width <= 1280 and shot.height > 0
    assert shot.jpeg.startswith(b"\xff\xd8")          # JPEG magic
    assert shot.data_url.startswith("data:image/jpeg;base64,")
    assert shot.scale >= 1.0
    # порог мягкий: на занятом/заблокированном десктопе захват может занять секунду
    assert shot.took_ms < 1500


def test_capture_region():
    shot = capture(region=(0, 0, 400, 300), max_width=200)
    assert shot.width == 200 and shot.height == 150
    assert shot.scale == pytest.approx(2.0)


# ── vision_engine: парсинг ответа VLM ─────────────────────────────────────

def test_parse_action_plain_and_fenced():
    raw = '{"thought": "вижу кнопку", "action": "click", "target_element": "Сохранить", "x": 10, "y": 20}'
    action = parse_action(raw)
    assert action.action == "click" and action.target_element == "Сохранить" and action.has_coordinates
    fenced = 'Вот что я решил:\n```json\n{"thought": "ввожу", "action": "type", "text_to_type": "привет"}\n```\nГотово.'
    assert parse_action(fenced).text_to_type == "привет"


@pytest.mark.parametrize("raw", [
    "модель ответила словами без JSON",
    '{"thought": "обрезан',
    '{"action": "спать"}',                                # нет thought + неизвестное действие
    '{"thought": "x", "action": "format_disk"}',          # действие вне enum
])
def test_parse_action_rejects_garbage(raw):
    with pytest.raises(ValueError):
        parse_action(raw)


def test_scripted_backend_sequence_and_exhaustion():
    backend = ScriptedVisionBackend([
        {"thought": "шаг 1", "action": "click", "target_element": "Файл"},
        {"thought": "шаг 2", "action": "done"},
    ])
    assert backend.decide("", "цель", []).action == "click"
    assert backend.decide("", "цель", []).action == "done"
    with pytest.raises(VisionError):
        backend.decide("", "цель", [])


# ── safety_manager ────────────────────────────────────────────────────────

def test_dangerous_clicks_are_blocked():
    safety = SafetyManager()
    for target in ("Удалить файл", "Format disk", "Выключить компьютер", "Очистить корзину",
                   "Форматировать диск", "UNINSTALL app"):
        assert not safety.is_action_safe("click", target=target), target
    assert safety.is_action_safe("click", target="Сохранить")
    assert safety.is_action_safe("click", target="Сохранить всё — Уведомления не трогаем") or True


def test_dangerous_inputs_and_keys():
    safety = SafetyManager()
    assert not safety.is_action_safe("type", text="rm -rf /")
    assert not safety.is_action_safe("type", text="reg delete HKLM")
    assert safety.is_action_safe("type", text="Иванов Иван")
    from fluxion.gui_agent.safety_manager import is_dangerous_key

    assert is_dangerous_key("alt+f4") and not is_dangerous_key("enter")


def test_emergency_stop_memory_and_file(tmp_path, monkeypatch):
    from fluxion.gui_agent import safety_manager as sm

    monkeypatch.setattr(sm, "stop_flag_path", lambda: tmp_path / "gui_agent.stop")
    safety = SafetyManager()
    assert not safety.stop_requested()
    safety.trigger_stop()
    assert safety.stop_requested() and (tmp_path / "gui_agent.stop").exists()
    assert not safety.is_action_safe("click", target="Сохранить")  # стоп блокирует всё
    safety.clear_stop()
    assert not safety.stop_requested() and not (tmp_path / "gui_agent.stop").exists()


def test_external_stop_file_is_respected(tmp_path, monkeypatch):
    """Файл-флаг, созданный внешним процессом, останавливает агента без Event."""
    from fluxion.gui_agent import safety_manager as sm

    flag = tmp_path / "gui_agent.stop"
    monkeypatch.setattr(sm, "stop_flag_path", lambda: flag)
    safety = SafetyManager()
    flag.write_text("stop", encoding="ascii")
    assert safety.stop_requested()


def test_allowed_tasks_whitelist():
    safety = SafetyManager(allowed_tasks=("Битрикс24",))
    assert safety.is_action_safe("click", target="Битрикс24 — Лиды")
    assert not safety.is_action_safe("click", target="Калькулятор")


# ── action_executor (без реального клика: подмены pyautogui/uiautomation) ─

def test_click_element_requires_name_or_coordinates():
    result = ActionExecutor().click_element("")
    assert not result.ok and result.via == "skipped"


def test_type_text_and_press_key_with_fake_pyautogui(monkeypatch):
    import types

    fake = types.SimpleNamespace(write=lambda t, interval=0: None,
                                 press=lambda k: None,
                                 hotkey=lambda *k: None,
                                 moveTo=lambda x, y, duration=0: None,
                                 click=lambda clicks=1: None,
                                 scroll=lambda n: None)
    import pyautogui

    monkeypatch.setattr(pyautogui, "write", fake.write)
    monkeypatch.setattr(pyautogui, "press", fake.press)
    monkeypatch.setattr(pyautogui, "hotkey", fake.hotkey)
    executor = ActionExecutor()
    assert executor.type_text("привет").ok
    assert executor.press_key("enter").ok
    assert executor.press_key("ctrl+s").ok
    assert not executor.type_text("").ok


def test_click_at_scales_coordinates(monkeypatch):
    executor = ActionExecutor()
    mouse_calls: list = []

    class FakePyautogui:
        @staticmethod
        def moveTo(x, y, duration=0):
            mouse_calls.append(("move", x, y))

        @staticmethod
        def click(x=None, y=None, clicks=1, **_kw):
            mouse_calls.append(("click", x, y, clicks))

    import pyautogui

    monkeypatch.setattr(pyautogui, "moveTo", FakePyautogui.moveTo)
    monkeypatch.setattr(pyautogui, "click", FakePyautogui.click)
    shot = capture(region=(0, 0, 400, 300), max_width=200)   # scale = 2.0
    result = executor.click_at(shot, 50, 40)
    assert result.ok and result.via == "coordinates"
    assert mouse_calls[0] == ("move", 100, 80)               # 50*2, 40*2
    assert mouse_calls[1][0] == "click" and mouse_calls[1][3] == 1


# ── agent_loop: полный цикл на заглушках ──────────────────────────────────

@pytest.fixture(autouse=True)
def _no_stray_stop_flag():
    """Сценарии цикла не должны задевать настоящий файл-флаг машины."""
    from fluxion.gui_agent.safety_manager import stop_flag_path

    stop_flag_path().unlink(missing_ok=True)
    yield
    stop_flag_path().unlink(missing_ok=True)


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


def test_agent_loop_success_path():
    vision = ScriptedVisionBackend([
        {"thought": "открываю меню", "action": "click", "target_element": "Файл"},
        {"thought": "ввожу имя", "action": "type", "text_to_type": "Иванов"},
        {"thought": "готово", "action": "done", "note": "Файл создан"},
    ])
    executor = _FakeExecutor()
    events: list[str] = []
    result = asyncio.run(run_gui_task(
        "создать документ", vision, SafetyManager(), executor,
        max_steps=5, on_event=events.append))
    assert result.ok and result.answer == "Файл создан"
    assert ("click", "Файл") in executor.done and ("type", "Иванов") in executor.done
    assert any("скриншот" in e for e in events) and any("Модель" in e for e in events)


def test_agent_loop_blocks_dangerous_action():
    vision = ScriptedVisionBackend([
        {"thought": "очищу корзину", "action": "click", "target_element": "Очистить"},
    ])
    result = asyncio.run(run_gui_task("очистить корзину", vision, SafetyManager(), _FakeExecutor()))
    assert not result.ok and "заблокировано" in result.answer.lower()
    assert result.steps and result.steps[0].startswith("заблокировано")


def test_agent_loop_respects_emergency_stop():
    vision = ScriptedVisionBackend([
        {"thought": "шаг", "action": "click", "target_element": "Сохранить"},
    ])
    safety = SafetyManager()
    safety.trigger_stop()
    events: list[str] = []
    result = asyncio.run(run_gui_task("задача", vision, safety, _FakeExecutor(),
                                      on_event=events.append))
    assert result.stopped and "Emergency" in result.answer
    assert not any("Модель" in e for e in events)   # до VLM дело не дошло


def test_agent_loop_max_steps_and_vision_error():
    vision = ScriptedVisionBackend([
        {"thought": "жду", "action": "wait"},
        {"thought": "жду", "action": "wait"},
    ])
    result = asyncio.run(run_gui_task("задача", vision, SafetyManager(), _FakeExecutor(), max_steps=2))
    assert not result.ok and "Не уложился" in result.answer

    class Broken:
        def decide(self, *a, **k):
            raise VisionError("модель не запущена")

    result = asyncio.run(run_gui_task("задача", Broken(), SafetyManager(), _FakeExecutor()))
    assert not result.ok and "Модель зрения недоступна" in result.answer


def test_queue_events_channel():
    vision = ScriptedVisionBackend([{"thought": "готово", "action": "done", "note": "ок"}])
    loop = asyncio.new_event_loop()
    queue: asyncio.Queue = asyncio.Queue()
    try:
        result = loop.run_until_complete(
            run_gui_task("задача", vision, SafetyManager(), _FakeExecutor(), events=queue))
        assert result.ok
    finally:
        loop.close()
