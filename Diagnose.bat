@echo off
setlocal
cd /d "%~dp0"
call "%LOCALAPPDATA%\ZanyAIClipper\env\Scripts\activate.bat"
where python
where ffprobe
ffmpeg -version
nvidia-smi
python -c "from media import *;print(ROOT,encoder(),psutil.virtual_memory(),shutil.disk_usage(ROOT))"
python -m pytest -q
pause
