@echo off
setlocal EnableDelayedExpansion
title Voice Assistant - Startup
cd /d "%~dp0"

echo =======================================================
echo   Voice Assistant - Startup (Was made by Oleh Datsyk)
echo =======================================================
echo.

rem --------------------------------------------------------------
rem 1. Verify Python is installed
rem --------------------------------------------------------------
echo [1/7] Checking for Python...
where python >nul 2>nul
if errorlevel 1 (
    echo.
    echo ERROR: Python was not found on this computer.
    echo Please install Python 3.12 or newer from https://www.python.org/downloads/
    echo IMPORTANT: During installation, check the box "Add Python to PATH".
    echo.
    goto :fail
)

for /f "tokens=2" %%v in ('python --version 2^>^&1') do set PY_VERSION=%%v
echo       Found Python %PY_VERSION%
echo.

rem --------------------------------------------------------------
rem 2. Create the virtual environment if it does not exist
rem --------------------------------------------------------------
echo [2/7] Checking for virtual environment...
if not exist ".venv\Scripts\activate.bat" (
    echo       No virtual environment found - creating one in .venv ...
    python -m venv .venv
    if errorlevel 1 (
        echo ERROR: Failed to create the virtual environment.
        goto :fail
    )
    echo       Virtual environment created.
) else (
    echo       Virtual environment already exists.
)
echo.

rem --------------------------------------------------------------
rem 3. Activate the virtual environment
rem --------------------------------------------------------------
echo [3/7] Activating virtual environment...
call ".venv\Scripts\activate.bat"
if errorlevel 1 (
    echo ERROR: Could not activate the virtual environment.
    goto :fail
)
echo       Activated.
echo.

rem --------------------------------------------------------------
rem 4. Install / update dependencies
rem --------------------------------------------------------------
echo [4/7] Installing dependencies (this may take a minute the first time)...
python -m pip install --upgrade pip --quiet
pip install -r requirements.txt --quiet
if errorlevel 1 (
    echo ERROR: Failed to install dependencies. Check your internet connection.
    goto :fail
)
echo       Dependencies installed.
echo.

rem --------------------------------------------------------------
rem 5. Verify the .env file exists
rem --------------------------------------------------------------
echo [5/7] Checking configuration...
if not exist ".env" (
    echo       No .env file found - creating one from .env.example
    copy ".env.example" ".env" >nul
    echo.
    echo       IMPORTANT: Open the new .env file and set your OPENAI_API_KEY
    echo       before using voice or chat features. See INSTRUCTION.md for help.
    echo.
) else (
    echo       .env file found.
)
echo.

rem --------------------------------------------------------------
rem 6. Reminder about microphone access
rem --------------------------------------------------------------
echo [6/7] Microphone note:
echo       Voice recording happens in your browser. When the app opens,
echo       click "Allow" if your browser asks for microphone permission.
echo.

rem --------------------------------------------------------------
rem 7. Launch the application
rem --------------------------------------------------------------
echo [7/7] Starting Voice Assistant...
echo       Once the server is running, this window will open your browser at:
echo       http://127.0.0.1:8000
echo.
echo       Press CTRL+C in this window to stop the server.
echo ============================================================
echo.

start "" http://127.0.0.1:8000
python -m uvicorn main:app --host 127.0.0.1 --port 8000

if errorlevel 1 (
    echo.
    echo ERROR: The application stopped unexpectedly. See the messages above.
    goto :fail
)

goto :eof

:fail
echo.
echo ------------------------------------------------------------
echo Startup did not complete successfully. See INSTRUCTION.md
echo for troubleshooting steps, or the "Troubleshooting" section
echo of README.md.
echo ------------------------------------------------------------
pause
exit /b 1
