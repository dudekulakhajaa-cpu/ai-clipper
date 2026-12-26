@echo off
cd /d "%~dp0"
powershell -NoProfile -Command "$w=New-Object -ComObject WScript.Shell; $s=$w.CreateShortcut([IO.Path]::Combine([Environment]::GetFolderPath('Desktop'),'ZANY AI CLIPPER.lnk'));$s.TargetPath=(Resolve-Path '.\Start.bat').Path;$s.WorkingDirectory=$PWD.Path;$s.Save()"
