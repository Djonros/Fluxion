"""GUI-агент: локальный агент, управляющий интерфейсом Windows по задаче словами.

Цикл (agent_loop): планировщик строит план по первому кадру → захват экрана
(mss, в памяти) → локальная VLM (Qwen2.5-VL через Ollama) выбирает действие →
pydantic-валидация → проверка безопасности (SafetyManager: запреты + Emergency
Stop) → исполнение (uiautomation, fallback pyautogui по координатам) → оценщик
проверяет «готово» по свежему кадру → событие для PySide6 → повтор.

Приватность: скриншоты не сохраняются на диск и не покидают машину — только
base64 в локальный Ollama.
"""
from fluxion.gui_agent.agent_loop import AgentEvent, GuiTaskResult, run_gui_task
from fluxion.gui_agent.action_executor import ActionExecutor, ExecutionResult
from fluxion.gui_agent.control import AgentControl, ApprovalRequest
from fluxion.gui_agent.planning import Assessment, Plan, PlanStep
from fluxion.gui_agent.preflight import ModelStatus, check_vision_model
from fluxion.gui_agent.safety_manager import SafetyManager
from fluxion.gui_agent.screen_capture import Screenshot, capture
from fluxion.gui_agent.vision_engine import (
    EmbeddedVisionBackend,
    GuiAction,
    OllamaVisionBackend,
    ScriptedVisionBackend,
    VisionBackend,
    VisionError,
)

__all__ = [
    "ActionExecutor",
    "AgentControl",
    "AgentEvent",
    "ApprovalRequest",
    "Assessment",
    "EmbeddedVisionBackend",
    "ExecutionResult",
    "GuiAction",
    "GuiTaskResult",
    "ModelStatus",
    "OllamaVisionBackend",
    "Plan",
    "PlanStep",
    "SafetyManager",
    "ScriptedVisionBackend",
    "Screenshot",
    "VisionBackend",
    "VisionError",
    "capture",
    "check_vision_model",
    "run_gui_task",
]
