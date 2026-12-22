"""Мост «телефон → агенты Fluxion»: статус, остановка, одобрение действий.

Телефон опрашивает ``GET /v1/agents`` (один вызов отдаёт и состояние GUI-агента,
и агента кода) и шлёт ``POST /v1/agents/approve`` / ``/v1/agents/stop``.
Хендлеры делегируют в окно (главный поток Qt), как PhoneHost для событий.

Безопасность: тот же Bearer-код сопряжения, что у всего phone-сервера; одобрение
действия с телефона равносильно нажатию «Да» в окне.
"""
from __future__ import annotations

import threading


class AgentBridge:
    """Хендлеры phone-сервера, делегирующие в окно. Потокобезопасно (Qt queued)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        # слоты, которые окно заполняет при старте агентов:
        self.status_provider = None    # () -> dict
        self.stop_provider = None      # () -> dict
        self.approve_provider = None   # (action_id, approve, reason) -> dict

    def register(self, status_provider, stop_provider, approve_provider) -> None:
        with self._lock:
            self.status_provider = status_provider
            self.stop_provider = stop_provider
            self.approve_provider = approve_provider

    def unregister(self) -> None:
        with self._lock:
            self.status_provider = None
            self.stop_provider = None
            self.approve_provider = None

    def status(self) -> dict:
        with self._lock:
            provider = self.status_provider
        if provider is None:
            return {"available": False, "reason": "Агенты не запущены"}
        try:
            return provider()
        except Exception as exc:
            return {"available": False, "reason": str(exc)}

    def stop(self) -> dict:
        with self._lock:
            provider = self.stop_provider
        if provider is None:
            return {"available": False, "reason": "Агенты не запущены"}
        try:
            return provider()
        except Exception as exc:
            return {"available": False, "reason": str(exc)}

    def approve(self, action_id: str, approve: bool, reason: str = "") -> dict:
        with self._lock:
            provider = self.approve_provider
        if provider is None:
            return {"available": False, "reason": "Агенты не запущены"}
        try:
            return provider(action_id, approve, reason)
        except Exception as exc:
            return {"available": False, "reason": str(exc)}
