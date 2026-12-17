"""Pro trial: a few file edits by the agent without a licence.

The state lives in a small JSON file ``{"device": ..., "remaining": ...}``.
The first consumed edit binds the trial to this machine; a state file carried
over from another machine counts as spent.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from .fingerprint import device_code

TRIAL_WRITES = 3
TRIAL_GUI_RUNS = 3


def trial_path() -> Path:
    """Return the state file: %APPDATA%/Fluxion when frozen, ``data/`` from sources."""
    if getattr(sys, "frozen", False):
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        return Path(base) / "Fluxion" / "trial.json"
    return Path(__file__).resolve().parents[1] / "data" / "trial.json"


def _load() -> dict | None:
    """Return the trial state; None when the file is absent or unreadable.

    None (нет файла) — машина новая, лимит полный; пустой dict (файл есть, но
    не читается) — состояние испорчено, попытки не восстанавливаем.
    """
    path = trial_path()
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError, TypeError, AttributeError):
        return {}


def _remaining(kind: str, limit: int) -> int:
    state = _load()
    if state is None:      # файла нет: свежая машина, полный лимит
        return limit
    if not state:          # файл есть, но не читается: попытки не восстанавливаем
        return 0
    device = state.get("device")
    if device is not None and device != device_code():
        return 0
    try:
        # ключа может не быть: счётчик другого вида ещё не тратился — полный лимит
        remaining = int(state.get(kind, limit))
    except (TypeError, ValueError):
        return 0
    return max(0, min(remaining, limit))


def _consume(kind: str, limit: int) -> bool:
    remaining = _remaining(kind, limit)
    if remaining <= 0:
        return False
    path = trial_path()
    state = _load() or {}          # нет файла → стартуем с чистого состояния
    state["device"] = device_code()
    state[kind] = remaining - 1
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(state), encoding="utf-8")
    except OSError:
        return False
    return True


def trial_remaining() -> int:
    """Return how many trial edits are left on this machine."""
    return _remaining("remaining", TRIAL_WRITES)


def trial_consume() -> bool:
    """Spend one trial edit; return False when none is left or it cannot be saved."""
    return _consume("remaining", TRIAL_WRITES)


def gui_trial_remaining() -> int:
    """Сколько пробных запусков GUI-агента осталось на этой машине."""
    return _remaining("gui_runs", TRIAL_GUI_RUNS)


def gui_trial_consume() -> bool:
    """Потратить один пробный запуск GUI-агента."""
    return _consume("gui_runs", TRIAL_GUI_RUNS)


def trial_reset() -> None:
    """Restore the full trial by removing the state file."""
    try:
        trial_path().unlink()
    except FileNotFoundError:
        pass
