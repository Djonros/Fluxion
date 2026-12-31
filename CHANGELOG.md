# Changelog

All notable changes to Fluxion will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.34.11] — 2026-12-31

### Added
- Конструктор документов: чат и агент теперь умеют создавать настоящие файлы — DOCX (пояснительные записки), XLSX (ведомости с живыми формулами =SUM), DXF (контуры для лазера/нормоконтроля), а также детали КОМПАС-3D (.m3d). Запись разрешена только в папки из белого списка `tools.output_dirs` в config.yaml (по умолчанию — проект и `%LOCALAPPDATA%\Fluxion\out`).
- Сводная ведомость проекта: одна Excel-таблица из нескольких спецификаций — одинаковые обозначения схлопываются, количество суммируется; оформление как в образце (синяя шапка, выделенная первая строка, тонкие рамки).

## [0.34.10] — 2026-12-28

### Fixed
- Чат: «Ошибка генерации: Conversation roles must alternate user/assistant…» на локальных GGUF-моделях при повторе сообщения и в следующих ходах — память диалога больше не вставляет прошлые ходы отдельным user-сообщением перед историей (два user подряд ломали чередование), фасад не дублирует ход, если приложение само ведёт историю.

## [0.34.9] — 2026-12-24

### Added
- Новогоднее украшение (1 декабря — 14 января): на сайте шапка Деда Мороза на логотипе-лемнискате и падающий снег; в программе — шапка на кнопке «Чат», снег в баннере логотипа, снежинка у «О Fluxion».

## [0.34.8] — 2026-12-24

### Added
- Сайт обновлён: тёмный стиль лендинга — плавающая навигация, крупный заголовок, карточки возможностей, тарифы, вопросы и ответы. Логотип стал живым: светящаяся лента-лемниската из частиц с мерцанием на канвасе.

### Fixed
- Чат: полоса прокрутки больше не прыгает во время генерации ответа; перемотка вниз (кнопкой или ползунком) работает и не откатывается следующим фрагментом текста. Читающие историю остаются на своей позиции.

## [0.34.7] — 2026-12-24

### Added
- Долговременная память диалога: Fluxion запоминает факты (стек, пути, решения, предпочтения), сводит старые ходы в резюме и подмешивает прошлые обмены, релевантные текущему вопросу. Ответы не переспрашивают известное и учитывают контекст прошлых сессий; память хранится локально (data/dialog_memory.jsonl) и переживает перезапуск.
- GUI-агент: планирование и оценка шагов по графундингу элементов активного окна (decide/plan получают «ЭЛЕМЕНТЫ АКТИВНОГО ОКНА»), сбор кадра и элементов одним хелпером цикла.

## [0.34.6] — 2026-12-23

### Fixed
- «Помощь → Лицензия…» снова открывает диалог лицензии всегда: вставить ключ можно и без файла ключа (из письма или буфера обмена). Раньше без скачанного файла ключа клик сразу уводил на страницу оплаты, и вставить ключ было некуда. Оплата — кнопками «Купить Pro…»/«Купить Макси…» внутри диалога.

### Added
- GUI-агент: графундинг по дереву доступности Windows (ui_tree) — точный и нечёткий поиск элементов с подсказками «ближайшие похожие» в отказах; захват экрана без «зеркала» — окно агента скрывается на время скриншота и больше не попадает в собственный кадр.

## [0.34.5] — 2026-12-23

### Changed
- Покупка: код устройства запрашивается прямо в форме оплаты (обязательное поле с подсказкой, где его взять) — код уходит в платёжные данные, ключ выпускается на этот компьютер без переписки. На случай оплаты без кода — раздел «Если код не ввели при оплате».
- Страница оплаты Макси и карточка на главной помечены как бета: программа дорабатывается, оплата принимается под ответственность плательщика; то же добавлено в оферту (термин «Лицензия Макси», пункт цены, абзац о бета-тестировании).
- Описание Pro в оферте приведено к актуальному составу функций.

## [0.34.4] — 2026-12-22

### Changed
- Индексация проекта стала наглядной: во время работы виден прогресс-бар с процентами, счётчик «N из M» и имя текущего файла; после завершения бар прячется.
- Загрузка и импорт моделей: статус показывает проценты, сколько скачано из общего объёма и скорость (МБ/с); импорт с диска теперь тоже с прогрессом (раньше выглядел как зависание).

### Changed
- GUI-агент: поле задачи — многострочное (Enter запускает, Shift+Enter — новая строка), «Максимум шагов» и «Автоодобрение» переехали в строку задачи, статус модели и mmproj перенесён вниз окна компактной строкой.

## [0.34.3] — 2026-12-22

### Added
- Ревизор у агента кода: после первой правки отдельный запрос перечитывает git diff и возвращает агенту до 5 реальных проблем до прогона тестов; не больше двух проходов на задачу, ошибка ревизора не ломает цикл.
- Управление агентами с телефона: пока открыт GUI-агент, телефон видит статус (задача, шаг, ждущее одобрения действие), может остановить агента и одобрить/отклонить действие — те же эндпоинты phone-сервера с кодом сопряжения.

## [0.34.2] — 2026-12-21

### Added
- GUI-агент работает без Ollama: если скачана встроенная vision-модель (те же файлы, что для «Связи с телефоном» — Qwen2.5-VL + mmproj), агент грузит её встроенным llama.cpp прямо в программе; Ollama используется, только если встроенной нет.
- Чат: кнопка «вниз» — плавает над сообщениями, когда вы читаете историю выше конца, возвращает к последнему сообщению одним кликом.

### Changed
- Статус лицензии в углу окна показывает «МАКСИ» для ключей Макси (раньше любой платный ключ назывался «PRO»).
- Сайт: описания планов Pro и Макси переписаны — теперь виден весь состав ступеней (терминал run_shell у Pro, план/самопроверка/одобрения у GUI-агента Макси).

## [0.34.1] — 2026-12-21

### Added
- GUI-агент: двухфазная работа — сначала модель составляет план из 3–7 шагов, затем исполняет его по кадру; перед «готово» отдельная проверка результата по экрану, без подтверждения задача не считается выполненной.
- GUI-агент: изменяющее действие выполняется только после явного «Да» в окне — одобрение привязано к точному действию, отказ с причиной возвращается агенту для перепланирования; есть «автоодобрение до конца задачи» (запреты на удаление и форматирование продолжают действовать) и пауза.
- GUI-агент: preflight — до запуска и до списания пробного запуска проверяется, что Ollama запущена и vision-модель скачана, с кнопкой «Проверить снова».

## [0.34.0] — 2026-12-18

### Added
- Ступень лицензий **Макси**: всё из Pro плюс GUI-агент — агент видит экран и работает в программах за вас (клики, ввод, прокрутка по задаче словами; всё локально, скриншоты не покидают компьютер). Ключи Макси выпускаются issue-key.bat (выбор плана pro/maxi), покупка — на сайте, 4 990 ₽. Без лицензии — 3 пробных запуска.

### Changed
- Диалог «Лицензия»: описание трёх планов (FREE/PRO/МАКСИ), кнопка «Купить Макси…», статус «Текущий план: МАКСИ».
- Сайт: карточка «Fluxion Макси» с прямой оплатой через ЮKassa (pay/maxi); текстовки покупки — код устройства обязателен (ключ выпускается привязанным к компьютеру), как на странице оплаты, так и в программе.

## [0.33.4] — 2026-12-17

### Added
- Агент («Агент» в чате) получил инструмент `run_shell`: одна команда в терминале с выбором shell — powershell (системные задачи Windows), bash (Git Bash: grep, sed, awk, git, curl), wsl (apt, docker), cmd (только старые .bat), auto. Деструктивные команды запрещены, команды, меняющие данные (удаление, установка пакетов, push), выполняются только после вашего «Да» в диалоге.

### Fixed
- Диалог «Приложения» помощника: поля адреса/логина/пароля встроенных серверов (Битрикс24, 1С) неактивны после выбора пресета — теперь активны сразу; команда встроенного сервера больше не разблокируется переключением типа.
- Версия программы перенесена в заголовок окна («Fluxion 0.33.4» в шапке) — в сайдбаре длинная подпись обрезалась и версию было не видно.

## [0.33.3] — 2026-12-17

### Fixed
- Окно «Личный помощник» не открывалось, если помощник уже запущен и какой-то источник сообщал об ошибке: внутренняя ошибка форматирования строки (TypeError) закрывала диалог. Заодно починена такая же ошибка в статусе ботов.

### Changed
- Версия программы теперь видна в главном окне — под надписью Fluxion слева, рядом с «Локальный AI-ассистент».
- «Проверить» у приложений помощника (Битрикс24, 1С, КОМПАС-3D, AutoCAD) теперь делает пробный вызов: раньше достаточно было списка инструментов, и приложение «проверялось» даже без адреса портала — а в чате инструменты не срабатывали. Теперь неверный вебхук или логин виден сразу.

## [0.33.2] — 2026-12-16

### Added
- Каталог моделей расширен с 9 до 13: Qwen3 4B Instruct 2507 и Gemma 3 4B (бесплатные), Gemma 3 12B и Qwen3 30B A3B Instruct 2507 (Pro). Модели нового поколения появляются у пользователей 0.33.1 и новее автоматически через каталог с сайта, без выпуска версии.
- «Приложения» помощника — четыре встроенных MCP-сервера (Pro): **Битрикс24** (лиды, сделки, контакты, задачи по входящему вебхуку), **1С** (справочники и документы через OData), **КОМПАС-3D** (построить простую деталь по описанию, масса и объём .m3d), **AutoCAD** (открыть DWG/DXF: слои, тексты, проверка по ЕСКД). Серверы запускаются самим Fluxion.exe (аргумент `--mcp-server`), отдельный Python пользователю не нужен; адрес портала/базы и пароль 1С — в диалоге приложения, пароль хранится в диспетчере учётных данных Windows.

## [0.33.1] — 2026-12-15

### Added
- Страница «Модели»: у каждой установленной модели появилась кнопка «Удалить» — включая импортированные с диска и из Ollama (раньше удалять так можно было только модели из каталога). Перед удалением — подтверждение; модель, загруженную в чат прямо сейчас, удалить нельзя — программа попросит сначала выбрать другую.

### Changed
- Инструмент выдачи ключей (`issue-key.bat`, `licensing.issuer`) требует код устройства покупателя: каждый ключ сохраняется с привязкой к компьютеру клиента, выпуск без привязки прекращён.
- Установка движка (`scripts/install_llamacpp.ps1`): если готовой сборки под эту версию Python нет, исходники распаковываются в короткий путь с пропуском слишком глубоких файлов веб-интерфейса — установка больше не падает на лимите длины пути Windows (260 символов), раньше падала даже с коротким TMP.

## [0.33.0] — 2026-12-11

### Changed
- Общие обновления интерфейса и устранение мелких ошибок.

## [0.32.0] — 2026-11-30

### Changed
- Программа: без активной Pro-лицензии клик по кнопке **FREE** внизу справа или «Помощь → Лицензия…» сразу открывает в браузере страницу оплаты ЮKassa (со стартовой ценой или обычной), минуя окно лицензии; если ключ уже действовал и его обновления истекли — открывается страница продления. Если на компьютере уже лежит скачанный файл ключа (в «Загрузках», на рабочем столе или рядом с программой), окно лицензии открывается как прежде — с кнопкой активации в один клик. Кнопка «Купить Pro…» в окне лицензии теперь тоже ведёт на страницу оплаты, а не в раздел «Цены».
- Сайт: приём оплаты переведён на ЮKassa — встроенные формы из конструктора платёжных форм (shopId в site.json): «Купить Pro» ведёт на страницу оплаты `pay/launch/` (стартовая цена) или `pay/pro/`, у «Продления обновлений» появилась кнопка «Продлить» → `pay/renewal/`; сумма формы берётся из site.json и всегда совпадает с ценой на странице, после оплаты ЮKassa возвращает покупателя на страницу «Спасибо» (`thanks/`, `payment_success_url` в site.json): благодарность, промо-картинка Fluxion, что делать дальше (ключ письмом, куда писать, как включить Pro). Пока магазин не настроен, кнопка снова открывает письмо на djonros@gmail.com. Страницы «Оферта» и «Реквизиты» говорят про ЮKassa вместо ЮMoney, строка «Кошелёк ЮMoney» из «Реквизитов» убрана; чек самозанятого формируется вручную в «Мой налог» и идёт покупателю письмом вместе с ключом (интеграции «Мой налог» с ЮKassa для самозанятых нет).

### Added
- Конструктор: «/компас» строит деталь по чертежу не только из DXF/DWG, но и по PDF или картинке (PNG, JPEG, TIFF, BMP; файл «+» → «Прикрепить файл…», перетаскиванием или Ctrl+V). PDF читается как текст (векторный экспорт) и как скан (страницы без текста), картинка — встроенным распознаванием Windows; когда на компьютере есть модель для фото («Связь с телефоном»), её описание чертежа добавляется к распознанному тексту. Сводка чертежа идёт в тот же разговор, что и от DXF: модель спросит недостающие размеры и построит деталь в КОМПАС-3D (для листовых — с развёрткой в DXF).

## [0.31.0] — 2026-11-22

### Added
- «Компас»: деталь по чертежу — в диалоге «/компас» к сообщению можно приложить DXF или DWG, и модель заполнит шаблон по настоящим размерам чертежа (пластины, фланцы и т.п.), без пересказа словами. Из файла читаются: габарит; контур — замкнутая полилиния, отрезки или наибольшая окружность для круглой детали; отверстия — группами «⌀D — N шт.» с центрами; размеры — линейные, ⌀, радиусы и углы; до 12 надписей. Сводка подставляется в описание один раз («СВОДКА … / Описание: …»); «/компас» без текста, но с чертежом тоже работает, файлов можно несколько, битый файл не роняет запрос, а возвращается строкой в проблемах. DWG читается через AutoCAD или ODA File Converter, DXF — напрямую (ezdxf). Чтение чертежа — cad/drawing_input.py, вложения диалога забираются в desktop_browser/app.py (прогресс «Читаю чертёж…»).

## [0.30.4] — 2026-11-15

