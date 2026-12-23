@echo off
rem Double-click this file. Keep it in the same folder as render_views.py and the london-*.blend files.
setlocal
cd /d "%~dp0"
title London renders
if not exist "render_views.py" goto noscript
if not exist "london-*.blend" goto noscene
set "BL="
for /f "usebackq delims=" %%P in (`powershell -NoProfile -Command "(Get-Process blender -ErrorAction SilentlyContinue | Select-Object -First 1).Path"`) do set "BL=%%P"
if defined BL goto found
for /d %%D in ("%ProgramFiles%\Blender Foundation\Blender *") do if exist "%%~D\blender.exe" set "BL=%%~D\blender.exe"
if defined BL goto found
if exist "%ProgramFiles(x86)%\Steam\steamapps\common\Blender\blender.exe" set "BL=%ProgramFiles(x86)%\Steam\steamapps\common\Blender\blender.exe"
if defined BL goto found
echo Blender was not found. Open Blender, leave it open, and double-click this file again.
goto end
:found
echo Using "%BL%"
echo Pictures go to the "renders" folder. You can close this window at any time and start again later.
echo.
for %%F in (london-*.blend) do "%BL%" -b "%%F" --python "%~dp0render_views.py"
if exist "renders" start "" "renders"
echo.
echo Finished.
goto end
:noscript
echo render_views.py is missing. Put it in the same folder as this file.
goto end
:noscene
echo No london-*.blend file here. Put the .blend files in the same folder as this file.
:end
echo.
pause
