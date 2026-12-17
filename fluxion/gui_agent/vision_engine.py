"""Vision-движок: скриншот + задача → структурированное действие (pydantic).

Локальная VLM (Qwen2.5-VL через локальный Ollama), никаких внешних API:
base64-кадр уходит на ``http://localhost:11434`` и обратно приходит JSON
действия. ``ScriptedVisionBackend`` — детерминированная заглушка для тестов
и работы без модели.
"""
from __future__ import annotations

import abc
import json
import re
from typing import Literal

import httpx
from pydantic import BaseModel, Field, ValidationError

#: что вообще умеет агент GUI (проверяется pydantic'ом)
GuiActionName = Literal["click", "type", "scroll", "wait", "done", "fail"]


class GuiAction(BaseModel):
    """Одно действие агента, ответ VLM. Валидация pydantic'ом: кривой JSON
    с лишними полями/неверным типом не доходит до исполнителя."""

    thought: str = Field(description="короткое рассуждение VLM: что видит и почему так")
    action: GuiActionName = Field(description="что сделать")
    target_element: str = Field(default="", description="видимое имя элемента: «Сохранить», поле «Пользователь»")
    text_to_type: str = Field(default="", description="текст для action=type")
    key: str = Field(default="", description='клавиша для done-подтверждения: "enter", "ctrl+s"')
    scroll: Literal["up", "down"] | None = Field(default=None, description="направление прокрутки")
    clicks: int = Field(default=1, ge=1, le=3, description="1 — обычный клик, 2 — двойной")
    x: int | None = Field(default=None, ge=0, description="координата X в пикселях ПРИСЛАННОГО изображения")
    y: int | None = Field(default=None, ge=0, description="координата Y в пикселях ПРИСЛАННОГО изображения")
    note: str = Field(default="", description="что увидел вместо цели, когда цель не найдена")

    @property
    def has_coordinates(self) -> bool:
        """VLM назвал точку клика — fallback pyautogui возможен без uiautomation."""
        return self.x is not None and self.y is not None


SYSTEM_PROMPT = """\
Ты — глаза и руки GUI-агента Fluxion на компьютере пользователя с Windows.
Тебе дают скриншот экрана и задачу. Ответь РОВНО одним JSON-объектом:
{"thought": "что видишь и почему так",
 "action": "click" | "type" | "scroll" | "wait" | "done" | "fail",
 "target_element": "видимое имя кнопки/поля, например «Сохранить»",
 "text_to_type": "текст для action=type",
 "key": "enter | ctrl+s | esc | tab | alt+f4",
 "scroll": "up" | "down",
 "clicks": 1,
 "x": 0, "y": 0,
 "note": "что видишь вместо цели, если цели нет"}
Правила:
- action=click — нажать элемент target_element; если в интерфейсе видны координаты
  цели, укажи x,y в пикселях картинки — это резервный путь клика.
- action=type — ввести text_to_type в сфокусированное поле; перед этим обычно click.
- action=wait — интерфейс занят (прогресс, песочные часы); смысл ждать.
- action=done — задача выполнена, key — финальное подтверждение (например enter), может быть пусто.
- action=fail — задача невыполнима из этого экрана; объясни в thought/note.
- Никогда не выбирай действия с «Удалить», «Форматировать», «Выключить» — это блокируется.
"""


def parse_action(raw: str) -> GuiAction:
    """Достать первый JSON-объект из ответа VLM и провалидировать pydantic'ом.

    Модели любят markdown-заборы и prose вокруг JSON — срезаем. ``ValueError``
    — ответ не распарсился или не подходит под схему: caller просит retry.
    """
    text = raw.strip()
    fence = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
    if fence:
        text = fence.group(1)
    start = text.find("{")
    if start == -1:
        raise ValueError("в ответе VLM нет JSON-объекта")
    decoder = json.JSONDecoder()
    while start != -1:
        try:
            obj, _end = decoder.raw_decode(text[start:])
            break
        except json.JSONDecodeError:
            start = text.find("{", start + 1)
    else:
        raise ValueError("JSON в ответе VLM обрезан")
    if not isinstance(obj, dict):
        raise ValueError("ответ VLM — не JSON-объект")
    try:
        return GuiAction.model_validate(obj)
    except ValidationError as exc:
        raise ValueError(f"действие VLM не прошло схему: {exc.error_count()} ошибок") from exc


class VisionBackend(abc.ABC):
    """Источник решений: скриншот + задача → GuiAction.

    Реализации — локальные; интерфейс один и тот же для Ollama, будущего
    llama.cpp-мультимодала и тестовой заглушки.
    """

    @abc.abstractmethod
    def decide(self, data_url: str, goal: str, history: list[str]) -> GuiAction:
        """Решить следующее действие.

        ``data_url`` — data:URL JPEG-кадра (screen_capture.Screenshot),
        ``history`` — что агент уже сделал (последние шаги первыми).
        Бросает ``VisionError``, когда модель недоступна или трижды вернула
        мусор вместо JSON.
        """


class VisionError(RuntimeError):
    """VLM недоступна или отвечает не JSON: агент сообщит и остановится."""


class OllamaVisionBackend(VisionBackend):
    """Локальный Ollama с vision-моделью (по умолчанию ``qwen2.5-vl:7b``).

    Таймаут щедрый: 7B-модель на CPU думает над скриншотом десятки секунд.
    """

    def __init__(self, model: str = "qwen2.5-vl:7b",
                 base_url: str = "http://localhost:11434",
                 timeout: float = 180.0,
                 retries: int = 2) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.retries = retries

    def decide(self, data_url: str, goal: str, history: list[str]) -> GuiAction:
        content: list[dict] = [{"type": "image_url", "image_url": {"url": data_url}}]
        prompt = goal
        if history:
            recent = "\n".join(f"- {h}" for h in history[:6])
            prompt += f"\n\nУже сделано (свежее сверху):\n{recent}\nДальше — одно следующее действие."
        content.append({"type": "text", "text": prompt})
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": content},
            ],
            "stream": False,
            "options": {"temperature": 0.1},  # детерминированность важнее «творчества»
        }
        last_error: Exception | None = None
        for _attempt in range(self.retries + 1):
            try:
                resp = httpx.post(f"{self.base_url}/api/chat", json=payload, timeout=self.timeout)
                resp.raise_for_status()
                raw = str(resp.json().get("message", {}).get("content", ""))
                return parse_action(raw)
            except (httpx.HTTPError, ValueError, KeyError) as exc:
                last_error = exc
        raise VisionError(f"локальная модель ({self.model}) не ответила действием: {last_error}")


class ScriptedVisionBackend(VisionBackend):
    """Заглушка: отдаёт заранее заданные действия по очереди.

    Для тестов agent_loop и демонстрации UI без запущенной 7B-модели.
    """

    def __init__(self, actions: list[GuiAction | dict]) -> None:
        self._queue: list[GuiAction] = [
            a if isinstance(a, GuiAction) else GuiAction.model_validate(a) for a in actions
        ]

    def decide(self, data_url: str, goal: str, history: list[str]) -> GuiAction:
        if not self._queue:
            raise VisionError("сценарий кончился")
        return self._queue.pop(0)


__all__ = [
    "GuiAction",
    "GuiActionName",
    "OllamaVisionBackend",
    "ScriptedVisionBackend",
    "SYSTEM_PROMPT",
    "VisionBackend",
    "VisionError",
    "parse_action",
]
