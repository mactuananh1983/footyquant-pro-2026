"""
One-Click Desktop Launcher for FootyQuant Pro.
- Checks if Electron native binary is installed (`node_modules/.bin/electron.cmd`) -> launches Electron Desktop Window.
- Otherwise starts the Python Probabilistic Engine on http://127.0.0.1:8765 and opens in Native App Mode (Edge/Chrome --app).
"""
from __future__ import annotations
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PORT = 8765
URL = f"http://127.0.0.1:{PORT}"


def _open_native_app_window(url: str) -> None:
    for _ in range(30):
        try:
            with urllib.request.urlopen(f"{url}/api/status", timeout=1) as r:
                if r.status == 200:
                    break
        except Exception:
            time.sleep(0.3)

    # Prefer Chromium/Edge frameless Desktop App Window (--app=...) on Windows
    candidates = [
        shutil.which("msedge"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        shutil.which("chrome"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    ]
    for exe in candidates:
        if exe and os.path.exists(exe):
            subprocess.Popen([exe, f"--app={url}", "--window-size=1460,920"])
            return
    webbrowser.open(url)


def main() -> None:
    electron_bin = ROOT / "node_modules" / ".bin" / ("electron.cmd" if os.name == "nt" else "electron")
    if electron_bin.exists():
        print("[DESKTOP] Launching FootyQuant Pro via Electron Native Shell...")
        subprocess.run([str(electron_bin), "."], cwd=str(ROOT))
        return

    print("[DESKTOP] Starting FootyQuant Pro Backend & Native Desktop App Window...")
    threading.Thread(target=_open_native_app_window, args=(URL,), daemon=True).start()
    from backend.server import run_server
    run_server(host="127.0.0.1", port=PORT)


if __name__ == "__main__":
    main()
