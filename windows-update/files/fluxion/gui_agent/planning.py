"""План и оценка результата GUI-агента (роли planner/assessor из NOCA).

Планировщик по первому кадру и задаче предлагает 3–7 проверяемых шагов.
Исполнитель получает план в промпте и указывает ``plan_step`` у действия.
Оценщик перед финальным «готово» смотрит на экран и решает, достигнут ли
результат; без его подтверждения задача не считается выполненной.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Literal

MAX_PLAN_STEPS = 7
MAX_PLAN_TEXT = 300

SYSTEM_PLANNER = """\
Ты — планировщик GUI-агента Fluxion на компьютере пользователя с Windows.
Тебе дают скриншот и задачу. Составь короткий план из 3–7 шагов, которые
можно проверить по экрану. Один шаг — законченное действие или небольшой
результат («открыть Блокнот», «ввести текст», «сохранить файл»).
Не выполняй действия, только планируй. Не выдумывай элементы, которых нет
на экране. Ответь РОВНО одним JSON-объектом:
{"steps": ["первый шаг", "второй шаг", "..."]}
"""

SYSTEM_ASSESSOR = """\
Ты — оценщик результата GUI-агента Fluxion. Тебе дают задачу, план,
выполненные действия и скриншот. Проверь, что на экране действительно виден
требуемый результат. Не верь описанию действий на слово: смотри на экран.
Если чего-то не хватает, перечисли это. Ответь РОВНО одним JSON-объектом:
{"done": true | false, "reason": "что видно и почему", "missing": ["чего не хватает"]}
"""


@dataclass
class PlanStep:
    """Один шаг плана и его состояние для окна агента."""

    number: int
    text: str
    status: Literal["pending", "active", "done", "failed"] = "pending"


@dataclass
class Plan:
    """План задачи: шаги в порядке выполнения."""

    goal: str
    steps: list[PlanStep] = field(default_factory=list)

    @classmethod
    def from_texts(cls, goal: str, texts: list[str]) -> "Plan":
        cleaned = [str(text).strip() for text in (texts or [])
                   if str(text).strip()][:MAX_PLAN_STEPS]
        return cls(goal=goal, steps=[
            PlanStep(number=index, text=text)
            for index, text in enumerate(cleaned, start=1)
        ])

    def texts(self) -> list[str]:
        return [step.text for step in self.steps]

    def payload(self) -> list[dict]:
        """Шаги для события UI: номер, текст, состояние."""
        return [{"number": step.number, "text": step.text, "status": step.status}
                for step in self.steps]

    def activate(self, number: int) -> bool:
        """Отметить шаг текущим; предыдущие активные считаются завершёнными."""
        if not 1 <= int(number or 0) <= len(self.steps):
            return False
        changed = False
        for step in self.steps:
            if step.number < number and step.status in ("pending", "active"):
                step.status = "done"
                changed = True
        target = self.steps[number - 1]
        if target.status == "pending":
            target.status = "active"
            changed = True
        return changed

    def mark_all_done(self) -> None:
        for step in self.steps:
            if step.status != "failed":
                step.status = "done"


@dataclass
class Assessment:
    """Вердикт оценщика: результат подтверждён или чего-то не хватает."""

    done: bool
    reason: str = ""
    missing: list[str] = field(default_factory=list)


@dataclass
class ActionLoopGuard:
    """Дешёвый детектор циклов: три одинаковых click/type подряд — стоп.

    Оценщик проверяет финальный экран, а этот страж ловит исполнителя,
    который застрял на одном элементе. Прокрутка, клавиши и ожидание
    сюда не входят: они часто повторяются законно.
    """

    max_repeats: int = 3
    _recent: list[str] = field(default_factory=list)

    def observe(self, action, frame: str = "") -> bool:
        """Запомнить действие; True — оно повторяется на том же кадре.

        ``frame`` — отпечаток скриншота: если экран меняется, одинаковые
        клики могут быть законным проходом по мастеру, и цикла нет.
        """
        name = str(getattr(action, "action", "") or "")
        if name not in ("click", "type"):
            self._recent.clear()
            return False
        signature = "|".join(str(getattr(action, field, "") or "") for field in (
            "action", "target_element", "text_to_type", "x", "y", "clicks"))
        signature += f"|{frame}"
        self._recent.append(signature)
        if len(self._recent) > self.max_repeats:
            self._recent.pop(0)
        return len(self._recent) >= self.max_repeats and len(set(self._recent)) == 1


def _extract_json(raw: str):
    """Достать первый JSON-объект/массив из ответа модели (markdown-заборы тоже)."""
    text = (raw or "").strip()
    fence = re.search(r"```(?:json)?\s*(.*?)\s*```", text, re.DOTALL)
    if fence:
        text = fence.group(1).strip()
    candidates = [index for index in (text.find("{"), text.find("[")) if index != -1]
    if not candidates:
        raise ValueError("в ответе модели нет JSON")
    start = min(candidates)
    decoder = json.JSONDecoder()
    while start != -1:
        try:
            obj, _end = decoder.raw_decode(text[start:])
            return obj
        except json.JSONDecodeError:
            start = min((index for index in (text.find("{", start + 1),
                                             text.find("[", start + 1)) if index != -1),
                        default=-1)
    raise ValueError("JSON в ответе модели обрезан")


def parse_plan(raw: str) -> list[str]:
    """Разобрать план; ValueError — ответ не план (caller решает, повторять ли)."""
    obj = _extract_json(raw)
    if isinstance(obj, dict):
        steps = obj.get("steps")
    else:
        steps = obj
    if not isinstance(steps, list):
        raise ValueError("в ответе нет списка steps")
    result: list[str] = []
    for item in steps:
        if isinstance(item, dict):
            item = item.get("text") or item.get("step") or item.get("title") or ""
        text = str(item or "").strip().lstrip("-•· ").strip()
        text = re.sub(r"^(?:шаг\s*)?\d+[.)]\s*", "", text, flags=re.IGNORECASE).strip()
        if not text:
            continue
        result.append(text[:MAX_PLAN_TEXT])
        if len(result) >= MAX_PLAN_STEPS:
            break
    if len(result) < 2:
        raise ValueError("план короче двух шагов")
    return result


def parse_assessment(raw: str) -> Assessment:
    """Разобрать вердикт оценщика; ValueError — ответ не по схеме."""
    obj = _extract_json(raw)
    if not isinstance(obj, dict):
        raise ValueError("вердикт оценщика — не JSON-объект")
    done = obj.get("done")
    if isinstance(done, str):
        done = done.strip().lower() in ("true", "1", "yes", "да", "готово")
    if not isinstance(done, bool):
        raise ValueError("в вердикте нет done: true/false")
    reason = str(obj.get("reason") or obj.get("note") or "").strip()[:600]
    missing_raw = obj.get("missing") or []
    if isinstance(missing_raw, str):
        missing_raw = [missing_raw]
    missing = [str(item).strip()[:200] for item in missing_raw
               if isinstance(item, (str, int, float)) and str(item).strip()]
    return Assessment(done=done, reason=reason, missing=missing)


__all__ = [
    "ActionLoopGuard",
    "Assessment",
    "MAX_PLAN_STEPS",
    "Plan",
    "PlanStep",
    "SYSTEM_ASSESSOR",
    "SYSTEM_PLANNER",
    "parse_assessment",
    "parse_plan",
]
