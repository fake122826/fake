@echo off
setlocal
cd /d "%~dp0"
chcp 65001 >nul
set PYTHONUTF8=1
set HF_HUB_DISABLE_TELEMETRY=1
if not exist "cache\pip" mkdir "cache\pip"
if not exist "cache\temp" mkdir "cache\temp"
set "PIP_CACHE_DIR=%CD%\cache\pip"
set "TEMP=%CD%\cache\temp"
set "TMP=%TEMP%"
where ffmpeg >nul 2>nul
if errorlevel 1 (
  echo Please install FFmpeg from ffmpeg.org and add it to PATH first.
  goto fail
)
if exist ".venv\Scripts\python.exe" goto install
py -3.11 -c "import sys;assert sys.version_info[:2]==(3,11)" >nul 2>nul
if not errorlevel 1 (
  py -3.11 -m venv .venv
  if errorlevel 1 goto fail
  goto install
)
python -c "import sys;assert sys.version_info[:2]==(3,11)" >nul 2>nul
if errorlevel 1 (
  echo Install Python 3.11 x64 and add it to PATH first.
  goto fail
)
python -m venv .venv
if errorlevel 1 goto fail
:install
".venv\Scripts\python.exe" install_torch.py "%~1"
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" setup_models.py
if errorlevel 1 goto fail
".venv\Scripts\python.exe" server.py --test
if errorlevel 1 goto fail
echo Installation test passed. Double click run.cmd.
if /I not "%~2"=="quiet" pause
exit /b 0
:fail
echo Installation failed. Review the message above.
if /I not "%~2"=="quiet" pause
exit /b 1
