"""Главный асинхронный цикл GUI-агента: захват → VLM → безопасность → действие → повтор.

Блокирующие операции (mss, pyautogui, uiautomation) исполняются в
``asyncio.to_thread`` — Qt-поток UI не замирает. Прогресс уходит подписчику
через callback и (опционально) ``asyncio.Queue`` — оба получают строки на
русском («Делаю скриншот…», «Кликаю по „Сохранить"»), готовые для PySide6.

Поверх цикла — управление из NOCA: пауза, остановка и одобрение каждого
изменяющего действия. Пока человек не нажал «Разрешить», действие не
исполняется; отказ с причиной возвращается модели в историю шагов.
"""
from __future__ import annotations

import asyncio
import hashlib
import time
from dataclasses import dataclass, field
from typing import Awaitable, Callable

from fluxion.gui_agent.action_executor import ActionExecutor, ExecutionResult
from fluxion.gui_agent.control import AgentControl, ApprovalRequest
from fluxion.gui_agent.planning import ActionLoopGuard, Plan
from fluxion.gui_agent.safety_manager import SafetyManager
from fluxion.gui_agent.screen_capture import Screenshot, capture
from fluxion.gui_agent.vision_engine import GuiAction, VisionBackend, VisionError

#: что говорится подписчику на каждом шаге (события для PySide6)
EventCallback = Callable[[str], None] | Callable[[str], Awaitable[None]]
#: (номер шага, кадр) — для живого экрана в окне агента
ScreenshotCallback = Callable[[int, Screenshot], None]
#: запрос одобрения; окно обязано рано или поздно вызвать request.resolve(...)
ApprovalCallback = Callable[[ApprovalRequest], None]

MAX_STEPS = 10
THINK_PAUSE_S = 1.2          # передышка после действия: интерфейс рисует результат
MAX_DENIALS = 3              # столько отказов подряд — и задача останавливается
#: действия, которые меняют состояние целевой программы (одобряются человеком)
MUTATING_ACTIONS = frozenset({"click", "type", "key", "scroll"})


class AgentEvent(str):
    """Строка события + машиночитаемые поля для окна.

    Наследник ``str``, поэтому старые подписчики (тесты, CLI), которые
    ждут обычный текст, продолжают работать: ``"скриншот" in event``.
    """

    kind: str
    step: int
    data: dict

    def __new__(cls, text: str, kind: str = "info", step: int = 0, **data) -> "AgentEvent":
        obj = super().__new__(cls, str(text))
        obj.kind = str(kind)
        obj.step = int(step or 0)
        obj.data = dict(data)
        return obj


@dataclass
class GuiTaskResult:
    """Итог задачи: успех, что сделано по шагам и почему остановились."""

    ok: bool
    goal: str
    steps: list[str] = field(default_factory=list)     # «клик по X (uiautomation)»
    thoughts: list[str] = field(default_factory=list)  # рассуждения VLM
    answer: str = ""      # финальное сообщение пользователю
    stopped: bool = False # emergency stop (флаг/файл), а не естественное завершение
    plan: list[str] = field(default_factory=list)  # шаги, предложенные планировщиком

    @property
    def steps_used(self) -> int:
        return len(self.steps)


def _collect_elements_and_plan(vision, data_url: str, goal: str) -> list[str]:
    """План + граундинг: элементы активного окна; без uiautomation — только кадр."""
    from fluxion.gui_agent.ui_tree import element_lines, foreground_elements

    try:
        elements = element_lines(foreground_elements())
    except Exception:
        elements = []
    return vision.plan(data_url, goal, elements)


def _collect_elements_and_decide(vision, data_url: str, goal: str, history: list[str],
                                 plan: list[str] | None) -> "GuiAction":
    """Действие + граундинг: элементы активного окна в промпт решения."""
    from fluxion.gui_agent.ui_tree import element_lines, foreground_elements

    try:
        elements = element_lines(foreground_elements())
    except Exception:
        elements = []
    return vision.decide(data_url, goal, history, plan, elements)



