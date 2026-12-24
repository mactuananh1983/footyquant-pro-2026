@echo off
chcp 65001 >nul
title Khoi dong FootyQuant Pro 2026
set "APP_EXE_ONEFILE=%~dp0dist\FootyQuant_Pro_2026.exe"
set "APP_EXE_ONEDIR=%~dp0dist\FootyQuant_Pro_2026\FootyQuant_Pro_2026.exe"

if exist "%APP_EXE_ONEFILE%" (
    start "" "%APP_EXE_ONEFILE%"
    exit /b 0
)

if exist "%APP_EXE_ONEDIR%" (
    start "" "%APP_EXE_ONEDIR%"
    exit /b 0
)

if exist "%~dp0.venv\Scripts\pythonw.exe" (
    start "" "%~dp0.venv\Scripts\pythonw.exe" "%~dp0main.py"
    exit /b 0
)

echo Khong tim thay tep thuc thi FootyQuant_Pro_2026.exe hoac moi truong .venv.
pause
