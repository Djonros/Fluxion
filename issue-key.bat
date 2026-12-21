@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion

rem ── Fluxion: выпуск лицензионного ключа ─────────────────────────────────
rem Использование:
rem   issue-key.bat <email> <1m^|3m^|1y^|days:N^|perpetual> <DEVICE-CODE> [pro^|maxi]
rem   (в режиме аргументов код устройства можно подать и строкой на stdin)
rem   issue-key.bat                          — интерактивный режим: спросит почту,
rem                                           срок, план и код устройства покупателя
rem Примеры:
rem   issue-key.bat client@mail.com 1m AB12-CD34-EF56-7890
rem   issue-key.bat client@mail.com 1y AB12-CD34-EF56-7890 maxi
rem   issue-key.bat client@mail.com days:14 AB12-CD34-EF56-7890
rem   issue-key.bat client@mail.com perpetual AB12-CD34-EF56-7890 pro
rem Планы:
rem   pro  — все pro-функции (по умолчанию)
rem   maxi — всё из Pro плюс GUI-агент
rem Код устройства обязателен: каждый ключ привязывается к компьютеру клиента.
rem Ключ печатается на экран и сохраняется в keys\issued\<email>-<stamp>.key
rem Журнал выдачи: keys\issued\registry.jsonl
rem Для кода устройства клиента: python -m licensing.fingerprint

set "ROOT=%~dp0"
cd /d "%ROOT%"

set "PYTHON=python"
where %PYTHON% >nul 2>nul || (echo Python not found in PATH & exit /b 1)

if not exist "keys\private.pem" (
    echo Private key not found: keys\private.pem
    exit /b 1
)

set "EMAIL=%~1"
set "TERM=%~2"
set "DEVICE=%~3"
set "PLAN=%~4"

rem set /p не читает перенаправленный stdin после chcp 65001, поэтому
rem в режиме аргументов код устройства читаем из stdin до смены кодировки
if not "%EMAIL%"=="" if not "%TERM%"=="" if "%DEVICE%"=="" (
    set /p "DEVICE=Device code (required): "
)

if "%EMAIL%"=="" (
    set /p "EMAIL=Email клиента: "
)
if "%EMAIL%"=="" (echo Email не указан & exit /b 1)

if "%PLAN%"=="" (
    echo План:
    echo   pro  - все pro-функции (по умолчанию)
    echo   maxi - Макси: всё из Pro плюс GUI-агент
    set /p "PLAN=Выбор [pro/maxi]: "
)
if "%PLAN%"=="" set "PLAN=pro"
if /i not "%PLAN%"=="pro" if /i not "%PLAN%"=="maxi" (
    echo Неизвестный план "%PLAN%": допустимы pro и maxi & exit /b 1
)

if "%TERM%"=="" (
    echo Срок действия:
    echo   1  - 1 месяц
    echo   3  - 3 месяца
    echo   12 - 1 год
    echo   0  - бессрочный
    set /p "TERM=Выбор [1/3/12/0]: "
)

set "EXPIRE_ARGS="
if "%TERM%"=="1"  set "EXPIRE_ARGS=--months 1"
if "%TERM%"=="3"  set "EXPIRE_ARGS=--months 3"
if "%TERM%"=="12" set "EXPIRE_ARGS=--years 1"
if "%TERM%"=="1m" set "EXPIRE_ARGS=--months 1"
if "%TERM%"=="3m" set "EXPIRE_ARGS=--months 3"
if "%TERM%"=="1y" set "EXPIRE_ARGS=--years 1"
if "%TERM%"=="0"  set "EXPIRE_ARGS="
if "%TERM%"=="perpetual" set "EXPIRE_ARGS="
if "!EXPIRE_ARGS!"=="" if "%TERM:~0,5%"=="days:" set "EXPIRE_ARGS=--days %TERM:~5%"

chcp 65001 >nul

if "%DEVICE%"=="" (
    set /p "DEVICE=Код устройства клиента (обязательно): "
)
if "!DEVICE!"=="" (
    echo Код устройства обязателен: выпуск без привязки отключён.
    echo Попросите клиента открыть Помощь - Лицензия и прислать «Код устройства»,
    echo или выполнить: python -m licensing.fingerprint
    exit /b 1
)

for /f %%I in ('powershell -NoProfile -Command "Get-Date -Format yyyyMMdd-HHmmss"') do set "STAMP=%%I"
set "SAFE_EMAIL=%EMAIL:@=at%"
set "SAFE_EMAIL=%SAFE_EMAIL:.=-%"
set "OUTFILE=keys\issued\%SAFE_EMAIL%-%STAMP%-%PLAN%.key"

if not exist "keys\issued" mkdir "keys\issued"

echo Выпуск ключа: %EMAIL% срок=[%TERM%] план=[%PLAN%] устройство=[!DEVICE!]
%PYTHON% -m licensing.issuer --email "%EMAIL%" --plan %PLAN% %EXPIRE_ARGS% --device "!DEVICE!" > "%OUTFILE%.tmp" 2> "%TEMP%\fluxion-issue.err"
if errorlevel 1 (
    type "%TEMP%\fluxion-issue.err"
    del /q "%OUTFILE%.tmp" >nul 2>nul
    exit /b 1
)

move /y "%OUTFILE%.tmp" "%OUTFILE%" >nul
set "KEY="
for /f "usebackq delims=" %%K in ("%OUTFILE%") do set "KEY=%%K"

echo.
echo ──────────────────────────────────────────────
echo Лицензионный ключ %PLAN% (сохранён в %OUTFILE%):
echo.
echo %KEY%
echo.
echo Проще всего отправить клиенту сам файл ключа:
echo   %OUTFILE%
echo Клиенту: Помощь - Лицензия - «Загрузить файл ключа…», или перетащить
echo файл в окно лицензии. Если файл лежит в Загрузках или на рабочем столе,
echo программа сама предложит активировать его одной кнопкой.
explorer /select,"%OUTFILE%"
echo.
echo Код устройства этого ПК:
%PYTHON% -m licensing.fingerprint
echo ──────────────────────────────────────────────
endlocal
