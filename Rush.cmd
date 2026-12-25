@echo off
setlocal
cd /d "%~dp0"
if not defined UE_ROOT set "UE_ROOT=C:\Program Files\Epic Games\UE_5.9"
set "EDITOR=%UE_ROOT%\Engine\Binaries\Win64\UnrealEditor.exe"
if not exist "%EDITOR%" (
    echo Set UE_ROOT to the UE 5.9 install directory.
    exit /b 1
)
set "RUSH_CONFIG="
if exist "Saved\RushQuality.txt" (
    findstr /x "3" "Saved\RushQuality.txt" >nul && set "RUSH_CONFIG=-CustomConfig=Extreme"
)
call "%UE_ROOT%\Engine\Build\BatchFiles\Build.bat" RushEditor Win64 Development "-Project=%CD%\Rush.uproject" -WaitMutex -NoHotReload
if errorlevel 1 exit /b 1
"%EDITOR%" "%CD%\Rush.uproject" -game -windowed -ResX=1600 -ResY=900 %RUSH_CONFIG% %*
