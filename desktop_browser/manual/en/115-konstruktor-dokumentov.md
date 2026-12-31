# Document builder
<!-- раздел: Чат и документы | инструмент: - -->
## What it is for

To get real files from the chat, not only text: explanatory notes as DOCX, bills of materials and tables as XLSX with live formulas, contours as DXF for the laser and the standards check, parts in KOMPAS-3D (.m3d). And a project summary sheet — one Excel table built from several specifications.

## How to start

Turn on **«Agent: files»** (the **+** button at the input field) and ask in plain words.

## Step by step

1. Ask: «Создай пояснительную записку АБВГ.2026…» (create the note АБВГ.2026 with sections «Исходные данные» and «Расчёт» and a weld calculation table) or «Сделай ведомость по этим позициям в Excel» (make an Excel bill of these positions).
2. Attach xlsx specifications and ask for a summary: «Сведи эти ведомости в одну таблицу» (merge these bills into one table) — equal designations merge, quantities sum up; the looks follow the sample: a blue header, the first row highlighted, thin borders, mass with two decimals.
3. Files are created only in the allowed folders — the `tools.output_dirs` whitelist in config.yaml: the project folder and `%LOCALAPPDATA%\Fluxion\out` by default. A request to write anywhere else is declined.
4. For a KOMPAS part name the parameters — see «A part in KOMPAS from a description»; the builder saves the .m3d and, for bent parts, the DXF flat pattern next to it.

## What you get

The finished files and the path to each — in the agent's answer. A DOCX opens in Word, an XLSX in Excel (the «Total» formulas count by themselves), a DXF in KOMPAS-3D, AutoCAD and any CAD program. The summary sheet is one sheet with the columns «Позиция, Обозначение, Наименование, Кол-во, Масса, кг, Материал, Длина сортамента, Гибка» (position, designation, name, quantity, mass kg, material, stock length, bending).

## If it does not work

- «Путь вне разрешённых папок» (path outside the allowed folders) — the path is not in the whitelist: ask for the file in `%LOCALAPPDATA%\Fluxion\out` or add the folder to `tools.output_dirs` (in an installed program — `%LOCALAPPDATA%\Fluxion\config\config.yaml`).
- Without a licence the agent writes files only within the three trial edits — see «Agent».
- The DXF came out empty — describe the contour by points («линия из 0,0 в 100,0…», a line from 0,0 to 100,0 …) or ask to export the flat pattern of a finished part.
- A KOMPAS part is built in an installed KOMPAS-3D (checked on v24); the templates and the limits — in «A part in KOMPAS from a description».
