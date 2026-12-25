@echo off
chcp 65001 >nul
cd /d "%~dp0"
echo ============================================================================
echo   DONG BO DU LIEU MOI NHAT VA CAP NHAT LEN GITHUB CHO IPHONE / IPAD
echo ============================================================================
echo [1/3] Dang cap nhat 6 tep JSON ket qua + Bao chi + Goi du lieu iPhone...
".\.venv\Scripts\python.exe" -m backend.export_iphone_pwa --sync

echo [2/3] Dang dong goi va day len GitHub (mactuananh1983/footyquant-pro-2026)...
git add -A
git commit -m "Update latest EPL & UCL predictions, press & iPhone PWA bundle"
git pull --rebase -X ours origin main
git push origin main

echo [3/3] Hoan tat! Mo tren Safari iPhone tai:
echo       https://mactuananh1983.github.io/footyquant-pro-2026/
echo ============================================================================
pause
