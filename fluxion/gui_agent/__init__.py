"""GUI-агент: локальный агент, управляющий интерфейсом Windows по задаче словами.

Цикл (agent_loop): захват экрана (mss, в памяти) → локальная VLM (Qwen2.5-VL
через Ollama) → pydantic-валидация действия → проверка безопасности
(SafetyManager: запреты + Emergency Stop) → исполнение (uiautomation, fallback
pyautogui по координатам) → событие для PySide6 → повтор до готовности.

Приватность: скриншоты не сохраняются на диск и не покидают машину — только
base64 в локальный Ollama.
"""
from fluxion.gui_agent.agent_loop import GuiTaskResult, run_gui_task
from fluxion.gui_agent.action_executor import ActionExecutor, ExecutionResult
from fluxion.gui_agent.safety_manager import SafetyManager
from fluxion.gui_agent.screen_capture import Screenshot, capture
from fluxion.gui_agent.vision_engine import (
    GuiAction,
    OllamaVisionBackend,
    ScriptedVisionBackend,
    VisionBackend,
    VisionError,
)

__all__ = [
    "ActionExecutor",
    "ExecutionResult",
    "GuiAction",
    "GuiTaskResult",
    "OllamaVisionBackend",
    "SafetyManager",
    "ScriptedVisionBackend",
    "Screenshot",
    "VisionBackend",
    "VisionError",
    "capture",
    "run_gui_task",
]