### Added
- «Раскрой листа» (Pro, «Производство» → «Раскрой листа…», «+» → Инструменты, в чате `/раскрой`): детали заявки раскладываются по их настоящей форме из DXF — сначала на деловые остатки цеха той же толщины, марки и вида (чечевица отдельно; «Ст3», «3пс», «Ст3сп» — одна марка), потом на целые листы. Заявка — Excel как ведётся на заводе («Обозначение», «Наименование», «Кол-во на 1 шт.», материал вида «Лист 8 (09Г2С)»), остатки — тем же списком, что ведёт цех; DXF ищется по обозначению в начале имени — в папке заявки, её подпапках, папке нужной толщины и «Архиве КД», «Проверить заявку» показывает каждую деталь и её DXF красным, если не найден. В «Документы\Fluxion CAD\Раскрой\<заявка> <дата>» — DXF и картинка каждого листа (слой «РЕЗ», «МАРКИРОВКА», линия отреза остатка «ОСТАТОК»), «Отчёт раскроя.xlsx» (откуда лист, использование, отход, длина реза, прожиги, время) и «Остатки — изменения.xlsx» — что списать и что добавить, сам список остатков не трогается. Окно с настройками листа, зазора, отступа и поворотов — desktop_browser/nesting_dialog.py, всё остальное — cad/nesting/; из консоли: `python -m cad.nesting заявка.xlsx --остатки остатки.xlsx`.
- Программа резки по профилю станка (JSON, как настройки станка в ProNest — кнопка «Профиль станка…»; правленая копия в %APPDATA%\Fluxion\machines заменяет встроенную): «HASA Aria MaxCut250» повторяет программу ProNest строка в строку, «Общий G-code» — для Mach3, PUMOTIX, LinuxCNC, «Без программы — только DXF». Резка: ширина реза, подвод в угол снаружи и перебег, мостики на наружном контуре, мелкие отверстия меньше заданного не режутся, сначала отверстия потом контур со смещением на половину реза, в конце — отрез делового остатка («CROP»); таблица технологий по толщинам — рез, подача, прожиг, подвод, перебег и удержание высоты резака (на HASA — M62P36). Подачи и резы примерные, кроме 5, 6 и 12 мм, взятых из программ ProNest.

## [0.30.3] — 2026-11-14

### Changed
- A request to change files with the agent off is not sent at once (it went to the chat model, which can only answer in text: «Fluxion worked idle»): a banner offers «Включить агента и отправить», «Отправить в чат как есть» and «Больше не спрашивать»; the chat settings have «Предупреждать, если для запроса нужен агент». The request is recognised by rules (desktop_browser/intent.py: an action on files and a file, a folder, code, a path or a file name), no model; questions («как создать…», «что такое .gitignore», «explain…») are not asked about.
- The spinner «Думаю…» is shown again while the model thinks: not only before the first word but after the text in a pause of more than 2 s and between the agent's steps (it went away with the first token and the chat looked hung), with the seconds after 3 s («Думаю… 12 с»); it goes away with the next word, the end or «Стоп».

### Fixed
- The agent: a test run blocked after two failures was shown in the chat as «run_tests: пройдены» while the model read «blocked»; now the chat says what the model got («упали 2», «ошибка при сборе тестов», «не запущены: заблокированы после двух провалов подряд…», «не запущены: тот же запуск, файлы не менялись»). A change of a file unblocks the tools that failed before it — the tests of the fixed code are run (they stayed blocked and the model went round reading the same file). A repeated read or test run tells the model the result is the same as above and the next step (edit_file or finish).
- edit_file: a snippet found inside an indented body and replaced by several lines written from column 0 keeps the indentation (the second line fell out of the function: a test «passed» with its assert outside it).
- The agent wrote the same file with the same text thirty times after a failing test run (each write counted as a change and reset the repeat check): the same content again is no change now — the model is told so, it counts as an idle step and the run stops after a few. Tests that were failing before the agent's changes are reported as not its task («падают только старые тесты»), so it does not try to fix an unrelated test. Repeated identical steps are one line in the chat: «(повторено N раз)».

## [0.30.2] — 2026-11-14

### Fixed
- The agent can make folders: a «make_dir» tool (with the parent folders; an empty folder is said not to be kept by git), and «write_file frontend/» with no content makes the folder instead of failing with «content is empty» — a project skeleton (backend/, frontend/, infra/, docs/, scripts/) used to stop the run on the futility breaker. An empty new file (`__init__.py`, `.gitkeep`) is written; an existing file is never emptied.
- The agent in a project without tests of its own no longer invents them: it was told to run tests after every change, so for a skeleton of folders it wrote run_tests.py and a dummy test and reported «tests passed». Several folders go in one make_dir («backend frontend docs/api»); the chat shows «→ папка frontend/ создана».

## [0.30.1] — 2026-11-13

### Added
- «Ведомость и металлоёмкость»: the length of the details of rolled stock (tubes, angles, channels, bars…) — «Длина 1 шт, мм» and «Длина всего, м» on the «Детали» sheet, «Длина всего, м» by sortament on «Металлоёмкость» (and the pieces whose length could not be read); the length comes from «@L = … мм» in the name (the KOMPAS metal structures), else from the longest overall size of the detail. «Заявка на закупку»: «Длина деталей, м» for rolled stock and tubes.

### Fixed
- «Ведомость и металлоёмкость», «Сравнить версии», «Исправить» and the welds read KOMPAS with a broken cache of the COM wrappers («…has no attribute 'CLSIDToClassMap' / 'MinorVersion'»): the cache is rebuilt before reading and, if the reading still fails on it, once more and read again (it used to work only after «Пакет на лазер» had rebuilt it).
- Tubes and profiles were counted as sheets when modeled as a sheet shell: a detail whose material is rolled stock (Труба, Уголок, Швеллер, Круг, Полоса, Профиль…) is cut from it, not from a sheet — in the estimate (cutting vs fitting), the purchase list (sheets by thickness), the technology checks and «Пакет на лазер».
- The estimate priced a tube of low-alloy steel by the sheet rule its grade matched («Труба 114x12 / 09Г2С» → «Лист низколегированный, отход 15 %»): a tube or a profile never takes a rule of sheets.

## [0.30.0] — 2026-11-11

### Added
- «Личный помощник» (Pro, «Связь» → «Личный помощник…»): Fluxion follows chosen sources on this computer and keeps a local journal (SQLite with full-text search, `%LOCALAPPDATA%\Fluxion\assistant\journal.db`, kept 30 days by default). Everything is off until turned on, a source is shown to a cloud model only when allowed, a pause button stops all sources.
- Folders: new, changed, renamed and removed files of the chosen folders (watchdog, a polling fallback), with a mask and exclusions.
- Activity: which program and document is in front and for how long (KOMPAS, AutoCAD, Excel, browsers by name); idle time is not counted, private browser windows are skipped, no keystrokes or screenshots.
- Mail: any box over IMAP (read-only, the settings found by the address: known services, Mozilla ISPDB, a guess) and Outlook on this computer; new letters go to the journal, the agent can search and read letters and write a draft — never sends. Passwords are kept in the Windows Credential Manager.
- Apps: any program connected as an MCP server (stdio), a command line or a web API; presets for files, git, SQLite and memory; each tool is «сам», «спросить» or «выключен». `/помощник <задача>` runs an agent over the journal and the apps, an action that changes something asks «Да/Нет» first.
- The chat answers questions about the day from the journal («что я делал вчера», «какие письма пришли»); the bots get `/сводка`.
- Rules: an event by source, kind and mask shows a notice in the tray or goes to the bots. While the assistant works the window closes to the tray; «Выход» in the tray menu quits.

## [0.29.1] — 2026-11-11

### Added
- The log of the program: `%LOCALAPPDATA%\Fluxion\logs\fluxion.log` (2 MB, three old files kept), next to dxfka.log; «Помощь» → «Открыть папку журналов». httpx writes only warnings (its URLs hold the Telegram token), what looks like a bot token is masked.

### Changed
- The project index updates by changes: unchanged files are skipped, a changed file's old chunks are removed before the new ones, removed files leave the index, another embedding model indexes everything again; .git, node_modules, venv and the like are not even entered. «Стоп» works (after the current file, the next run goes on), the status shows «N из M — файл». An index of 0.29 and earlier is read whole once, without doubles.
- The chat history lives in SQLite (`chats.db`, one row a chat): a save writes that chat, not the whole history. `chats.json` moves in on the first start and stays as `chats.json.bak`; the 500-chat limit, rename, delete, search as before.
- The built-in model (llama.cpp) answers one request at a time: the chat, the agent, the bots, «Fluxion везде» and the phone wait their turn instead of sharing a model that is not thread-safe; «Стоп» frees it at once.
- Token counting without tiktoken (the built program) knows Cyrillic: measured against the Qwen2.5 tokenizer a Russian text has 2.65 characters per token, not 4 — the estimate is now 97–128 % of the real count on texts of a page or more; a long Russian chat no longer overflows the model's window. From the sources, tiktoken that cannot download its table falls back to the estimate.
- A stream from Ollama or a cloud API gives up after 10 s without a connection or 5 minutes of silence, with a message that says so (it used to wait until «Стоп»); a model download may be silent for an hour.
- requirements.txt: sentence-transformers, duckdb, tenacity and tqdm removed (not used; sentence-transformers pulled PyTorch into CI).

### Fixed
- «Пакет на лазер», «/компас», welds: a half-written cache of the COM wrappers of KOMPAS (`%TEMP%\gen_py`, «module 'win32com.gen_py.…' has no attribute 'CLSIDToClassMap'») is rebuilt once, automatically; every detail used to fail with «Нет обёрток API7 — листовое тело не ищу» and «Ни одна стандартная проекция не дала контур». If the wrappers still cannot be made, the package stops at once and says what to do.
- DXF assembly walk: one component KOMPAS does not give is skipped with a line in the log (it used to empty the whole list); standard parts are the files of Program Files, %ProgramData%\ASCON and the Libs of KOMPAS only (a project folder with «ASCON» in its path lost all its details); details without a designation and a Reference are no longer merged.
- The sheet bending calculator read «0,5 м» as 0,5 mm (a backspace character in the unit pattern).
- `/adapters register` of the console version failed (AdapterInfo not imported).
- Files sent to the bots: only the name of the file is kept (no «..\», no forbidden characters, a reserved name prefixed), an existing file is not overwritten («(2)»), more than 50 MB is not saved.
- The error text of a failed Ollama/cloud stream raised an error of its own (the response was not read).
- The design archive is used from several threads under one lock (the chat, the agent, the indexing); a search in a closing archive finds nothing instead of failing; the agent gets the archive read by the window before it starts.
- The project index count is read in the background (the first read loads ChromaDB and froze the window at start).
- Tests: the window tests waited 5 s each (the flags of `_drain` were read once) and the health check at the start of every window (a refused connection to localhost takes seconds on Windows): 206 s → 32 s.

## [0.29.0] — 2026-11-10

### Added
- «Повторить», «Повторить агентом», «Изменить» under the last message of the user and «Ответить заново» under the answer: the last question once more with the modes that are on now, or through the agent, in place of the old question and answer (in the chat and in the history of the model). A request that looks like changing files while the agent is off brings a banner «Повторить агентом». Up in an empty input gives the last message back.
- The design archive in the chat: with «+» → «Архив КД» on (Pro, on by default once indexed) the chat searches the project and the archive together — up to 5 pieces of the project and 3 of the archive, cited «Архив КД: …» and opened on a click, «архив КД: N» over the answer; a question with a designation (792720.2801214) or about a drawing, specification, КД goes to the archive whatever the router chose. The model is told the archive is connected and how many files it holds. The agent gets the tool `search_archive`.

### Changed
- «Проверять правки тестами» (chat settings): «Авто» by default — the agent runs the tests only in a project with tests of its own, elsewhere the syntax is checked quietly with no line in the answer; «Всегда»; «Никогда». Before the first change the failing tests are noted and only new failures must be fixed; the same failures twice in a row stop the checks and the agent says what does not pass.
- Microsoft Store: an MSIX package (`scripts/build_msix.ps1`, `installer/msix`); a copy installed from the Store checks no updates of its own («Проверить обновления» opens the Store) and hides the start at Windows sign-in.
- For the owner: `fluxion-commit.bat` (commit chosen files, push to main on top of newer commits, nothing pushed on a conflict) and `fluxion-version.bat x.y.z` (the version, the release date, the CHANGELOG section, a draft of RELEASE_NOTES_RU.md; `scripts/bump_version.py`).

### Fixed
- The agent's test runs write no bytecode: a module imported by the baseline run and edited within the same second to the same size was run from its stale `.pyc`, and the check saw the code before the change.

## [0.28.0] — 2026-11-04

### Added
- «Fluxion везде» (`desktop_browser/everywhere.py`): select text in any program and press Ctrl+Alt+Space (RegisterHotKey, while Fluxion is open, minimized too) — a small window over the program with the text and Переписать, Мой стиль (Pro), Короче, Перевести, Объяснить, Ответить or the user's own words; the answer streams from the chat model; «Вставить вместо выделенного» (Ctrl+V to that program), «Копировать», «В чат», Esc. The selection is taken with Ctrl+C and the clipboard given back as it was, after pasting too. A program run as administrator gives no selection: the window says so and takes a pasted text. The key is changed or turned off in the chat settings; when another program holds Ctrl+Alt+Space (the Claude app does), Fluxion goes on Ctrl+Alt+Q and says so. A page «Fluxion везде» in the Инструкция.
- The vision model asks first: before it is downloaded («Связь с телефоном», or the first photo attached in the chat without it) a window over the program says what it needs — about 5,5 GB of disk, 16 GB of memory or more, preferably a video card with 8 GB — and checks the PC: under 12 GB of memory «most likely not enough», 12–16 GB «slow», no video card «1–3 minutes a photo»; «Скачать» / «Отмена», never forbidden. When llama.cpp runs out of memory the chat and the phone get «Не хватило памяти для модели для фото…» instead of the raw error.
- «Проверка развёрток»: holes near a bend line (nearer than k·t + R, recommended 2·t + R, R = t), a bend line across a hole and flanges shorter than k·t (recommended 3·t, to the edge or the next parallel bend); the limits are two new norms of «Нормы и цены завода» → «Лист». «Пакет на лазер» saves the bend lines of each sheet detail apart: a flat-pattern view with Unfold and BendLinesVisible (bend lines are K5LT_CHAIN_LINE_WITH_2_POINTS) in «_гибы» of the thickness folder; the check turns it onto the contour of the laser DXF (turns by 90° and a mirror tried, 0,5 mm), the bot's zip leaves it out.
- Messenger bots: a SOCKS5 proxy (`socks5://`, `socks5h://`, with a login and password; socksio shipped); «адрес:порт» means HTTP, an unknown scheme is said in words.

