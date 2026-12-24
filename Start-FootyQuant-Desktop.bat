@echo off
chcp 65001 >nul
title FootyQuant Pro — Desktop Launcher
cd /d "%~dp0"
echo ====================================================================
echo   FootyQuant Pro — Du Doan Bong Da Xac Suat ^& Mo Phong Chien Thuat
echo   Ngoai Hang Anh (EPL) ^& Cup C1 Chau Au (UEFA Champions League)
echo ====================================================================
py run_desktop.py
pause
