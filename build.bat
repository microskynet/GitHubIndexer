@echo off
chcp 65001 >nul
cd /d "%~dp0"

if not exist icon.ico python make_icon.py

pyinstaller --noconfirm --onefile --windowed --icon icon.ico --name GitHubIndexer main.py
if errorlevel 1 (
    echo.
    echo 打包失败，请检查上方错误信息。
    pause
    exit /b 1
)

echo.
echo 打包完成：%~dp0dist\GitHubIndexer.exe
pause