### Changed
- Voice messages of the bots are decoded by libsndfile (soundfile, about 1 MB: OGG/Opus, MP3, FLAC, WAV) and brought to 16 kHz here — no ffmpeg needed; ffmpeg on PATH or PyAV stay for other formats.
- Qt's own texts (the standard buttons «Save», «Cancel», «Yes», «No», the context menus of the fields) follow the interface language: qtbase translations of ru, uk, es, fr (Russian for be and kk) are loaded at start and kept in the build.

## [0.27.0] — 2026-11-02

### Added
- Files in the chat and the agent: «+» → «Прикрепить файл…» / «Фото или скриншот…», drag and drop on the input field, Ctrl+V (a screenshot from the clipboard too); up to 8 files a message, shown as chips over the field and in the message. Documents, KOMPAS-3D files, DXF/DWG and old .doc/.xls are read the way the design archive reads them, any other file as text (up to 40 000 characters a file); a picture is described by the vision model of «Связь с телефоном» (phone/vision.py) and the description goes in front of the question (`desktop_browser/attachments.py`).
- «Связь с телефоном»: a QR code in the window (`fluxion://pair?code=…&url=…`, segno); Fluxion Mobile 0.7.2 scans it and keeps the address that answers `/health`.
- The microphone without a speech model offers to download it (Whisper Small, 484 MB) and starts listening when it is downloaded.

### Changed
- The chat input redesigned: «+» on the left holds the attachments, the modes «Агент: файлы», «План», «Мой стиль», «Разово агентом» (Ctrl+Enter), the slash commands and the tools, and «Озвучивать ответы»; the modes that are on are chips over the field with a cross; a round up-arrow button sends. The row of mode check boxes and the «Ctrl+Enter — агенту» hint are gone.
- Outline icons everywhere (Lucide shapes in the theme colour, lit in the accent colour when on): the chat settings, ⋮, the sidebar, the status bar (Браузер, Боты, Состояние) and the menus (`desktop_browser/icons.py`).
- The menu «Инструменты» split into «Конструктор», «Производство» (Сборка, Лазер) and «Связь»; the paid tools are marked «PRO» the same way, «Пакет на лазер» included; «Расширенный веб-поиск» moved from «Правка» to «Связь». The Инструкция, the guide and the messages name the new menus.
- «Правка»: Отменить, Повторить, Вырезать, Копировать, Вставить, Выделить всё; the same in the context menus of the chat and of the input field; «Копировать» under each answer.
- «Думаю…»: a light running along the infinity of the logo, and one phrase per answer — «Думаю…», «Раздумываю…», «В раздумье…» in turn from question to question; only the picture is redrawn, not the chat.

### Fixed
- «Связь с телефоном» showed the address of a VPN in TUN mode (198.18.0.0/15) first, and the phone could not reach the PC: the addresses are ranked now — home networks first, tunnels and link-local (169.254) hidden.

## [0.26.0] — 2026-11-02

### Added
- «Связь с телефоном» (Инструменты; package `phone`): Fluxion Mobile asks this PC over the home network. While Fluxion is open and the link is on, an OpenAI-compatible server listens on port 8766 (`GET /v1/health`, `GET /v1/models`, `POST /v1/chat/completions`, `stream: true` as SSE; standard library, no new dependency) and answers only `Authorization: Bearer <pairing code>`. A message with an `image_url` goes to the vision model: Qwen2.5-VL 7B (Apache 2.0) with its mmproj in llama-cpp-python (`Qwen25VLChatHandler`, 0.3.9+), downloaded from the window (about 5,5 GB) or own files, loaded on the first photo and unloaded after 10 minutes without photos; else `qwen2.5vl` of a running Ollama. Any other message goes to the chat model of the window. The window shows the addresses for the phone and the code («Новый код» drops old phones), keeps them in `%APPDATA%\Fluxion\phone.json`. Used by the «Ремонт» tab of Fluxion Mobile 0.7.1.

## [0.25.0] — 2026-11-01

### Added
- «Боты в мессенджерах» (Инструменты; package `bots`): Telegram, MAX and ВКонтакте answer from this computer while Fluxion is open — long polling, no server, no open port. Questions go to the chat of Fluxion (its model and project index), voice messages to its speech model (ffmpeg decodes OGG/Opus); `/расчёт`, `/компас` (the .m3d sent back), and with Pro `/архив`, `/отчёт`, `/смета`, `/лазер` (the DXF by thickness in a .zip; the details that need a hand in KOMPAS skipped and named), `/сравнить`, `/заявка`, `/файл`; `/уведомления` tells when a report, laser package, comparison or purchase request started in the window is over. A stranger gets a six-digit code and nothing else until the owner confirms it; models and files only from the folders open to the bots. The settings window keeps the tokens in `%APPDATA%\Fluxion\bots.json`, checks a token («Проверить»), takes an HTTP proxy and starts Fluxion minimized at Windows sign-in (`--minimized`). The bot chats are kept in the chat history marked «[Telegram · Имя]». A button «Боты: Telegram ✓» in the status bar. Telegram and ВКонтакте checked against their servers; MAX only against a fake one (its hosts did not answer from the development machine). A page «Боты в мессенджерах» in the Инструкция.
- «Проверка развёрток» (`cad/dxf_check.py`, Pro): the DXF flat patterns are read with ezdxf — lines, arcs, splines, polylines and blocks joined into closed loops, the biggest one the outline — and a hole smaller than the sheet thickness, a narrow web to the edge or between holes (circles by their centre and radius) and a narrow cut-out are listed, identical holes as «×4». It runs by itself at the end of «Пакет на лазер» («Проверка развёрток.xlsx» in the package folder and a line in the chat) and for any folder from Инструменты → «Проверить развёртки DXF (Pro)…»; the thickness comes from the thickness folder of the package or the file name («S10», «лист 12», «8мм»). The limits are a tab «Лист» of «Нормы и цены завода» (recommended 1·t). Bend lines are removed from a laser flat pattern, so holes near a bend and short flanges are not checked (said so in the report). Checked on the 85 DXF of the 792720 trailer: 2 s.
- «Инженерный калькулятор», third stage, three tabs (`calc/pins.py`, `calc/cylinder.py`, `calc/axles.py`). «Пальцы»: a pin in a fork (double shear) or a cantilever pin — shear and bending of the pin (M = kд·F/2·(a + s/2 + t/4)), bearing, the lug torn at the hole and behind it, the cheeks of the fork with half the force; the next pin diameter, the lug thickness or a stronger pin steel. «Гидроцилиндр»: push and pull by the pressure (MPa or bar), the pressure a load needs, the rod in compression and in Euler buckling at full extension (margin 3,5); the next bore and rod of ГОСТ 6540. «Развесовка»: the loads on the axles and the coupling from the masses and centres of gravity — a semitrailer or centre-axle trailer, or a drawbar trailer with a front axle, axles of a group sharing equally — against the permissible ones, a coupling lifted, less than 4 % on the coupling of a centre-axle trailer, the static rollover threshold B/(2h) against the lateral acceleration asked (0,4 g, margin 1,25); where the centre of gravity of the cargo may be. Pressures in bar and atm are understood.
- «Смета» of an assembly report (`cad/estimate.py`, Pro): metal by material × ₽/kg with the waste of its sortament, fasteners and bought units apiece by name (a fastener without a price by its mass), work by operation — sheet cutting per sheet detail, bending per bend of the build tree, welding per metre of seam brought to a 6 mm leg (the time grows as the square of the leg), painting per m², fitting per detail, assembly per component — × the rate, overhead and profit. A sheet «Смета» in the workbook (the batch size is an input cell: the totals follow) with «Не задано» for what has no price or norm, a line in the chat; an operation the report cannot measure says «нет данных» instead of a guess.
- «Нормы и цены завода» (Инструменты, Pro; `desktop_browser/norms_dialog.py`): the norms the estimate is built on, kept in `%APPDATA%\Fluxion\plant_norms.json`. Fluxion starts from recommended ones (enlarged typical general machine-building time norms, average metal prices of 2026); every value can be corrected, a corrected one is highlighted, «Вернуть рекомендуемые» puts a row or everything back; export to Excel and import. The estimate says whether it is built on the recommended norms or the plant's. A page «Смета изделия и нормы завода» in the Инструкция.
- «Сравнить версии сборки» (Инструменты, Pro; `cad/compare.py`): two versions of a product — assemblies read like the report, or snapshots of earlier reports (every assembly report now saves «… - снимок.json» next to its workbook) — and a workbook «… - изменения.xlsx»: the totals «было → стало» (mass, positions, welds, painting, hours, cost, metal by material, fasteners by size), every added, removed and changed position (quantity on the product, material, mass, section, designation, model file) and the bought ones on a sheet of their own; a line in the chat. Components are matched by designation without the change notice («792720.2801010 Изм2» is 792720.2801010), else by name and file. Checked on the 792720 trailer and its «Изм2».

