@echo off
echo Starting BMS APK build...
echo ==============================================
echo Build started at: %date% %time%
echo ==============================================

:: Change to project directory
cd /d "e:\wen\MPLAB\Python\BMS_test\android_bms"

:: Check if directory change was successful
if not exist "main.py" (
    echo ERROR: Could not find main.py in current directory
    pause
    exit /b 1
)

echo Current directory: %cd%
echo Found files:
dir /b

echo ==============================================
echo Starting buildozer with auto-yes...
echo ==============================================

:: Set environment variable to skip root warning
set BUILDOZER_WARN_ON_ROOT=0

:: Create input file with 'y' for all prompts
echo y > build_input.txt
echo y >> build_input.txt
echo y >> build_input.txt
echo y >> build_input.txt
echo y >> build_input.txt

:: Run buildozer with input redirection
buildozer android debug < build_input.txt > build_output.txt 2>&1

echo ==============================================
echo Build finished at: %date% %time%
echo ==============================================
echo Output saved to build_output.txt

:: Show last 30 lines of output
echo.
echo Last 30 lines of output:
echo ------------------------
powershell -Command "Get-Content build_output.txt | Select-Object -Last 30"

:: Cleanup
del build_input.txt