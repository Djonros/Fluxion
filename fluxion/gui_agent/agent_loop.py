"""Главный асинхронный цикл GUI-агента: захват → VLM → безопасность → действие → повтор.

Блокирующие операции (mss, pyautogui, uiautomation) исполняются в
``asyncio.to_thread`` — Qt-поток UI не замирает. Прогресс уходит подписчику
через callback и (опционально) ``asyncio.Queue`` — оба получают строки на
русском («Делаю скриншот…», «Кликаю по „Сохранить"»), готовые для PySide6.
"""
from __future__ import annotations

import asyncio
import time
from dataclasses import dataclass, field
from typing import Awaitable, Callable

from fluxion.gui_agent.action_executor import ActionExecutor
from fluxion.gui_agent.safety_manager import SafetyManager
from fluxion.gui_agent.screen_capture import Screenshot, capture
from fluxion.gui_agent.vision_engine import GuiAction, VisionBackend, VisionError

#: что говорится подписчику на каждом шаге (события для PySide6)
EventCallback = Callable[[str], None] | Callable[[str], Awaitable[None]]

MAX_STEPS = 10
THINK_PAUSE_S = 1.2          # передышка после действия: интерфейс рисует результат


@dataclass
class GuiTaskResult:
    """Итог задачи: успех, что сделано по шагам и почему остановились."""

    ok: bool
    goal: str
    steps: list[str] = field(default_factory=list)     # «клик по X (uiautomation)»
    thoughts: list[str] = field(default_factory=list)  # рассуждения VLM
    answer: str = ""      # финальное сообщение пользователю
    stopped: bool = False # emergency stop (флаг/файл), а не естественное завершение

    @property
    def steps_used(self) -> int:
        return len(self.steps)


