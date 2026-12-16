"""MCP-сервер Битрикс24: CRM и задачи через входящие вебхуки.

Адрес вебхука: http(s)://<портал>/rest/<user_id>/<код>/ — Fluxion хранит его
в диспетчере учётных данных Windows (assistant.secrets), json его не содержит.
Инструменты: поиск и карточки лидов/сделок/контактов/компаний, задачи.
"""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request

from .base import OUTPUT_LIMIT, Tool, ToolError, serve

NAME = "bitrix24"
VERSION = "1.0.0"
TIMEOUT = 30


def _base() -> str:
    base = os.environ.get("B24_WEBHOOK", "").strip()
    if not base:
        raise ToolError(
            "Адрес вебхука не задан. В настройках приложения укажите его — "
            "Fluxion спросит и сохранит в диспетчере учётных данных Windows.")
    if not base.lower().startswith(("http://", "https://")):
        raise ToolError("адрес вебхука должен начинаться с http:// или https://")
    return base.rstrip("/")


def _call(method: str, params: dict | None = None) -> object:
    url = f"{_base()}/{method}.json"
    data = json.dumps(params or {}, ensure_ascii=False).encode("utf-8")
    request = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as resp:
            payload = json.loads(resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        try:
            payload = json.loads(exc.read().decode("utf-8", "replace"))
        except ValueError:
            raise ToolError(f"Битрикс ответил {exc.code}") from None
    except (urllib.error.URLError, OSError) as exc:
        raise ToolError(f"портал не отвечает: {exc}") from exc
    if not isinstance(payload, dict):
        raise ToolError("Битрикс вернул не объект")
    if "error" in payload:
        raise ToolError(f"Битрикс: {payload.get('error')}: {payload.get('error_description', '')}")
    return payload.get("result")


def _rows(value) -> list[dict]:
    if isinstance(value, dict):
        value = value.get("tasks") if "tasks" in value else value.get("contacts")
        if value is None and "commands" in value:
            value = value["commands"]
    if not isinstance(value, list):
        return []
    return [r for r in value if isinstance(r, dict)]


def _short(row: dict, fields: list[str]) -> str:
    parts = []
    for key in fields:
        value = row.get(key)
        if value in (None, "", [], "0"):
            continue
        if isinstance(value, list) and value and isinstance(value[0], list):
            value = " / ".join(v[1] for v in value if isinstance(v, list) and len(v) > 1)
        parts.append(f"{key}: {value}")
    return " | ".join(parts) or "(пусто)"


ENTITY = {
    "lead": ("crm.lead.list", "crm.lead.get", ["TITLE", "NAME", "SECOND_NAME", "COMMENTS",
                                               "STATUS_ID", "PHONE", "EMAIL", "SOURCE_ID", "ASSIGNED_BY_ID"]),
    "deal": ("crm.deal.list", "crm.deal.get", ["TITLE", "OPPORTUNITY", "CURRENCY_ID", "STAGE_ID",
                                               "COMMENTS", "CONTACT_ID", "COMPANY_ID", "CATEGORY_ID"]),
    "contact": ("crm.contact.list", "crm.contact.get", ["NAME", "SECOND_NAME", "PHOTO", "PHONE", "EMAIL", "COMMENTS"]),
    "company": ("crm.company.list", "crm.company.get", ["TITLE", "PHONE", "EMAIL", "WEB", "COMMENTS", "INDUSTRY"]),
}


def crm_search(entity: str, query: str = "", limit: int = 10) -> str:
    """Поиск по лидам/сделкам/контактам/компаниям Битрикс24."""
    if entity not in ENTITY:
        raise ToolError(f"тип должен быть одним из: {', '.join(ENTITY)}")
    list_method = ENTITY[entity][0]
    params: dict = {"select": ["ID", "TITLE", "NAME", "OPPORTUNITY", "PHONE", "EMAIL"], "order": {"ID": "DESC"}}
    if query.strip():
        params["filter"] = {"%" + ("FIND" if entity == "lead" else "TITLE" if entity == "deal"
                                   else "NAME" if entity == "contact" else "TITLE"): query.strip()}
    rows = _rows(_call(list_method, {**params, "start": 0}))[: max(1, min(int(limit), 20))]
    if not rows:
        return _out(f"Ничего не найдено ({entity})" + (f" по «{query.strip()}»" if query.strip() else ""))
    lines = [f"Найдено {len(rows)} ({entity}):"]
    for row in rows:
        title = row.get("TITLE") or row.get("NAME") or f"#{row.get('ID')}"
        lines.append(f"- #{row.get('ID')} {title} {_short(row, ['OPPORTUNITY', 'PHONE', 'EMAIL'])}")
    return _out("\n".join(lines))


def _out(text: str) -> str:
    if len(text) > OUTPUT_LIMIT:
        text = text[:OUTPUT_LIMIT] + "\n… (обрезано)"
    return text


def crm_get(entity: str, id: int) -> str:
    """Карточка лида/сделки/контакта/компании по номеру."""
    if entity not in ENTITY:
        raise ToolError(f"тип должен быть одним из: {', '.join(ENTITY)}")
    get_method, fields = ENTITY[entity][1], ENTITY[entity][2]
    row = _call(get_method, {"id": str(id)})
    if not isinstance(row, dict) or not row:
        return _out(f"#{id}: не найдено")
    return _out(f"# {row.get('ID', id)} — {row.get('TITLE') or row.get('NAME') or ''}\n" +
                "\n".join(f"- {_short(row, [f])}" for f in fields))


def task_list(days: int = 7, limit: int = 15) -> str:
    """Задачи Битрикс24: свежие, с ответственным и крайним сроком."""
    from datetime import datetime, timedelta, timezone

    since = datetime.now(timezone.utc) - timedelta(days=max(1, min(int(days), 90)))
    params = {
        "filter": {">CREATED_DATE": since.strftime("%Y-%m-%dT%H:%M:%S")},
        "select": ["ID", "TITLE", "STATUS", "PRIORITY", "DEADLINE", "RESPONSIBLE_ID", "CREATED_DATE"],
        "order": {"ID": "DESC"},
    }
    rows = _rows(_call("tasks.task.list", params))[: max(1, min(int(limit), 30))]
    if not rows:
        return _out(f"Задач за {days} дн. нет")
    lines = [f"Задач за {days} дн.: {len(rows)}"]
    for row in rows:
        task = row.get("task") if isinstance(row.get("task"), dict) else row
        lines.append(f"- #{task.get('id') or task.get('ID')} {task.get('title') or task.get('TITLE')} "
                     f"[статус {task.get('status') or task.get('STATUS')}]"
                     + (f" до {task.get('deadline') or task.get('DEADLINE')}" if task.get('deadline') or task.get('DEADLINE') else ""))
    return _out("\n".join(lines))


def task_add(title: str, description: str = "", deadline: str = "") -> str:
    """Создать задачу в Битрикс24 (после подтверждения пользователя)."""
    if not title.strip():
        raise ToolError("заголовок задачи пуст")
    fields: dict = {"TITLE": title.strip()}
    if description.strip():
        fields["DESCRIPTION"] = description.strip()
    if deadline.strip():
        fields["DEADLINE"] = deadline.strip()
    result = _call("tasks.task.add", {"fields": fields})
    task = result.get("task") if isinstance(result, dict) else None
    task_id = (task or {}).get("id") if isinstance(task, dict) else None
    return _out(f"Задача создана #{task_id}" if task_id else f"Задача создана: {result}")


TOOLS = [
    Tool("b24_crm_search", "Поиск по лидам, сделкам, контактам или компаниям Битрикс24", crm_search,
         {"type": "object", "properties": {
             "entity": {"type": "string", "enum": list(ENTITY), "description": "что искать"},
             "query": {"type": "string", "description": "текст: название, имя"},
             "limit": {"type": "integer", "description": "сколько записей, по умолчанию 10"}},
          "required": ["entity"]}, read_only=True),
    Tool("b24_crm_get", "Карточка лида/сделки/контакта/компании по номеру", crm_get,
         {"type": "object", "properties": {
             "entity": {"type": "string", "enum": list(ENTITY)},
             "id": {"type": "integer", "description": "номер в Битрикс24"}},
          "required": ["entity", "id"]}, read_only=True),
    Tool("b24_task_list", "Свежие задачи Битрикс24", task_list,
         {"type": "object", "properties": {
             "days": {"type": "integer", "description": "за сколько дней, по умолчанию 7"},
             "limit": {"type": "integer", "description": "сколько задач, по умолчанию 15"}}}, read_only=True),
    Tool("b24_task_add", "Создать задачу в Битрикс24", task_add,
         {"type": "object", "properties": {
             "title": {"type": "string", "description": "название"},
             "description": {"type": "string", "description": "описание"},
             "deadline": {"type": "string", "description": "крайний срок, ГГГГ-ММ-ДДTЧЧ:ММ:SS"}},
          "required": ["title"]}),
]


def main() -> None:
    serve(NAME, VERSION, TOOLS)


if __name__ == "__main__":
    main()
