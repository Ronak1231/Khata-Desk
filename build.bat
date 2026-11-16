@echo off
setlocal EnableDelayedExpansion
title Khata Desk - Windows Build
color 0A

echo.
echo  =============================================
echo    Khata Desk - Windows Build Script
echo  =============================================
echo.

:: ── Locate Python (venv first, then system) ──────────────────────────────
set "PYTHON=%~dp0venv\Scripts\python.exe"
if not exist "%PYTHON%" (
    for /f "delims=" %%P in ('where python 2^>nul') do (
        set "PYTHON=%%P"
        goto :found_python
    )
    echo [ERROR] Python not found. Install Python 3.11+ and try again.
    pause & exit /b 1
)
:found_python
echo [OK] Using Python: %PYTHON%

:: ── Install requirements ─────────────────────────────────────────────────
echo.
echo [1/4] Installing requirements...
"%PYTHON%" -m pip install -q -r "%~dp0requirements.txt"
if errorlevel 1 ( echo [ERROR] Failed to install requirements.txt & pause & exit /b 1 )
"%PYTHON%" -m pip install -q -r "%~dp0requirements-build.txt"
if errorlevel 1 ( echo [ERROR] Failed to install requirements-build.txt & pause & exit /b 1 )
echo [OK] Requirements installed.

:: ── Build main Khata Desk app ─────────────────────────────────────────────
echo.
echo [2/4] Building Khata Desk application (PyInstaller)...
"%PYTHON%" -m PyInstaller --noconfirm --clean --onedir --noconsole ^
    --name "Khata Desk" ^
    --icon "%~dp0Icons\favicon.ico" ^
    --collect-all flask ^
    --collect-all flask_sqlalchemy ^
    --collect-all sqlalchemy ^
    --collect-all webview ^
    --collect-submodules app ^
    "--add-data=%~dp0app\templates;app\templates" ^
    "--add-data=%~dp0app\static;app\static" ^
    "--add-data=%~dp0assets;assets" ^
    "--add-data=%~dp0Icons;Icons" ^
    "%~dp0run.py"
if errorlevel 1 ( echo [ERROR] PyInstaller build failed for main app. & pause & exit /b 1 )
echo [OK] Khata Desk built at dist\Khata Desk\

:: ── Build License Manager ─────────────────────────────────────────────────
echo.
echo [3/4] Building License Manager (PyInstaller)...
"%PYTHON%" -m PyInstaller --noconfirm --clean --onefile --noconsole ^
    --name "Khata Desk License Manager" ^
    --icon "%~dp0Icons\favicon.ico" ^
    "%~dp0license_manager.py"
if errorlevel 1 ( echo [ERROR] PyInstaller build failed for license manager. & pause & exit /b 1 )
echo [OK] License Manager built at dist\Khata Desk License Manager.exe

:: ── Run Inno Setup ───────────────────────────────────────────────────────
echo.
echo [4/4] Building Windows installer (Inno Setup)...

set "ISCC="
if exist "%ProgramFiles%\Inno Setup 6\ISCC.exe"       set "ISCC=%ProgramFiles%\Inno Setup 6\ISCC.exe"
if exist "%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"  set "ISCC=%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist "%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe" set "ISCC=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"

if "%ISCC%"=="" (
    echo [WARNING] Inno Setup 6 not found. Skipping installer creation.
    echo           Download it free from: https://jrsoftware.org/isdl.php
    echo           Executables are ready in dist\
    goto :done
)

"%ISCC%" "/O%~dp0dist" /FKhataDeskSetup "%~dp0installer\VyaparBook.iss"
if errorlevel 1 (
    echo [ERROR] Inno Setup failed. 
    echo         If you see a virus warning, add these folders to your AV exclusions:
    echo           - %~dp0dist
    echo           - %~dp0build
    echo           - %~dp0installer
    pause & exit /b 1
)
echo [OK] Installer created at dist\KhataDeskSetup.exe

:done
echo.
echo  =============================================
echo    BUILD COMPLETE
echo  =============================================
echo.
echo  Files ready in:
echo    dist\Khata Desk\Khata Desk.exe      (app)
echo    dist\Khata Desk License Manager.exe  (tool)
if exist "%~dp0dist\KhataDeskSetup.exe" (
echo    dist\KhataDeskSetup.exe              (installer)
)
echo.
pause