async def run_gui_task(goal: str,
                       vision: VisionBackend,
                       safety: SafetyManager,
                       executor: ActionExecutor | None = None,
                       max_steps: int = MAX_STEPS,
                       on_event: EventCallback | None = None,
                       events: asyncio.Queue | None = None) -> GuiTaskResult:
    """Выполнить GUI-задачу *goal* глазами локальной VLM и руками исполнителя.

    ``on_event``/``events`` — каналы прогресса для UI; оба необязательны.
    Ничего не бросает наружу: любая ошибка превращается в ``GuiTaskResult``
    с ``ok=False`` и объяснением — вызывающий код (кнопка PySide6) всегда
    получает управляемый итог.
    """
    result = GuiTaskResult(ok=False, goal=goal)
    executor = executor or ActionExecutor()

    async def emit(text: str) -> None:
        if on_event is not None:
            maybe = on_event(text)
            if asyncio.iscoroutine(maybe):
                await maybe
        if events is not None:
            events.put_nowait(text)

    try:
        await emit(f"Задача принята: {goal}")
        history: list[str] = []
        for step_no in range(1, max_steps + 1):
            if safety.stop_requested():
                result.stopped = True
                result.answer = "Остановлено: получен сигнал Emergency Stop."
                await emit(result.answer)
                break

            # ── захват ──
            await emit(f"Шаг {step_no}/{max_steps}: делаю скриншот…")
            try:
                shot: Screenshot = await asyncio.to_thread(capture)
            except Exception as exc:
                result.answer = f"Скриншот не удался: {exc}"
                await emit(result.answer)
                break
            if shot.took_ms > 250:
                await emit(f"Скриншот {shot.width}×{shot.height} за {shot.took_ms:.0f} мс")

            # ── решение VLM ──
            await emit(f"Шаг {step_no}/{max_steps}: спрашиваю модель…")
            started = time.perf_counter()
            try:
                action: GuiAction = await asyncio.to_thread(vision.decide, shot.data_url, goal, history)
            except VisionError as exc:
                result.answer = f"Модель зрения недоступна: {exc}"
                await emit(result.answer)
                break
            result.thoughts.append(action.thought)
            await emit(f"Модель ({(time.perf_counter() - started):.1f} с): {action.thought}")

            # ── финал от модели ──
            if action.action == "done":
                if action.key and not safety.is_action_safe("type", text=action.key):
                    result.answer = "Готово (финальная клавиша запрещена безопасностью)."
                else:
                    if action.key:
                        await asyncio.to_thread(executor.press_key, action.key)
                    result.ok = True
                    result.answer = action.note or action.thought or "Задача выполнена."
                await emit(result.answer)
                break
            if action.action == "fail":
                result.answer = action.note or action.thought or "Модель считает задачу невыполнимой с этого экрана."
                await emit(result.answer)
                break

            # ── безопасность ──
            if not safety.is_action_safe(action.action, target=action.target_element,
                                         text=action.text_to_type, key=action.key):
                reason = safety.last_violation or "действие не прошло проверку"
                result.steps.append(f"заблокировано: {reason}")
                await emit(f"Заблокировано безопасностью: {reason}. Останавливаюсь.")
                result.answer = f"Действие заблокировано безопасностью: {reason}"
                break
            if safety.stop_requested():  # файл-флаг могли положить между проверками
                result.stopped = True
                result.answer = "Остановлено: Emergency Stop."
                await emit(result.answer)
                break

            # ── исполнение ──
            await emit(f"Шаг {step_no}/{max_steps}: {describe_action(action)}")
            execution = await asyncio.to_thread(execute_action, executor, action, shot)
            line = f"{describe_action(action)} — {execution.detail or ('ок, ' + execution.via)}"
            (result.steps if execution.ok else result.steps).append(line)
            history.insert(0, line)
            await emit(("✓ " if execution.ok else "✖ ") + line)

            if action.action == "wait":
                await asyncio.sleep(THINK_PAUSE_S)
            await asyncio.sleep(THINK_PAUSE_S)
        else:
            result.answer = (
                f"Не уложился в {max_steps} шагов. Сделано: {'; '.join(result.steps[-3:]) or 'ничего'}. "
                "Уточните задачу или увеличьте лимит шагов."
            )
            await emit(result.answer)
    except asyncio.CancelledError:
        result.stopped = True
        result.answer = "Задача отменена пользователем."
        raise
    except Exception as exc:  # ни одна ошибка цикла не должна уронить UI
        result.answer = f"Ошибка GUI-агента: {exc}"
        try:
            await emit(result.answer)
        except Exception:
            pass
    return result


def describe_action(action: GuiAction) -> str:
    """Человекочитаемое описание действия для события UI."""
    if action.action == "click":
        where = f" по «{action.target_element}»" if action.target_element else f" по ({action.x},{action.y})"
        return ("Двойной клик" if action.clicks == 2 else "Клик") + where
    if action.action == "type":
        shown = action.text_to_type[:40] + ("…" if len(action.text_to_type) > 40 else "")
        return f"Ввожу «{shown}»" + (f" в «{action.target_element}»" if action.target_element else "")
    if action.action == "scroll":
        return f"Прокручиваю {action.scroll or 'down'}"
    if action.action == "wait":
        return "Жду, пока интерфейс отработает"
    return action.action


def execute_action(executor: ActionExecutor, action: GuiAction, shot: Screenshot):
    """Синхронное исполнение одного действия (вызывается через to_thread)."""
    if action.action == "click":
        return executor.click_element(action.target_element, shot=shot,
                                      x=action.x, y=action.y, clicks=action.clicks)
    if action.action == "type":
        return executor.type_text(action.text_to_type)
    if action.action == "scroll":
        return executor.scroll(action.scroll or "down")
    if action.action == "wait":
        return executor.press_key("")  # skipped: ничего не нажимаем
    return executor.press_key(action.key) if action.key else None


__all__ = ["GuiTaskResult", "MAX_STEPS", "run_gui_task"]
