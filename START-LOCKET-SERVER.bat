@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
title Personal Locket Gold Self-Host Server

cd /d "%~dp0"

:: Optional LAN IP override: START-LOCKET-SERVER.bat 192.168.1.50
if not "%~1"=="" set "LK_IP=%~1"

:: --- 1. Detect LAN IPv4 (interface holding the default gateway) ---
set "LANIP="
for /f "usebackq delims=" %%i in (`powershell -NoProfile -Command "(Get-NetIPConfiguration | Where-Object IPv4DefaultGateway | Select-Object -First 1).IPv4Address.IPAddress"`) do set "LANIP=%%i"
if defined LK_IP set "LANIP=%LK_IP%"
if "%LANIP%"=="" (
    echo [x] Could not detect LAN IP. Pass it as argument: START-LOCKET-SERVER.bat 192.168.1.50
    pause
    exit /b 1
)

:: --- 2. Find Python ---
set "PY="
where python >nul 2>&1
if %errorlevel%==0 set "PY=python"
if not defined PY (
    where py >nul 2>&1
    if !errorlevel!==0 set "PY=py"
)
if not defined PY (
    echo [x] Python not found in PATH.
    pause
    exit /b 1
)

echo ============================================================
echo   PERSONAL LOCKET GOLD SERVER (SELF-HOSTED)
echo   LAN IP : %LANIP%
echo ============================================================
echo.

:: --- 3. Free 443/8080/8888/8899 (kills stale copies of this server) ---
%PY% "%~dp0server\locket_preflight.py" "%LANIP%" 443 8080 8888 8899
if not "%errorlevel%"=="0" (
    echo.
    echo [x] Ports busy - close the program above, then run again.
    pause
    exit /b 1
)

:: --- 4. Firewall rule check (needs Admin once: ALLOW-FIREWALL.bat) ---
netsh advfirewall firewall show rule name="LocketSelfHost_443_8080_8888_8899" >nul 2>&1
if not "%errorlevel%"=="0" (
    echo [i] Firewall rule not found. If the phone cannot connect, run ALLOW-FIREWALL.bat once as Admin.
)

echo.
echo   iPhone / iPad - Safari, same Wi-Fi:
echo     http://%LANIP%:8080         (bootstrap + profile)
echo     http://%LANIP%.nip.io:8080   (same host, DNS-safe)
echo   Android / desktop:
echo     http://%LANIP%:8888         (storefront)
echo     http://%LANIP%:8899         (admin console)
echo.
echo   Ctrl+C to stop.
echo ============================================================
echo.

%PY% "%~dp0server\locket_selfhost.py" --host "%LANIP%.nip.io" --ip "%LANIP%" --port 443 --http-port 8080 --out-dir "%~dp0locket_certs"
echo.
if errorlevel 1 (
    echo [x] Server exited with a non-zero code - read the error above.
    goto :done
)
echo [i] Server stopped.
:done
pause
