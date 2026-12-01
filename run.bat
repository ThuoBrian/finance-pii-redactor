@echo off
setlocal EnableDelayedExpansion
title Finance PII Redactor

:: -- Colours (Windows 10+ VT100) ----------------------------------------------
for /f %%a in ('echo prompt $E ^| cmd') do set "ESC=%%a"
set "RESET=%ESC%[0m"
set "BOLD=%ESC%[1m"
set "DIM=%ESC%[2m"
set "CYAN=%ESC%[1;36m"
set "GREEN=%ESC%[1;32m"
set "YELLOW=%ESC%[1;33m"
set "RED=%ESC%[1;31m"
set "MAGENTA=%ESC%[1;35m"
set "WHITE=%ESC%[1;37m"
:: IPA brand colour (primary green #49ac57) - 24-bit truecolor (Windows 11+)
set "IPA_GREEN=%ESC%[38;2;73;172;87m"

call :banner

:: -- 1. Install uv if not already present -------------------------------------
call :stepnum 1 3 "Checking the setup helper"
where uv >nul 2>&1
if %errorlevel% neq 0 (
    call :info "First-time setup: installing a small helper (one-time)."
    call :wait "This can take a minute. Please leave this window open..."
    powershell -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex" >nul 2>&1
    rem !errorlevel!, not %errorlevel%: inside ( ) the latter is read before the block runs
    if !errorlevel! neq 0 (
        call :error "Setup helper could not be installed."
        call :hint "Please check your internet connection, then run this again."
        call :bye
        exit /b 1
    )
    :: Reload PATH so uv is available in this session
    for /f "tokens=*" %%i in ('powershell -Command "[System.Environment]::GetEnvironmentVariable(\"PATH\",\"User\")"') do set "PATH=%%i;%PATH%"
    call :ok "Setup helper installed."
) else (
    call :ok "Setup helper is ready."
)

:: -- 2. Create virtual environment and install dependencies -------------------
:: Strip trailing backslash from %~dp0 before passing to --project
set "APPDIR=%~dp0"
if "%APPDIR:~-1%"=="\" set "APPDIR=%APPDIR:~0,-1%"

call :stepnum 2 3 "Preparing the program"
:: Set up on first run, and again whenever uv.lock changed since the last
:: setup (an update copied over an existing folder, or a git pull). A copy
:: of uv.lock kept inside .venv records what was last installed.
set "SYNCED=%APPDIR%\.venv\.synced-uv.lock"
set "NEEDSYNC="
if not exist "%APPDIR%\.venv" set "NEEDSYNC=first"
if not defined NEEDSYNC (
    fc /b "%APPDIR%\uv.lock" "!SYNCED!" >nul 2>&1 || set "NEEDSYNC=update"
)
if defined NEEDSYNC (
    if "!NEEDSYNC!"=="first" (
        call :info "First-time setup: installing the program and language model (one-time)."
        call :wait "This is a large download and can take a few minutes. Please leave this window open..."
    ) else (
        call :info "Installing updated components for this version (one-time)."
        call :wait "This can take a minute. Please leave this window open..."
    )
    set "SETUPLOG=%TEMP%\finance-redact-setup.log"
    uv sync --python 3.12 --project "%APPDIR%" >"!SETUPLOG!" 2>&1
    if !errorlevel! neq 0 (
        call :error "The program could not be set up."
        call :hint "Please check your internet connection, then run this again."
        echo.
        echo Setup log ^(!SETUPLOG!^):
        type "!SETUPLOG!"
        call :bye
        exit /b 1
    )
    copy /y "%APPDIR%\uv.lock" "!SYNCED!" >nul
)
:: The name model (GLiNER) is downloaded here, once, so the app itself never
:: goes online. Quick and offline when it is already on disk.
set "PYTHONPATH=%APPDIR%"
"%APPDIR%\.venv\Scripts\python.exe" -m finance_redactor.infrastructure.detection.fetch_models
if !errorlevel! neq 0 (
    call :error "The name model could not be downloaded."
    call :hint "Please check your internet connection, then run this again."
    call :bye
    exit /b 1
)
set "PYTHONPATH="
call :ok "Program is ready."

:: -- 3. Make sure a Desktop shortcut exists (self-heals if missing/deleted) ----
call :stepnum 3 3 "Checking your Desktop shortcut"
set "SHORTCUT=%USERPROFILE%\Desktop\Finance PII Redactor.lnk"
if not exist "%SHORTCUT%" (
    powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $s = New-Object -ComObject WScript.Shell; $l = $s.CreateShortcut('%SHORTCUT%'); $l.TargetPath = '%APPDIR%\run.bat'; $l.WorkingDirectory = '%APPDIR%'; $l.Description = 'Redact names from Excel, PDF and Word files (runs locally)'; $l.IconLocation = '%SystemRoot%\System32\shell32.dll,47'; $l.Save() } catch {}" >nul 2>&1
)
if exist "%SHORTCUT%" (
    call :ok "Desktop shortcut is ready."
) else (
    call :info "Could not add a Desktop shortcut. You can still run this file directly."
)

:: -- 4. Launch the app --------------------------------------------------------
call :ready
"%APPDIR%\.venv\Scripts\python.exe" "%APPDIR%\app.py"

endlocal
goto :eof

:: -- Subroutines --------------------------------------------------------------
:banner
cls
echo.
echo  %IPA_GREEN%====================================================================%RESET%
echo.
echo      %BOLD%%WHITE%FINANCE PII REDACTOR%RESET%
echo      %DIM%Removes names and organizations from your Excel, PDF and Word files.%RESET%
echo      %BOLD%%IPA_GREEN%Runs 100%% on your computer - nothing is ever uploaded.%RESET%
echo.
echo  %IPA_GREEN%====================================================================%RESET%
echo.
echo     %DIM%Getting things ready. This usually takes only a few seconds.%RESET%
echo     %DIM%The first time you run it, setup can take a few minutes.%RESET%
echo.
goto :eof

:stepnum
echo.
echo    %IPA_GREEN%[ Step %~1 of %~2 ]%RESET% %BOLD%%~3%RESET%
goto :eof

:ok
echo       %IPA_GREEN%[OK]%RESET% %~1
goto :eof

:info
echo       %DIM%%WHITE%[INFO]%RESET% %~1
goto :eof

:wait
echo       %YELLOW%[WAIT]%RESET% %~1
goto :eof

:hint
echo       %DIM%%~1%RESET%
goto :eof

:error
echo.
echo       %RED%[PROBLEM]%RESET% %~1
goto :eof

:ready
echo.
echo  %IPA_GREEN%====================================================================%RESET%
echo.
echo      %BOLD%%IPA_GREEN%All set - starting the app now!%RESET%
echo.
echo      %WHITE%Your web browser will open automatically in a moment.%RESET%
echo      %DIM%If it does not, open this address:%RESET% %IPA_GREEN%http://127.0.0.1:8501%RESET%
echo.
echo      %YELLOW%Keep this window open while you use the app.%RESET%
echo      %DIM%When you are finished, click "Close the app" in the sidebar.%RESET%
echo.
echo  %IPA_GREEN%====================================================================%RESET%
echo.
goto :eof

:bye
echo.
echo    %DIM%Press any key to close this window.%RESET%
pause >nul
goto :eof
