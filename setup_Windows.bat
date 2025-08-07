@echo off
setlocal enabledelayedexpansion

echo =========================================
echo Credential Request Processor Setup
echo =========================================
echo.

REM Check Python version (requiring 3.8 or higher)
python -c "import sys; version=sys.version_info; sys.exit(0 if version.major==3 and version.minor>=8 else 1)" 2>nul
if errorlevel 1 (
    echo Error: This application requires Python 3.8 or higher
    echo Your current Python version is:
    python --version
    echo Please install a compatible Python version
    pause
    exit /b 1
)

REM Check memory
for /f "usebackq tokens=2 delims==" %%A in (`wmic os get TotalVisibleMemorySize /value`) do set mem=%%A
set /a memGB=%mem:~0,-1%/1024/1024
if %memGB% LSS 8 (
    echo Warning: System has less than 8GB RAM (%memGB%GB detected^)
    echo Performance may be impacted
    timeout /t 5
)

REM Create directory structure
echo Creating directory structure...
for %%d in (
    logs
    output
    input
    scripts
    tools
) do (
    if not exist %%d (
        mkdir %%d
        echo Created: %%d
    )
)

REM Remove existing virtual environment if present
if exist venv (
    echo Removing existing virtual environment...
    rmdir /s /q venv
)

REM Create and activate virtual environment
echo Creating new virtual environment...
python -m venv venv
call venv\Scripts\activate.bat

REM Upgrade pip and install essential tools
echo Upgrading pip and installing essential tools...
python -m pip install --upgrade pip
python -m pip install --upgrade setuptools wheel

REM Install requirements
echo Installing dependencies...
pip install -r requirements.txt

REM Create empty source file if doesn't exist
if not exist "input\source_list.txt" (
    echo Creating empty source_list.txt...
    type nul > input\source_list.txt
)

REM Write .env.example with minimal required keys
echo Writing .env.example...
(
    echo # Server Configuration
    echo server_url=
    echo.
    echo # Regproc ^(Client Credentials^)
    echo regproc_client_id=
    echo regproc_secret_key=
    echo regproc_app_id=
    echo.
    echo # Application Settings
    echo ssl_verify=true
    echo # debug=false  ^# optional
    echo.
    echo # Credential Settings
    echo auth_credential_type=auth
    echo auth_partner_id=
    echo auth_recepiant=
    echo auth_user=
    echo print_credential_type=print
    echo print_partner_id=
) > .env.example

REM Create .env from example if not exists
if not exist ".env" (
    echo Creating .env from .env.example...
    copy /Y .env.example .env >nul
)

REM Create run scripts
echo Creating run scripts...

echo @echo off> scripts\run_auth_uin.bat
echo call venv\Scripts\activate.bat>> scripts\run_auth_uin.bat
echo python main.py --types auth_uin --optimize>> scripts\run_auth_uin.bat

echo @echo off> scripts\run_vid_type.bat
echo call venv\Scripts\activate.bat>> scripts\run_vid_type.bat
echo python main.py --types auth_vid --workers 25 --memory 8 --detailed-report>> scripts\run_vid_type.bat

echo Setup completed successfully!
echo.
echo Created run scripts:
echo - scripts\run_auth_uin.bat: Process UIN auth requests
echo - scripts\run_vid_type.bat: Process VID auth requests (with report)
echo.
echo Configuration files:
echo  - .env.example: Minimal environment variables template
echo  - .env: Environment variables (requires configuration)
echo  - tools\salts.json: Salt configuration template ^(requires update^)
echo.
echo Please configure your .env file before running the application.
pause