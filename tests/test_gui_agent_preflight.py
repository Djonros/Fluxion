"""Preflight модели зрения: Ollama жива, нужный тег скачан, ошибки не бросаются."""
from __future__ import annotations

import httpx

from fluxion.gui_agent import preflight


class _Response:
    def __init__(self, payload: dict | None = None, status: int = 200):
        self.payload = payload or {}
        self.status_code = status

    def raise_for_status(self) -> None:
        if self.status_code >= 400:
            raise httpx.HTTPStatusError("bad status", request=None, response=None)

    def json(self) -> dict:
        return self.payload


def _tags(*names: str) -> dict:
    return {"models": [{"name": name, "model": name} for name in names]}


def test_preflight_ok_when_model_is_present(monkeypatch):
    seen = {}

    def fake_get(url, timeout):
        seen["url"] = url
        seen["timeout"] = timeout
        return _Response(_tags("llama3:8b", "qwen2.5vl:7b"))

    monkeypatch.setattr(preflight.httpx, "get", fake_get)
    status = preflight.check_vision_model("http://localhost:11434", "qwen2.5vl:7b")

    assert status.ok
    assert status.model == "qwen2.5vl:7b"
    assert "qwen2.5vl:7b" in status.detail
    assert "qwen2.5vl:7b" in status.available
    assert seen["url"] == "http://localhost:11434/api/tags"
    assert seen["timeout"] == 2.5


def test_preflight_matches_implicit_latest_tag(monkeypatch):
    monkeypatch.setattr(preflight.httpx, "get",
                        lambda *a, **k: _Response(_tags("qwen2.5vl:latest")))
    assert preflight.check_vision_model(model="qwen2.5vl").ok


def test_preflight_missing_model_explains_pull_command(monkeypatch):
    monkeypatch.setattr(preflight.httpx, "get",
                        lambda *a, **k: _Response(_tags("llama3:8b")))
    status = preflight.check_vision_model(model="qwen2.5vl:7b")

    assert not status.ok
    assert "ollama pull qwen2.5vl:7b" in status.detail
    assert status.available == ("llama3:8b",)


def test_preflight_empty_ollama_is_not_ok(monkeypatch):
    monkeypatch.setattr(preflight.httpx, "get", lambda *a, **k: _Response(_tags()))
    status = preflight.check_vision_model()

    assert not status.ok
    assert "ни одной модели" in status.detail
    assert status.available == ()


def test_preflight_connection_error_returns_status_instead_of_raising(monkeypatch):
    def refused(*args, **kwargs):
        raise httpx.ConnectError("connection refused")

    monkeypatch.setattr(preflight.httpx, "get", refused)
    status = preflight.check_vision_model("http://localhost:11434")

    assert not status.ok
    assert "Ollama не отвечает" in status.detail
    assert "connection refused" in status.detail


def test_preflight_bad_json_returns_status(monkeypatch):
    monkeypatch.setattr(preflight.httpx, "get",
                        lambda *a, **k: _Response({"models": "not-a-list"}))
    status = preflight.check_vision_model()

    assert not status.ok
    assert "ни одной модели" in status.detail


def test_app_checks_model_before_consuming_a_trial():
    """Регрессия: preflight обязан стоять до gui_trial_consume в меню агента."""
    import ast
    from pathlib import Path

    source = Path(__file__).resolve().parents[1] / "desktop_browser" / "app.py"
    tree = ast.parse(source.read_text(encoding="utf-8"))
    method = next(
        node for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name == "_open_gui_agent")

    def first_attr_call(attribute: str) -> int:
        lines = [
            node.lineno for node in ast.walk(method)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == attribute
        ]
        assert lines, f"в _open_gui_agent нет вызова .{attribute}()"
        return min(lines)

    def first_name_call(name: str) -> int:
        lines = [
            node.lineno for node in ast.walk(method)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id == name
        ]
        assert lines, f"в _open_gui_agent нет вызова {name}()"
        return min(lines)

    assert first_attr_call("check") < first_name_call("gui_trial_consume")


def test_default_model_matches_the_ollama_library_tag():
    # В библиотеке Ollama тег называется qwen2.5vl:7b (без дефиса).
    assert preflight.DEFAULT_MODEL == "qwen2.5vl:7b"
