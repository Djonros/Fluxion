"""Мост «телефон → агенты»: маршруты phone-сервера и методы диалога GUI-агента."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from phone.agents import AgentBridge
from phone.server import Link, PhoneServer


# ── AgentBridge: делегирование и ошибки ──────────────────────────────────

def test_bridge_without_providers_says_not_available():
    bridge = AgentBridge()
    assert bridge.status() == {"available": False, "reason": "Агенты не запущены"}
    assert bridge.stop()["available"] is False
    assert bridge.approve("1", True)["available"] is False


def test_bridge_delegates_and_survives_exceptions():
    bridge = AgentBridge()
    bridge.register(
        lambda: {"available": True, "running": True},
        lambda: (_ for _ in ()).throw(RuntimeError("упало")),
        lambda action_id, approve, reason: {"available": True, "resolved": approve},
    )
    assert bridge.status()["running"] is True
    assert bridge.stop()["available"] is False and "упало" in bridge.stop()["reason"]
    assert bridge.approve("1", True)["resolved"] is True


def test_bridge_unregister():
    bridge = AgentBridge()
    bridge.register(lambda: {"available": True}, lambda: {}, lambda *_: {})
    bridge.unregister()
    assert bridge.status()["available"] is False


# ── маршруты phone-сервера ────────────────────────────────────────────────

class _FakeBridge:
    def __init__(self):
        self.status_data = {"available": True, "running": False, "goal": ""}
        self.stopped = False
        self.approvals: list[tuple[str, bool, str]] = []

    def status(self):
        return self.status_data

    def stop(self):
        self.stopped = True
        return {"available": True, "stopped": True}

    def approve(self, action_id, approve, reason=""):
        self.approvals.append((action_id, approve, reason))
        return {"available": True, "resolved": True, "approved": approve}


def _server(bridge):
    return PhoneServer("CODE1234", 0, None, lambda: None, agent_bridge=bridge)


def test_server_agents_routes_delegate_to_bridge(monkeypatch):
    """Маршруты /v1/agents*: через живой HTTP сервера на свободном порту."""
    import httpx

    bridge = _FakeBridge()
    server = _server(bridge)
    port = server.start()
    try:
        base = f"http://127.0.0.1:{port}"
        headers = {"Authorization": "Bearer CODE1234"}

        status = httpx.get(f"{base}/v1/agents", headers=headers, timeout=5).json()
        assert status["ok"] and status["agents"]["available"] is True

        stop = httpx.post(f"{base}/v1/agents/stop", headers=headers, json={}, timeout=5).json()
        assert stop["ok"] and stop["stopped"] is True and bridge.stopped

        approve = httpx.post(f"{base}/v1/agents/approve", headers=headers,
                             json={"action_id": "42", "approve": True}, timeout=5).json()
        assert approve["ok"] and approve["resolved"] is True
        assert bridge.approvals == [("42", True, "")]

        deny = httpx.post(f"{base}/v1/agents/approve", headers=headers,
                          json={"action_id": "42", "approve": False, "reason": "не надо"},
                          timeout=5).json()
        assert deny["ok"] and bridge.approvals[-1] == ("42", False, "не надо")

        wrong = httpx.get(f"{base}/v1/agents", headers={"Authorization": "Bearer NOPE"}, timeout=5)
        assert wrong.status_code == 401

        no_body = httpx.post(f"{base}/v1/agents/approve", headers=headers, timeout=5)
        assert no_body.status_code == 400  # одобрение без action_id и approve — некорректный запрос
    finally:
        server.stop()


# ── Link прокидывает bridge ──────────────────────────────────────────────

def test_link_passes_agent_bridge():
    cfg = {"code": "CODE1234", "port": 0}
    bridge = _FakeBridge()
    link = Link(cfg, "http://localhost:11434", lambda: None, agent_bridge=bridge)
    assert link.server.agent_bridge is bridge
    assert link.server.agents_status()["available"] is True


# ── методы диалога phone_* (без запуска агента) ──────────────────────────

def test_dialog_phone_methods_when_idle():
    pytest.importorskip("PySide6")
    import os

    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    os.environ.setdefault("FLUXION_DISABLE_WEBENGINE", "1")
    from PySide6.QtWidgets import QApplication

    QApplication.instance() or QApplication([])
    from desktop_browser.gui_agent_dialog import GuiAgentDialog

    dialog = GuiAgentDialog()
    status = dialog.phone_status()
    assert status["available"] is True and status["running"] is False
    assert status["pending_approval"] is None
    stop = dialog.phone_stop()
    assert stop["available"] is True and stop["stopped"] is False
    approve = dialog.phone_approve("1", True)
    assert approve["resolved"] is False  # нечего одобрять
    dialog.deleteLater()
