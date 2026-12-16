"""Встроенные MCP-серверы приложений (Битрикс24, 1С, КОМПАС-3D, AutoCAD) и их Pro-гейт."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent))

from assistant import apps as app_kinds
from assistant.mcp import McpServer
from mcp_servers import base

SERVERS = ["bitrix24", "onec", "kompas3d", "autocad"]


# ── каркас протокола ──────────────────────────────────────────────────────

def _serve(tools, messages):
    """Прогоняет сообщения через serve() с подменёнными stdin/stdout."""
    import io

    stdin, stdout = io.StringIO(), io.StringIO()
    for message in messages:
        stdin.write(json.dumps(message, ensure_ascii=False) + "\n")
    stdin.seek(0)
    original = (sys.stdin, sys.stdout)
    sys.stdin, sys.stdout = stdin, stdout
    try:
        base.serve("test", "1.0.0", tools)
    finally:
        sys.stdin, sys.stdout = original
    return [json.loads(line) for line in stdout.getvalue().splitlines()]


def _tool(name="demo", read_only=False):
    import io

    def handler(text: str = "") -> str:
        if not text:
            raise base.ToolError("текст пуст")
        return f"эхо {text}"

    return base.Tool(name, "тестовый инструмент", handler,
                     {"type": "object", "properties": {"text": {"type": "string"}}}, read_only)


def test_initialize_and_tools_list():
    messages = [
        {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "x"}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {}},
        {"jsonrpc": "2.0", "method": "notifications/initialized"},  # без id: ответа нет
    ]
    out = _serve([_tool(read_only=True)], messages)
    assert len(out) == 2
    assert out[0]["result"]["serverInfo"]["name"] == "test"
    tool = out[1]["result"]["tools"][0]
    assert tool["name"] == "demo" and tool["annotations"]["readOnlyHint"] is True


def test_tool_call_and_errors():
    messages = [
        {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": "demo", "arguments": {"text": "привет"}}},
        {"jsonrpc": "2.0", "id": 2, "method": "tools/call", "params": {"name": "demo", "arguments": {}}},
        {"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "нет", "arguments": {}}},
        {"jsonrpc": "2.0", "id": 4, "method": "tools/call", "params": {"name": "demo", "arguments": {"текст": "x"}}},
    ]
    out = _serve([_tool()], messages)
    assert out[0]["result"]["content"][0]["text"] == "эхо привет"
    assert out[1]["result"].get("isError") and "пуст" in out[1]["result"]["content"][0]["text"]
    assert out[2]["result"].get("isError") and "нет инструмента" in out[2]["result"]["content"][0]["text"]
    assert out[3]["result"].get("isError") and "неверные аргументы" in out[3]["result"]["content"][0]["text"]


def test_unknown_method_and_bad_json():
    out = _serve([], [
        {"jsonrpc": "2.0", "id": 1, "method": "resources/list", "params": {}},
        {"jsonrpc": "2.0", "id": 2, "method": "ping", "params": {}},
    ])
    assert "error" in out[0]["result"]
    assert out[1]["result"] == {}


# ── серверы как процессы: initialize + tools/list ─────────────────────────

@pytest.mark.parametrize("name", SERVERS)
def test_server_process_protocol(name):
    env = {"PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1"}
    with McpServer(sys.executable, ["-m", f"mcp_servers.{name}"], env, name=name) as server:
        tools = server.tools()
    assert tools, f"{name}: пустой tools/list"
    names = {t.name for t in tools}
    assert names <= {"b24_crm_search", "b24_crm_get", "b24_task_list", "b24_task_add",
                     "onec_entities", "onec_list", "onec_get",
                     "kompas_build", "kompas_mass", "acad_info", "acad_texts", "acad_check"}
    assert all(len(t.description) > 5 for t in tools)


# ── инструменты Битрикс24/1С с подменой HTTP ──────────────────────────────

class _FakeResp:
    def __init__(self, payload, status=200):
        self._payload, self.status = payload, status

    def read(self):
        if isinstance(self._payload, bytes):
            return self._payload
        return json.dumps(self._payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def test_bitrix_search(monkeypatch):
    from mcp_servers import bitrix24

    monkeypatch.setenv("B24_WEBHOOK", "https://portal.bitrix24.ru/rest/1/abc/")
    seen = {}

    def fake_urlopen(request, timeout):
        seen["url"] = request.full_url
        seen["body"] = json.loads(request.data.decode())
        return _FakeResp({"result": [{"ID": "5", "TITLE": "ООО Ромашка", "OPPORTUNITY": 1000}]})

    monkeypatch.setattr(bitrix24.urllib.request, "urlopen", fake_urlopen)
    text = bitrix24.crm_search("lead", "Ромашка")
    assert "crm.lead.list.json" in seen["url"]
    assert "%FIND" in seen["body"]["filter"] or "%FIND" in list(seen["body"]["filter"])
    assert "Ромашка" in text and "#5" in text


def test_bitrix_no_webhook_is_tool_error():
    from mcp_servers import bitrix24

    with pytest.raises(base.ToolError, match="вебхук"):
        bitrix24.crm_search("lead")
    with pytest.raises(base.ToolError, match="тип"):
        bitrix24.crm_search("товар")


def test_bitrix_api_error(monkeypatch):
    from mcp_servers import bitrix24

    monkeypatch.setenv("B24_WEBHOOK", "https://portal/rest/1/x/")
    monkeypatch.setattr(bitrix24.urllib.request, "urlopen",
                        lambda *a, **k: _FakeResp({"error": "QUERY_LIMIT", "error_description": "слишком часто"}))
    with pytest.raises(base.ToolError, match="QUERY_LIMIT"):
        bitrix24.crm_search("deal")


def test_onec_list_and_entities(monkeypatch):
    from mcp_servers import onec

    monkeypatch.setenv("ONEC_ODATA", "http://srv/demo")
    monkeypatch.setenv("ONEC_USER", "ivanov")
    monkeypatch.setenv("ONEC_PASSWORD", "secret")
    seen = {}

    def fake_urlopen(request, timeout):
        seen["url"] = request.full_url
        seen["auth"] = request.headers.get("Authorization")
        return _FakeResp({"value": [
            {"Ref_Key": "aaa-bbb", "Description": "ООО Вымпел", "ИНН": "1234"},
            {"Ref_Key": "ccc", "Description": "ООО Флагман"},
        ]})

    monkeypatch.setattr(onec.urllib.request, "urlopen", fake_urlopen)
    text = onec.odata_list("Catalog_Контрагенты", "Вымпел")
    assert "odata/standard.odata/Catalog_%D0%9A%D0%BE%D0%BD%D1%82%D1%80%D0%B0%D0%B3%D0%B5%D0%BD%D1%82%D1%8B" in seen["url"]
    assert "Basic" in seen["auth"]
    assert "Вымпел" in text and "aaa-bbb" in text

    metadata = _FakeResp('<EntitySet Name="Catalog_Контрагенты"/><EntitySet Name="Document_Заказ"/>'.encode("utf-8"))
    monkeypatch.setattr(onec.urllib.request, "urlopen", lambda *a, **k: metadata)
    text = onec.odata_entities("")
    assert "Catalog_Контрагенты" in text and "Document_Заказ" in text
    catalog_only = onec.odata_entities("Catalog")
    assert "Catalog_Контрагенты" in catalog_only and "Document_" not in catalog_only


def test_onec_wrong_login(monkeypatch):
    from mcp_servers import onec

    import urllib.error

    monkeypatch.setenv("ONEC_ODATA", "http://srv/demo")
    monkeypatch.setattr(onec.urllib.request, "urlopen",
                        lambda *a, **k: (_ for _ in ()).throw(urllib.error.HTTPError("u", 401, "x", {}, io.BytesIO(b""))))
    with pytest.raises(base.ToolError, match="логин"):
        onec.odata_list("Catalog_x")


import io  # noqa: E402  (нужен тестам выше)


# ── Pro-гейт и пресеты ────────────────────────────────────────────────────

def _app(**kwargs):
    base = {"id": "b24", "name": "Битрикс24 (Pro)", "kind": "mcp", "enabled": True,
            "command": "{self}", "args": ["--mcp-server", "bitrix24"], "pro": True}
    base.update(kwargs)
    return base


def test_pro_apps_hidden_without_license(monkeypatch):
    monkeypatch.setattr(app_kinds, "_pro_apps_enabled", lambda: False)
    apps = app_kinds.Apps([_app(), {"id": "files", "name": "Файлы", "kind": "cli", "command": "x.exe"}])
    assert [a["id"] for a in apps.apps] == ["files"]


def test_pro_apps_shown_with_license(monkeypatch):
    monkeypatch.setattr(app_kinds, "_pro_apps_enabled", lambda: True)
    apps = app_kinds.Apps([_app()])
    assert [a["id"] for a in apps.apps] == ["b24"]


def test_mcp_argv_frozen_and_sources(monkeypatch):
    app = _app()
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", "C:\\Fluxion\\Fluxion.exe", raising=False)
    assert app_kinds.mcp_argv(app) == ["C:\\Fluxion\\Fluxion.exe", "--mcp-server", "bitrix24"]
    monkeypatch.setattr(sys, "frozen", False, raising=False)
    argv = app_kinds.mcp_argv(app)
    assert argv[0] == sys.executable and argv[1:3] == ["-m", "mcp_servers.bitrix24"]


def test_builtin_server_name():
    assert app_kinds._builtin_server_name(_app()) == "bitrix24"
    assert app_kinds._builtin_server_name({"command": "npx", "args": ["-y", "x"]}) == ""


def test_pro_presets_in_catalog():
    pro = [p for p in app_kinds.PRESETS if p.get("pro")]
    assert len(pro) == 4
    assert all(p["kind"] == "mcp" and p["command"] == "{self}" for p in pro)
    assert all("--mcp-server" in p["args"] for p in pro)
    names = {p["name"] for p in pro}
    assert names == {"Битрикс24 (Pro)", "1С (Pro)", "КОМПАС-3D (Pro)", "AutoCAD (Pro)"}


def test_free_presets_not_pro():
    free = [p for p in app_kinds.PRESETS if not p.get("pro")]
    assert len(free) == 7 and all(not p.get("pro") for p in free)


# ── фича лицензии ─────────────────────────────────────────────────────────

def test_mcp_apps_is_a_pro_feature():
    from licensing import PRO_FEATURES

    assert app_kinds.PRO_FEATURE in PRO_FEATURES


# ── диспетчер --mcp-server в точке входа ──────────────────────────────────

def test_entrypoint_dispatches_mcp_servers(monkeypatch, tmp_path):
    import run_desktop_browser

    called = {}
    monkeypatch.setattr(run_desktop_browser, "MCP_SERVERS", {"bitrix24"})
    monkeypatch.setattr("mcp_servers.run", lambda name: called.setdefault("name", name) and 0)
    argv = [sys.executable, "--mcp-server", "bitrix24"]
    monkeypatch.setattr(sys, "argv", argv)
    assert run_desktop_browser._run_mcp_server("bitrix24") == 0
    assert called["name"] == "bitrix24"
    assert run_desktop_browser._run_mcp_server("нет") == 2


def test_entrypoint_server_list():
    import run_desktop_browser

    assert set(run_desktop_browser.MCP_SERVERS) == {"bitrix24", "onec", "kompas3d", "autocad"}
