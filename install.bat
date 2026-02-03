@echo off
echo ========================================
echo Stock Ticker Installer
echo ========================================
echo.
echo Checking if Python is installed...
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed!
    echo.
    echo Please install Python from: https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during installation
    echo.
    pause
    exit
)

echo Python found!
echo.
echo Setting up install folder...
set "INSTALL_DIR=%LOCALAPPDATA%\Stock-Ticker"
if not exist "%INSTALL_DIR%" (
    mkdir "%INSTALL_DIR%"
    echo Created folder: %INSTALL_DIR%
)

echo.
echo Copying files to %INSTALL_DIR%...
copy /Y "%~dp0app.py" "%INSTALL_DIR%\app.py"
copy /Y "%~dp0launch.bat" "%INSTALL_DIR%\launch.bat"

echo.
echo Installing required libraries...
echo This may take 1-2 minutes...
echo.
python -m pip install yfinance pandas pywin32

echo.
echo Creating desktop shortcut...
powershell -Command "$s = (New-Object -com 'WScript.Shell').CreateShortcut('%USERPROFILE%\Desktop\Stock Ticker.lnk'); $s.TargetPath = '%INSTALL_DIR%\launch.bat'; $s.WorkingDirectory = '%INSTALL_DIR%'; $s.Description = 'Stock Ticker Widget'; $s.Save()"
echo Desktop shortcut created!

echo.
echo ========================================
echo Installation Complete!
echo ========================================
echo.
echo Files installed to: %INSTALL_DIR%
echo A shortcut 'Stock Ticker' has been added to your Desktop.
echo Just double-click it anytime to launch!
echo.
pause