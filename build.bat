@echo off
setlocal
echo ============================================
echo 🚀 Building Brand Conversion Dashboard (PyInstaller)
echo ============================================

REM --- 1. Активируем виртуальное окружение ---
echo 🐍 Activating virtual environment...
call .venv\Scripts\activate
if errorlevel 1 (
    echo ❌ Не удалось активировать .venv. Проверь путь .venv\Scripts\activate
    pause
    exit /b 1
)

REM --- 2. Очистка старых сборок ---
echo 🧹 Cleaning old build artifacts...
rmdir /s /q build 2>nul
rmdir /s /q dist 2>nul
del dashboard.spec 2>nul
del build_log.txt 2>nul

REM --- 3. Устанавливаем/обновляем нужные пакеты ---
echo 📦 Installing/updating required packages...
pip install --upgrade pip >nul
pip install streamlit pandas plotly requests streamlit-autorefresh pyinstaller pillow >nul

REM --- 4. Сборка EXE ---
set PYTHONPATH=%CD%
echo 🏗️  Running PyInstaller build...
pyinstaller --onefile --noconsole dashboard.py ^
    --additional-hooks-dir=. ^
    --hidden-import importlib.metadata ^
    --hidden-import streamlit.runtime.scriptrunner.script_runner ^
    --hidden-import streamlit.web.cli ^
    --collect-all streamlit ^
    --copy-metadata streamlit ^
    --collect-all streamlit_autorefresh ^
    --collect-all plotly ^
    --collect-data plotly ^
    > build_log.txt 2>&1

IF %ERRORLEVEL% NEQ 0 (
    echo ❌ Build failed. See build_log.txt for details.
    notepad build_log.txt
    pause
    exit /b %ERRORLEVEL%
)

REM --- 5. Проверяем, что бинарник создан ---
if not exist dist\dashboard.exe (
    echo ❌ Файл dist\dashboard.exe не найден. Проверь build_log.txt
    notepad build_log.txt
    pause
    exit /b 1
)

echo ✅ Build complete!
echo ============================================
echo 📁 dist\dashboard.exe создан успешно
echo ============================================

pause
endlocal
