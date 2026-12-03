@echo off
chcp 65001 >nul
setlocal EnableDelayedExpansion
title Allow Locket Server through Windows Firewall

:: Run once. Self-elevates, adds inbound TCP 443/8080/8888/8899.

set "ADMIN=0"
for /f "usebackq delims=" %%i in (`powershell -NoProfile -Command "([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)"`) do set "ADMIN=%%i"
if /i not "%ADMIN%"=="True" (
    echo [*] Elevating ...
    powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
    exit /b
)

echo [*] Removing old rule ...
netsh advfirewall firewall delete rule name="LocketSelfHost_443_8080_8888_8899" >nul 2>&1
echo [*] Adding inbound TCP 443, 8080, 8888, 8899 ...
netsh advfirewall firewall add rule name="LocketSelfHost_443_8080_8888_8899" dir=in action=allow protocol=TCP localport=443,8080,8888,8899 >nul
if %errorlevel%==0 (
    echo [+] Firewall rule added.
) else (
    echo [x] Failed to add rule.
)
echo.
netsh advfirewall firewall show rule name="LocketSelfHost_443_8080_8888_8899" | findstr /i "Rule Name LocalPort Action"
pause
