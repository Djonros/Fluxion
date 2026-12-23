"""Planner: один следующий шаг, заграунденный по живому UI-дереву."""
from __future__ import annotations

import json
import logging
import re

from .types import ActionType, PlanStep
from .ui_tree import element_lines

logger = logging.getLogger(__name__)

_JSON_RE = re.compile(r"\{.*\}", re.S)

SYSTEM_PROMPT = """Ты — планировщик GUI-агента. За один ответ предлагаешь ОДИН следующий шаг.
ЭЛЕМЕНТЫ АКТИВНОГО ОКНА (выбирай ТОЧНОЕ имя из списка, не выдумывай):
{elements}

ПРАВИЛА:
1. target_element — точная строка Name из списка выше (без префикса типа).
2. Если нужного элемента НЕТ в списке — сначала сделай шаг, который его откроет
   (click по «Файл», press_key Ctrl+S и т.п.). НЕ кликай несуществующее.
3. Не объединяй несколько действий в одно имя.
4. Ответ — строго JSON:
{{"action_type": "click_element|type_text|press_key|scroll|wait|run_shell|done|ask_user",
  "target_element": str|null, "text_to_type": str|null, "key_to_press": str|null,
  "shell_command": str|null, "wait_seconds": float|null,
  "scroll_direction": "up"|"down"|null, "thought": str}}

РЕЦЕПТЫ:
- Сохранить как X: press_key Ctrl+S → type_text X в поле «Имя файла:» → click «Сохранить».
- Открыть приложение: run_shell "start notepad" (надеежнее кликов по ярлыкам).
- Печать в поле: сначала click по полю, затем type_text.
"""


class Planner:
    """complete(system, user, image_b64|None) -> str — ваш VLM/LLM-бэкенд."""

    def __init__(self, complete):
        self._complete = complete

    def propose(self, goal: str, elements: list, history: list[str],
                screenshot_b64: str | None = None) -> PlanStep:
        lines = element_lines(elements)
        system = SYSTEM_PROMPT.format(
            elements="\n".join(lines) if lines else "(дерево пусто — опирайся на скриншот)"
        )
        parts = [f"ЦЕЛЬ: {goal}"]
        if history:
            parts.append("ИСТОРИЯ ШАГОВ:\n" + "\n".join(history[-6:]))
        parts.append("Сделай ОДИН следующий шаг.")
        raw = self._complete(system, "\n\n".join(parts), screenshot_b64)
        return self._parse(raw)

    @staticmethod
    def _parse(raw: str) -> PlanStep:
        m = _JSON_RE.search(raw or "")
        try:
            data = json.loads(m.group(0)) if m else {}
        except json.JSONDecodeError:
            data = {}
        try:
            action_type = ActionType(str(data.get("action_type", "ask_user")).strip().lower())
        except ValueError:
            action_type = ActionType.ASK_USER
        return PlanStep(
            step_number=0,
            action_type=action_type,
            target_element=data.get("target_element"),
            text_to_type=data.get("text_to_type"),
            key_to_press=data.get("key_to_press"),
            shell_command=data.get("shell_command"),
            wait_seconds=data.get("wait_seconds"),
            scroll_direction=data.get("scroll_direction"),
            thought=str(data.get("thought", "")),
        )