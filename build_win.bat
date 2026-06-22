@echo off
chcp 65001 >nul
:: ============================================================
::  Windows 打包脚本 —— 生成 ASR语音转录 安装目录 (.exe)
::  用法: 双击运行 或 在命令行执行 build_win.bat
:: ============================================================

set APP_NAME=ASR语音转录
set DIST_DIR=dist

echo =====================================================
echo   ASR 语音转录工具 · Windows 打包
echo =====================================================

:: ── 1. 检查 Python ────────────────────────────────────
echo.
echo [1/4] 检查 Python 环境...
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ 未找到 Python，请先安装 Python 3.10+
    echo    下载地址: https://www.python.org/downloads/
    pause
    exit /b 1
)
python --version

:: ── 2. 安装依赖 ──────────────────────────────────────
echo.
echo [2/4] 安装/更新依赖...
pip install -r requirements.txt pyinstaller --quiet
if errorlevel 1 (
    echo ❌ 依赖安装失败，请检查网络或手动执行: pip install -r requirements.txt pyinstaller
    pause
    exit /b 1
)

:: ── 3. 清理旧产物 ────────────────────────────────────
echo.
echo [3/4] 清理旧构建...
if exist build rmdir /s /q build
if exist dist  rmdir /s /q dist
if exist __pycache__ rmdir /s /q __pycache__

:: ── 4. PyInstaller 打包 ──────────────────────────────
echo.
echo [4/4] 开始打包（首次可能需要几分钟）...
pyinstaller app.spec --noconfirm --clean
if errorlevel 1 (
    echo ❌ 打包失败，请查看上方错误信息
    pause
    exit /b 1
)

echo.
echo =====================================================
echo ✅ 打包完成！
echo    程序目录: %DIST_DIR%\%APP_NAME%\
echo    可执行文件: %DIST_DIR%\%APP_NAME%\%APP_NAME%.exe
echo.
echo 提示: 将整个 %DIST_DIR%\%APP_NAME%\ 文件夹复制给用户即可使用。
echo       如需制作安装包，可使用 NSIS 或 Inno Setup 工具。
echo =====================================================
pause
