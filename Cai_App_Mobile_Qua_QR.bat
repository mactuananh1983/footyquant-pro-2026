@echo off
chcp 65001 >nul
title Cai dat Phien ban Mobile (Android ^& iOS) qua QR Wi-Fi
if exist "%~dp0dist\FootyQuant_Pro_2026.exe" (
    start "" "%~dp0dist\FootyQuant_Pro_2026.exe" --mobile-qr
    exit /b 0
)
if exist "%~dp0.venv\Scripts\pythonw.exe" (
    start "" "%~dp0.venv\Scripts\pythonw.exe" "%~dp0main.py" --mobile-qr
    exit /b 0
)
pause
