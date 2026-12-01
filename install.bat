@echo off
setlocal
cd /d "%~dp0"

echo =====================================================
echo  VisionApp installer
echo  Sets up everything needed to run the exercise app
echo =====================================================
echo.

rem --- 1. Python ------------------------------------------------------
python --version >nul 2>&1
if errorlevel 1 (
    echo Python not found. Trying to install it with winget...
    winget install -e --id Python.Python.3.12 --accept-package-agreements --accept-source-agreements
    if errorlevel 1 (
        echo.
        echo Could not install Python automatically.
        echo Please install Python 3.11 or newer from https://www.python.org/downloads/
        echo IMPORTANT: tick "Add python.exe to PATH" in the installer,
        echo then run install.bat again.
        pause
        exit /b 1
    )
    echo.
    echo Python installed. Please close this window and run install.bat
    echo again so the updated PATH takes effect.
    pause
    exit /b 0
)
for /f "tokens=*" %%v in ('python --version') do echo Found %%v

rem --- 2. Virtual environment -----------------------------------------
if not exist ".venv\Scripts\python.exe" (
    echo Creating virtual environment...
    python -m venv .venv
    if errorlevel 1 (
        echo Failed to create the virtual environment.
        pause
        exit /b 1
    )
)

rem --- 3. Dependencies -------------------------------------------------
echo Installing dependencies - this can take a few minutes...
".venv\Scripts\python.exe" -m pip install --quiet --upgrade pip
".venv\Scripts\python.exe" -m pip install --quiet -r requirements.txt
if errorlevel 1 (
    echo Dependency installation failed. Check your internet connection.
    pause
    exit /b 1
)

rem --- 4. Pose model ----------------------------------------------------
if not exist "models" mkdir models
if not exist "models\pose_landmarker_full.task" (
    echo Downloading the pose detection model...
    curl.exe -sSL -o "models\pose_landmarker_full.task" "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_full/float16/latest/pose_landmarker_full.task"
    if errorlevel 1 (
        echo Model download failed. Check your internet connection.
        pause
        exit /b 1
    )
)

rem --- 5. Verify --------------------------------------------------------
echo Verifying the installation...
".venv\Scripts\python.exe" -c "import mediapipe, cv2, numpy, pyttsx3; from app.pose_engine import PoseEngine; PoseEngine().close(); print('All components OK')" 2>nul
if errorlevel 1 (
    echo Verification failed - something did not install correctly.
    pause
    exit /b 1
)

echo.
echo =====================================================
echo  Installation complete!  Start the app with run.bat
echo =====================================================
echo.

rem --- 6. Optional 20-minute schedule -----------------------------------
if /i "%~1"=="/nosched" goto :done

choice /c YN /m "Also schedule VisionApp to run every 20 minutes (schedule.bat)"
if errorlevel 2 goto :done
call schedule.bat

:done
echo Done.
endlocal
