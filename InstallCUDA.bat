@echo off
setlocal
cd /d "%~dp0"
nvidia-smi || exit /b 1
echo Optional NVIDIA speech libraries. Download is approximately 1.2 GB.
uv pip install --python "%LOCALAPPDATA%\ZanyAIClipper\env\Scripts\python.exe" nvidia-cublas-cu12==12.9.1.4 nvidia-cudnn-cu12==9.10.2.21
if errorlevel 1 echo Installation failed. CPU speech remains available.
pause
