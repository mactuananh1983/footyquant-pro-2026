/**
 * FootyQuant Pro — Native Desktop Shell (Electron)
 * Automatically boots the Python Probabilistic Engine (`backend.server`) on port 8765,
 * waits until ready, and opens a native hardware-accelerated Desktop Dashboard window.
 */
const { app, BrowserWindow, shell } = require('electron');
const { spawn } = require('child_process');
const http = require('http');
const path = require('path');

const PORT = process.env.FOOTY_PORT || '8765';
const API_URL = `http://127.0.0.1:${PORT}`;
let pyProc = null;
let mainWin = null;

function resolvePythonCommand() {
  if (process.platform === 'win32') return 'py';
  return 'python3';
}

function startPythonBackend() {
  const cmd = resolvePythonCommand();
  const rootDir = path.resolve(__dirname, '..');
  pyProc = spawn(cmd, ['-m', 'backend.server'], {
    cwd: rootDir,
    env: { ...process.env, FOOTY_PORT: PORT, FOOTY_HOST: '127.0.0.1', PYTHONIOENCODING: 'utf-8' },
    stdio: 'pipe',
  });

  pyProc.stdout.on('data', (chunk) => {
    process.stdout.write(`[PY] ${chunk.toString()}`);
  });
  pyProc.stderr.on('data', (chunk) => {
    process.stderr.write(`[PY-LOG] ${chunk.toString()}`);
  });
}

function waitForBackend(retries = 40) {
  return new Promise((resolve) => {
    const attempt = (rem) => {
      http
        .get(`${API_URL}/api/status`, (res) => {
          if (res.statusCode === 200) {
            resolve(true);
          } else if (rem > 0) {
            setTimeout(() => attempt(rem - 1), 350);
          } else {
            resolve(false);
          }
        })
        .on('error', () => {
          if (rem > 0) {
            setTimeout(() => attempt(rem - 1), 350);
          } else {
            resolve(false);
          }
        });
    };
    attempt(retries);
  });
}

async function createDesktopWindow() {
  mainWin = new BrowserWindow({
    width: 1460,
    height: 920,
    minWidth: 1024,
    minHeight: 700,
    backgroundColor: '#060a13',
    title: 'FootyQuant Pro — Dự Đoán Bóng Đá Xác Suất & Mô Phỏng Chiến Thuật',
    autoHideMenuBar: true,
    webPreferences: {
      contextIsolation: true,
      nodeIntegration: false,
    },
  });

  const ready = await waitForBackend();
  if (ready) {
    mainWin.loadURL(API_URL);
  } else {
    mainWin.loadFile(path.resolve(__dirname, '..', 'web', 'index.html'));
  }

  mainWin.webContents.setWindowOpenHandler(({ url }) => {
    shell.openExternal(url);
    return { action: 'deny' };
  });
}

app.whenReady().then(() => {
  startPythonBackend();
  createDesktopWindow();

  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createDesktopWindow();
  });
});

app.on('window-all-closed', () => {
  if (pyProc) {
    try {
      pyProc.kill();
    } catch (_) {}
  }
  if (process.platform !== 'darwin') app.quit();
});

app.on('before-quit', () => {
  if (pyProc) {
    try {
      pyProc.kill();
    } catch (_) {}
  }
});
