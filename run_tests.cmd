@echo off
rem Runs every test without opening a window. Exit code 0 means all passed.
rem Set the GODOT variable if your Godot console executable is somewhere else.
setlocal
cd /d "%~dp0"
if "%GODOT%"=="" set "GODOT=%LOCALAPPDATA%\Programs\Godot\4.8\Godot_v4.8-stable_win64_console.exe"
if not exist "%GODOT%" (
  echo Godot not found at "%GODOT%". Set the GODOT environment variable to its path.
  exit /b 1
)
"%GODOT%" --headless --path . --import || exit /b 1
"%GODOT%" --headless --path . -s addons/gut/gut_cmdln.gd -gconfig=res://.gutconfig.json %*
exit /b %ERRORLEVEL%
