@echo off
setlocal

rem Define URLs and paths
set "PIPX_URL=https://github.com/pypa/pipx/releases/latest/download/pipx.pyz"
set "PIPX_PATH=%USERPROFILE%\pipx.pyz"

rem Step 1: Download pipx.pyz
echo Downloading pipx.pyz from GitHub...
curl -L -o "%PIPX_PATH%" "%PIPX_URL%" || (
    echo Failed to download pipx.pyz. Make sure curl is installed and available as a command.
    exit /b 1
)

rem Step 2: Ensure pipx is on PATH
echo Adding pipx to PATH...
python "%PIPX_PATH%" ensurepath || (
    echo Failed to run pipx ensurepath. Make sure python is installed and available as a command.
    exit /b 1
)

rem Reload the environment to ensure PATH changes are applied
for /f "tokens=2*" %%A in ('reg query "HKCU\Environment" /v PATH') do setx PATH "%%B" >nul
call "%SystemRoot%\System32\refreshenv.cmd"

rem Step 3: Install Poetry using pipx
echo Installing Poetry with pipx...
python "%PIPX_PATH%" install poetry || (
    echo Failed to install Poetry.
    exit /b 1
)

rem Step 4: Enable virtual env within project
echo Configuring Poetry to create virtual environments within the project...
poetry config virtualenvs.in-project true || (
    echo Failed to configure Poetry.
    exit /b 1
)

rem Step 5: Run Poetry install with specified extras
echo Running poetry install with tests, doc, and dev extras...
poetry install --all-groups --all-extras || (
    echo Failed to run poetry install.
    exit /b 1
)

echo PyZemax installation completed successfully! Activate the virtual environment with '.venv\Scripts\activate' to start using PyZemax.
endlocal
