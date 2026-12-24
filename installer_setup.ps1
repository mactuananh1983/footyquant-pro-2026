# PowerShell Windows Installer Wizard for FootyQuant Pro 2026
$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8

Add-Type -AssemblyName System.Windows.Forms

$OneFileExe = Join-Path $PSScriptRoot "dist\FootyQuant_Pro_2026.exe"
$OneDirFolder = Join-Path $PSScriptRoot "dist\FootyQuant_Pro_2026"

if (-not (Test-Path $OneFileExe) -and -not (Test-Path (Join-Path $OneDirFolder "FootyQuant_Pro_2026.exe"))) {
    [System.Windows.Forms.MessageBox]::Show(
        "Không tìm thấy tệp thực thi FootyQuant_Pro_2026.exe trong thư mục dist\.",
        "Lỗi bộ cài đặt",
        [System.Windows.Forms.MessageBoxButtons]::OK,
        [System.Windows.Forms.MessageBoxIcon]::Error
    ) | Out-Null
    exit 1
}

$InstallDir = Join-Path $env:LOCALAPPDATA "Programs\FootyQuant_Pro_2026"
$Confirm = [System.Windows.Forms.MessageBox]::Show(
    "Bạn có muốn cài đặt phần mềm 'FootyQuant Pro 2026 — Dự Báo Bóng Đá Ngoại Hạng Anh & C1' (kèm 6 tệp CSDL JSON) lên máy tính không?`n`n" +
    "• Thư mục cài đặt: $InstallDir`n" +
    "• Tạo biểu tượng ngoài màn hình Desktop & Start Menu",
    "Trình Cài Đặt — FootyQuant Pro 2026",
    [System.Windows.Forms.MessageBoxButtons]::YesNo,
    [System.Windows.Forms.MessageBoxIcon]::Information
)

if ($Confirm -ne [System.Windows.Forms.DialogResult]::Yes) {
    exit 0
}

New-Item -ItemType Directory -Force -Path (Join-Path $InstallDir "data\seasons") | Out-Null
New-Item -ItemType Directory -Force -Path (Join-Path $InstallDir "data\squads") | Out-Null

if (Test-Path $OneFileExe) {
    Copy-Item -Path $OneFileExe -Destination (Join-Path $InstallDir "FootyQuant_Pro_2026.exe") -Force
    Copy-Item -Path (Join-Path $PSScriptRoot "data\*") -Destination (Join-Path $InstallDir "data") -Recurse -Force
} else {
    Copy-Item -Path (Join-Path $OneDirFolder "*") -Destination $InstallDir -Recurse -Force
}

$TargetExe = Join-Path $InstallDir "FootyQuant_Pro_2026.exe"
$WshShell = New-Object -ComObject WScript.Shell

# Desktop Shortcut
$DesktopPath = [Environment]::GetFolderPath("Desktop")
$DesktopShortcut = $WshShell.CreateShortcut((Join-Path $DesktopPath "FootyQuant Pro 2026.lnk"))
$DesktopShortcut.TargetPath = $TargetExe
$DesktopShortcut.WorkingDirectory = $InstallDir
$DesktopShortcut.IconLocation = "$TargetExe,0"
$DesktopShortcut.Description = "Phần mềm dự báo xác suất bóng đá Ngoại Hạng Anh & C1 Châu Âu (8 Thuật Toán + Sân 2D)"
$DesktopShortcut.Save()

# Start Menu Shortcut
$StartMenuDir = Join-Path ([Environment]::GetFolderPath("Programs")) "FootyQuant Pro 2026"
New-Item -ItemType Directory -Force -Path $StartMenuDir | Out-Null
$StartShortcut = $WshShell.CreateShortcut((Join-Path $StartMenuDir "FootyQuant Pro 2026.lnk"))
$StartShortcut.TargetPath = $TargetExe
$StartShortcut.WorkingDirectory = $InstallDir
$StartShortcut.IconLocation = "$TargetExe,0"
$StartShortcut.Description = "Phần mềm dự báo xác suất bóng đá Ngoại Hạng Anh & C1 Châu Âu"
$StartShortcut.Save()

$LaunchNow = [System.Windows.Forms.MessageBox]::Show(
    "Cài đặt thành công FootyQuant Pro 2026!`n`n" +
    "• Đã tạo biểu tượng 'FootyQuant Pro 2026' trên màn hình Desktop & Start Menu.`n" +
    "• Đã sao chép kho 6 tệp CSDL JSON (EPL & C1 2024–2027).`n`n" +
    "Bạn có muốn khởi động phần mềm ngay bây giờ không?",
    "Cài Đặt Hoàn Tất",
    [System.Windows.Forms.MessageBoxButtons]::YesNo,
    [System.Windows.Forms.MessageBoxIcon]::Information
)

if ($LaunchNow -eq [System.Windows.Forms.DialogResult]::Yes) {
    Start-Process -FilePath $TargetExe -WorkingDirectory $InstallDir
}