async def run_gui_task(goal: str,
                       vision: VisionBackend,
                       safety: SafetyManager,
                       executor: ActionExecutor | None = None,
                       max_steps: int = MAX_STEPS,
                       on_event: EventCallback | None = None,
                       events: asyncio.Queue | None = None,
                       control: AgentControl | None = None,
                       on_approval: ApprovalCallback | None = None,
                       on_screenshot: ScreenshotCallback | None = None,
                       capture_fn: Callable[[], Screenshot] | None = None,
                       max_denials: int = MAX_DENIALS) -> GuiTaskResult:
    """Выполнить GUI-задачу *goal* глазами локальной VLM и руками исполнителя.

    ``on_event``/``events`` — каналы прогресса для UI; оба необязательны.
    ``control`` — пауза и остановка. ``on_approval`` — окно, которое решает,
    можно ли выполнить изменяющее действие; без него (CLI, тесты) действия
    исполняются сразу, как раньше. ``on_screenshot`` получает каждый кадр —
    окно показывает, что видит модель. ``capture_fn`` подменяется в тестах,
    чтобы не требовать настоящего экрана.

    Перед первым шагом планировщик (``vision.plan``) предлагает план по кадру;
    он уходит в промпт, а прогресс — событием ``plan_updated``. Перед финальным
    «готово» оценщик (``vision.assess``) смотрит на экран; без подтверждения
    цикл продолжается. Повтор одного и того же click/type на неизменном кадре
    три раза подряд останавливается как цикл.

    Ничего не бросает наружу: любая ошибка превращается в ``GuiTaskResult``
    с ``ok=False`` и объяснением — вызывающий код (кнопка PySide6) всегда
    получает управляемый итог.
    """
    result = GuiTaskResult(ok=False, goal=goal)
    executor = executor or ActionExecutor()
    control = control or AgentControl()
    capture_frame = capture_fn or capture
    denials = 0
    loop_guard = ActionLoopGuard()

    async def emit(text: str, kind: str = "info", step: int = 0, **data) -> None:
        event = text if isinstance(text, AgentEvent) else AgentEvent(text, kind=kind, step=step, **data)
        if on_event is not None:
            maybe = on_event(event)
            if asyncio.iscoroutine(maybe):
                await maybe
        if events is not None:
            events.put_nowait(event)

    def stop_requested() -> bool:
        """Остановка из окна или внешний файл-флаг Emergency Stop."""
        return control.stopped() or safety.stop_requested()

    async def stop_here(step_no: int) -> None:
        result.stopped = True
        result.answer = "Остановлено: получен сигнал Emergency Stop."
        await emit(result.answer, kind="stopped", step=step_no)

    async def wait_while_paused(step_no: int) -> bool:
        """Дождаться «Продолжить» в безопасной точке; False — остановили."""
        if not control.paused():
            return True
        await emit(f"Пауза перед шагом {step_no}. Продолжить — кнопка «Продолжить».",
                   kind="paused", step=step_no)
        resumed = await asyncio.to_thread(control.wait_until_resumed)
        if not resumed or stop_requested():
            return False
        await emit(f"Продолжаю с шага {step_no}.", kind="resumed", step=step_no)
        return True

    async def ask_approval(action: GuiAction, step_no: int, shot: Screenshot) -> tuple[bool, str]:
        """Спросить человека о действии; вернуть (разрешено, причина отказа)."""
        if on_approval is None or control.auto_approve or action.action not in MUTATING_ACTIONS:
            return True, ""
        request = ApprovalRequest(action=action, step=step_no, shot=shot)
        description = describe_action(action)
        await emit(f"Шаг {step_no}: жду одобрения — {description}",
                   kind="approval_requested", step=step_no,
                   description=description, action=action)
        on_approval(request)
        approved = await asyncio.to_thread(
            request.wait, lambda: control.stopped() or safety.stop_requested())
        if stop_requested():
            return False, "Остановлено"
        if approved:
            await emit(f"Одобрено: {description}",
                       kind="approval_resolved", step=step_no,
                       approved=True, description=description)
            return True, ""
        reason = request.reason or "без причины"
        await emit(f"Отклонено: {description} — {reason}",
                   kind="approval_resolved", step=step_no,
                   approved=False, reason=reason, description=description)
        return False, reason

    try:
        await emit(f"Задача принята: {goal}", kind="started")
        history: list[str] = []
        plan: Plan | None = None

        # ── планировщик (NOCA planner): план по первому кадру ──
        if stop_requested():
            await stop_here(0)
            return result
        if max_steps > 0:
            await emit("Составляю план по экрану…", kind="status", step=0)
            try:
                first_shot: Screenshot = await asyncio.to_thread(capture_frame)
                plan_texts = await asyncio.to_thread(
                    _collect_elements_and_plan, vision, first_shot.data_url, goal)
            except Exception as exc:
                plan_texts = []
                await emit(f"План не составлен: {exc}", kind="status", step=0)
            else:
                if not plan_texts:
                    await emit("Планировщик не предложил план — работаю по шагам.",
                               kind="status", step=0)
            if isinstance(plan_texts, (list, tuple)) and plan_texts:
                plan = Plan.from_texts(goal, list(plan_texts))
                result.plan = plan.texts()
                await emit(f"План готов: {len(plan_texts)} шаг(ов)", kind="plan_created",
                           step=0, goal=goal, steps=plan.payload())
            if stop_requested():
                await stop_here(0)
                return result

        async def assess_result(step_no: int, shot: Screenshot):
            """Спросить оценщика по свежему кадру; None — оценка недоступна."""
            await emit("Проверяю результат по экрану…", kind="assessing", step=step_no)
            try:
                verdict = await asyncio.to_thread(
                    vision.assess, shot.data_url, goal,
                    plan.texts() if plan else None, history)
            except Exception as exc:
                await emit(f"Оценщик недоступен: {exc}. Принимаю «готово» без проверки.",
                           kind="assessment_skipped", step=step_no, error=str(exc))
                return None
            await emit(
                f"Оценщик: {'готово' if verdict.done else 'ещё нет'} — {verdict.reason}",
                kind="assessment", step=step_no, done=verdict.done,
                reason=verdict.reason, missing=verdict.missing)
            return verdict

        for step_no in range(1, max_steps + 1):
            if stop_requested():
                await stop_here(step_no)
                break
            if not await wait_while_paused(step_no):
                await stop_here(step_no)
                break

            # ── захват ──
            await emit(f"Шаг {step_no}/{max_steps}: делаю скриншот…", kind="status", step=step_no)
            try:
                shot: Screenshot = await asyncio.to_thread(capture_frame)
            except Exception as exc:
                result.answer = f"Скриншот не удался: {exc}"
                await emit(result.answer, kind="error", step=step_no)
                break
            if on_screenshot is not None:
                try:
                    on_screenshot(step_no, shot)
                except Exception:  # окно уже закрыто — кадр больше некому показывать
                    pass
            frame_id = hashlib.blake2b(shot.jpeg, digest_size=8).hexdigest()
            if shot.took_ms > 250:
                await emit(f"Скриншот {shot.width}×{shot.height} за {shot.took_ms:.0f} мс",
                           kind="status", step=step_no)

            # ── решение VLM ──
            await emit(f"Шаг {step_no}/{max_steps}: спрашиваю модель…", kind="model", step=step_no)
            started = time.perf_counter()
            try:
                action: GuiAction = await asyncio.to_thread(
                    _collect_elements_and_decide, vision, shot.data_url, goal,
                    history, plan.texts() if plan else None)
            except VisionError as exc:
                result.answer = f"Модель зрения недоступна: {exc}"
                await emit(result.answer, kind="error", step=step_no)
                break
            result.thoughts.append(action.thought)
            await emit(f"Модель ({(time.perf_counter() - started):.1f} с): {action.thought}",
                       kind="model", step=step_no)

            # ── прогресс по плану ──
            if plan is not None and action.plan_step:
                if plan.activate(action.plan_step):
                    current = plan.steps[action.plan_step - 1]
                    await emit(f"План: шаг {action.plan_step} — {current.text}",
                               kind="plan_updated", step=step_no,
                               current=action.plan_step, steps=plan.payload())

            # ── финал от модели: сначала проверка оценщиком ──
            if action.action == "done":
                if action.key and not safety.is_action_safe("key", key=action.key):
                    result.answer = "Готово (финальная клавиша запрещена безопасностью)."
                else:
                    verdict = await assess_result(step_no, shot)
                    if verdict is not None and not verdict.done:
                        reason = verdict.reason or "результат на экране не подтверждён"
                        missing = "; ".join(verdict.missing)
                        line = f"Оценщик не подтвердил результат: {reason}"
                        if missing:
                            line += f" Не хватает: {missing}."
                        history.insert(0, line + " Продолжай выполнять задачу.")
                        await emit(line, kind="assessment_rejected", step=step_no,
                                   reason=reason, missing=verdict.missing)
                        continue
                    if action.key:
                        await asyncio.to_thread(executor.press_key, action.key)
                    result.ok = True
                    result.answer = action.note or action.thought or "Задача выполнена."
                    if plan is not None:
                        plan.mark_all_done()
                        await emit("План выполнен.", kind="plan_updated", step=step_no,
                                   current=len(plan.steps), steps=plan.payload())
                await emit(result.answer, kind="finished", step=step_no)
                break
            if action.action == "fail":
                result.answer = action.note or action.thought or "Модель считает задачу невыполнимой с этого экрана."
                await emit(result.answer, kind="failed", step=step_no)
                break

            # ── безопасность ──
            if not safety.is_action_safe(action.action, target=action.target_element,
                                         text=action.text_to_type, key=action.key):
                reason = safety.last_violation or "действие не прошло проверку"
                result.steps.append(f"заблокировано: {reason}")
                await emit(f"Заблокировано безопасностью: {reason}. Останавливаюсь.",
                           kind="blocked", step=step_no, description=describe_action(action))
                result.answer = f"Действие заблокировано безопасностью: {reason}"
                break
            if stop_requested():  # файл-флаг могли положить между проверками
                await stop_here(step_no)
                break

            # ── оценщик прогресса: дешёвый детектор циклов ──
            if loop_guard.observe(action, frame_id):
                description = describe_action(action)
                result.answer = (
                    f"Похоже на цикл: «{description}» повторяется "
                    f"{loop_guard.max_repeats} раза подряд. Останавливаюсь, "
                    "чтобы не тратить шаги; уточните задачу.")
                await emit(result.answer, kind="loop_detected", step=step_no,
                           description=description, repeats=loop_guard.max_repeats)
                break

            # ── одобрение человеком ──
            approved, deny_reason = await ask_approval(action, step_no, shot)
            if stop_requested():
                await stop_here(step_no)
                break
            if not approved:
                description = describe_action(action)
                line = f"Отклонено: {description} ({deny_reason})"
                result.steps.append(line)
                history.insert(0, f"Пользователь отклонил: {description}. "
                                  f"Причина: {deny_reason}. Не повторяй это действие.")
                await emit(f"✋ {line}", kind="approval_denied", step=step_no,
                           description=description, reason=deny_reason)
                denials += 1
                if denials >= max_denials:
                    result.answer = (f"Остановлено: человек отклонил {denials} действия подряд. "
                                     "Уточните задачу или разрешите действия вручную.")
                    await emit(result.answer, kind="error", step=step_no)
                    break
                continue

            # ── исполнение ──
            description = describe_action(action)
            await emit(f"Шаг {step_no}/{max_steps}: {description}",
                       kind="action_started", step=step_no, description=description)
            execution: ExecutionResult = await asyncio.to_thread(execute_action, executor, action, shot)
            line = f"{description} — {execution.detail or ('ок, ' + execution.via)}"
            result.steps.append(line)
            history.insert(0, line)
            await emit(("✓ " if execution.ok else "✖ ") + line,
                       kind="action_finished", step=step_no, description=description,
                       detail=execution.detail, ok=execution.ok, via=execution.via)

            if action.action == "wait":
                await asyncio.sleep(THINK_PAUSE_S)
            await asyncio.sleep(THINK_PAUSE_S)
        else:
            result.answer = (
                f"Не уложился в {max_steps} шагов. Сделано: {'; '.join(result.steps[-3:]) or 'ничего'}. "
                "Уточните задачу или увеличьте лимит шагов."
            )
            await emit(result.answer, kind="error", step=max_steps)
    except asyncio.CancelledError:
        result.stopped = True
        result.answer = "Задача отменена пользователем."
        raise
    except Exception as exc:  # ни одна ошибка цикла не должна уронить UI
        result.answer = f"Ошибка GUI-агента: {exc}"
        try:
            await emit(result.answer, kind="error")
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
    if action.action == "key":
        return f"Нажимаю {action.key or 'клавишу'}"
    if action.action == "scroll":
        return f"Прокручиваю {action.scroll or 'down'}"
    if action.action == "wait":
        return "Жду, пока интерфейс отработает"
    return action.action


def execute_action(executor: ActionExecutor, action: GuiAction, shot: Screenshot) -> ExecutionResult:
    """Синхронное исполнение одного действия (вызывается через to_thread)."""
    if action.action == "click":
        return executor.click_element(action.target_element, shot=shot,
                                      x=action.x, y=action.y, clicks=action.clicks)
    if action.action == "type":
        return executor.type_text(action.text_to_type)
    if action.action == "key":
        return executor.press_key(action.key)
    if action.action == "scroll":
        return executor.scroll(action.scroll or "down")
    if action.action == "wait":
        return ExecutionResult(True, "skipped", "ожидание интерфейса")
    return executor.press_key(action.key) if action.key else ExecutionResult(False, "skipped", "нет действия")


__all__ = [
    "AgentEvent",
    "GuiTaskResult",
    "MAX_DENIALS",
    "MAX_STEPS",
    "MUTATING_ACTIONS",
    "describe_action",
    "run_gui_task",
]
