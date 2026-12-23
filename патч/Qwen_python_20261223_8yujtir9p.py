"""Executor: выполняет один шаг PlanStep через UI Automation / терминал."""
from __future__ import annotations

import logging
import time

from .types import ActionResult, ActionType, PlanStep
from .ui_tree import find_control, foreground_window

logger = logging.getLogger(__name__)

try:
    import uiautomation as auto
except Exception:  # pragma: no cover
    auto = None

KEY_MAP = {
    "enter": "{Enter}", "tab": "{Tab}", "escape": "{Escape}",
    "ctrl+s": "{Ctrl}s", "ctrl+c": "{Ctrl}c", "ctrl+v": "{Ctrl}v",
    "ctrl+z": "{Ctrl}z", "backspace": "{Backspace}", "delete": "{Delete}",
    "down": "{Down}", "up": "{Up}", "left": "{Left}", "right": "{Right}",
}


class Executor:
    def __init__(self, run_shell=None):
        # run_shell — ваша существующая функция терминала (fluxion/terminal)
        self._run_shell = run_shell

    def execute(self, step: PlanStep) -> ActionResult:
        handlers = {
            ActionType.CLICK_ELEMENT: self._click,
            ActionType.TYPE_TEXT: self._type,
            ActionType.PRESS_KEY: self._key,
            ActionType.SCROLL: self._scroll,
            ActionType.WAIT: self._wait,
            ActionType.RUN_SHELL: self._shell,
        }
        handler = handlers.get(step.action_type)
        if handler is None:
            return ActionResult(
                success=False,
                message=f"Действие {step.action_type.value} обрабатывается циклом, не executor'ом",
            )
        try:
            return handler(step)
        except Exception as exc:
            logger.exception("executor failed")
            return ActionResult(success=False, message="Исключение в executor", error=str(exc))

    # --- действия ---------------------------------------------------
    def _click(self, step: PlanStep) -> ActionResult:
        if auto is None:
            return ActionResult(success=False, message="uiautomation недоступен")
        win = foreground_window()
        ctrl, matched, candidates = find_control(win, step.target_element or "")
        if ctrl is None:
            hint = f" Ближайшие похожие: {', '.join(candidates)}." if candidates else ""
            return ActionResult(
                success=False,
                message=(f"Элемент «{step.target_element}» не найден.{hint} "
                         f"Возможно, сначала нужно открыть диалог/меню отдельным шагом."),
            )
        ctrl.Click()
        note = "" if matched == step.target_element else f" (нечёткое совпадение: «{matched}»)"
        return ActionResult(success=True, message=f"Клик по «{matched}»{note}")

    def _type(self, step: PlanStep) -> ActionResult:
        text = step.text_to_type or ""
        if not text or auto is None:
            return ActionResult(success=False, message="Нет текста или uiautomation недоступен")
        try:  # через буфер обмена — надёжно для кириллицы
            import pyperclip
            pyperclip.copy(text)
            auto.SendKeys("{Ctrl}v", interval=0.02)
        except Exception:
            auto.SendKeys(text, interval=0.02)
        return ActionResult(success=True, message=f"Введено: {text[:60]}")

    def _key(self, step: PlanStep) -> ActionResult:
        if auto is None:
            return ActionResult(success=False, message="uiautomation недоступен")
        key = (step.key_to_press or "").strip().lower()
        seq = KEY_MAP.get(key)
        if seq is None and key.isalpha():
            seq = "{" + key.capitalize() + "}"
        if seq is None:
            return ActionResult(success=False, message=f"Неизвестная клавиша: {step.key_to_press}")
        auto.SendKeys(seq, interval=0.02)
        return ActionResult(success=True, message=f"Нажато: {step.key_to_press}")

    def _scroll(self, step: PlanStep) -> ActionResult:
        if auto is None:
            return ActionResult(success=False, message="uiautomation недоступен")
        if step.scroll_direction == "down":
            auto.WheelDown(wheelTimes=3)
        else:
            auto.WheelUp(wheelTimes=3)
        return ActionResult(success=True, message=f"Скролл: {step.scroll_direction}")

    def _wait(self, step: PlanStep) -> ActionResult:
        time.sleep(min(float(step.wait_seconds or 1.0), 10.0))
        return ActionResult(success=True, message="Ожидание завершено")

    def _shell(self, step: PlanStep) -> ActionResult:
        if self._run_shell is None:
            return ActionResult(success=False, message="run_shell не подключён")
        res = self._run_shell(step.shell_command or "", shell="auto")
        ok = res.get("returncode") == 0
        return ActionResult(
            success=ok,
            message=(res.get("stdout") or "")[-300:],
            error=res.get("stderr") or None,
        )