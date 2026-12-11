@echo off
rem 用 Python 直接跑源码（改代码、换默认图之后用这个）
rem 平时直接双击 "Typyboo.exe" 就行
cd /d "%~dp0"

where pythonw >nul 2>nul
if %errorlevel%==0 (
    start "" pythonw "main.py"
    exit /b
)

echo.
echo 没找到 pythonw。先装 Python 3.9+，再执行：
echo     pip install -r requirements.txt
echo 装好后再双击这个文件，或者直接双击 "Typyboo.exe"。
echo.
pause
