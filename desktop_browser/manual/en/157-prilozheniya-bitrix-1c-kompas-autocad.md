# Assistant apps: Bitrix24, 1C, KOMPAS-3D, AutoCAD
<!-- раздел: Чат и документы | инструмент: assistant | pro -->
## Why

Built-in MCP servers of Fluxion: the assistant connects to Bitrix24, a 1C
database, KOMPAS-3D and AutoCAD and answers questions about live data —
«find the Romashka deals in Bitrix», «which Sales Order documents does the
1C base have for March», «build a 200×300×10 plate in KOMPAS», «check this
drawing per ESKD». Fluxion starts the servers itself
(`Fluxion.exe --mcp-server <name>`), a separate Python is not needed.
All four are part of Fluxion Pro.

## How to start

Menu **Связь → «Личный помощник…»** → the **«Приложения»** tab → **«Добавить
приложение…»** → pick «Битрикс24 (Pro)», «1С (Pro)», «КОМПАС-3D (Pro)» or
«AutoCAD (Pro)» in the ready-made list.

## Step by step

1. **Bitrix24** — create an inbound webhook on the portal: Developers → Other →
   Inbound webhook (the `crm` and `tasks` rights), copy the address like
   `https://portal.bitrix24.ru/rest/1/code/` and paste it into the «Адрес»
   field of the app window. No password needed — the webhook code is inside
   the address.
2. **1C** — the base must be published on a web server with OData enabled
   (Configurator: Administration → Publication on a web server → the standard
   OData interface). Paste the address like `http://server/base` into «Адрес»,
   add the login and password if needed (stored in the Windows Credential
   Manager; empty — Windows domain authentication).
3. **KOMPAS-3D** — an installed KOMPAS is enough (checked on v24): Fluxion
   connects through COM at the first tool. No address needed.
4. **AutoCAD** — an installed AutoCAD is enough; to read DWG without AutoCAD
   the free ODA File Converter also works. No address needed.
5. Press **«Проверить»**: Fluxion starts the server and shows the tools. For
   each pick: **сам** (read-only by default), **спросить меня** (the default
   for anything that changes data — «create a task», «build a part») or
   **выключен**.
6. Ask in the chat through `/помощник` in plain words. Tools with the «спросить
   меня» policy run only after the «Разрешить?» window.

## What each server can do

| Server | Tools |
|---|---|
| Bitrix24 | `b24_crm_search` (leads, deals, contacts, companies), `b24_crm_get` (a card), `b24_task_list`, `b24_task_add` |
| 1C | `onec_entities` (which catalogs and documents exist), `onec_list` (search records), `onec_get` (a card by Ref_Key) |
| KOMPAS-3D | `kompas_build` (plate, cylinder, tube, sheet part), `kompas_mass` (mass and volume of .m3d) |
| AutoCAD | `acad_info` (sheets, layers, texts), `acad_texts`, `acad_check` (ESKD: title block, scales, fonts, dimensions) |

## What you get

«/помощник найди в Битриксе сделки по Ромашке и покажи первую» — the list of
deals, a card with the sum and the stage. «/помощник какие контрагенты с Вымпел
в 1С» — catalog records with Ref_Key and INN. «/помощник построй плиту 200 300 10
и скажи массу» — an .m3d file and the mass. «/помощник проверь D:\чертежи\рама.cdw» —
the ESKD check summary and the remarks. Changing actions wait for «Разрешить?».

## If it does not work

- **«Это приложение Pro»** — the servers are part of Fluxion Pro: menu «Помощь» →
  «Лицензия…». Without an active key the app will not start.
- **Bitrix24 «нет инструмента b24_…»** — the check passed but the webhook has too
  few rights: recreate it with the `crm` and `tasks` rights.
- **Bitrix24 «портал не отвечает»** — the address must end with `/` and contain
  `/rest/<number>/<code>/`; the portal must be reachable from this computer.
- **1C «OData выключен»** — Configurator → Administration → Publication on a web
  server → tick «Стандартный интерфейс OData», update the publication.
- **1C «неверный логин или пароль»** — check this login in a browser; the password
  is changed in the app window.
- **KOMPAS «не удалось подключиться»** — KOMPAS is not installed or its first
  start takes up to a minute; open KOMPAS manually and retry.
- **AutoCAD «AutoCAD не найден»** — install AutoCAD or the free ODA File Converter
  (to read DWG without AutoCAD).
- **The assistant does not call the tools** — check that the app is enabled
  (the «Приложения» tab, the «Включено» column) and its tools are not «выключен».
