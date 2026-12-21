"""План и оценка: JSON от модели разбирается, шаги живут по статусам."""
from __future__ import annotations

import pytest

from fluxion.gui_agent.planning import (
    MAX_PLAN_STEPS,
    Plan,
    parse_assessment,
    parse_plan,
)


def test_parse_plan_from_markdown_json_strips_fence_and_numbering():
    raw = """Вот план:
```json
{"steps": ["1. Открыть Блокнот", "2) Набрать текст", "- Сохранить файл"]}
```"""
    assert parse_plan(raw) == ["Открыть Блокнот", "Набрать текст", "Сохранить файл"]


def test_parse_plan_accepts_plain_list_and_caps_steps():
    raw = "[" + ", ".join(f'"шаг {index}"' for index in range(1, 12)) + "]"
    steps = parse_plan(raw)

    assert len(steps) == MAX_PLAN_STEPS
    assert steps[0] == "шаг 1"


def test_parse_plan_supports_step_objects():
    raw = '{"steps": [{"text": "Открыть окно"}, {"step": "Ввести запрос"}]}'
    assert parse_plan(raw) == ["Открыть окно", "Ввести запрос"]


def test_parse_plan_rejects_single_step_and_garbage():
    with pytest.raises(ValueError):
        parse_plan('{"steps": ["только один"]}')
    with pytest.raises(ValueError):
        parse_plan("никакого JSON")


def test_parse_assessment_reads_done_reason_and_missing():
    verdict = parse_assessment(
        '{"done": "да", "reason": "поле пустое", "missing": ["текст в поле"]}')
    assert verdict.done is True
    assert verdict.reason == "поле пустое"
    assert verdict.missing == ["текст в поле"]


def test_parse_assessment_not_done():
    verdict = parse_assessment('{"done": false, "reason": "диалог не открыт"}')
    assert not verdict.done
    assert verdict.missing == []


def test_parse_assessment_requires_done_field():
    with pytest.raises(ValueError):
        parse_assessment('{"reason": "без вердикта"}')


def test_plan_activates_step_and_marks_previous_done():
    plan = Plan.from_texts("задача", ["открыть", "ввести", "сохранить"])

    assert plan.activate(1)
    assert [step.status for step in plan.steps] == ["active", "pending", "pending"]
    assert plan.activate(2)
    assert [step.status for step in plan.steps] == ["done", "active", "pending"]
    assert not plan.activate(9)  # чужой номер не ломает план

    plan.mark_all_done()
    assert all(step.status == "done" for step in plan.steps)


def test_plan_from_texts_cleans_and_limits():
    plan = Plan.from_texts("", ["  первый  ", "", "второй"])
    assert plan.texts() == ["первый", "второй"]
    assert [step.number for step in plan.steps] == [1, 2]
