@echo off
chcp 65001 >nul
echo ========================================
echo   Smart Weather Platform - 后端服务启动
echo ========================================
echo.

REM 请先在同级目录下创建 .env 文件，内容参考 .env.example
if not exist .env (
    echo [错误] 找不到 .env 文件！
    echo 请复制 .env.example 为 .env 并填入你的 OpenWeatherMap API Key
    pause
    exit /b 1
)

set REDIS_HOST=localhost
set REDIS_PORT=6379

echo [1/3] 启动 Weather Service (端口 8001)...
cd /d "%~dp0weather-service"
start "Weather Service" cmd /k "set /p OPENWEATHER_API_KEY=< ..\..env && python -m uvicorn main:app --host 0.0.0.0 --port 8001"

echo [2/3] 启动 AirQuality Service (端口 8002)...
cd /d "%~dp0airquality-service"
start "AirQuality Service" cmd /k "set /p OPENWEATHER_API_KEY=< ..\..env && python -m uvicorn main:app --host 0.0.0.0 --port 8002"

echo [3/3] 启动 Alert Service (端口 8003)...
cd /d "%~dp0alert-service"
start "Alert Service" cmd /k "set /p OPENWEATHER_API_KEY=< ..\..env && python -m uvicorn main:app --host 0.0.0.0 --port 8003"

echo.
echo ========================================
echo   全部启动完成！
echo ========================================
echo.
echo   测试地址（在浏览器里打开）：
echo   天气:  http://localhost:8001/weather?city=Seoul
echo   空气:  http://localhost:8002/air?city=Seoul
echo   警报:  http://localhost:8003/alert?city=Seoul
echo   文档:  http://localhost:8001/docs
echo.
echo   关闭服务：直接关闭弹出的 3 个黑色窗口即可
echo ========================================
pause
