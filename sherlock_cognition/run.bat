@echo off
REM Maigret-Cognition Startup Script for Windows
REM This script handles virtual environment activation and application startup

setlocal enabledelayedexpansion

REM Colors for output (Windows doesn't support colors in batch easily, so using text markers)
set "INFO=[INFO]"
set "SUCCESS=[SUCCESS]"
set "WARNING=[WARNING]"
set "ERROR=[ERROR]"

echo ================================================
echo ^🕵️  Maigret-Cognition OSINT System
echo ================================================
echo.

REM Check if Python is available
echo %INFO% Checking Python installation...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo %ERROR% Python not found. Please install Python 3.8+ and add to PATH
    echo Download from: https://python.org
    pause
    exit /b 1
)

REM Get Python version
for /f "tokens=2" %%i in ('python --version') do set PYTHON_VERSION=%%i
echo %SUCCESS% Python %PYTHON_VERSION% detected

REM Check if virtual environment exists
if not exist "venv" (
    echo %INFO% Creating virtual environment...
    python -m venv venv
    if %errorlevel% neq 0 (
        echo %ERROR% Failed to create virtual environment
        pause
        exit /b 1
    )
    echo %SUCCESS% Virtual environment created
) else (
    echo %INFO% Virtual environment already exists
)

REM Activate virtual environment
echo %INFO% Activating virtual environment...
call venv\Scripts\activate.bat
if %errorlevel% neq 0 (
    echo %ERROR% Failed to activate virtual environment
    pause
    exit /b 1
)
echo %SUCCESS% Virtual environment activated

REM Install dependencies
echo %INFO% Installing dependencies...
if not exist "requirements.txt" (
    echo %ERROR% requirements.txt not found
    pause
    exit /b 1
)

python -m pip install --upgrade pip
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo %ERROR% Failed to install dependencies
    pause
    exit /b 1
)
echo %SUCCESS% Dependencies installed

REM Run tests if requested
if "%1"=="--test" (
    echo %INFO% Running system tests...
    python test_pipeline.py
    if %errorlevel% neq 0 (
        echo %WARNING% Some tests failed. Check output above.
        set /p choice="Continue anyway? (y/N): "
        if /i not "!choice!"=="y" (
            echo %INFO% Exiting...
            pause
            exit /b 1
        )
    ) else (
        echo %SUCCESS% All tests passed!
    )
)

if "%1"=="-t" (
    echo %INFO% Running system tests...
    python test_pipeline.py
    if %errorlevel% neq 0 (
        echo %WARNING% Some tests failed. Check output above.
        set /p choice="Continue anyway? (y/N): "
        if /i not "!choice!"=="y" (
            echo %INFO% Exiting...
            pause
            exit /b 1
        )
    ) else (
        echo %SUCCESS% All tests passed!
    )
)

REM Start application
echo %INFO% Starting Maigret-Cognition...
echo %INFO% Application will open in your browser
echo %INFO% Press Ctrl+C to stop the application
echo.

REM Check if default port is available and start Streamlit
netstat -an | find "8501" | find "LISTENING" >nul
if %errorlevel% equ 0 (
    echo %WARNING% Port 8501 is already in use
    echo %INFO% Trying alternative port 8502...
    streamlit run app.py --server.port 8502
) else (
    streamlit run app.py
)

if %errorlevel% neq 0 (
    echo %ERROR% Failed to start application
    pause
    exit /b 1
)

pause