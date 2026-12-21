"""Исполнение действий GUI-агента: uiautomation, fallback pyautogui по координатам.

Иерархия клика по элементу: 1) поиск окна-контейнера (application frame) по
корню проекта, 2) ``uiautomation`` поиск кнопки/поля по видимому имени внутри
него, 3) fallback — клик по координатам, которые назвала VLM (пересчёт из
пикселей изображения в пиксели экрана через масштаб кадра). Каждый шаг в
try/except: исполнитель отвечает результатом, никогда не бросает.
"""
from __future__ import annotations

import time
from dataclasses import dataclass

from fluxion.gui_agent.screen_capture import Screenshot


@dataclass
class ExecutionResult:
    """Что произошло при исполнении: успех, каким путём и что увидели вместо цели."""

    ok: bool
    via: str            # "uiautomation" | "coordinates" | "keyboard" | "skipped"
    detail: str = ""    # сообщение для события UI / thought агента


class ActionExecutor:
    """Клики, ввод и клавиши. ``window_title`` — подсказка для поиска окна.

    ``pyautogui.FAILSAFE`` (угол экрана) оставлен включённым как аварийный
    канал пользователя; ``PYAUTOGUI_DELAY`` небольшой, чтобы не тормозить цикл.
    """

    #: сколько узлов uiautomation просмотреть за один поиск (иначе 3-минутные сканы)
    WALK_NODES_BUDGET = 4000
    SEARCH_TIMEOUT_S = 3.0

    def __init__(self, window_title: str = "", confirm_pause_s: float = 0.35) -> None:
        self.window_title = window_title
        self.confirm_pause_s = confirm_pause_s  # пауза после клика: интерфейсу нужно время
        self._last_failure = ""

    # ── публичные действия ────────────────────────────────────────────

    def click_element(self, element_name: str, shot: Screenshot | None = None,
                      x: int | None = None, y: int | None = None,
                      clicks: int = 1) -> ExecutionResult:
        """Клик по элементу с видимым именем *element_name*.

        Сначала uiautomation (точный путь, работает и со скрытыми координатами);
        если не нашли — клик по координатам VLM (*x*, *y* в пикселях присланного
        кадра, пересчитываются масштабом). Ни того, ни другого — честный отказ.
        """
        if not element_name and (x is None or y is None):
            return ExecutionResult(False, "skipped", "нет ни имени элемента, ни координат")
        try:  # uiautomation: только Windows с доступом к UI Tree
            import uiautomation as uia

            control = self._find_control(uia, element_name)
            if control is not None:
                try:
                    rect = control.BoundingRectangle
                    cx, cy = (rect.left + rect.right) // 2, (rect.top + rect.bottom) // 2
                    clicked, why = self._mouse_click(cx, cy, clicks)
                    if clicked:
                        return ExecutionResult(True, "uiautomation", f"«{element_name}» нажата ({cx},{cy})")
                    self._last_failure = f"клик не удался: {why}"
                except Exception as exc:  # control без прямоугольника — уйдём в координаты
                    self._last_failure = f"у элемента «{element_name}» нет координат: {exc}"
        except ImportError:
            self._last_failure = "uiautomation не установлен"
        except Exception as exc:
            self._last_failure = f"uiautomation: {exc}"

        if shot is not None and x is not None and y is not None:
            return self.click_at(shot, int(x), int(y), clicks=clicks)
        return ExecutionResult(False, "skipped",
                               f"«{element_name}» не найдена. {self._last_failure}".strip())

    def click_at(self, shot: Screenshot, x: int, y: int, clicks: int = 1) -> ExecutionResult:
        """Fallback-клик по координатам VLM: они в пикселях присланной картинки."""
        screen_x = round(x * shot.scale)
        screen_y = round(y * shot.scale)
        clicked, why = self._mouse_click(screen_x, screen_y, clicks)
        if clicked:
            return ExecutionResult(True, "coordinates", f"клик по ({screen_x},{screen_y})")
        return ExecutionResult(False, "coordinates", f"клик не удался: {why}")

    def type_text(self, text: str) -> ExecutionResult:
        """Ввести *text* в текущий фокус (клик по полю делает VLM раньше)."""
        if not text:
            return ExecutionResult(False, "skipped", "пустой текст")
        try:
            import pyautogui

            pyautogui.write(text, interval=0.01)
            return ExecutionResult(True, "keyboard", f"введено {len(text)} символов")
        except Exception as exc:
            return ExecutionResult(False, "keyboard", f"ввод не удался: {exc}")

    def press_key(self, key: str) -> ExecutionResult:
        """Нажать клавишу/сочетание: enter, ctrl+s, esc, tab…"""
        clean = (key or "").strip().lower()
        if not clean:
            return ExecutionResult(False, "skipped", "клавиша не указана")
        from fluxion.gui_agent.safety_manager import is_dangerous_key

        if is_dangerous_key(clean):
            return ExecutionResult(False, "keyboard", f"клавиша {clean} запрещена безопасностью")
        try:
            import pyautogui

            pyautogui.hotkey(*clean.split("+")) if "+" in clean else pyautogui.press(clean)
            return ExecutionResult(True, "keyboard", f"нажато {clean}")
        except Exception as exc:
            return ExecutionResult(False, "keyboard", f"клавиша {clean} не сработала: {exc}")

    def scroll(self, direction: str = "down", amount: int = 3) -> ExecutionResult:
        """Прокрутка колеса: direction up/down, amount — «щелчки» колеса."""
        try:
            import pyautogui

            pyautogui.scroll(amount if direction == "up" else -amount)
            return ExecutionResult(True, "keyboard", f"прокрутка {direction}")
        except Exception as exc:
            return ExecutionResult(False, "keyboard", f"прокрутка не удалась: {exc}")

    # ── внутреннее ────────────────────────────────────────────────────

    def _find_control(self, uia, element_name: str):
        """Поиск контролa по имени внутри окна *window_title* (или рабочего стола).

        Возвращаем первый подходящий видимый/включённый контрол; бюджет узлов
        ограничивает время поиска на больших деревьях.
        """
        container = None
        if self.window_title:
            try:
                container = uia.WindowControl(searchDepth=1, Name=self.window_title)
            except Exception:
                container = None
        if container is None:
            container = uia.GetRootControl()

        found: list = []
        visited = 0

        def walker(control, _depth) -> bool:
            """True → продолжить спуск. Собираем первое совпадение и стопорим бюджетом."""
            nonlocal visited
            visited += 1
            if visited > self.WALK_NODES_BUDGET:
                return False
            if control and control.Name and element_name.lower() in str(control.Name).lower():
                try:
                    if control.IsOffscreen:
                        return False
                except Exception:
                    pass
                found.append(control)
                return False
            return True

        try:
            container.WalkTree(walker, timeout=self.SEARCH_TIMEOUT_S)
        except Exception:
            pass
        time.sleep(0)  # место для будущих ретраев; поиск синхронный
        return found[0] if found else None

    @staticmethod
    def _mouse_click(x: int, y: int, clicks: int) -> tuple[bool, str]:
        """Клик и причина неудачи (вторая часть кортежа), никогда не бросает."""
        try:
            import pyautogui

            pyautogui.moveTo(x, y, duration=0.08)
            pyautogui.click(clicks=max(1, min(int(clicks), 3)))
            return True, ""
        except Exception as exc:
            return False, f"{type(exc).__name__}: {exc}"


__all__ = ["ActionExecutor", "ExecutionResult"]
