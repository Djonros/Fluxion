"""Vision-движок: скриншот + задача → действие, план и оценка результата.

Локальная VLM (Qwen2.5-VL через локальный Ollama), никаких внешних API:
base64-кадр уходит на ``http://localhost:11434`` и обратно приходит JSON.
``ScriptedVisionBackend`` — детерминированная заглушка для тестов.

Роли из NOCA: planner строит план по первому кадру, executor выбирает одно
действие (с номером шага плана), assessor проверяет «готово» по экрану.
"""
from __future__ import annotations

import abc
import json
import re
from pathlib import Path
from typing import Literal

import httpx
from pydantic import BaseModel, Field, ValidationError

from fluxion.gui_agent.planning import (
    Assessment,
    SYSTEM_ASSESSOR,
    SYSTEM_PLANNER,
    parse_assessment,
    parse_plan,
)
from fluxion.gui_agent.preflight import ModelStatus, check_vision_model

#: что вообще умеет агент GUI (проверяется pydantic'ом)
GuiActionName = Literal["click", "type", "key", "scroll", "wait", "done", "fail"]


class GuiAction(BaseModel):
    """Одно действие агента, ответ VLM. Валидация pydantic'ом: кривой JSON
    с лишними полями/неверным типом не доходит до исполнителя."""

    thought: str = Field(description="короткое рассуждение VLM: что видит и почему так")
    action: GuiActionName = Field(description="что сделать")
    target_element: str = Field(default="", description="видимое имя элемента: «Сохранить», поле «Пользователь»")
    text_to_type: str = Field(default="", description="текст для action=type")
    key: str = Field(default="", description='клавиша для action=key или done: "enter", "ctrl+s"')
    scroll: Literal["up", "down"] | None = Field(default=None, description="направление прокрутки")
    clicks: int = Field(default=1, ge=1, le=3, description="1 — обычный клик, 2 — двойной")
    x: int | None = Field(default=None, ge=0, description="координата X в пикселях ПРИСЛАННОГО изображения")
    y: int | None = Field(default=None, ge=0, description="координата Y в пикселях ПРИСЛАННОГО изображения")
    plan_step: int = Field(default=0, ge=0, le=50,
                           description="номер шага плана, к которому относится действие; 0 — вне плана")
    note: str = Field(default="", description="что увидел вместо цели, когда цель не найдена")

    @property
    def has_coordinates(self) -> bool:
        """VLM назвал точку клика — fallback pyautogui возможен без uiautomation."""
        return self.x is not None and self.y is not None


