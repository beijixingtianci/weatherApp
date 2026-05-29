@echo off
chcp 65001 >nul
echo 正在关闭所有服务...
taskkill /F /FI "WINDOWTITLE eq Weather Service*" >nul 2>&1
taskkill /F /FI "WINDOWTITLE eq AirQuality Service*" >nul 2>&1
taskkill /F /FI "WINDOWTITLE eq Alert Service*" >nul 2>&1
echo 已关闭！
pause