- «Заявка на закупку» (Инструменты, Pro; `cad/purchase.py`): several products in their quantities — assemblies or snapshots of their reports — and what to buy for all of them: sheets by material and thickness (the area by the mass and density, the waste of the plant's norms, the sheets of the standard format rounded up, the mass), rolled metal and tubes by mass with waste, fasteners and bought units in pieces with the plant's prices, an empty «Поставщик». Details without a material are not ordered as KOMPAS's «Сталь 10». The sheet formats are a tab of «Нормы и цены завода» (1250×2500 up to 4 mm, 1500×6000 thicker); snapshots of reports keep the sheet thickness of the details.

- The download page shows the SHA-256 of the installer and of the portable archive (the digest GitHub keeps for every release file) and how to check a download with `certutil`.

- The Инструкция in English: all 24 pages (`desktop_browser/manual/en`); the English interface showed 23 of them in Russian.

### Fixed
- The one-click update: the window raised in `closeEvent` on an update worker already deleted (0.22–0.24) and did not close for the installer. Fluxion started while the installer copies its files (a shortcut, a second copy) loaded half-copied PySide6 and crashed («shiboken6\libshiboken does not exist»): the installer holds `SetupMutex`, and Fluxion waits for it, up to three minutes.

## [0.24.0] — 2026-10-31

### Added
- «Технологичность» of an assembly report (`cad/dfma.py`, Pro): the fasteners read from the names of the standard items (type, thread with a fine pitch, length, standard, strength class) — a summary by type and size and hints to bring the range down (close lengths of one size, four lengths and more, one fastener under different standards or strength classes; washers of different standards are different washers); twin details (the same material, mass and area under different designations, not the executions «-01»). A sheet «Технологичность» in the workbook and a line in the chat; advice does not hold the report up.
- The sheet details: `cad/assembly.py` reads the thickness and the inner bend radius of the sheet body (`ISheetMetalBody.Radius`, checked on KOMPAS v24). The norm control warns about a bend radius too small for the material (steel 1 t, duralumin 2.5 t, АМг5–6 1.5 t, spring steel 2 t, soft metals 0.5 t) on details with bends in the build tree, and a sheet body thicker or thinner than the sheet of the material.
- «Отметить все такие» in the window «Перед оформлением отчёта» (a button and the context menu): every row of the same remark in one click.

### Changed
- «Пакет на лазер» takes the thickness of the material when the sheet body disagrees with it (a sheet modelled on edge: a body of 1040 mm under «Лист 10»); it took the body's.

## [0.23.0] — 2026-10-28

### Added
- Chat history in the sidebar under «Чат»/«Проект» (`desktop_browser/memory.py`): the saved chats under «Сегодня / Вчера / Раньше», a search over names and messages, «+» for a new chat. A click opens a chat to go on with it — its messages with their sources, the chat chips, the model, and an offer to open its project folder. Rename by double click or the context menu (an empty name returns to the first question); delete one or several chats (Ctrl/Shift) with confirmation, Delete key; «Очистить всю историю…» in the list and in the chat menu ⋮. `chats.json` keeps the view, mode, model and folder of each chat, is written through a temporary file and holds up to 500 chats (was 50); the old format is read. A chat only looked at is not saved again, so it keeps its place and its folder. «Забыть проект» keeps the history. Translations for the 7 languages, a section in the Инструкция.
- The documentation site has the «Инструкция» of the program: `scripts/mkdocs_manual.py` adds the pages of `desktop_browser/manual` while the site is built, in the same sections, so the site says what the program says.

### Changed
- New app icon: the starry infinity sign on a transparent background — the exe and the installer (`assets/icon.ico`, 16–256 px), the window, the favicons of the site and the docs, the VS Code extension; a new banner for the README, the docs and the site preview.
- The documentation site looks like the website (dark night-sky theme by default, violet and cyan, Golos Text and Unbounded, the new logo) and is brought up to the program: quick start, installation, FAQ and troubleshooting describe the installer, the one-click update, the chat history and the data folders; developer pages are under «Для разработчиков».

### Fixed
- Selected rows, combo box items and selected text in the dark theme were drawn on cyan with white text (contrast about 1.3:1) — the materials catalog, the grades in the calculator, the lists and tables of the tools, the chat input. The selection is deep violet with white text (light theme: pale violet with dark text), whatever the Windows accent colour.
- The default chat title was stored in a broken encoding («Р§Р°С‚»).
- The banner and the button icons on the documentation home page showed as raw text; links to sections with Russian headings did not work.

## [0.22.0] — 2026-10-28

### Added
- Russian API providers in «Облачная модель по API» (Pro): ProxyAPI, VseGPT, AITunnel, BotHub, GigaChat (Сбер), YandexGPT (Yandex Cloud) and Cloud.ru Foundation Models — paid in roubles, no VPN. Picking a provider fills the address and an example model and shows where to get the key. GigaChat's authorization key is exchanged for its 30-minute access token and renewed by itself (`core/gigachat.py`); its requests trust the system certificates («Сертификаты Минцифры») besides certifi's, `FLUXION_GIGACHAT_SCOPE` sets a corporate scope. A page «Облачная модель по API» in the Инструкция.

### Fixed
- The chat input and the engineering calculator connected Qt signals to lambdas; a signal emitted while the window was being closed called them on a deleted widget and could crash the program at exit. They are bound methods now, and Qt drops the connection with the widget.

### Changed
- The site offers the Fluxion Mobile download (the newest `mobile-v*` release) next to the Windows build.

## [0.21.1] — 2026-10-27

### Added
- «Забыть проект» (chat menu ⋮ and the «Проект» menu): a new chat that refers to nothing — the conversation starts over, the project folder is unselected and its index is not searched for answers (`Assistant.use_project`), «Мой стиль» is off; the agent says there is no folder instead of working anywhere. Nothing is deleted: the index stays on disk, and picking the folder again (or indexing) brings the project back. Kept between runs.

### Changed
- The chat input has several lines (`desktop_browser/chat_input.py`): it grows with the text up to eight lines and then scrolls; Enter sends, Shift+Enter breaks the line, Ctrl+Enter still runs the message through the agent. The one-line field kept a long message out of sight and cut a pasted text at 32 767 characters.
- «Деталь в КОМПАС» asks for the description in a window that wraps its explanation and fits the screen (`desktop_browser/text_dialog.py`); QInputDialog laid the explanation out on one line, wider and taller than the screen.
- The dialogs of the tools follow the dark theme: they inherited its light buttons on the light system background.
- One program on the site, in the README and the docs: the «Lite» and «Full» builds are gone from the download section, the FAQ, the installation and training pages and the user guide; the README describes 0.20–0.21 — the engineering calculator, «Архив КД», «Инструкция», the interface languages and the one-click update.
- The note about web pages in brief says what it is («краткой выжимкой из результатов поиска») instead of sending to a Full build.

### Fixed
- The address bar of the built-in browser searched through `http://localhost:8080` (the SearXNG address) even with extended search off, and showed an error page without Docker; now it searches DuckDuckGo unless «Расширенный веб-поиск» is on, and follows the menu at once. The address stays in `config.yaml` (`web.searxng_url`).

## [0.21.0] — 2026-10-27

### Added
- Interface language: «Вид → Язык / Language» — Russian, English, Ukrainian, Belarusian, Kazakh, Spanish and French. The texts of the window and its dialogs go through `tr()` (`desktop_browser/i18n.py`): the Russian text is the key, `desktop_browser/locales/<code>.json` holds the translations. The choice is kept and applies after a restart the program offers; the manual shows its page in the chosen language when there is one (new page «Язык интерфейса»).
- The installer `FluxionSetup-<version>.exe` (Inno Setup, `installer/fluxion.iss`): per user, no administrator rights, into `%LOCALAPPDATA%\Programs\Fluxion`; the Start menu, a desktop shortcut on request, an entry in «Установленные приложения», «Запустить Fluxion» at the end. A new version installs over the old one and closes a running Fluxion; `/VERYSILENT /SUPPRESSMSGBOXES` for an unattended update. Uninstalling removes the program and asks whether to remove the data too (never in silent mode; the licence stays). `scripts/build_installer.ps1` builds it after `build_lite.ps1` with a `.sha256` next to it; `fluxion-build.bat --lite` does it when Inno Setup is installed (otherwise says how: `winget install JRSoftware.InnoSetup --scope user`), and `fluxion-release.bat` attaches it to the release. The site and the README offer the installer first, the `.7z` as the portable version.
- One-click update. An installed Fluxion checks the latest release in the background a little after start, at most once a day (silent without an update or a connection; «Проверять обновления автоматически» in the dialog turns it off). The dialog shows the version and «Что нового», «Обновить сейчас», «Пропустить эту версию», «Позже» and links to the site and GitHub. «Обновить сейчас» downloads `FluxionSetup-<version>.exe` of the release with a cancelable progress, checks it against the `.sha256` asset (a missing or different checksum cancels the update), runs it with `/VERYSILENT /SUPPRESSMSGBOXES /NORESTART /CLOSEAPPLICATIONS /RESTARTAPP` and quits; the installer replaces the program and starts it again. A portable or unpacked copy and a run from the sources get «Скачать с сайта» instead (`core/app_paths.is_installed`: the uninstaller next to the exe).
- Optional code signing of the build: `FLUXION_SIGN_THUMBPRINT` (a certificate in the store or on a token, signtool) or `FLUXION_SIGNTOOL_CMD` (a cloud signer) sign `FluxionBrowserLite.exe` before packing and the setup with its uninstaller; without them nothing changes (OWNER_GUIDE.md, «Подпись кода»).
- «Инструкция по инструментам»: the page «Установка и обновление».
- Помощь → «О Fluxion» works: the version, a link to the site djonros.github.io/Fluxion, the data folder and «Открыть сайт». «Доступна новая версия» opens the download section of the site (the installer is there); the GitHub release page is the second button. The installer's entry in «Установленные приложения» links to the site too.

### Changed
- An installed Fluxion keeps the user's data out of the program folder (`core/app_paths.py`): chats, indexes, logs, the web cache, SearXNG settings and a user `config/config.yaml` are in `%LOCALAPPDATA%\Fluxion` (`data`, `config`), next to the models and the training environment. The first start of the new version copies `data` and `config` from next to the exe there once (the old folders stay; the training environment is used where it is). A file `portable.txt` next to the exe keeps everything in the exe folder, as before. Runs from the sources are unchanged.
- `fluxion-update.bat` says it is a developer tool and refuses an archive with the same or an older `APP_VERSION` than the folder has (`--force` accepts it): a stale `Fluxion-main-fixed.zip` in Downloads rolled the code back.

### Fixed
- Pillow is in `requirements.txt`: the OCR tests of «Архив КД» failed on CI.

## [0.20.0] — 2026-10-27

### Changed
- «Инструкция по инструментам» replaces «Памятка»: Помощь → «Инструкция по инструментам…» (F1); one page per tool in `desktop_browser/manual/` (getting started, chat and documents, KOMPAS-3D, AutoCAD, design archive, agent and training), every page in the same parts — «Для чего», «Как запустить», «Пошагово», «Что получится», «Если не получается» — with the Pro mark; the contents on the left, search on top, «Открыть инструмент» opens the tool of the page; the windows of the tools have «?» (and F1) that open their page. The developer note on adding pages moved to CONTRIBUTING.md.

### Added
- «Инженерный калькулятор», second stage. «Рама»: a whole trailer frame — spars, cross-members, a V-drawbar — as a grillage by the stiffness method (`calc/frames.py`): bending and torsion of every member, rigid (welded) or hinged (bolted) cross-member joints, axles and the coupling as supports (a single-axle trailer needs the coupling), the whole deck load and point loads left, right or in the middle; the forces in each member, σ, τ from the shear and the torsion (Bredt's for tubes), σэкв, the reactions, the deflection of the spars, the welds of the cross-members all round, a plan view coloured by the margin and the next profile for the members that do not pass. Lateral-torsional buckling of open sections (Mcr with Iw and J, φb by СП 16 прил. Ж) — on the beams with the spacing of the restraints and on every open member of a frame; compressed members on the new tab «Стойки» (φ by СП 16 п. 7.1.3, curves a/b/c, μ by the end fixing, with a bending moment too); the local stress in the web under a force and over a support (σloc = F/(tw·(b + 2tf))). The sections know J, Wt, Iw and their buckling curve. The stiffness matrices are solved in their band (`calc/linear.py`): a multithreaded OpenBLAS spent a third of a second on each system.
- «Инженерный калькулятор» (package `calc`): Инструменты → «Инженерный калькулятор…», `/расчёт вопрос` in the chat, «Расчёт, …» or «посчитай балку …» by voice. Five calculations by formulas, not by the model: welds (fillet and butt, a moment in the plane of the weld; craters, the least leg and 1,2·t noted), bolts (shear, bearing, tension, tightening torque, friction), beams on any supports (a stiffness solver: spans, overhangs, fixed ends, point, partial distributed loads and moments; σ, τ, the deflection of each span against l/[f] and 2·l/[f] for an overhang, reactions, diagrams of M and the deflection; channels ГОСТ 8240 and I-beams ГОСТ 8239 from the tables, tubes, bent channels, strips and rounds computed from their sizes), sheet bending (the least radius by the grade and the rolling direction, the flat length with the same K table as the KOMPAS parts, the force in a V-die, the press) and shafts (static strength by σэкв, fatigue with Kσ, ε, β, the parallel key by ГОСТ 23360). Machine building (the margin against the yield point, [n] = 1,5, kд for the road loads of trailers) or СП 16.13330 (Rwf, Rwz, Rbs, Rbp, Rbt) on the welds and bolts tabs. The verdict «запас 1,1 — мало: катет 8 мм даёт запас 1,6» and the suggestions — the next profile, leg, bolt, diameter, key length or a stronger grade — are calculated too. Units as typed: кН, кгс, тс, мм, м, Н·м, кН/м. The chat model only reads the question into the inputs (asks for what is missing) and says the verdict in plain words under the numbers; the calculator window opens with the chat calculation. σт, σв by thickness and E are in the materials catalog (`strength`, `elastic`). The calculations are free; the report in Excel and PDF with the formulas and the diagrams is Pro (`calc_report`).
- «Архив КД» reads AutoCAD drawings and old Office files too (`rag/legacy_files.py`): DXF with ezdxf — texts, multiline texts, title block attributes, dimension texts written by hand, the year from $TDCREATE; DWG through the ODA File Converter when it is installed; .doc and .xls by their UTF-16 and one-byte text runs, without the names Word and Excel keep in every file. A file that cannot be read is listed and the update goes on; a scan up to 300 megapixels is read (a JPEG decoded scaled down).
- «Архив КД» (Pro, `design_archive`): search over a design archive with answers and sources. Инструменты → «Архив КД (Pro)…» takes the archive folders and builds a full-text index (SQLite FTS5, `rag/archive.py`, kept apart from the project index): KOMPAS-3D files are read without KOMPAS as zips (`rag/kompas_files.py`: designation, name, material, mass, title block people, creation date, the components of specifications and assemblies), PDF/Word/Excel/PowerPoint by pages, scans (pictures, PDF pages without text) by the OCR built into Windows (`rag/ocr.py`, through PowerShell, nothing to download). The update reads only new and changed files, drops the gone, shows progress, stops and goes on from where it stopped; `.bak`/`~`/`$$$` copies are skipped. In the chat `/архив вопрос` answers from the archive with «Источники»; a product number (the folder) and years («после 2019», «2016–2018», the year from the KOMPAS creation date — the file date is the cloud sync date) narrow the search.

### Fixed
- The AutoCAD norm control did not work in the Lite build of 0.18 and 0.19: ezdxf was missing from the Python the build was made with. It is in the build now.

## [0.19.0] — 2026-10-25

### Changed
- The reports on a KOMPAS-3D assembly (statement, metal, welds, paint, workload), their norm control with «Исправить в модели» and «Задать материал», and the norm control of AutoCAD drawings are features of Fluxion Pro now (`assembly_report`, `acad_check`): the menu items say «(Pro)», without a licence the window explains how to activate it, `python -m cad --report/--acad` and `fluxion-acad.bat` stop with exit code 2. Building parts in KOMPAS-3D by a description stays free.

## [0.18.1] — 2026-10-24

### Fixed
- The site address is `djonros.github.io/Fluxion/` (GitHub Pages is case sensitive here): the button to the prices in «Помощь → Лицензия…» opened a 404 page and the model catalog was not updated from the site.
- The file name in «Источники» and the folder of a borrowed model are taken from a Windows path on any system (the tests failed on Linux CI).

## [0.18.0] — 2026-10-24

### Added
- AutoCAD norm control (for everyone): Инструменты → «Нормоконтроль чертежа AutoCAD…», `/автокад file.dwg` in the chat, `python -m cad --acad`, `fluxion-acad.bat`. A DWG is opened as a read-only copy in AutoCAD (COM) or converted by ODA File Converter and read as DXF with ezdxf (new dependency). The frames of ГОСТ 2.301 formats in the model or on the sheets, title blocks as attribute blocks or texts over the frame, ЕСКД or СПДС by the stamp; remarks: empty stamp fields, the scale in the stamp against the frame or the viewport, ГОСТ 2.302 scales, ГОСТ 2.304 fonts and heights, objects on layer 0, colours and linetypes not ByLayer, Defpoints, empty layers, dimensions with an overridden value, missing xrefs, objects outside the frame. Each remark is marked before the Excel report is made, the marks are kept per drawing.
- «Памятка» in the Инструменты menu: short instructions on every feature with a search over all of them; one Markdown file per topic in `desktop_browser/notes`, the first «# » line is the title, the file name prefix sets the order.
- «Исправить в модели…» in the warnings of an assembly report (cad/fix.py): bought units left out of «Прочие изделия» are moved there in the specification of their assembly — the section of their specification object changes, or an object is created (with the designation and the name of the component) when there is none. The list of fixes and the files that change are shown first and the designer agrees; every file is copied to «Резервные копии Fluxion» next to it with the date; then the fixes, then the report again. The files of the bought units (often a shared library) are never changed; a model open in KOMPAS-3D is not touched; an assembly without a specification gets one (the usual style of GRAPHIC.LYT).
- «Задать материал…» in the warnings of an assembly report: the details without a material (or with the KOMPAS default «Сталь 10») are ticked, the material or sortament is chosen in the «Материалы» library of KOMPAS-3D (Полином, `Ascon.Polynom.Materials.Integrator`) — its designation as KOMPAS keeps it and its density — and after the consent (files outside the folder of the product are pointed out) and the backups it is written into the detail files (a local detail — the file it lives in), then the report is made again. A detail open in KOMPAS-3D is not changed.
- Links to the objects of a report: the designations in the Excel workbook open the file of the part or the assembly (a local part — its assembly), a double click on a row of the warnings opens the model, and the chat lists the workbook, the product and the models of the warnings under the report.
- Warnings of an assembly report for models from outside the product: «Модель из другого проекта» and «Модель из общей библиотеки» (a folder «Покупные», «Изделия», «Библиотека»…). The folder of the product is the folder named by its number above its assembly (`…\792720`), else the folder of the assembly; the KOMPAS-3D libraries and standard items are not warned about, and of a borrowed subassembly only the subassembly itself. The message has the path; a double click on it in the warnings window shows the file in its folder; the mark is remembered for the product like the others.
- «Пакет на лазер» (Pro): Инструменты → "Пакет на лазер (DXFka)…" exports the flat patterns of every detail cut from a sheet (a sheet-metal body or a "Лист …" material) of an assembly — subassemblies, executions and local details included — as DXF 1:1 without frame and texts, into subfolders by thickness. The core of DXFka 2.0 is part of Fluxion now (package `dxfka`: the walk, the export and the worker unchanged; its tkinter UI and its own licensing left out); `cad/laser.py` drives it, the window shows the progress in the chat and asks the thickness or the manual step when needed, and ends with the DXF count per thickness and a link to the folder.
- Answers from documents cite their sources: every indexed fragment of a PDF, Excel or PowerPoint file knows its page, sheet or slide ("стр. 3", "стр. 3–4", "лист Смета", "слайд 5"); the model gets the fragments titled "Договор.pdf, стр. 3" and is asked to put the fragment number after every fact and not to guess; under the answer the chat lists "Источники" — file and page — and a click opens the document. Documents indexed before need indexing again to get the pages.
- «Из документов…» on the «Обучение» page (`finetune/doc_dataset.py`): a training dataset from your own documents — PDF, Word, Excel, PowerPoint, txt and md, files or a whole folder. The chat model reads them in fragments of about 3000 characters and writes question–answer pairs on each (JSON schema; a failed call is skipped, repeated questions are dropped). The pairs are reviewed in a table — an answer is edited in place, a bad pair unticked, the source (file, fragment) shown, the review kept as a draft when the window is closed — and the ticked ones are saved as ChatML JSONL in `data/datasets` and put into the dataset field. It runs without a graphics card (slowly on the CPU, fast with a cloud model); the training itself still needs an NVIDIA card.
- «Мой стиль» (Pro, `orchestrator/writing_style.py`): memos, explanatory notes and letters to customers in the user's own manner, without training. Инструменты → «Мой стиль письма…» takes 3–10 of the user's texts (files or pasted, the kind guessed and changeable); the chat model describes the manner once — address, signature, tone, length of phrases, set phrases, lists, dates and attachments, the differences between the kinds — and the description can be edited and is kept in `data/writing_style.json` with the samples. While the «✍ Мой стиль» chip under the chat is on, the request gets the description and the two samples closest to it (its kind first) in the system prompt; facts are taken from the request only, gaps are left [in brackets].

### Fixed
- The specification section of a component is read from the specification of its assembly (the subassemblies, local ones too, are opened invisible and read-only through their source documents): the property "Раздел спецификации" is often empty while the object is in «Прочие изделия», and valves and fittings were reported as bought units "in «Детали»". Executions with other designations ("А.1" and "А.1-01") are not mixed up.

## [0.17.0] — 2026-10-23

### Added
- Reports on a finished KOMPAS-3D assembly (for everyone): Инструменты → "Ведомость и металлоёмкость сборки…" or `python -m cad --report file.a3d`. The assembly is opened read-only and invisible and closed unsaved; one the designer has open is read and left open. The Excel workbook (`Документы\Fluxion CAD`, never overwritten) has: the summary statement in the shape of the build tree (positions from the specifications, the order of specification sections, subassemblies fold in Excel), the details with quantity on the product, mass and surface area, the metal report by material and sortament with a check against the mass in KOMPAS, the bought units ("Прочие изделия", kept out of the metal report and the remarks), the welds and the remarks a norm controller would make (no designation, no material, zero mass).
- Welds from the joints of details (`cad/welds.py`): in every assembly without fasteners two details are joined where flat faces of them lie in one plane and overlap; the seam goes around the common area, its leg is the smaller thickness of the two details (from the sortament, else the smallest overall size) but at most 12 mm, and the deposited metal is k²/2 × length × 7.85 g/cm³ × 1.2. Installations ("Установка …"), axles and details without a material are not welded. The sheet "Сварка" lists the joints of each welded assembly and a welding table by leg size. Subassemblies kept inside the product file are covered too.
- The sheet «Покраска»: the surface for shot blasting and painting — the details made here on the product, by material, without the materials that are not painted (stainless, aluminium, galvanised, copper alloys, plastics, rubber) and without both faces of every weld joint (the joints now keep their common area).
- The sheet «Трудоёмкость» (`cad/workload.py`): hours of the model by the number and complexity of the parts, for the norm and the bonus of the designer. Every detail counts once; its category comes from the operations of its build tree (read from KOMPAS, sketches and auxiliary planes left out): "простая" up to 3 → 0.5 h, "средняя" up to 10 → 1.5 h, "сложная" → 3 h; an assembly is 0.25 h + 0.02 h per component. The norms are `%APPDATA%\Fluxion\time_norms.json`, written with these defaults on first use.
- «Сталь 10 ГОСТ 1050» without a sortament, the material KOMPAS gives a new part, counts as no material: in the metal report and the remarks.
- Bought units are found by their name too ("Настил решетчатый …", "Фонарь …", "Клапан …", "Кран …", "Фитинг …", РВД, tyres, axles with their load…) when they are left in "Детали" or "Сборочные единицы": the report counts them as «Прочие изделия» and warns the designer.
- The disputed places come before the document and block it: the window lists every warning ("Внимание"/"Проверьте", what will go wrong in the specification and what to do) as a row to mark "Проверено", a bought unit also "Покупное" (unmarked: it is made here and the report is built again); "Сформировать отчёт" is enabled only when every row is marked. The marks are kept per product (`%APPDATA%\Fluxion\report_decisions.json`), so the next report asks about new places only, and the sheet «Предупреждения» shows "Проверено" for each. `python -m cad --report file.a3d --check` prints the warnings; without the marks the command line saves no report unless `--accept` is given. The workbook opens on the sheet «Предупреждения». Assemblies show no material in the statement (KOMPAS gives them «Сталь 10»).
- `openpyxl` in `requirements.txt` and in the Lite build.

## [0.16.0] — 2026-10-21

### Added
- Voice input in the chat (for everyone): the microphone button next to the input field or Ctrl+Space records the microphone until a pause in speech or a second press, recognises the speech on the computer with faster-whisper and puts the text into the input field (not sent unless "⚙ Настройки чата" → "Отправлять сразу после диктовки" is on). Speech models are a new "Распознавание речи" section of the "Модели" page: Whisper Base (0.1 GB, weak computers), Small (0.5 GB, the default, good Russian on a CPU) and Medium (1.5 GB), downloaded from Hugging Face with resume into `%LOCALAPPDATA%\Fluxion\models\speech`. Without a model the chat says where to get one; a missing or forbidden microphone is reported in plain words.
- Answers read aloud by the Windows voice (SAPI, a Russian voice when the system has one): the speaker button next to the microphone (also "⚙ Настройки чата" → "Озвучивать ответы", off by default) reads every answer, and "Озвучить" under each answer reads that one; pressing it again or "Стоп" cuts it off. Markdown is cleaned, code is not read ("Пример кода пропущен").
- The microphone, speaker and stop icons of the chat are thin line icons drawn in the colours of the theme (`desktop_browser/icons.py`), not emoji; recording shows a red stop square.
- Hands-free voice mode: the headphones button next to the speaker (Ctrl+Shift+Space) listens, sends what was said, reads the answer aloud and listens again, so a whole conversation, a part in KOMPAS with its questions included, goes by voice. "Стоп" said aloud, the button or the microphone switches it off, and so do three turns without speech. Recording gives up after 8 s without speech.
- A spoken "Компас, …" or "В компасе …" becomes the `/компас …` command (a slash cannot be said), in dictation and in hands-free mode.
- Typical part descriptions are read by rules without the chat model (`cad/quick.py`): bushing, plate, flange, nut, shaft with its steps, angle and the sheet parts with sizes given in figures. A part that took about 3 minutes with the 7B model on a CPU is built in under 5 s; the answer is marked "разобрано без модели". The rules answer only when the part type is clear and every number of the description went into a size or the material name; anything else goes to the model as before.
- `FLUXION_SMOKE_VOICE=<folder>` in the smoke mode of the exe: a Windows voice says a phrase into a WAV and the downloaded speech model must recognise it.

### Changed
- New dependencies: `faster-whisper` and `sounddevice` (the microphone); `pywin32` is listed in `requirements.txt` for Windows (it was needed by KOMPAS already). The Lite build leaves out PyAV and onnxruntime: Fluxion passes the samples to Whisper itself and trims silence without the VAD filter.
- Reading aloud skips file paths and says sizes as a person would ("100 на 96,15 мм" for "100.00 × 96.15 мм"); a part answer is read without the list of sizes the chat shows.

### Fixed
- The light theme shows the green texts (the model in the status bar, PRO, finished steps) in a darker green: the lime of the dark theme was unreadable on white.

## [0.15.0] — 2026-10-21

### Added
- A part in KOMPAS-3D from a description (prototype, for everyone, Windows with KOMPAS-3D and `pywin32`): a chat message starting with "/компас " or "/kompas ", or the new top menu "Инструменты" → "Деталь в КОМПАС…" (takes the text of the chat input or asks for it). The chat model picks one of six templates (plate, flange, bushing, shaft, angle bracket, hex nut) and the sizes, the chat shows what it understood and which sizes were taken by default, and KOMPAS builds the part in the background and saves it to `Документы\Fluxion CAD`. Errors (no KOMPAS, no `pywin32`, sizes that do not fit) are reported in plain words. The same works from the command line: `python -m cad "описание"`, `python -m cad --demo`.
- Templates of the `cad` package got holes in side faces and chamfers: blind holes in both ends of a plate and a chamfer on its outer contour, a cross pin hole through a shaft at a given height, chamfers on the end faces of a shaft and a bushing. Operation lists can sketch in the XOZ and YOZ planes with an offset, cut in either direction or both ways, and chamfer edges picked by a point on them.
- Material of the part: a reference of common grades with GOST designation and density (Сталь 3/20/45, 40Х, 09Г2С, 08пс, galvanised steel, 12Х18Н10Т and AISI 304, АМг2/3/6, Д16Т, ЛС59-1 brass, БрАЖ9-4 bronze, СЧ20 cast iron, caprolon, PTFE), recognised in free text ("из стали 45", "нержавейка", "алюминий", "д16", "40X" typed in Latin). KOMPAS gets the material and density (it shows in the part properties), and the chat answer ends with the mass of the part.
- Fluxion asks before building: when the main sizes of the part (e.g. the length of a bushing, the outer diameter of a flange) or the material are not in the description, the chat asks one short question with everything missing; the next message is the answer (no "/компас" needed), "по умолчанию" takes the defaults and "отмена" cancels. At most two questions, then the part is built with defaults and the answer says which. An unknown material is asked about, not guessed. The command line asks too (`--no-ask` builds at once).
- The materials reference is a catalog file now: `cad/materials.json` ships with Fluxion and `%APPDATA%\Fluxion\materials.json` adds to it (an entry with the same name replaces the shipped one). Each material has a name for KOMPAS, a short name, kind (solid, sheet, checker plate), density, synonyms for recognising it in text and, for sheets, the thicknesses it is rolled in. The catalog has sheets of Ст3, 08пс, 09Г2С, galvanised steel, 12Х18Н10Т, AISI 304, АМг2 and АМг3 with their usual thicknesses, and "чечевица" checker plate (ГОСТ 8568-77) of Ст3 and 09Г2С in 3, 4 and 5 mm whose mass is taken from the mass of 1 m² (KOMPAS gets the equivalent density; the table values are marked to be checked against the standard). Top menu "Инструменты" → "Каталог материалов…" lists the catalog, opens the user's file and imports a CSV or Excel table (columns name, grade/GOST, density, thicknesses, synonyms, kind, mass of 1 m²); bad rows are listed and skipped.
- Sheet-metal parts with bends in KOMPAS: bent angle, angle bracket with holes in the flanges, U channel, Z profile, tray (2 sides) or box (4 sides, open corners) and shelf with a turned edge on one or two sides. Parameters: sheet thickness, inner bend radius (default = thickness), neutral layer factor K (default from the Romanovsky table for r/t), flange lengths by the outer size (or the inner one when the description says so — the answer says which), bend angle for the angle, width, holes. Fluxion unfolds the part in KOMPAS, measures the flat pattern and saves it as "<name> — развёртка.dxf" next to the .m3d: a plain R12 DXF with the contour and holes on layer CUT and the bend lines on layer BEND, without the drawing frame, ready for laser cutting. The chat answer gives the flat size, the DXF and the mass. A thickness the chosen sheet is not rolled in is asked about, with the nearest ones offered.

### Changed
- A new part never overwrites a file in `Документы\Fluxion CAD`: it is saved as "name (2).m3d" and so on.
- While Fluxion builds a part, KOMPAS answers its own "save changes?" questions with "No" (the user's setting is restored afterwards), so a build never stops on a dialog.

### Fixed
- The window could crash on close or during a later status check ("QThread: Destroyed while thread is still running", or an access violation): background workers of the chat, the agent, KOMPAS and the status check are now kept alive until their thread ends and forgotten before they are deleted.
- The server could not open its database on a fresh install: the folder of the default SQLite database (`./data/fluxion.db`) is created on startup.
- The Lite build carries the `cad` package, `cad/materials.json` and `pywin32`, so "Деталь в КОМПАС" works in the exe, not only from the sources.

## [0.14.0] — 2026-10-13

### Added
- A short sound when Fluxion finishes an answer in the chat or the agent (`assets/message.wav`, played with `winsound` on Windows, the system beep elsewhere). Not after an empty answer or Stop; switch it off in "⚙ Настройки чата" → "Звук, когда Fluxion ответил".
- The "Модели" page has a search box and filters: kind (code, texts and documents, weak computers, project search, installed, free, Pro) and video memory, including "Моя видеокарта (N ГБ)" when an NVIDIA card is found (`nvidia-smi`).
- New models arrive without a release: the catalog moved to `core/model_catalog.json`, the website publishes it as `data/catalog.json`, and the page fetches it in the background on open and on "Обновить". Fetched records are checked (Hugging Face repo, one plain `.gguf` file name) and cached in the models folder for offline use; they cannot change the default model, and a record can ask for a newer app with `min_app_version`. `FLUXION_CATALOG_URL=off` switches fetching off.
- "Скачать по ссылке…" on the "Модели" page (free): paste a Hugging Face link (model page, file link or `hf.co/owner/model:Q4_K_M`), pick a GGUF file from the list (sizes shown, Q4_K_M preselected) and it downloads with resume like a catalog model, checked against the SHA256 that Hugging Face reports. Gated, split and mmproj files are listed but cannot be picked; the dialog says models outside the catalog are not tested with the agent.
- General text models for letters, documents and translations: Qwen2.5 1.5B and 7B Instruct (free) and Qwen2.5 14B Instruct (Pro).
- The project index reads documents: PDF, Word (.docx), Excel (.xlsx), PowerPoint (.pptx) and CSV, so the chat answers from contracts, reports and tables in the folder. PDF needs `pypdf` (added to `requirements.txt`); damaged, password-protected and files over 50 MB are skipped.

### Changed
- "Модели" and "Обучение" left the sidebar: they open from the new top menu "Модели" ("Скачать и выбрать модели…" Ctrl+M, "Облачная модель по API…", "Обучение модели…"). The sidebar keeps "Чат" and "Проект".

### Fixed
- "⚙ Настройки чата" → «Модель» was greyed out with the built-in engine: the list was taken from Ollama only. It now lists the chat models downloaded on the "Модели" page (or imported); the choice switches the model without a restart and is remembered.
- Splitting a large text file for the index took quadratic time (every piece was searched from the start of the file).

## [0.13.0] — 2026-10-09

### Added
- "Облачная модель по API" section on the "Модели" page (Pro): provider (OpenRouter, Groq, Together AI, OpenAI or any OpenAI-compatible address), key, model with a "Список моделей" button, a "Проверить связь" one-token test request that explains a rejected key, missing model, empty balance or rate limit, and a switch to use the cloud model instead of the local one. Saving switches the chat and agent engine at once, without a restart. Until now the API backend could be turned on only with `FLUXION_API_*` environment variables, which a buyer of the build could not find. Settings are kept per user in `%APPDATA%\Fluxion\cloud_api.json` (`core/cloud_api.py`); variables set in the system or `.env` still win and the section says so.

### Fixed
- The engine chip and the chat's model box showed the Ollama model name while the API backend was running; they now show the cloud model.

## [0.12.3] — 2026-10-08

### Fixed
- Indexing a project in the app said "Ollama недоступна": the code-search model was taken from the app's models folder only at startup and only with the embedded chat engine, otherwise RAG fell back to Ollama. The app now looks for the downloaded BGE-M3 model at the moment of indexing (a model downloaded after start works) and uses Ollama only when the embedded engine is missing; without the model it says to download "BGE-M3" on the "Модели" page.
- Black console windows flashed over the app whenever it ran git, pip, winget, Python or docker (agent tests, git snapshots, training environment install, health checks): child processes now start without a console window (`core/proc.py`).
- Python 3.12 for the training environment is installed per user (`winget --scope user --disable-interactivity`): no installer windows and no administrator prompt.
- Training with the HF trainer failed on Windows after downloading the base model: `flash_attention_2` was requested although FlashAttention is not installed. It is used only when the package is present, otherwise PyTorch SDPA.
- The training log showed `&quot;` and `<b>` literally (lines were added as plain text), and a failed step ended with just "Команда завершилась с кодом 1". Lines are shown as written, status lines are bold, and a failure names the Python error (`Причина: ImportError: …`). Per-request HTTP lines and symlink warnings of the model download are no longer printed.
- A frozen build keeps the training environment in `%LOCALAPPDATA%\Fluxion\training_env` (a ready environment in the old `data\training_env` is still used): it survives a new version in another folder and a start from an archiver's temp folder. A copied environment without `pyvenv.cfg` ("No pyvenv.cfg file", exit code 106) is reported as damaged with a reinstall button instead of failing the run.
- Training and installing its environment are refused while the exe runs from an archiver's temp folder, with an explanation: everything installed there was lost when the archiver closed.
- Training failed with "Unsloth cannot find any torch accelerator" on a machine with an NVIDIA card: installing the ML stack (`pip install unsloth …`) replaced the CUDA build of PyTorch with the newest PyPI build, which on Windows is CPU-only. The stack is now installed with a constraints file pinning `torch==…+cu126` and the PyTorch CUDA index as an extra index. After installing, and before every training run, the environment is checked: PyTorch without CUDA is reported with a reinstall hint (or a driver hint when the card is not seen) instead of a traceback.
- Agent tests in the exe ran in the training environment once it was installed, and it has no pytest ("pytest is not installed"). A frozen build now picks the first interpreter that has pytest: system Python (`python`, then `py`) first, then Fluxion's training environment; when none has it, pytest is installed into Fluxion's own environment (never into the system Python). The Microsoft Store `python.exe` stub is skipped. The "pytest is not installed" error gives the install command.
- The moving bar and the "Обучение идёт · …" clock never appeared when training was started with the button: the start set the running flag directly instead of switching the activity on (it worked only for the environment install).
- Library deprecation notices (`FutureWarning`, `DeprecationWarning`) are no longer printed to the training log.
- Training crashed with "'charmap' codec can't decode byte 0x98": the trainer's output (UTF-8, unsloth prints emoji) was read in the console code page. Child processes now run with `PYTHONUTF8=1` and their output is decoded as UTF-8.
- A dataset in another format than ChatML printed one "no 'messages' key" warning per line (15 000 lines) and was found out only after the base model had been loaded. ShareGPT (`conversations`), Alpaca (`instruction`/`input`/`output`) and `prompt`/`completion`, `prompt`/`response`, `question`/`answer`, `input`/`output` records are now converted to chat messages; a file without a usable line is rejected before training with one message naming its fields and the supported formats, and the dataset chip on the Training page says "формат не распознан". A UTF-8 BOM is accepted.
- A crash of the app during training took the training log with it. The log of every training run and environment install is now also written, line by line, to `data\logs\training-<time>.log` (`env-install-<time>.log`) next to the exe, and native crashes (no Python traceback) are recorded in `data\logs\native-crash.log`.
- Training failed right after loading the base model with the trl 1.x installed in the training environment: `SFTTrainer` no longer accepts `tokenizer`, `max_seq_length`, `dataset_text_field` and `packing`. Both trainers now build an `SFTConfig` from the parameters the installed trl actually has (`max_length` or `max_seq_length`) and pass the tokenizer as `processing_class` when supported (`finetune/sft_compat.py`).
- Datasets with `problem`/`solution` and Russian `вопрос`/`ответ` fields are recognised. With "Макс. примеров" set, the dataset is read only up to that many records instead of parsing the whole file.
- Starting training on a dataset of more than ~20 000 records with "Макс. примеров: все" asks first and offers to take the first 5 000 (a run over 100 000 records on one 8 GB card takes days and a lot of RAM). The dataset chip shows the approximate number of records.
- Training a 7B model with the `low` preset ran out of video memory on an 8 GB laptop card at the first step ("No or negligible GPU memory available for fused cross entropy"). The `low` preset now trains on 1024-token sequences without LoRA dropout (unsloth's leaner fused kernels), packing targets ~3 characters per token (4 overflowed the sequence and was cut), the embedded chat model is unloaded before training, and an out-of-memory failure explains what to close or which smaller base model to pick.
- `warmup_ratio` was silently dropped with transformers 5 (the field is gone): it is passed as a fractional `warmup_steps`, which transformers 5 reads as a ratio.
- Progress bars of the trainer (`Loading weights: 37%|…`) filled the log with one line per update; each bar is logged once per 10 %. Empty lines are dropped.
- Stopping a training step waited up to 5000 seconds for the process to exit instead of 5.
- The agent could burn its whole iteration budget repeating one already executed action (seen with the 7B model in plan mode: the same `grep` nine times). Consecutive steps that execute nothing — a repeated action or an attempt on a blocked tool — are now counted: the observation warns from the second one, and the fourth ends the run with a plain explanation instead of the model's last observation.
- Plan mode offered "▶ Выполнить план" after a failed run and stored the failure text as the plan. A plan is kept only when the agent finished successfully. The plan-mode instruction now tells the model to read each file once and then call `finish` with the plan: with the old wording the 7B model kept re-reading files instead of answering.

### Added
- Training page: a "Переустановить окружение" button under a ready training environment (with a confirmation): before, the install button disappeared once the environment was ready, so a broken one could only be fixed by deleting its folder by hand.
- Training page: a moving progress bar and a live line "Обучение идёт · 12 мин 05 с · последняя строка журнала — 8 с назад" (also for installing the training environment), so a long silent step is distinguishable from a hang; after 5 minutes without output it explains what to do.
- Prices: the site has a "Цены" section (Free, Pro 1 990 ₽ one-time with a year of updates, renewal 990 ₽ a year, launch price) with an order button that opens a pre-filled letter. Numbers and the launch offer live in `website/site.json` (`pricing`).
- The licence dialog has a "Купить Pro…" button that opens the price section of the site.
- Update period of a licence: a Pro key covers every build released within 365 days of the day it was issued (`licensing/release.py`: `RELEASE_DATE`, `UPDATE_PERIOD_DAYS`). Those builds keep Pro forever; a later build runs as Free, shows "PRO (обновления закончились)" with the covered date and offers a renewal, which is a fresh key. Keys without an issue date are not limited. `/license status` prints the covered date.

## [0.12.2] — 2026-10-06

### Fixed
- Lite build failed with `WinError 32` when `dist\FluxionBrowserLite` was held: `scripts/build_lite.ps1` now closes copies of the app (and QtWebEngineProcess) running from that folder, removes the old build with retries (antivirus/search indexer), builds into `dist\_build_tmp` and moves the result in when only an empty folder is left that Explorer or a terminal holds, and names the locked file when a file itself cannot be deleted.
- Agent `run_tests` used Fluxion's own interpreter, so a project whose pytest lives in its virtual environment got "pytest is not installed". The interpreter is now chosen in this order: `FLUXION_TEST_PYTHON` (when the file exists), the project's `.venv` / `venv` / `env`, `sys.executable` when run from sources, the bundled `data/training_env` of a frozen build, then `python` / `py` from PATH. The "pytest is not installed" error names the interpreter that was used and says how to fix it.
- Chat and the training log jumped to the bottom on every token, so earlier text could not be read while an answer was streaming. Scrolling is now sticky: the view follows new output only while it is at the bottom (within 8 px), keeps its position once the user scrolls up, and follows again after returning to the bottom.
- Training from the exe failed with `ModuleNotFoundError: No module named 'finetune'`: the training environment's interpreter cannot import from the exe's archive. The Lite spec (and Full, which reuses it) now ships plain sources of `finetune` and `licensing` in `pysource/`, and the trainer's `PYTHONPATH` points there.
- Built-in web search through the embedded browser raised `TypeError` on current PySide6 when called from a worker thread (`QMetaObject.invokeMethod` got a bare string instead of `Q_ARG`), so every search silently fell back to the plain DuckDuckGo provider.
- "Work without git" could not be switched on: the stored `agent_git_enabled = 0` was read back as enabled (`0 or 1`), so the agent kept its git tools.
- Test runs of the desktop window could end with a crash at interpreter exit ("QThread: Destroyed while thread is still running", non-zero exit code although every test passed): tests now close the windows they open.
- In a frozen build relative `paths.data_dir`, `paths.repos_dir` and `rag.chroma_dir` followed the working directory (a shortcut or an archiver's temp folder); they are now anchored to the exe folder right after settings are loaded.

### Added
- `fluxion-build.bat`: rebuild the exe from the current code without updating (`--lite`, `--full`); a thin wrapper over `fluxion-update.bat --build-only`, so the pre-build checks and the post-build verification stay in one place.
- `fluxion-public-check.bat` (`scripts/check_public.ps1`): read-only audit before the repository is made public — private keys, `.env`, `keys/`, `data/` and tokens anywhere in the history, internal documents, archives and large files, personal data in commits. Exit code 1 when there are blockers.
- Futility breaker in the agent: after two consecutive failures of the same tool (any arguments) the observation carries a warning, and the third attempt in that run is not executed — the agent has to change approach or finish. A success resets the counter; the verification gate's own test run is not counted.
- Warning banner when the exe is started from a temporary folder (archive opened in an archiver, recycle bin): data, the training environment and models would be lost. Detection is the pure predicate `desktop_browser.runtime.is_temp_run`.
- Pro trial: three file edits by the agent without a licence, each confirmed in a dialog ("Пробная запись: <path>. Разрешить? Осталось попыток: N"). State is kept in `%APPDATA%/Fluxion/trial.json` (`data/trial.json` from sources) and bound to the machine on the first edit (`licensing/trial.py`: `trial_remaining`, `trial_consume`, `trial_reset`). `CodingAgent` got the `write_confirm(path, kind)` callback, asked before `write_file` / `edit_file` change anything.
- Plan mode in the chat: the "План" chip makes the agent answer with a numbered plan without touching files; "▶ Выполнить план" under the answer runs the agent on that plan.
- Ctrl+Enter in the chat input sends that one message through the agent without changing the chips.
- Agent settings in the "⚙ Настройки чата" popover: "Макс. итераций" (1–50) and, with Pro, "Без лимита". `CodingAgent(max_iterations=0)` means no limit, bounded by a hard cap of 200 iterations, a stop request and the loop breakers.
- "Git: …" button in the chat settings: shows whether the project is a git repository and offers to initialise one, work without git tools or switch them back on. The dialog existed in the code but no button opened it.
- The chat shows the agent's iteration count and verification result in the answer's meta line.

### Changed
- Repository hygiene before going public: the update archive, patch files and `docs/internal/` are no longer tracked (they stay on disk and are listed in `.gitignore`).
- The agent lives in the chat: the separate "Агент" page and the "Агент" menu are gone (sidebar: Чат, Проект, Обучение, Модели). Mode switches "Агент: файлы" and "План" sit in a slim row under the input; the header's "⚙ Настройки чата" popover holds the model selector (moved from the header), the iteration limit and the git button.
- The "Агент: файлы" chip now decides write access: with it the agent may change files (Pro, or trial edits), without it — also via Ctrl+Enter — the agent is read-only. Previously any agent run from the chat wrote files whenever a Pro licence was active.

## [0.12.1] — 2026-10-02

### Changed — Docker/SearXNG only on request
- The app no longer starts Docker Desktop and the SearXNG container at every launch (it rarely helped: the search provider was chosen once at startup, before the container came up). Built-in web search (DuckDuckGo via the embedded browser / lite page) is the default; **Правка → «Расширенный веб-поиск (SearXNG в Docker)»** switches SearXNG on or off, remembered in QSettings (`FLUXION_SEARXNG=1` without the menu), and the health page's fix button enables it too. `OptionalSearxngProvider` (web/search_backend.py) uses SearXNG as soon as it answers, without a restart, and falls back per query; `web.pipeline` no longer replaces such a provider. Switching off stops the container without launching Docker.
- Fixed: with SearXNG off, the agent's `web_search` reported "SearXNG is not reachable" although built-in search worked.

### Fixed — Training page
- "⚙ Дополнительно" squeezed its fields into thin strips (the page could not grow): the page scrolls now, the toggle reads «▸/▾ Дополнительные настройки», labels are plain-language with tooltips, and a note explains what building the GGUF needs (`LLAMA_CPP_DIR`).
- A trained model was registered only in Ollama and never reached the app's own engine: after the GGUF export it is copied into the models folder under the chosen name and appears in the chat's model list (`ModelManager.import_from_disk(target_name=…)`).

### Fixed — Behaviour the docs described but the code did not do
- `SEARXNG_URL` was documented but not read; `config/.env` (the documented place) was not loaded — both work now (real environment variables still win).
- The agent page started agents with 8 steps although the agent's default is 15 — the window now uses 15.
- Without Pro, a configured API backend fell back to Ollama; it now falls back to the free embedded llama.cpp engine when available (a clean machine has no Ollama).

### Documentation
- README, USER_GUIDE (now app-first), configuration (every variable the code reads, engine selection), quick start, install, FAQ (what leaves the computer: search queries go to DuckDuckGo; where data is stored), web search, agent, chat, fine-tuning, troubleshooting, privacy, deployment (SaaS mode, required secrets), OWNER_GUIDE, CONTRIBUTING, README-TRAIN and the extension README checked against the code and rewritten where stale.
- Tests never touch the developer's real models folder (`tests/conftest.py`).

## [0.12.0] — 2026-09-30

### Added — Pro model catalog
- Three Pro models in `core/model_manager.MODEL_CATALOG`, all Qwen2.5-Coder (same chat template, agent grammar and llama.cpp support as the default model; Apache-2.0; single-file GGUFs verified on Hugging Face): 7B Instruct Q8_0 (8.10 GB), 14B Instruct Q4_K_M (8.99 GB), 32B Instruct Q4_K_M (19.85 GB), from `bartowski/*-GGUF`.
- New Pro feature `model_catalog` (enabled by every Pro licence, existing keys included). `ModelManager.download` refuses Pro models without it before any network request, so no caller can skip the check; `model_allowed()` is shared with the UI.
- "Models" page: each card shows a one-line summary and a PRO mark; without a licence the button reads "Доступно в Pro" and explains how to activate; activating a licence refreshes the buttons. Licence dialog lists the catalog among Pro features.
- Website: Pro models in the table with a Pro label and "in the app, with a Pro licence" instead of a file link; `catalog.json` carries `pro` and `summary`.
- Docs: new `guides/models.md`; the Pro table in `guides/licensing.md`.

### Fixed — Model download stuck with "416 Range Not Satisfiable"
- Resuming asked the server for bytes past the end when the `.part` file was already complete (or larger than the remote file), and every retry failed with 416. Now a complete part is finished, an oversized one restarts from scratch; a stream that ends early keeps the part and says that the next click resumes; the result must be a GGUF file (an error page is no longer saved as a model). Errors are short and readable instead of a long signed CDN URL (`ModelDownloadError`).
- The status bar showed the Ollama `model` setting (e.g. `qwen3.5:9b — offline`) on the llama.cpp engine; it now shows the GGUF file or "не скачана", and refreshes after a download.

### Added — Simpler licence activation
- Licence dialog: **Загрузить файл ключа…**, drag & drop of a key file, and a one-click **Активировать ключ из файла …** when a valid key file is in Downloads, on the Desktop or next to the program (top level only, every candidate passes the offline signature check). Pasted text may be a whole e-mail or a key wrapped over several lines (`licensing.store.extract_key / activate_text / activate_file / find_key_files`). Activating refreshes Pro features in the window at once.
- `/license activate` in the CLI accepts a path to a key file; `issue-key.bat` tells the owner to send the `.key` file and opens it in Explorer.

### Fixed — Website text
- The site said the agent edits code and runs tests without mentioning that writing files is a Pro feature (free agent is read-only).

## [0.11.1] — 2026-09-27

### Fixed — The app required Ollama on a clean machine
- Without an explicit `backend`, the embedded llama.cpp engine was chosen only if a model was already downloaded, so a fresh install fell back to Ollama. It is now chosen whenever llama-cpp-python is available (the builds ship it); installation detection falls back to an import for frozen builds.
- The llama.cpp engine loaded the model at startup; without a model the engine failed, the window opened without settings and the first-run wizard, which downloads the model, never appeared. New `LazyLlamaCppBackend` (used by `BackendFactory`) starts without a model, reports unavailable until the file exists and loads it on the first request: a model downloaded while the app runs works without a restart, and choosing another model reloads it.
- A `gguf_path` bundled from the build machine (non-existent elsewhere) no longer hides the model downloaded into the app's models folder: `resolve_gguf_path` is shared by the engine and the wizard's model check.
- Downloading a model on the "Models" page now selects it with the auto-detected engine too (it required an explicit `backend: llama_cpp`).
- Tests: `tests/test_clean_machine.py`; the default backend in tests no longer depends on whether llama.cpp is installed on the developer machine (`tests/conftest.py`).

## [0.11.0] — 2026-09-27

Website with downloads, training presets as files.

### Added — Website
- Download page (`website/`, built by `scripts/build_site.py`): the app (Lite/Full buttons resolved in the browser from the latest GitHub release, newest archive per kind, fallbacks to the release page; Full can point to an external URL via `website/site.json` since it exceeds GitHub's 2 GB asset limit), models (table generated from `core/model_manager.MODEL_CATALOG` with Hugging Face links) and training presets (from `presets/training/*.json`). Hero: Bernoulli's lemniscate with a moving point and its tangent — the "fluxion"; static with reduced motion.
- `.github/workflows/pages.yml`: publishes the page at the site root and the MkDocs documentation under `/docs/` on every relevant push (Pages source: GitHub Actions).
- `tests/test_website.py`: every catalog model and preset is on the page, published presets are valid, internal links resolve, the site's repository matches the in-app update check.

### Added — Training presets as files
- `finetune/presets.py`: `fluxion-training-preset` v1 JSON — strict loading (known fields only, value ranges, size limit) and a base-model allowlist (Qwen2.5-Coder 1.5B/3B/7B Instruct): trainers load the base model with `trust_remote_code=True`, so a preset from the internet must not be able to name an arbitrary repository.
- Presets `economy` and `standard` (identical to the built-in ones, enforced by a test) and `quick-check` (1 epoch, 200 samples).
- Training page: **Load from file…** fills trainer, epochs, sample limit and base model; choosing a built-in preset drops the file. The pipeline applies the file and passes `--settings-file` to `finetune.train_unsloth` / `finetune.train_hf`.
- `tests/test_training_presets.py` (validation, rejected base models, pipeline wiring) and window tests for the button.

## [0.10.0] — 2026-09-27

Production-readiness release: agent reliability and security fixes, structured
tool calls, semantic code search, agent benchmark, updater/test/release tooling,
project cleanup. Plain-language summary: `docs/internal/RELEASE_NOTES_0.10.0.md`.

### Added — Release tooling
- `fluxion-release.bat`: checks the repo and that tag `v<APP_VERSION>` is free (locally and on GitHub), runs tests, shows the changes, asks whether to publish local `config` edits, commits, tags, pushes and creates the GitHub release with the newest Lite/Full archives (files over GitHub's 2 GB limit are skipped) via GitHub CLI, or explains the web steps. `--check` runs the checks only. A folder downloaded as a zip can be connected to the repository without touching the files.
- `tests/test_release.py`: CHANGELOG section and release notes for the current version, crash reports carry `APP_VERSION` (was hard-coded `desktop-0.9`), numeric update comparison.
- Version 0.10.0; VS Code extension 0.1.1 (manifest fix).

### Fixed — Tests hermetic for CI
- `tests/test_training_pipeline.py` no longer depends on a Pro licence activated on the machine (CI has none), Windows-only auto-install tests are skipped elsewhere.

### Fixed — Lite build failed ('tuple' object is not callable)
- `fluxion-desktop-browser-lite.spec`: when the bundled assets were narrowed to the window icon, the comma after the tuple ended up inside the trailing comment, so two `datas` tuples became a call. New `tests/test_build_specs.py` compiles every spec with warnings as errors and checks that the entry script, `datas` sources and the exe icon exist; it runs in `fluxion-update.bat` before the build and in `fluxion-test.bat`.

### Changed — Project cleanup, part 2 (owner decisions)
- Removed the legacy desktop app (`desktop/`, `run_desktop.py`, `fluxion-desktop.spec`): the exe is built from `desktop_browser`. Its window tests (45) are ported to `tests/test_desktop_window.py`, `tests/test_training_pipeline.py` now tests `desktop_browser.training` (the only copy tested before was the legacy one). `fluxion-desktop.bat` launches `desktop_browser`.
- **Fixed (found by the ported tests):** `desktop_browser.training.install_training_environment` had a merge leftover — the offline install from the Full build's wheel pack crashed with `UnboundLocalError`, and the online install installed an unpinned torch and the ML stack a second time. Restored the licence-file hand-over (`FLUXION_LICENSE_FILE`) to the trainer subprocess, which the legacy copy had and the new one lost. Regression tests added.
- **Fixed:** tests of the desktop window wrote to the developer's real chat history (`data/chats.json`); `tests/conftest.py` isolates it for every test.
- Removed `fluxion-desktop-browser.spec` (superseded by the Lite spec), `fluxion-license.bat` (superseded by `issue-key.bat`), `scripts/export_training_package.py` (unused).
- Batch files consolidated: removed `fluxion-deploy.bat` (duplicated setup + launch menu + tests) and `fluxion-web.bat` (created SearXNG without the JSON-format settings → web search got 403; the app starts SearXNG itself, `scripts/setup_searxng.ps1` for CLI/server). `fluxion-setup.bat` rewritten for the llama.cpp product: optional `.venv`, requirements, embedded engine (prebuilt CPU wheel first, source/GPU build via `install_llamacpp.ps1` as fallback), optional server deps, verification; no Ollama. Launchers (`fluxion-desktop.bat`, `fluxion.bat`, `fluxion-server.bat`) use the project `.venv`. Fixed broken blocks (`echo … (~4.7 GB)` inside `( … )`) of the old setup/deploy.
- **Fixed:** `fluxion-vscode.bat` branch without `code` in PATH never worked (missing `if`, variable expanded at parse time); rewritten. The VS Code extension manifest pointed to `./out/extension.js`, which nothing builds — the extension failed to activate; now `./src/extension.js`.
- `scripts/install_llamacpp.ps1`: uses `$env:FLUXION_PYTHON`; `pip --user` only outside a virtual environment (it is rejected inside one).
- `issue-key.bat` converted to CRLF line endings (LF breaks label jumps in cmd).
- Internal notes moved to `docs/internal/` (DOGFOOD log, roadmap, video script) and excluded from the docs site; README/USER_GUIDE/install/web-search docs updated to the new set of batch files.

### Changed — Project cleanup
- Removed `reference/` (unrelated seq2seq/LSTM tutorial code, not used anywhere).
- `REMOVED_FILES.txt` lists paths removed from the project; `fluxion-update.bat` deletes them from an installed copy (inside the program folder only, never config/data/models/.git/venvs; they stay in the backup for `--rollback`). Previously copy-over updates never removed anything.
- Fixed: `fluxion-web.bat` and `fluxion-deploy.bat` managed a SearXNG container with the old project name `vibe-coder-searxng` on port 8080, while the app and `setup_searxng.ps1` use `fluxion-searxng` — the bats tried to create a second container on a busy port. Web fetcher user agent `VibeCoderBot` → `FluxionBot`.
- Fixed: desktop_browser told users to run `python -m desktop` (the old app) when the engine is missing; now `python -m desktop_browser`.
- Window icon: square `assets/icon-256.png` (from `icon.ico`, same as the exe icon) instead of the non-square 1664×928 `icon.png`; the exe bundles only this file instead of the whole `assets/` folder (−4.5 MB: logo, banner, .ico, full-size icon).
- docs/quick-start: the Full build contains `FluxionBrowserLite.exe` (not `FluxionBrowser.exe`).

### Added — Rebuild the exe from the updater
- `fluxion-update.bat` step 6 rebuilds the app after successful checks: Lite or Full (asked, or `--build` / `--build-full` / `--no-build`), `--build-only` rebuilds without updating. Pre-checks: PyInstaller (offers to install), llama-cpp-python in the build Python (a build without it cannot run models), 7-Zip (without it the app folder is built and packing is skipped; Full falls back to Lite). Full is always built on top of a freshly rebuilt Lite. After the build the exe and the llama.cpp DLLs are verified.
- `scripts/build_lite.ps1` / `build_full.ps1`: `$env:FLUXION_PYTHON` selects the interpreter (they used `python` from PATH, ignoring a project `.venv`); `build_lite.ps1 -NoPack` skips the 7z step (it failed at the end without 7-Zip although the exe was built).

### Fixed — Agent answer shown twice in the chat (manual testing)
- The chat printed the `finish` action with the full answer text and then the final answer again; the language-gate step also showed the answer in the wrong language. New `orchestrator/presentation.py` (no Qt) formats steps for both desktop apps: `finish` is not repeated, the language-gate step shows a short note, `write_file`/`edit_file` show code/diff blocks with a line count, test runs and auto-verification show a readable status.
- Chat messages render ``` code blocks (monospace, escaped) and `inline code`; previously fences were shown as raw text, also in plain chat.
- The agent's system prompt asks for thoughts and the final answer in the user's language (avoids an extra rewrite step) and requires the final answer to say which files were created/changed, how to use them and the key code when code was requested.
- `language: off` now really disables language handling (it behaved like `auto`).

### Fixed — Agent benchmark progress and time limit
- A long task looked frozen (a CPU run stalled at #34, `chat-general` on the baseline agent): each agent step is now printed as it runs, and `--task-timeout` (default 900 s, checked after each step) stops a task and counts it as failed; new Timeouts column in the report. Time estimates updated from a real CPU run (~85 s/task); `fluxion-test.bat` option 5 runs one repeat by default.

### Fixed — Default backend
- Without an explicit `backend`, the embedded llama.cpp engine is selected when llama-cpp-python is installed and a local GGUF model exists (`gguf_path`, `FLUXION_GGUF_PATH` or the chat model installed via the "Models" page); previously the default was always Ollama, contradicting the docs ("llama.cpp by default in builds"), so the app failed to pick up a downloaded model. Explicit `backend:`/`FLUXION_BACKEND` still wins. Factory tests made hermetic against models on the developer machine.
- `RELEASE_NOTES_RU.md` — all changes of this release in plain Russian.

### Fixed — Agent benchmark model lookup
- The benchmark resolves the model like the desktop app (llama.cpp + model installed via the "Models" page, no `gguf_path` needed), prints the engine and model in use, and explains how to configure the backend instead of a traceback.

### Fixed — Checkpoint snapshot race (found by fluxion-test.bat on Windows)
- The snapshot index was a copy with a fresh mtime, which disabled git's "racy clean" re-check: a same-size edit made in the same second as the index write was read from the stale stat cache, so a checkpoint could record old content and rollback could silently skip a file. The copy now keeps the original mtime (`shutil.copy2`). Deterministic regression test added.

### Added — Test runner
- `fluxion-test.bat` — menu and CLI modes (`quick`, `groups`, `ci`, `smoke`, `bench`): tests run in groups (agent, core, server, desktop, licensing, training) with a pre-check of required packages, so a missing PySide6/FastAPI shows as "skipped" instead of import errors; summary table, JUnit XML in `logs/tests/`, exit code for automation; smoke and full agent benchmark on the configured model with resume.
- `logs/` and `results/` are git-ignored.

### Added — Updater
- `fluxion-update.bat` — updates the program from a release zip: code backup (models/data/venv excluded), extraction, copy-over that keeps `config.yaml`/`repos.yaml`/`continue_config.json`, post-update validation and tests, one-step rollback (`--rollback`).

### Added — Agent benchmark
- `eval/agent_bench/` — 36 realistic agent tasks (qa, chat, create, fix, refactor, safety) with automatic post-run checks, anti-cheat (tests must stay unchanged) and a mutation check for test writing. Modes: `baseline` (frozen pre-fix agent), `text`, `json`. Resumable runs, `report.md` with per-mode/category/task results and pairwise comparison. `--validate` proves each task is solvable and its checks reject the untouched fixture; `tests/test_agent_bench.py` runs an oracle through the real agent loop in all modes.

### Fixed — Agent reliability (production-readiness review)
- Final answer was cut to its first line (`Action: finish` parsed without DOTALL); multi-line answers with code are now kept intact.
- Failed tools (e.g. failing `run_tests`) returned `Error: ` with no text — the model never saw the pytest output. Observations now include error + output (tail of pytest output preserved).
- Repeat-guard blocked re-running tests / re-reading a file after `edit_file`; it now resets after every successful write.
- No stop sequences were sent, so the model invented its own `Observation:` and it was written into files. All backends now pass `stop`; the parser also cuts hallucinated observations. Markdown fences are stripped from `write_file`/`edit_file` content (DOGFOOD 18.8, t3).
- Missing pytest was reported as "no tests → PASSED". New verification status `syntax_only` is shown honestly in the UI.
- `edit_file` failed on CRLF files (Windows) and on trailing-whitespace differences; both are handled, line endings preserved.
- `LlamaCppBackend`/`APIBackend` ignored `generation` settings from config.yaml.
- Backups in `.fluxion-backup/` keep the pre-agent version and are excluded from git.

### Added — Structured tool calls
- JSON-schema constrained actions: `TOOL_SPECS` drives both the schema and the prompt; llama.cpp (`response_format` → GBNF grammar) and Ollama (`format`) enforce it, so small models cannot emit malformed actions. Default `auto` for these backends; `FLUXION_AGENT_FORMAT=json|text` overrides; `FLUXION_API_STRUCTURED=1` opts the API backend in.
- Automatic fallback to text ReAct in the same run when a backend rejects the schema; both reply formats are always understood.
- Cut-off JSON (max_tokens hit during a large write) is reported to the model instead of being accepted as a final answer.
- `search_code <query>` tool — semantic search over the existing RAG index (previously `rag_service` was passed to the agent but never used). Results are restricted to the current project, deduplicated and point to `read_file` ranges.
- Tools offered to the model follow the configuration (no write tools in read-only, no `search_code` without RAG, no `web_search` when not configured).

### Added — Agent
- `list_files [dir|glob]` tool; `read_file <path> <a>-<b>` paging for long files; `grep` searches all text files (not only `*.py`), skipping vendored/build dirs, binaries and secrets.
- History compaction when the conversation exceeds the context budget.
- `/rollback` CLI command.
- `allow_exec` flag (disables `run_tests`), used by the hosted server.

### Security
- **Data loss:** the auto-checkpoint used `git stash push -u`, which removed the user's uncommitted work from disk before the agent's first write. Checkpoints are now snapshot commits under `refs/fluxion/checkpoints/` that never touch the working tree or index; `rollback` restores them (and recovers legacy `fluxion-checkpoint` stashes).
- `git_commit` no longer runs `git add -A`: it commits only files the agent wrote (or the changed files when asked explicitly) and never `.env`/keys.
- `read_file`/`grep` could read any file on disk (absolute paths, `../`). Access is confined to the project; `.env`, keys and `.git` internals are not sent to the model. Web search results are marked as untrusted.
- `run_tests` rejects pytest options/paths that load foreign code or leave the project.
- `APIBackend` no longer falls back to `HF_TOKEN` as the provider API key.
- Server: `FLUXION_SERVER_MODE=saas` (default in the Docker image) — agent read-only, no test execution, project roots confined to `FLUXION_WORKSPACES_DIR/<user_id>`, server-side RAG indexing disabled (shared index).
- Server: JWT secret — startup fails in production without a strong `FLUXION_JWT_SECRET`; the public default is never used (ephemeral random secret in dev).
- Server: CORS no longer `*` with credentials; localhost/VS Code by default, `FLUXION_CORS_ORIGINS` for production.
- Local server (`fluxion-server.bat`, `fluxion-deploy.bat`) binds to `127.0.0.1` instead of `0.0.0.0`; `docker-compose.prod.yml` requires `POSTGRES_PASSWORD`.

### Added — Desktop App (Phase 15, in progress)
- `desktop/` package — PySide6 desktop GUI:
  - `app.py` — branded window (logo palette, dark/light theme with persistence via QSettings), sidebar navigation (Чат / Проект / Агент), chat page with suggestion chips
  - Streaming chat via `Assistant.ask_stream` in a `QThread` worker (`ChatWorker`), stop button, `[strategy | rag | web]` meta line per reply
  - Agent page: `CodingAgent.run_iter` streamed in `AgentWorker` — per-iteration Thought/Action/Observation log, max-iterations spinner, stop button, `agent_write` Pro gate on the write checkbox
  - License UI: sidebar badge (FREE/PRO, email tooltip) + `desktop/license_dialog.py` dialog — offline activate/deactivate via `licensing.store`, expiry display, error messages
  - Project page: folder picker (persisted in QSettings), background RAG indexing via `IndexWorker`, live chunk-count label, friendly completion/error log
  - `StatusWorker` — background backend availability check shown in the sidebar
  - `engine.py` — reuses CLI startup (multi-model Pro gate included); returns assistant + backend + settings + rag + web for chat and agent wiring
- `fluxion-desktop.bat` — launcher with dependency check/auto-install
- 24 offscreen tests in `tests/test_desktop.py` (streaming, history, stop, meta, no-engine fallback, theme persistence, agent steps/stop/gates, license dialog/badge, project indexing)
- `PySide6>=6.10` in requirements.txt

### Added — Desktop UI Themes
- Logo-inspired dark/light CLI themes (`cli/theme.py`) with purple/cyan Fluxion palette
- Styled `∞ Fluxion ∞` banner, prompt, status, success, warning, and error output
- `/theme dark|light` command with persisted selection in `data/ui-theme.json`
- `FLUXION_THEME` environment variable for the initial theme
- 8 theme tests in `tests/test_theme.py`

### Added — Phase 14: Desktop Licensing (Pro)
- `licensing/` package — offline Ed25519 license system (no server required):
  - `models.py` — frozen `License` (email, plan, issued_at, optional expires), wire format `b64(payload).b64(sig)` with compact sorted-JSON payload
  - `verifier.py` — signature verification against embedded public key (`PUBLIC_KEY_B64`); perpetual = no `expires`
  - `issuer.py` — owner-only issuance CLI: `python -m licensing.issuer --email --plan [--expires] [--key-path]`
  - `store.py` — local activation (`activate` / `load_activation` / `clear_activation`, `data/license.key`)
  - `gate.py` — `ProRequiredError`, `current_license()`, `feature_enabled()`, `ensure_pro()`
- Pro feature gates: `PRO_FEATURES = {agent_write, qlora, multi_model}` — `/agent --write`, API/llama.cpp backends (fallback to Ollama with warning), QLoRA training scripts; unknown features always free
- CLI `/license status | activate <key> | deactivate` in `cli/app.py`
- `cryptography>=42` in requirements.txt; dev keypair in `keys/` (gitignored)
- 64 tests in `tests/test_licensing.py` (model/wire/issue/verify, store, gates, CLI)
- Docs: `docs/guides/licensing.md`, USER_GUIDE §8, OWNER_GUIDE §6

### Added — Phase 11: Git Integration
- `git_status` tool — show modified/untracked files
- `git_diff` tool — show unstaged changes
- `git_commit` tool — stage all changes and commit with message (RW mode only)
- `orchestrator/git_helper.py` — thin subprocess wrapper (status, diff, commit, stash, checkpoint, rollback)
- Auto-checkpoint: first `write_file`/`edit_file` in an agent session creates a `git stash` (fluxion-checkpoint)
- Rollback support via `git_helper.rollback()` — pops latest checkpoint stash
- `git_status` and `git_diff` available in read-only mode; `git_commit` requires `--write`
- 25 tests (skipped when git not installed)

### Added — Phase 12: Multi-Model Support
- `APIBackend` (`core/api_backend.py`) — OpenAI-compatible API client (OpenRouter, Groq, Together, vLLM)
  - Supports generate + streaming via SSE
  - Configurable via `FLUXION_API_KEY`, `FLUXION_API_BASE_URL`, `FLUXION_API_MODEL`
- `LlamaCppBackend` (`core/llama_cpp_backend.py`) — direct GGUF inference via llama-cpp-python
  - No server process needed, loads model in-process
  - Configurable via `FLUXION_GGUF_PATH`, `FLUXION_N_GPU_LAYERS`
- `BackendFactory` (`core/backend_factory.py`) — auto-selects backend from config/env with fallback chain
  - Detection order: explicit `FLUXION_BACKEND` env → `FLUXION_API_KEY` present → default Ollama
  - Fallback chain: primary → ollama → api → llama_cpp
- Updated `config/config.yaml` with backend selection documentation
- Updated `config/.env.example` with all backend env vars
- 20 tests covering APIBackend, BackendFactory detection/fallback, LlamaCppBackend

### Added — Phase 13: Productization (in progress)
- Updated ROADMAP.md to v2.0 — all phases 8–12 marked complete
- CI/CD pipeline via GitHub Actions
- MBPP eval benchmark support

### Added — Phase 8: Agent Write Capabilities
- `write_file` tool — create or overwrite files with full content
- `edit_file` tool — precise snippet replacement via `---OLD---` / `---NEW---` sentinels
- `allow_write` parameter on `CodingAgent` (default `False` — read-only by default)
- Path validation: rejects path traversal, blocked directories (`.git/`, `.venv/`, etc.)
- Automatic backup to `.fluxion-backup/` before any file mutation
- File size guard: rejects writes exceeding 1 MB
- Dynamic system prompt: separate RO (read-only) and RW (read-write) variants
- Multiline response parsing for `write_file` and `edit_file` actions
- CLI `/agent --write <task>` flag to enable write mode
- 29 new tests covering write/edit tools, path safety, backups, and edge cases

### Added — Phase 10: VS Code Extension & API Server
- **FastAPI server** (`server/`) — wraps existing Fluxion engine:
  - `GET /api/health` — status, model, ollama, rag, web info
  - `POST /api/chat` — streaming SSE or JSON response
  - `POST /api/agent/run` — ReAct agent execution with `allow_write` flag
  - `POST /api/rag/index` — index a directory into ChromaDB
  - CORS middleware for browser/extension access
- **16 server tests** (`tests/test_server.py`) — all endpoints with mocked backends
- **VS Code extension** (`extension/`):
  - Chat sidebar with streaming, agent mode toggle
  - Commands: Open Chat, Index Project, Server Status, Run Agent
  - Activity bar icon, webview with VS Code theme integration
  - Settings: `fluxion.serverUrl`, `fluxion.agentAllowWrite`
  - Pure JavaScript — no TypeScript, no bundler
- `fluxion-server.bat` — one-click server launch

### Changed — Phase 9: License & Publication Prep
- License changed from MIT to **Apache License 2.0**
- Added `.gitignore` for Python, IDE, Fluxion runtime, models, and secrets
- Added `CONTRIBUTING.md` with development workflow and coding standards
- Added `CHANGELOG.md` (this file)

## [0.1.0-alpha] — 2026-08-11

### Added — Phases 1–7 (Initial Release)
- **Phase 1:** Ollama integration (`OllamaClient`, `OllamaBackend`), config system, streaming chat
- **Phase 2:** RAG pipeline — Python AST chunker, ChromaDB indexer, cosine retriever, flashrank reranking
- **Phase 3:** Query router (DIRECT / RAG / WEB strategy), prompt builder with budget management, assistant facade
- **Phase 4:** Web search — SearXNG integration, content fetcher, disk cache, pipeline orchestration
- **Phase 5:** Data pipeline — code quality filters, MinHash deduplication, ChatML formatting, repo cloner
- **Phase 6:** QLoRA fine-tuning — settings presets, ChatML formatting, dataset loader, sequence packing, Modelfile generation
- **Phase 7:** ReAct agent — 5 tools (`read_file`, `grep`, `run_tests`, `web_search`, `finish`), eval framework (HumanEval pass@1 = 1.0)
- REPL with rich live-streaming output
- Full test suite: 131 tests across 7 phase files