SYSTEM_PROMPT = """\
Ты — глаза и руки GUI-агента Fluxion на компьютере пользователя с Windows.
Тебе дают скриншот экрана, задачу и, если он есть, план. Ответь РОВНО одним JSON-объектом:
{"thought": "что видишь и почему так",
 "action": "click" | "type" | "key" | "scroll" | "wait" | "done" | "fail",
 "target_element": "видимое имя кнопки/поля, например «Сохранить»",
 "text_to_type": "текст для action=type",
 "key": "enter | ctrl+s | esc | tab",
 "scroll": "up" | "down",
 "clicks": 1,
 "x": 0, "y": 0,
 "plan_step": 1,
 "note": "что видишь вместо цели, если цели нет"}
Правила:
- action=click — нажать элемент target_element; если в интерфейсе видны координаты
  цели, укажи x,y в пикселях картинки — это резервный путь клика.
- action=type — ввести text_to_type в сфокусированное поле; перед этим обычно click.
- action=key — нажать клавишу или сочетание из key (enter, tab, esc, ctrl+s), когда клик не нужен.
- action=wait — интерфейс занят (прогресс, песочные часы); смысл ждать.
- action=done — задача выполнена, key — финальное подтверждение (например enter), может быть пусто.
- action=fail — задача невыполнима из этого экрана; объясни в thought/note.
- plan_step — номер шага плана, к которому относится действие; 0 — вне плана.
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
    """Источник решений: скриншот + задача → действие, план и оценка.

    Реализации — локальные; интерфейс один и тот же для Ollama, будущего
    llama.cpp-мультимодала и тестовой заглушки. ``plan``/``assess``/``check``
    необязательны: заглушка без них работает как раньше.
    """

    @abc.abstractmethod
    def decide(self, data_url: str, goal: str, history: list[str],
               plan: list[str] | None = None,
               elements: list[str] | None = None) -> GuiAction:
        """Решить следующее действие.

        ``data_url`` — data:URL JPEG-кадра (screen_capture.Screenshot),
        ``history`` — что агент уже сделал (последние шаги первыми),
        ``plan`` — шаги плана, если планировщик их предложил.
        Бросает ``VisionError``, когда модель недоступна или вернула мусор.
        """

    def plan(self, data_url: str, goal: str, elements: list[str] | None = None) -> list[str]:
        """Предложить 3–7 шагов плана; [] — планировщик недоступен."""
        return []

    def assess(self, data_url: str, goal: str, plan: list[str] | None,
               history: list[str]) -> Assessment:
        """Проверить результат по экрану; по умолчанию доверяем модели."""
        return Assessment(done=True, reason="Оценщик недоступен — результат принят.")

    def check(self) -> ModelStatus:
        """Preflight модели; по умолчанию проверка не требуется."""
        return ModelStatus(ok=True, host="", model="", detail="Проверка не требуется")


def _planner_text(goal: str, elements: list[str] | None) -> str:
    """Задача + элементы активного окна (граундинг): модель выбирает точные имена."""
    text = f"Задача: {goal}\n\nСоставь план по этому экрану."
    if elements:
        listed = "\n".join(f"- {e}" for e in elements[:80])
        text += (f"\n\nЭЛЕМЕНТЫ АКТИВНОГО ОКНА (используй точные имена из списка, "
                 f"не выдумывай):\n{listed}")
    return text


class VisionError(RuntimeError):
    """VLM недоступна или отвечает не JSON: агент сообщит и остановится."""


class OllamaVisionBackend(VisionBackend):
    """Локальный Ollama с vision-моделью (по умолчанию ``qwen2.5vl:7b``).

    Таймаут щедрый: 7B-модель на CPU думает над скриншотом десятки секунд.
    """

    def __init__(self, model: str = "qwen2.5vl:7b",
                 base_url: str = "http://localhost:11434",
                 timeout: float = 180.0,
                 retries: int = 2) -> None:
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.retries = retries

    # ── транспорт ─────────────────────────────────────────────────────
    def _chat_once(self, system: str, content: list[dict]) -> str:
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": content},
            ],
            "stream": False,
            "options": {"temperature": 0.1},  # детерминированность важнее «творчества»
        }
        resp = httpx.post(f"{self.base_url}/api/chat", json=payload, timeout=self.timeout)
        resp.raise_for_status()
        return str(resp.json().get("message", {}).get("content", ""))

    def _ask(self, system: str, content: list[dict], parser,
             error: str):
        """Повторить запрос, пока модель не вернёт валидный JSON."""
        last_error: Exception | None = None
        for _attempt in range(self.retries + 1):
            try:
                return parser(self._chat_once(system, content))
            except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
                last_error = exc
        raise VisionError(f"{error}: {last_error}")

    # ── роли ──────────────────────────────────────────────────────────
    def decide(self, data_url: str, goal: str, history: list[str],
               plan: list[str] | None = None,
               elements: list[str] | None = None) -> GuiAction:
        content: list[dict] = [{"type": "image_url", "image_url": {"url": data_url}}]
        prompt = goal
        if elements:
            listed = "\n".join(f"- {e}" for e in elements[:80])
            prompt += (f"\n\nЭЛЕМЕНТЫ АКТИВНОГО ОКНА (target_element — точное имя "
                       f"из списка; если нужного нет — сначала открой его шагом):\n{listed}")
        if plan:
            steps = "\n".join(f"{index}. {step}" for index, step in enumerate(plan, start=1))
            prompt += (f"\n\nПлан (укажи plan_step — номер шага, к которому относится "
                       f"действие; 0 — вне плана):\n{steps}")
        if history:
            recent = "\n".join(f"- {item}" for item in history[:6])
            prompt += f"\n\nУже сделано (свежее сверху):\n{recent}\nДальше — одно следующее действие."
        content.append({"type": "text", "text": prompt})
        return self._ask(SYSTEM_PROMPT, content, parse_action,
                         f"локальная модель ({self.model}) не ответила действием")

    def plan(self, data_url: str, goal: str, elements: list[str] | None = None) -> list[str]:
        content = [
            {"type": "image_url", "image_url": {"url": data_url}},
            {"type": "text", "text": _planner_text(goal, elements)},
        ]
        try:
            return self._ask(SYSTEM_PLANNER, content, parse_plan,
                             f"планировщик ({self.model}) не ответил планом")
        except VisionError:
            return []  # план не обязателен: задача продолжится по шагам

    def assess(self, data_url: str, goal: str, plan: list[str] | None,
               history: list[str]) -> Assessment:
        plan_text = "\n".join(f"{index}. {step}" for index, step in enumerate(plan or [], start=1))
        done_text = "\n".join(f"- {item}" for item in history[:8]) or "- (действий не было)"
        content = [
            {"type": "image_url", "image_url": {"url": data_url}},
            {"type": "text", "text": (
                f"Задача: {goal}\n\nПлан:\n{plan_text or '(плана нет)'}\n\n"
                f"Что сделал агент:\n{done_text}\n\n"
                "Проверь результат по скриншоту и ответь JSON."
            )},
        ]
        return self._ask(SYSTEM_ASSESSOR, content, parse_assessment,
                         f"оценщик ({self.model}) не ответил вердиктом")

    def check(self, timeout: float = 2.5) -> ModelStatus:
        return check_vision_model(self.base_url, self.model, timeout=timeout)


class ScriptedVisionBackend(VisionBackend):
    """Заглушка: отдаёт заранее заданные действия, план и оценки по очереди.

    Для тестов agent_loop и демонстрации UI без запущенной 7B-модели.
    """

    def __init__(self, actions: list[GuiAction | dict],
                 plan: list[str] | None = None,
                 assessments: list[Assessment | dict] | None = None) -> None:
        self._queue: list[GuiAction] = [
            action if isinstance(action, GuiAction) else GuiAction.model_validate(action)
            for action in actions
        ]
        self._plan = list(plan or [])
        self._assessments: list[Assessment] = [
            item if isinstance(item, Assessment) else Assessment(**item)
            for item in (assessments or [])
        ]

    def decide(self, data_url: str, goal: str, history: list[str],
               plan: list[str] | None = None,
               elements: list[str] | None = None) -> GuiAction:
        if not self._queue:
            raise VisionError("сценарий кончился")
        return self._queue.pop(0)

    def plan(self, data_url: str, goal: str, elements: list[str] | None = None) -> list[str]:
        return list(self._plan)

    def assess(self, data_url: str, goal: str, plan: list[str] | None,
               history: list[str]) -> Assessment:
        if self._assessments:
            return self._assessments.pop(0)
        return Assessment(done=True, reason="Сценарий: результат принят.")

    def check(self) -> ModelStatus:
        return ModelStatus(ok=True, host="scripted", model="scripted",
                           detail="Тестовая модель")


class EmbeddedVisionBackend(VisionBackend):
    """Vision-модель в процессе Fluxion — без Ollama.

    Использует встроенный llama.cpp (llama.dll из комплекта) с
    ``Qwen25VLChatHandler``: те же файлы модели и mmproj, что качает
    «Связь с телефоном» (phone/vision.py). Движок грузится при первом
    запросе и выгружается после простоя — память не занята всегда.
    """

    def __init__(self, model: Path | None = None, mmproj: Path | None = None,
                 timeout: float = 180.0, retries: int = 1) -> None:
        from phone.vision import files as vision_files

        self._vision_files = vision_files
        if model is not None and mmproj is not None:
            self._model, self._mmproj = Path(model), Path(mmproj)
        else:
            self._model, self._mmproj = vision_files({})
        self.timeout = timeout
        self.retries = retries
        self._engine = None  # phone.vision.EmbeddedVision, лениво

    def _get_engine(self):
        if self._engine is None:
            from phone.vision import EmbeddedVision, gpu_layers

            self._engine = EmbeddedVision(self._model, self._mmproj, gpu_layers())
        return self._engine

    # ── транспорт:complete через phone.vision.EmbeddedVision ─────────
    def _chat_once(self, system: str, content: list[dict]) -> str:
        messages = [{"role": "system", "content": system},
                    {"role": "user", "content": content}]
        # temperature/max_tokens роли не играют: обработчик Qwen25VL требует этот формат
        return self._get_engine().complete(messages, temperature=0.1, max_tokens=1024)

    def _ask(self, system: str, content: list[dict], parser, error: str):
        """Повторить запрос, пока модель не вернёт валидный JSON."""
        last_error: Exception | None = None
        for _attempt in range(self.retries + 1):
            try:
                return parser(self._chat_once(system, content))
            except (ValueError, KeyError, TypeError, RuntimeError) as exc:
                last_error = exc
        raise VisionError(f"{error}: {last_error}")

    # ── роли ──────────────────────────────────────────────────────────
    def decide(self, data_url: str, goal: str, history: list[str],
               plan: list[str] | None = None,
               elements: list[str] | None = None) -> GuiAction:
        content: list[dict] = [{"type": "image_url", "image_url": {"url": data_url}}]
        prompt = goal
        if elements:
            listed = "\n".join(f"- {e}" for e in elements[:80])
            prompt += (f"\n\nЭЛЕМЕНТЫ АКТИВНОГО ОКНА (target_element — точное имя "
                       f"из списка; если нужного нет — сначала открой его шагом):\n{listed}")
        if plan:
            steps = "\n".join(f"{index}. {step}" for index, step in enumerate(plan, start=1))
            prompt += (f"\n\nПлан (укажи plan_step — номер шага, к которому относится "
                       f"действие; 0 — вне плана):\n{steps}")
        if history:
            recent = "\n".join(f"- {item}" for item in history[:6])
            prompt += f"\n\nУже сделано (свежее сверху):\n{recent}\nДальше — одно следующее действие."
        content.append({"type": "text", "text": prompt})
        return self._ask(SYSTEM_PROMPT, content, parse_action,
                         "встроенная модель зрения не ответила действием")

    def plan(self, data_url: str, goal: str, elements: list[str] | None = None) -> list[str]:
        content = [
            {"type": "image_url", "image_url": {"url": data_url}},
            {"type": "text", "text": _planner_text(goal, elements)},
        ]
        try:
            return self._ask(SYSTEM_PLANNER, content, parse_plan,
                             "встроенный планировщик не ответил планом")
        except VisionError:
            return []  # план не обязателен: задача продолжится по шагам

    def assess(self, data_url: str, goal: str, plan: list[str] | None,
               history: list[str]) -> Assessment:
        plan_text = "\n".join(f"{index}. {step}" for index, step in enumerate(plan or [], start=1))
        done_text = "\n".join(f"- {item}" for item in history[:8]) or "- (действий не было)"
        content = [
            {"type": "image_url", "image_url": {"url": data_url}},
            {"type": "text", "text": (
                f"Задача: {goal}\n\nПлан:\n{plan_text or '(плана нет)'}\n\n"
                f"Что сделал агент:\n{done_text}\n\n"
                "Проверь результат по скриншоту и ответь JSON."
            )},
        ]
        return self._ask(SYSTEM_ASSESSOR, content, parse_assessment,
                         "встроенный оценщик не ответил вердиктом")

    def check(self, timeout: float = 2.5) -> ModelStatus:
        """Файлы модели и mmproj на месте (без загрузки весов)."""
        ok = self._model.is_file() and self._mmproj.is_file()
        return ModelStatus(
            ok=ok,
            host="embedded",
            model=self._model.name,
            detail=("модель и mmproj на месте" if ok else
                    f"нет файлов: {self._model} и/или {self._mmproj} — скачайте через "
                    "«Связь с телефоном» (модель общая)"),
        )


__all__ = [
    "EmbeddedVisionBackend",
    "GuiAction",
    "GuiActionName",
    "OllamaVisionBackend",
    "ScriptedVisionBackend",
    "SYSTEM_PROMPT",
    "VisionBackend",
    "VisionError",
    "parse_action",
]
