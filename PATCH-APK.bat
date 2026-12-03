@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
cd /d "%~dp0"

:: Usage: PATCH-APK.bat [server-host]
::   server-host default: <LAN IP>.nip.io
set "HOST=%~1"
if "%HOST%"=="" (
    set "LANIP="
    for /f "usebackq delims=" %%i in (`powershell -NoProfile -Command "(Get-NetIPConfiguration | Where-Object IPv4DefaultGateway | Select-Object -First 1).IPv4Address.IPAddress"`) do set "LANIP=%%i"
    if "!LANIP!"=="" set "LANIP=192.168.1.123"
    set "HOST=!LANIP!.nip.io"
)

echo [*] Building LocketGold.apk (server-host=%HOST%)
python "%~dp0android_apk\locket_android_patcher.py" ^
  --apk "%~dp0android_apk\apk_source\Locket_base.apk" ^
  --out "%~dp0android_apk\LocketGold.apk" ^
  --server-host "%HOST%"

if %errorLevel% neq 0 (
    echo [!] Patch failed.
) else (
    echo [+] Done: %~dp0android_apk\LocketGold.apk
)
pause
