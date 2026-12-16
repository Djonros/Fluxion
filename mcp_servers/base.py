"""Каркас stdio MCP-сервера: JSON-RPC 2.0 по строкам stdin/stdout, UTF-8.

Только стандартная библиотека. Сервер отвечает на initialize, ping,
tools/list и tools/call; каждый инструмент — функция с схемой аргументов.
Ошибки инструментов уходят клиенту текстом с isError, а не роняют сервер.
"""
from __future__ import annotations

import json
import sys
import traceback
from dataclasses import dataclass, field

PROTOCOL = "2025-06-18"
OUTPUT_LIMIT = 12000


class ToolError(RuntimeError):
    """Ошибка инструмента, показываемая помощнику как есть."""


@dataclass
class Tool:
    name: str
    description: str
    handler: object
    schema: dict = field(default_factory=lambda: {"type": "object", "properties": {}})
    read_only: bool = False


def text_result(text: str, is_error: bool = False) -> dict:
    text = str(text)
    if len(text) > OUTPUT_LIMIT:
        text = text[:OUTPUT_LIMIT] + f"\n… (обрезано, всего {len(text)} символов)"
    out = {"content": [{"type": "text", "text": text}]}
    if is_error:
        out["isError"] = True
    return out


def serve(name: str, version: str, tools: list[Tool]) -> None:
    """Цикл запросов: читает stdin построчно, отвечает JSON-строками."""
    for raw in sys.stdin:
        raw = raw.strip()
        if not raw:
            continue
        try:
            msg = json.loads(raw)
        except ValueError:
            continue
        if not isinstance(msg, dict) or "id" not in msg:
            continue  # уведомление или мусор: ответа не требует
        method = str(msg.get("method") or "")
        params = msg.get("params") or {}
        result = _dispatch(name, version, tools, method, params)
        _write({"jsonrpc": "2.0", "id": msg["id"], "result": result})


def _dispatch(name: str, version: str, tools: list[Tool], method: str, params: dict) -> dict:
    if method == "initialize":
        return {
            "protocolVersion": params.get("protocolVersion") or PROTOCOL,
            "capabilities": {"tools": {}},
            "serverInfo": {"name": name, "version": version},
        }
    if method == "ping":
        return {}
    if method == "tools/list":
        return {"tools": [
            {"name": t.name, "description": t.description,
             "inputSchema": t.schema,
             "annotations": {"readOnlyHint": t.read_only}}
            for t in tools
        ]}
    if method == "tools/call":
        tool = next((t for t in tools if t.name == params.get("name")), None)
        if tool is None:
            return text_result(f"нет инструмента «{params.get('name')}»", is_error=True)
        args = params.get("arguments") or {}
        try:
            result = tool.handler(**args) if isinstance(args, dict) else None
        except ToolError as exc:
            return text_result(str(exc), is_error=True)
        except TypeError as exc:
            return text_result(f"неверные аргументы: {exc}", is_error=True)
        except Exception:
            return text_result("ошибка инструмента: " + traceback.format_exc(limit=3), is_error=True)
        if not isinstance(result, dict):
            result = text_result("(пустой ответ)" if result is None else str(result))
        return result
    return {"error": {"code": -32601, "message": f"метод {method} не поддерживается"}}


def _write(message: dict) -> None:
    sys.stdout.write(json.dumps(message, ensure_ascii=False) + "\n")
    sys.stdout.flush()
