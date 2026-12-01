@echo off
rem =====================================================================
rem  schedule.bat - schedule VisionApp to run every 20 minutes
rem
rem  Usage:
rem    schedule.bat           create (or update) the schedule
rem    schedule.bat remove    delete the schedule
rem    schedule.bat status    show the schedule
rem =====================================================================

set "TASK_NAME=VisionApp Workout"
set "APP=%~dp0run.bat"

if /i "%~1"=="remove" (
    schtasks /Delete /TN "%TASK_NAME%" /F
    goto :eof
)

if /i "%~1"=="status" (
    schtasks /Query /TN "%TASK_NAME%" /V /FO LIST
    goto :eof
)

schtasks /Create /TN "%TASK_NAME%" /TR "\"%APP%\"" /SC MINUTE /MO 20 /F
if errorlevel 1 (
    echo.
    echo Failed to create the scheduled task.
    exit /b 1
)

echo.
echo Scheduled "%TASK_NAME%" to run every 20 minutes.
echo   Check it:   schedule.bat status
echo   Remove it:  schedule.bat remove
