@echo off
setlocal
cd /d "%~dp0"

rem =====================================================================
rem  package.bat - build VisionApp-portable.zip for moving to another PC
rem  Excludes .venv and caches (they are machine-specific and get rebuilt
rem  by install.bat on the target computer).
rem =====================================================================

set "STAGE=%TEMP%\VisionApp-stage"
set "ZIP=%~dp0VisionApp-portable.zip"

if exist "%STAGE%" rmdir /s /q "%STAGE%"

robocopy . "%STAGE%" /E /XD .venv __pycache__ .pytest_cache /XF *.pyc VisionApp-portable.zip >nul
if errorlevel 8 (
    echo Failed to stage files.
    exit /b 1
)

powershell -NoProfile -Command "Compress-Archive -Path '%STAGE%\*' -DestinationPath '%ZIP%' -Force"
if errorlevel 1 (
    echo Failed to create the zip.
    rmdir /s /q "%STAGE%"
    exit /b 1
)
rmdir /s /q "%STAGE%"

echo.
echo Created %ZIP%
echo Copy it to the new computer, extract it, then run install.bat there.
