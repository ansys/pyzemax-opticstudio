@echo off
setlocal

rem Prerequisite: python must be available
where python >nul 2>&1
if errorlevel 1 (
    echo Python is required but was not found on PATH.
    echo Install Python and re-run this script.
    exit /b 1
)

rem Step 1: Create a virtual environment in the project directory
echo Creating virtual environment...
python -m venv .venv || (
    echo Failed to create virtual environment.
    exit /b 1
)

rem Step 2: Activate the virtual environment
echo Activating virtual environment...
call .venv\Scripts\activate.bat || (
    echo Failed to activate virtual environment.
    exit /b 1
)

rem Step 3: Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip || (
    echo Failed to upgrade pip.
    exit /b 1
)

rem Step 4: Install PyZemax in editable mode with all optional dependencies
echo Installing PyZemax with all optional dependencies...
pip install -e ".[all-dev]" || (
    echo Failed to install PyZemax.
    exit /b 1
)

echo PyZemax installation completed successfully! Activate the virtual environment with '.venv\Scripts\activate' to start using PyZemax.
endlocal
