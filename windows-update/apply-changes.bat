@echo off
setlocal EnableExtensions EnableDelayedExpansion
chcp 65001 >nul
title Fluxion: обновление GUI-агента

rem Папка программы по умолчанию. Можно передать свою первым аргументом:
rem   apply-changes.bat "D:\Fluxion"
set "TARGET=%~1"
if not defined TARGET set "TARGET=C:\Users\PC\AI agent"
if "%TARGET:~-1%"=="\" set "TARGET=%TARGET:~0,-1%"

rem Источник: папка files рядом с батником, windows-update\files
rem или корень обновлённого проекта (если батник положили туда).
set "HERE=%~dp0"
set "SOURCE=%HERE%files"
if not exist "%SOURCE%\desktop_browser\app.py" if exist "%HERE%windows-update\files\desktop_browser\app.py" set "SOURCE=%HERE%windows-update\files"
if not exist "%SOURCE%\desktop_browser\app.py" if exist "%HERE%desktop_browser\app.py" set "SOURCE=%HERE%"

if not exist "%SOURCE%\desktop_browser\app.py" (
    echo [ОШИБКА] Не найдена папка files с обновлёнными файлами.
    echo Положите apply-changes.bat рядом с папкой files.
    goto :fail
)
if not exist "%TARGET%\" (
    echo [ОШИБКА] Папка программы не найдена: "%TARGET%"
    echo Передайте путь первым аргументом, например:
    echo   apply-changes.bat "D:\Fluxion"
    goto :fail
)

for %%I in ("%SOURCE%") do set "SOURCE=%%~fI"
for %%I in ("%TARGET%") do set "TARGET=%%~fI"
if "%SOURCE:~-1%"=="\" set "SOURCE=%SOURCE:~0,-1%"
if "%TARGET:~-1%"=="\" set "TARGET=%TARGET:~0,-1%"
if /I "%SOURCE%"=="%TARGET%" (
    echo [ОШИБКА] Источник и папка программы совпадают.
    echo Запустите батник из отдельной папки windows-update.
    goto :fail
)

if not defined LOCALAPPDATA set "LOCALAPPDATA=%TEMP%"
set "STAMP=%DATE:/=-%_%TIME::=-%"
set "STAMP=%STAMP: =0%"
set "STAMP=%STAMP:,=.%"
set "BACKUP=%LOCALAPPDATA%\Fluxion\gui-agent-backup\%STAMP%"
if not exist "%BACKUP%" mkdir "%BACKUP%" >nul 2>&1

rem Полный список изменённых файлов (v0.34.0 -> GUI-agent + preflight/planner/assessor).
set "FILES=USER_GUIDE.md desktop_browser\app.py desktop_browser\gui_agent_dialog.py"
set "FILES=%FILES% fluxion-desktop-browser-lite.spec requirements.txt"
set "FILES=%FILES% fluxion\gui_agent\__init__.py fluxion\gui_agent\action_executor.py"
set "FILES=%FILES% fluxion\gui_agent\agent_loop.py fluxion\gui_agent\control.py"
set "FILES=%FILES% fluxion\gui_agent\planning.py fluxion\gui_agent\preflight.py"
set "FILES=%FILES% fluxion\gui_agent\safety_manager.py fluxion\gui_agent\vision_engine.py"
set "FILES=%FILES% tests\test_gui_agent_control.py tests\test_gui_agent_dialog.py"
set "FILES=%FILES% tests\test_gui_agent_planner_loop.py tests\test_gui_agent_planning.py"
set "FILES=%FILES% tests\test_gui_agent_preflight.py tests\test_gui_agent_vision_roles.py"

set /a COPIED=0
set /a FAILED=0
echo.
echo Источник: "%SOURCE%"
echo Программа: "%TARGET%"
echo.
echo Закройте Fluxion перед обновлением. Копирую файлы с заменой...
echo.

for %%F in (%FILES%) do (
    if not exist "%SOURCE%\%%F" (
        echo   [НЕТ]      %%F
        set /a FAILED+=1
    ) else (
        if exist "%TARGET%\%%F" (
            if defined BACKUP (
                for %%D in ("%BACKUP%\%%F") do if not exist "%%~dpD" mkdir "%%~dpD" >nul 2>&1
                copy /Y "%TARGET%\%%F" "%BACKUP%\%%F" >nul 2>&1
            )
        )
        for %%D in ("%TARGET%\%%F") do if not exist "%%~dpD" mkdir "%%~dpD" >nul 2>&1
        copy /Y "%SOURCE%\%%F" "%TARGET%\%%F" >nul 2>&1
        if errorlevel 1 (
            echo   [ОШИБКА]  %%F
            set /a FAILED+=1
        ) else (
            echo   [OK]      %%F
            set /a COPIED+=1
        )
    )
)

rem Сбросить кэш байткода, чтобы Python взял новые .py
for %%P in ("%TARGET%\fluxion\gui_agent" "%TARGET%\desktop_browser" "%TARGET%\tests") do (
    if exist "%%~P\__pycache__" rmdir /S /Q "%%~P\__pycache__" >nul 2>&1
)

echo.
if !FAILED! gtr 0 (
    echo Обновление завершено с ошибками: скопировано !COPIED!, не удалось !FAILED!.
    if defined BACKUP echo Резервная копия: "%BACKUP%"
    goto :fail
)
echo Готово: скопировано !COPIED! файл(ов) с заменой.
if defined BACKUP echo Резервная копия: "%BACKUP%"
echo Закройте окно и запустите Fluxion заново.
if /I not "%~2"=="--no-pause" pause
exit /b 0

:fail
echo.
echo Обновление не завершено. Проверьте сообщения выше.
if /I not "%~2"=="--no-pause" pause
exit /b 1
