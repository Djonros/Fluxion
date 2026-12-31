"""Инструмент агента create_document: DOCX/XLSX/DXF по JSON-спеке, whitelist."""
import json

import pytest
from pathlib import Path

pytest.importorskip("docx")
pytest.importorskip("openpyxl")
pytest.importorskip("ezdxf")

from tools.fs_util import output_dirs_from_settings


def _agent(tmp_path, allow_write=True):
    """Агент с корнем в tmp_path и whitelist'ом этого tmp_path."""
    from orchestrator.agent import CodingAgent

    class _B:
        model = "fake"

        def stream(self, messages, gen=None):
            yield "ok"

    agent = CodingAgent(
        backend=_B(), project_root=str(tmp_path),
        allow_write=allow_write, allow_exec=False, git_enabled=False,
        verify_after_write=False,
    )

    class _Tools:
        output_dirs = [str(tmp_path)]

    class _Settings:
        tools = _Tools()

    agent._output_dirs = output_dirs_from_settings(_Settings())
    return agent


def test_create_document_xlsx(tmp_path):
    agent = _agent(tmp_path)
    spec = {"sheets": [{"name": "ВР", "headers": ["A"], "rows": [[1]]}]}
    res = agent._dispatch_tool("create_document", json.dumps({
        "path": "out/веdomost.xlsx", "kind": "xlsx", "spec": spec,
    }))
    assert res.success, res.error
    assert (tmp_path / "out" / "веdomost.xlsx").exists()


def test_create_document_docx(tmp_path):
    agent = _agent(tmp_path)
    spec = {"title": "ПЗ", "sections": [{"num": "1", "title": "Общие",
                                         "paragraphs": ["Текст"], "tables": []}]}
    res = agent._dispatch_tool("create_document", json.dumps({
        "path": "пз.docx", "kind": "docx", "spec": spec,
    }))
    assert res.success, res.error
    assert "пз.docx" in res.output


def test_create_document_dxf(tmp_path):
    agent = _agent(tmp_path)
    res = agent._dispatch_tool("create_document", json.dumps({
        "path": "contour.dxf", "kind": "dxf",
        "spec": {"entities": [{"type": "line", "start": [0, 0], "end": [10, 0]}]},
    }))
    assert res.success, res.error


def test_create_document_outside_project_denied(tmp_path):
    """Путь вне корня проекта — отказ инструмента (без записи)."""
    agent = _agent(tmp_path)
    res = agent._dispatch_tool("create_document", json.dumps({
        "path": str(tmp_path.parent / "elsewhere.docx"), "kind": "docx",
        "spec": {"title": "x", "sections": []},
    }))
    assert not res.success


def test_create_document_bad_json(tmp_path):
    agent = _agent(tmp_path)
    res = agent._dispatch_tool("create_document", "не json")
    assert not res.success


def test_create_document_bad_kind(tmp_path):
    agent = _agent(tmp_path)
    res = agent._dispatch_tool("create_document", json.dumps({
        "path": "f.exe", "kind": "exe", "spec": {},
    }))
    assert not res.success


def test_create_document_needs_write(tmp_path):
    agent = _agent(tmp_path, allow_write=False)
    res = agent._dispatch_tool("create_document", json.dumps({
        "path": "a.docx", "kind": "docx", "spec": {"title": "x", "sections": []},
    }))
    assert not res.success and "Write operations disabled" in res.error


def test_create_document_listed_in_write_tools(tmp_path):
    agent = _agent(tmp_path, allow_write=True)
    names = agent.prompt_tool_names()
    assert "create_document" in names
    agent_ro = _agent(tmp_path, allow_write=False)
    assert "create_document" not in agent_ro.prompt_tool_names()
