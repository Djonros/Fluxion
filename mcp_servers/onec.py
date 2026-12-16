"""MCP-сервер 1С: чтение справочников и документов через OData REST.

Адрес: http://<сервер>/<база>/odata/standard.odata/ с логином и паролем
(или пустыми для доменной аутентификации). Логин/пароль Fluxion хранит в
диспетчере учётных данных Windows; без них — Windows-аутентификация.
Сущности OData: Catalog_<Имя>, Document_<Имя> — имена как в 1С (латиница).
"""
from __future__ import annotations

import base64
import json
import os
import urllib.error
import urllib.parse
import urllib.request

from .base import OUTPUT_LIMIT, Tool, ToolError, serve

NAME = "onec"
VERSION = "1.0.0"
TIMEOUT = 30
ENTITY = ("Catalog_", "Document_", "InformationRegister_", "AccumulationRegister_",
          "ChartOfAccounts_", "ExchangePlan_", "Task_", "BusinessProcess_")


def _base() -> str:
    base = os.environ.get("ONEC_ODATA", "").strip().rstrip("/")
    if not base:
        raise ToolError(
            "Адрес OData не задан. В настройках приложения укажите его — "
            "Fluxion спросит и сохранит логин/пароль в диспетчере учётных данных Windows.")
    if not base.lower().startswith(("http://", "https://")):
        raise ToolError("адрес должен начинаться с http:// или https://")
    if not base.endswith("odata/standard.odata"):
        base += "/odata/standard.odata"
    return base


def _auth_header() -> dict:
    user = os.environ.get("ONEC_USER", "").strip()
    password = os.environ.get("ONEC_PASSWORD", "").strip()
    if user:
        token = base64.b64encode(f"{user}:{password}".encode("utf-8")).decode("ascii")
        return {"Authorization": "Basic " + token}
    return {}  # доменная аутентификация Windows


def _call(entity: str, query: str = "") -> dict:
    url = f"{_base()}/{urllib.parse.quote(entity)}" + (f"?{query}" if query else "")
    request = urllib.request.Request(url, headers={"Accept": "application/json;odata=nometadata",
                                                   **_auth_header()})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as resp:
            payload = json.loads(resp.read().decode("utf-8", "replace"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")[:300]
        words = {401: "неверный логин или пароль", 404: "нет такой сущности (проверьте имя Catalog_/Document_)",
                 400: "1С отвергла запрос"}
        raise ToolError(f"1С ответила {exc.code}: {words.get(exc.code, '')} {detail}") from None
    except (urllib.error.URLError, OSError) as exc:
        raise ToolError(f"сервер 1С не отвечает: {exc}") from exc
    return payload if isinstance(payload, dict) else {"value": []}


def _fmt(value) -> str:
    if isinstance(value, bool):
        return "да" if value else "нет"
    if value in (None, ""):
        return ""
    return str(value)


def odata_entities(prefix: str = "Catalog") -> str:
    """Какие сущности есть в базе 1С: список имён для Catalog_/Document_/…."""
    import re

    request = urllib.request.Request(_base() + "/$metadata", headers=_auth_header())
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT) as resp:
            text = resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        raise ToolError(f"1С ответила {exc.code} на $metadata — вероятно, OData выключен в базе") from None
    except (urllib.error.URLError, OSError) as exc:
        raise ToolError(f"сервер 1С не отвечает: {exc}") from exc
    names = sorted(set(re.findall(r'EntitySet Name="([^"]+)"', text)))
    if prefix.strip():
        names = [n for n in names if n.lower().startswith(prefix.strip().lower())]
    if not names:
        return "Сущности не найдены — возможно, OData выключен в базе (Конфигуратор → свойства → публикация)"
    head, tail = names[:40], names[40:]
    return _out("\n".join(head) + (f"\n… и ещё {len(tail)}" if tail else ""))


def odata_list(entity: str, query: str = "", limit: int = 10) -> str:
    """Список записей сущности 1С (Catalog_Клиенты, Document_Заказ и т.п.)."""
    if not entity.strip():
        raise ToolError("укажите сущность, например Catalog_Клиенты или Document_ЗаказКлиенту")
    params: list[str] = ["$top=" + str(max(1, min(int(limit), 50))), "$format=json"]
    if query.strip():
        params.append("$filter=" + urllib.parse.quote(f"contains(Description, '{query.strip().strip(chr(39))}')"))
    payload = _call(entity.strip(), "&".join(params))
    rows = [r for r in payload.get("value") or [] if isinstance(r, dict)]
    if not rows:
        return _out(f"Записей нет ({entity})" + (f" по «{query.strip()}»" if query.strip() else ""))
    lines = [f"{entity}: записей {len(rows)}"]
    for row in rows:
        title = row.get("Description") or "запись"
        extra = " | ".join(f"{k}: {_fmt(v)}" for k, v in row.items()
                           if k != "Description" and v not in (None, ""))[:200]
        lines.append(f"- {title} [Ref_Key {row.get('Ref_Key', '?')}]"
                     + (f" ({extra})" if extra else ""))
    return _out("\n".join(lines))


def odata_get(entity: str, ref_key: str) -> str:
    """Одна запись 1С по её Ref_Key (GUID из списка)."""
    if not ref_key.strip():
        raise ToolError("нужен Ref_Key записи (GUID, виден в odata_list)")
    payload = _call(entity.strip(), "$filter=" + urllib.parse.quote(f"Ref_Key eq {ref_key.strip()}") + "&$format=json")
    rows = [r for r in payload.get("value") or [] if isinstance(r, dict)]
    if not rows:
        return _out("Запись не найдена")
    row = rows[0]
    lines = [f"{entity} {row.get('Description') or ref_key}:"]
    for key, value in list(row.items())[:20]:
        if value not in (None, "") and key != "Ref_Key":
            lines.append(f"- {key}: {_fmt(value)}")
    return _out("\n".join(lines))


def _out(text: str) -> str:
    if len(text) > OUTPUT_LIMIT:
        text = text[:OUTPUT_LIMIT] + "\n… (обрезано)"
    return text


TOOLS = [
    Tool("onec_entities", "Какие сущности есть в базе 1С (имена для Catalog_/Document_/…)", odata_entities,
         {"type": "object", "properties": {
             "prefix": {"type": "string", "description": "начало имени: Catalog, Document…"}}}, read_only=True),
    Tool("onec_list", "Список записей сущности 1С: справочники и документы", odata_list,
         {"type": "object", "properties": {
             "entity": {"type": "string", "description": "например Catalog_Клиенты или Document_ЗаказКлиенту"},
             "query": {"type": "string", "description": "поиск по наименованию"},
             "limit": {"type": "integer", "description": "сколько записей, по умолчанию 10"}},
          "required": ["entity"]}, read_only=True),
    Tool("onec_get", "Запись 1С по Ref_Key со всеми полями", odata_get,
         {"type": "object", "properties": {
             "entity": {"type": "string"},
             "ref_key": {"type": "string", "description": "GUID записи"}},
          "required": ["entity", "ref_key"]}, read_only=True),
]


def main() -> None:
    serve(NAME, VERSION, TOOLS)


if __name__ == "__main__":
    main()
