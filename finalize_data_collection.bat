@echo off
REM Data Collection - Finalization Script
REM Run this to complete the data collection setup

echo ========================================
echo Data Collection Finalization
echo ========================================
echo.

cd backend

echo [1/3] Reorganizing downloaded files...
python reorganize_downloads.py
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Reorganization failed
    pause
    exit /b 1
)
echo.

echo [2/3] Verifying file integrity...
python verify_downloads.py
if %ERRORLEVEL% NEQ 0 (
    echo ERROR: Verification failed
    pause
    exit /b 1
)
echo.

echo [3/3] Checking download summary...
if exist "data\raw_reports\official\download_summary.json" (
    echo Download summary found:
    type "data\raw_reports\official\download_summary.json"
) else (
    echo Warning: Download summary not found
)
echo.

echo ========================================
echo Finalization Complete!
echo ========================================
echo.
echo Next steps:
echo 1. Review DATA_COLLECTION_REPORT.md
echo 2. Check NEXT_STEPS.md for remaining tasks
echo 3. Run additional downloads for TB, Immunization, Mental Health
echo.
pause
