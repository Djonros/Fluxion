"""Ollama-бэкенд: planner и assessor реально шлют свои промпты и разбирают JSON."""
from __future__ import annotations

import pytest

from fluxion.gui_agent.planning import SYSTEM_ASSESSOR, SYSTEM_PLANNER
from fluxion.gui_agent.vision_engine import OllamaVisionBackend, VisionError


class _Response:
    def __init__(self, content: str):
        self.content = content

    def raise_for_status(self) -> None:
        return None

    def json(self) -> dict:
        return {"message": {"content": self.content}}


def _patch_post(monkeypatch, content: str):
    from fluxion.gui_agent import vision_engine

    seen = {}

    def fake_post(url, json, timeout):
        seen["url"] = url
        seen["payload"] = json
        seen["timeout"] = timeout
        return _Response(content)

    monkeypatch.setattr(vision_engine.httpx, "post", fake_post)
    return seen


def test_plan_uses_planner_prompt_and_parses_steps(monkeypatch):
    seen = _patch_post(monkeypatch, '{"steps": ["Открыть окно", "Ввести текст"]}')
    backend = OllamaVisionBackend(model="qwen2.5vl:7b",
                                  base_url="http://localhost:11434", retries=0)

    steps = backend.plan("data:image/jpeg;base64,xxx", "сделать заметку")

    assert steps == ["Открыть окно", "Ввести текст"]
    assert seen["url"] == "http://localhost:11434/api/chat"
    assert seen["payload"]["messages"][0]["content"] == SYSTEM_PLANNER
    assert seen["payload"]["options"]["temperature"] == 0.1


def test_assess_uses_assessor_prompt_with_goal_plan_and_history(monkeypatch):
    seen = _patch_post(monkeypatch, '{"done": true, "reason": "текст виден"}')
    backend = OllamaVisionBackend(retries=0)

    verdict = backend.assess("data:image/jpeg;base64,xxx", "набрать текст",
                             ["Открыть Блокнот", "Набрать текст"],
                             ["Клик по «Блокнот»"])

    assert verdict.done and verdict.reason == "текст виден"
    system = seen["payload"]["messages"][0]["content"]
    assert system == SYSTEM_ASSESSOR
    prompt = seen["payload"]["messages"][1]["content"][1]["text"]
    assert "набрать текст" in prompt
    assert "Открыть Блокнот" in prompt
    assert "Клик по «Блокнот»" in prompt


def test_decide_receives_plan_in_prompt(monkeypatch):
    seen = _patch_post(monkeypatch, '{"thought": "жму", "action": "click", '
                                    '"target_element": "Файл", "plan_step": 1}')
    backend = OllamaVisionBackend(retries=0)

    action = backend.decide("data:image/jpeg;base64,xxx", "открыть меню",
                            [], ["Открыть меню «Файл»", "Выбрать пункт"])

    assert action.action == "click" and action.plan_step == 1
    prompt = seen["payload"]["messages"][1]["content"][1]["text"]
    assert "Открыть меню «Файл»" in prompt
    assert "plan_step" in prompt


def test_plan_is_optional_but_assessor_is_strict(monkeypatch):
    _patch_post(monkeypatch, "это не JSON")
    backend = OllamaVisionBackend(retries=0)

    assert backend.plan("data:image/jpeg;base64,xxx", "цель") == []
    with pytest.raises(VisionError):
        backend.assess("data:image/jpeg;base64,xxx", "цель", None, [])


def test_backend_default_model_matches_the_ollama_library_tag():
    assert OllamaVisionBackend().model == "qwen2.5vl:7b"
