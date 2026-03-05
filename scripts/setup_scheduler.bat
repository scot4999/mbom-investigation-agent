@echo off
REM Windows Task Scheduler Setup for MBOM Investigation Agent
REM This script creates a scheduled task to run the agent daily at 9 AM EST

echo ===============================================================
echo MBOM Investigation Agent - Task Scheduler Setup
echo ===============================================================
echo.

REM Get the current directory
set "SCRIPT_DIR=%~dp0"
set "PROJECT_DIR=%SCRIPT_DIR%.."
set "PYTHON_SCRIPT=%PROJECT_DIR%\src\mbom_investigation_agent.py"
set "VENV_PYTHON=%PROJECT_DIR%\venv\Scripts\python.exe"
set "LOG_FILE=%PROJECT_DIR%\logs\scheduled_run.log"

echo Project Directory: %PROJECT_DIR%
echo Python Script: %PYTHON_SCRIPT%
echo Virtual Env Python: %VENV_PYTHON%
echo.

REM Check if Python script exists
if not exist "%PYTHON_SCRIPT%" (
    echo ERROR: Main script not found at %PYTHON_SCRIPT%
    echo Please ensure the project is set up correctly.
    pause
    exit /b 1
)

REM Check if virtual environment exists
if not exist "%VENV_PYTHON%" (
    echo WARNING: Virtual environment not found at %VENV_PYTHON%
    echo Please create virtual environment first with:
    echo   python -m venv venv
    echo   venv\Scripts\activate
    echo   pip install -r requirements.txt
    pause
    exit /b 1
)

echo Creating scheduled task...
echo.

REM Create the scheduled task
schtasks /create ^
  /tn "MBOM Investigation Agent" ^
  /tr "\"%VENV_PYTHON%\" \"%PYTHON_SCRIPT%\" >> \"%LOG_FILE%\" 2>&1" ^
  /sc daily ^
  /st 09:00 ^
  /ru "%USERNAME%" ^
  /f

if %ERRORLEVEL% == 0 (
    echo.
    echo ===============================================================
    echo SUCCESS: Scheduled task created!
    echo ===============================================================
    echo.
    echo Task Name: MBOM Investigation Agent
    echo Schedule: Daily at 9:00 AM
    echo User: %USERNAME%
    echo.
    echo To view the task:
    echo   schtasks /query /tn "MBOM Investigation Agent" /v /fo list
    echo.
    echo To run the task manually:
    echo   schtasks /run /tn "MBOM Investigation Agent"
    echo.
    echo To delete the task:
    echo   schtasks /delete /tn "MBOM Investigation Agent" /f
    echo.
) else (
    echo.
    echo ERROR: Failed to create scheduled task
    echo You may need to run this script as Administrator
    echo.
    pause
    exit /b 1
)

pause
