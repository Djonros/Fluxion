"""Контроль безопасности GUI-агента: запрет деструктивных действий + Emergency Stop.

Две линии защиты, обе обязательны перед исполнением действия:
1. ``is_action_safe`` — текстовая: клик по «Удалить»/«Форматировать»/«Выключить»,
   ввод опасных команд (`rm -rf`, `reg delete`, `shutdown`) — запрещено.
2. Emergency stop — флаг в памяти И файл-флаг
   ``%LOCALAPPDATA%\\Fluxion\\gui_agent.stop``; проверка перед каждым действием.
   Файл можно создать извне (скрипт, планировщик) — цикл увидит и остановится.
"""
from __future__ import annotations

import os
import threading
from pathlib import Path

#: клики по этим словам (в любом регистре, в начале или целиком) запрещены
DANGEROUS_CLICKS = (
    "удалить", "удаление", "delete", "format", "форматировать", "форматирование",
    "выключить", "завершить работу", "shutdown", "перезагрузить", "restart",
    "очистить", "сброс", "reset", "uninstall", "удал. ", "wipe",
    "диспетчер задач", "task manager", "kill process", "завершить процесс",
)
#: ввод текста, который выполняет деструктивную команду где-либо (терминал, «Выполнить»)
DANGEROUS_INPUTS = (
    "rm -rf", "rm -fr", "del /s", "rmdir /s", "format ", "mkfs",
    "reg delete", "reg add", "shutdown", "taskkill", "stop-process -force",
    "remove-item -recurse", "dd if=", ":(){:|:&};:", "chmod 777 /",
    "diskpart", "cipher /w", "vssadmin delete",
)
#: клавиши, способные потерять данные или уйти из системы
DANGEROUS_KEYS = ("alt+f4", "ctrl+alt+delete", "win+l", "meta+l")


def stop_flag_path() -> Path:
    """Файл-флаг Emergency Stop (создание его извне останавливает агента)."""
    base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
    return Path(base) / "Fluxion" / "gui_agent.stop"


class SafetyManager:
    """Ворота перед каждым действием: текстовые запреты + emergency stop.

    ``allowed_tasks`` — необязательный whitelist: если задан, клики и ввод
    разрешены только на элементах, чей текст упоминает его слова (страховка
    от действий VLM «не по теме»).
    """

    def __init__(self, emergency_stop: threading.Event | None = None,
                 allowed_tasks: tuple[str, ...] = ()) -> None:
        self.emergency_stop = emergency_stop or threading.Event()
        self.allowed_tasks = tuple(w.lower() for w in allowed_tasks if w.strip())

    # ── emergency stop ────────────────────────────────────────────────

    def trigger_stop(self) -> None:
        """Немедленно остановить цикл: поднять флаг и положить файл-маркер."""
        self.emergency_stop.set()
        try:
            stop_flag_path().parent.mkdir(parents=True, exist_ok=True)
            stop_flag_path().write_text("stop", encoding="ascii")
        except OSError:
            pass  # флаг в памяти уже работает; файл — доп. канал для внешних процессов

    def clear_stop(self) -> None:
        """Снять остановку (файл-флаг тоже удаляется)."""
        self.emergency_stop.clear()
        try:
            stop_flag_path().unlink(missing_ok=True)
        except OSError:
            pass

    def stop_requested(self) -> bool:
        """Остановка: флаг в памяти ИЛИ файл-флаг (его мог создать кто-то другой)."""
        if self.emergency_stop.is_set():
            return True
        try:
            return stop_flag_path().exists()
        except OSError:
            return False

    # ── правила ───────────────────────────────────────────────────────

    def is_action_safe(self, action: str, target: str = "", text: str = "", key: str = "") -> bool:
        """Разрешено ли действие. ``action`` — click/type/scroll/wait/done/fail.

        Оценка консервативная: сомнительное — запрещено; причина нарушения
        логируется методом ``last_violation`` (для события в UI).
        """
        self.last_violation = ""
        if self.stop_requested():
            self.last_violation = "Emergency stop активен"
            return False
        action = (action or "").strip().lower()
        if action in ("wait", "done", "fail"):
            return True
        target_l = (target or "").strip().lower()
        text_l = (text or "").strip().lower()
        key_l = (key or "").strip().lower()

        if action == "click":
            if self._dangerous_click(target_l):
                return False
            if self.allowed_tasks and target_l and not self._matches_task(target_l):
                self.last_violation = f"«{target}» не относится к задаче"
                return False
            return True
        if action == "type":
            if self._dangerous_input(text_l):
                return False
            if self.allowed_tasks and target_l and not self._matches_task(target_l):
                self.last_violation = f"поле «{target}» не относится к задаче"
                return False
            return True
        if action == "scroll":
            return True
        if action == "key":
            if is_dangerous_key(key_l):
                self.last_violation = f"клавиша «{key_l}» — выход из системы или потеря данных"
                return False
            return True
        self.last_violation = f"неизвестное действие «{action}»"
        return False

    def _dangerous_click(self, target_lower: str) -> bool:
        for word in DANGEROUS_CLICKS:
            if word in target_lower:
                self.last_violation = f"клик по «{target_lower}» — деструктивное действие"
                return True
        return False

    def _dangerous_input(self, text_lower: str) -> bool:
        for marker in DANGEROUS_INPUTS:
            if marker in text_lower:
                self.last_violation = f"ввод «{text_lower[:60]}…» — деструктивная команда"
                return True
        return False

    def _matches_task(self, target_lower: str) -> bool:
        """Хотя бы одно слово задачи видно в цели — действие по теме."""
        return any(word in target_lower for word in self.allowed_tasks if len(word) >= 3)


def is_dangerous_key(key: str) -> bool:
    """Клавиша из запретного списка (alt+f4, win+l…) — исполнителю не передавать."""
    return (key or "").strip().lower() in DANGEROUS_KEYS


__all__ = [
    "DANGEROUS_CLICKS",
    "DANGEROUS_INPUTS",
    "DANGEROUS_KEYS",
    "SafetyManager",
    "is_dangerous_key",
    "stop_flag_path",
]
