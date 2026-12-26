@echo off
setlocal
cd /d "%~dp0"
set "Z=%LOCALAPPDATA%\ZanyAIClipper"
if not exist "%Z%\env\Scripts\python.exe" call Setup.bat || exit /b 1
call "%Z%\env\Scripts\activate.bat" || exit /b 1
for /f "delims=" %%P in ('powershell -NoProfile -Command "[Environment]::GetEnvironmentVariable('Path','User')"') do set "PATH=%PATH%;%%P"
set "PATH=%Z%\env\Lib\site-packages\nodejs_wheel;%PATH%"
python app.py %*
if errorlevel 1 pause
