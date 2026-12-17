"""Инструмент run_shell агента: shells (powershell/bash/wsl/cmd/auto), запреты,
подтверждение изменяющих команд, таймаут и лимит вывода (промпт пользователя)."""
from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from orchestrator.agent import (
    SHELL_ASK_PATTERNS,
    SHELL_BAN_PATTERNS,
    CodingAgent,
    ToolResult,
)


class _FakeBackend:
    supports_json_schema = False

    def generate(self, messages, gen=None):
        return ""


def _agent(**kwargs) -> CodingAgent:
    defaults = dict(backend=_FakeBackend(), project_root=".", allow_write=False,
                    allow_exec=True, shell_confirm=None, verify_after_write=False)
    defaults.update(kwargs)
    return CodingAgent(**defaults)


# ── выбор shell и запуск ──────────────────────────────────────────────────

def test_shell_argv_auto_and_explicit():
    if os.name == "nt":
        argv = CodingAgent._shell_argv("auto", "Get-Date")
        assert argv[0].lower().endswith(("powershell.exe", "pwsh"))
        assert "-NoProfile" in argv and "-NonInteractive" in argv and argv[-1] == "Get-Date"
    argv = CodingAgent._shell_argv("cmd", "echo x")
    assert argv is None or argv[-1] == "echo x"
    argv = CodingAgent._shell_argv("нет-такого", "x")
    assert argv is None


def test_run_shell_echo_and_exit_code():
    agent = _agent()
    command = "echo fluxion_shell_ok" if os.name != "nt" else "Write-Output fluxion_shell_ok"
    result = agent._tool_run_shell(command)
    assert result.success and "fluxion_shell_ok" in result.output

    bad = agent._tool_run_shell("Get-Content C:\\нет-такого-файла-все-равно-нет.txt")
    assert not bad.success and "Exit code" in bad.error


def test_run_shell_unknown_shell_is_a_clean_error():
    result = _agent()._tool_run_shell("echo x", "нет-такой-shell")
    assert not result.success and "не available" in result.error or "not available" in result.error \
        or "Shell" in result.error


def test_run_shell_disabled_without_allow_exec():
    result = _agent(allow_exec=False)._tool_run_shell("Get-Date")
    assert not result.success and "disabled" in result.error


# ── запреты (SHELL_BAN_PATTERNS) ──────────────────────────────────────────

@pytest.mark.parametrize("command", [
    "rm -rf /tmp/x",
    "rm -fr build",
    "Remove-Item C:\\x -Recurse -Force",
    "del /s /q C:\\temp",
    "format C:",
    "reg delete HKLM\\Software\\X",
    "shutdown /s /t 0",
    "shutdown -h now",
    "taskkill /f /im app.exe",
    "Stop-Process -Name x -Force",
    "chmod 777 /etc",
    "sudo rm -rf /",
    "dd if=/dev/zero of=/dev/sda",
    "Start-Process powershell -Verb RunAs",
])
def test_banned_commands_are_refused_without_confirmation(command):
    agent = _agent(shell_confirm=lambda c, s: True)  # даже «Да» не спасает: запрет выше подтверждения
    result = agent._tool_run_shell(command)
    assert not result.success
    assert "forbidden" in result.error or "Refused" in result.error


# ── подтверждение изменяющих команд ───────────────────────────────────────

@pytest.mark.parametrize("command", [
    "Remove-Item .\\build\\log.txt",
    "pip install requests",
    "git push origin main",
    "Move-Item a.txt b.txt",
    "winget install something",
    "npm install",
])
def test_changing_commands_ask_and_respect_the_answer(command):
    asked = []

    def confirm(cmd, shell):
        asked.append(cmd)
        return False

    result = _agent(shell_confirm=confirm)._tool_run_shell(command)
    assert asked and asked[0] == command
    assert not result.success and "did not allow" in result.error

    result = _agent(shell_confirm=lambda c, s: True)._tool_run_shell("Get-Date")
    assert result.success  # разрешение не мешает


def test_readonly_commands_do_not_ask():
    asked = []
    result = _agent(shell_confirm=lambda c, s: asked.append(c) or True)._tool_run_shell("Get-Date")
    assert result.success and asked == []


def test_ask_patterns_cover_the_prompt_list():
    joined = [p.pattern for p in SHELL_ASK_PATTERNS]
    for marker in ("pip\\s+(install", "git\\s+(push", "Remove-Item", "winget", "chmod"):
        assert any(marker in p for p in joined), marker


def test_ban_patterns_cover_the_prompt_list():
    joined = [p.pattern for p in SHELL_BAN_PATTERNS]
    for marker in ("rm\\s+", "del\\s+/[sq]", "format", "reg\\s+(delete", "shutdown",
                   "taskkill\\s+/f", "-Verb\\s+RunAs", "chmod\\s+777", "sudo\\s+rm"):
        assert any(marker in p for p in joined), marker


# ── таймаут и лимит вывода ────────────────────────────────────────────────

def test_output_is_truncated(monkeypatch):
    import orchestrator.agent as agent_module

    agent = _agent()
    command = "Write-Output ('x' * 100000)" if os.name == "nt" else "python3 -c \"print('x'*100000)\""
    result = agent._tool_run_shell(command)
    assert len(result.output) <= agent_module.SHELL_OUTPUT_LIMIT + 200
    assert "(truncated)" in result.output


def test_timeout_message(monkeypatch):
    import subprocess

    import orchestrator.agent as agent_module

    def hang(*a, **k):
        raise subprocess.TimeoutExpired(cmd="x", timeout=1)

    monkeypatch.setattr(agent_module.subprocess, "run", hang)
    result = _agent()._tool_run_shell("Start-Sleep 999")
    assert not result.success and "did not finish" in result.error


# ── регистрация в промптах и схемах ───────────────────────────────────────

def test_run_shell_is_in_prompts_and_schema():
    agent = _agent(allow_write=True)
    names = agent.prompt_tool_names()
    assert "run_shell" in names
    schema = agent.action_schema()
    variants = {v["properties"]["tool"]["const"] for v in schema["anyOf"]}
    assert "run_shell" in variants
    text_prompt = agent.system_prompt
    assert "run_shell" in text_prompt and "BatchMode" in text_prompt


def test_run_shell_not_offered_without_exec():
    agent = _agent(allow_exec=False)
    assert "run_shell" not in agent.prompt_tool_names()


def test_structured_call_maps_command_and_shell():
    agent = _agent()
    name, args, runner = agent._structured_call(
        {"tool": "run_shell", "command": "git log --oneline -5", "shell": "bash"})
    assert name == "run_shell" and args == "git log --oneline -5"
    assert callable(runner)
    # runner не должен упасть при подмене subprocess на фейк
    import subprocess as sp

    class R:
        returncode = 0
        stdout = "abc"
        stderr = ""

    monkeyed = {"run": lambda *a, **k: R()}
    real_run = sp.run
    sp.run = monkeyed["run"]
    try:
        result = runner()
    finally:
        sp.run = real_run
    assert result.success and "abc" in result.output
