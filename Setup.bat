@echo off
setlocal
cd /d "%~dp0"
set "Z=%LOCALAPPDATA%\ZanyAIClipper"
if not defined PROCESSOR_ARCHITECTURE goto fail
powershell -NoProfile -Command "if(-not [Environment]::Is64BitOperatingSystem -or [Environment]::OSVersion.Version.Major -lt 10){exit 1};Get-PSDrive -PSProvider FileSystem;Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion" || goto fail
where python
where uv >nul 2>&1 || winget install --id astral-sh.uv -e --source winget --silent --accept-package-agreements || goto fail
where ffprobe >nul 2>&1 || winget install --id Gyan.FFmpeg -e --source winget --silent --accept-package-agreements || goto fail
for /f "delims=" %%P in ('powershell -NoProfile -Command "[Environment]::GetEnvironmentVariable('Path','User')"') do set "PATH=%PATH%;%%P"
uv python list --only-installed
if not exist "%Z%\env\Scripts\python.exe" uv venv --python 3.12 "%Z%\env" || goto fail
call "%Z%\env\Scripts\activate.bat" || goto fail
uv pip install --python "%Z%\env\Scripts\python.exe" -r requirements.txt || goto fail
set "NODE=%Z%\env\Lib\site-packages\nodejs_wheel"
set "PATH=%NODE%;%PATH%"
node "%NODE%\lib\node_modules\npm\bin\npm-cli.js" ci --no-audit --no-fund || goto fail
node "%NODE%\lib\node_modules\npm\bin\npm-cli.js" run build || goto fail
python -c "import cv2,fastapi,faster_whisper,rapidocr_onnxruntime,yt_dlp;from media import *;run('ffprobe','-version');print('Encoder:',encoder());space(1000000000)" || goto fail
nvidia-smi --query-gpu=name,memory.free --format=csv
set "MODEL=tiny"
if /i not "%~1"=="--auto" set /p "MODEL=Install tiny (default), base, small, turbo, large-v3 or off: "
if /i not "%MODEL%"=="off" python -c "import os;from faster_whisper import WhisperModel;m=os.getenv('MODEL');assert m in ['tiny','base','small','turbo','large-v3'];WhisperModel(m,device='cpu',compute_type='int8')" || goto fail
echo Ready. Open Start.bat.
if /i not "%~1"=="--auto" pause
exit /b 0
:fail
echo Setup failed. Review the error above and TROUBLESHOOTING.md.
if /i not "%~1"=="--auto" pause
exit /b 1
