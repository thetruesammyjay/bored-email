@echo off
REM Bored Email Setup Script for Windows

echo ==================================================
echo   Bored Email - Intelligent Email Digest System
echo ==================================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH
    echo Please install Python 3.8 or higher from python.org
    pause
    exit /b 1
)

echo Checking Python version...
for /f "tokens=2" %%i in ('python --version') do set python_version=%%i
echo Python %python_version% detected
echo.

REM Create virtual environment
echo Creating virtual environment...
if exist venv (
    echo Virtual environment already exists. Skipping...
) else (
    python -m venv venv
    echo Virtual environment created
)
echo.

REM Activate virtual environment
echo Activating virtual environment...
call venv\Scripts\activate.bat
echo Virtual environment activated
echo.

REM Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip >nul 2>&1
echo pip upgraded
echo.

REM Install dependencies
echo Installing dependencies...
pip install -r requirements.txt
if errorlevel 1 (
    echo Error installing dependencies
    pause
    exit /b 1
)
echo Dependencies installed
echo.

REM Create .env file if it doesn't exist
if not exist .env (
    echo Creating .env configuration file...
    copy .env.example .env >nul
    echo .env file created from template
    echo.
    echo IMPORTANT: Please edit .env file with your credentials:
    echo    - Gmail user and app password
    echo    - OpenAI API key
    echo    - Team recipient emails
    echo.
) else (
    echo .env file already exists. Skipping...
    echo.
)

REM Final instructions
echo ==================================================
echo   Setup Complete!
echo ==================================================
echo.
echo Next steps:
echo 1. Edit .env file with your credentials:
echo    notepad .env
echo.
echo 2. Test the application:
echo    python main.py --run-once --period morning
echo.
echo 3. Start the scheduler:
echo    python main.py
echo.
echo For Gmail API setup, see README.md
echo.
echo Need help? Open an issue at:
echo https://github.com/thetruesammyjay/bored-email/issues
echo.
pause