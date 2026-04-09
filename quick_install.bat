@echo off
setlocal

rem Define URLs and paths
set "PIPX_URL=https://github.com/pypa/pipx/releases/latest/download/pipx.pyz"
set "PIPX_PATH=%USERPROFILE%\pipx.pyz"
set "USE_PIPX_PYZ=0"
set "POETRY_RUNNER=poetry"

rem Prerequisite: python must be available
where python >nul 2>&1
if errorlevel 1 (
    echo Python is required but was not found on PATH.
    echo Install Python and re-run this script.
    exit /b 1
)

rem Step 0: Check if Poetry is already installed
where poetry >nul 2>&1
if not errorlevel 1 (
    echo Poetry is already installed. Skipping Poetry installation.
    set "POETRY_INSTALLED=1"
) else (
    echo Poetry is not installed.
    set "POETRY_INSTALLED=0"
)

rem Step 0.1: Check if pipx command is available
where pipx >nul 2>&1
if not errorlevel 1 (
    echo pipx is already installed and available on PATH.
    set "PIPX_INSTALLED=1"
) else (
    echo pipx command is not available on PATH.
    set "PIPX_INSTALLED=0"
)

if "%POETRY_INSTALLED%"=="0" (
    if "%PIPX_INSTALLED%"=="0" (
        rem Prerequisite: curl is required to download pipx.pyz
        where curl >nul 2>&1
        if errorlevel 1 (
            echo curl is required to download pipx.pyz but was not found on PATH.
            exit /b 1
        )

        rem Step 1: Download pipx.pyz only if pipx command is missing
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

        set "USE_PIPX_PYZ=1"
    )

    rem Step 3: Install Poetry using pipx (command if available, otherwise pipx.pyz)
    echo Installing Poetry with pipx...
    if "%USE_PIPX_PYZ%"=="1" (
        python "%PIPX_PATH%" install poetry || (
            echo Failed to install Poetry.
            exit /b 1
        )
    ) else (
        pipx install poetry || (
            echo Failed to install Poetry.
            exit /b 1
        )
    )
) else (
    echo Skipping Poetry installation because Poetry is already present.
)

rem Determine how to run Poetry in this current shell
where poetry >nul 2>&1
if not errorlevel 1 (
    set "POETRY_RUNNER=poetry"
) else (
    echo Poetry is installed but not yet available in this shell PATH.
    where pipx >nul 2>&1
    if not errorlevel 1 (
        echo Using pipx run poetry for this session.
        set "POETRY_RUNNER=pipx run poetry"
    ) else (
        if exist "%PIPX_PATH%" (
            echo Using pipx.pyz run poetry for this session.
            set "POETRY_RUNNER=python \"%PIPX_PATH%\" run poetry"
        ) else (
            echo Could not locate a runnable Poetry command in this shell.
            echo Please open a new terminal and rerun this script.
            exit /b 1
        )
    )
)

rem Step 4: Enable virtual env within project
echo Configuring Poetry to create virtual environments within the project...
%POETRY_RUNNER% config virtualenvs.in-project true || (
    echo Failed to configure Poetry.
    exit /b 1
)

rem Step 5: Run Poetry install with specified extras
echo Running poetry install with tests, doc, and dev extras...
%POETRY_RUNNER% install --all-groups --all-extras || (
    echo Failed to run poetry install.
    exit /b 1
)

echo PyZemax installation completed successfully! Activate the virtual environment with '.venv\Scripts\activate' to start using PyZemax.
endlocal
