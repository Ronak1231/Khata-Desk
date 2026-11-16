@echo off
setlocal enabledelayedexpansion

echo ===================================================
echo     Khata Desk - Free Android App Build Tool
echo ===================================================
echo.

where java >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Java JDK is not installed or not in your PATH.
    echo.
    echo To build locally on your Windows PC:
    echo 1. Download and install free Android Studio or OpenJDK 17:
    echo    https://developer.android.com/studio
    echo 2. OR use the included FREE GitHub Actions workflow:
    echo    Just push this repo to GitHub, and GitHub will automatically
    echo    build the APK and Google Play AAB for FREE in the Actions tab!
    echo.
    pause
    exit /b 1
)

echo [1/3] Checking keystore...
if not exist "app\release.keystore" (
    echo Generating free release keystore...
    keytool -genkeypair -v -keystore app\release.keystore -alias khatadesk -keyalg RSA -keysize 2048 -validity 10000 -storepass KhataDesk123 -keypass KhataDesk123 -dname "CN=Khata Desk, OU=Mobile, O=Khata Desk, L=City, S=State, C=IN"
)

echo [2/3] Building Debug APK and Google Play Release AAB...
call gradlew.bat assembleDebug bundleRelease -PRELEASE_STORE_FILE=release.keystore -PRELEASE_STORE_PASSWORD=KhataDesk123 -PRELEASE_KEY_ALIAS=khatadesk -PRELEASE_KEY_PASSWORD=KhataDesk123

if %errorlevel% equ 0 (
    echo.
    echo ===================================================
    echo [SUCCESS] Build Completed!
    echo.
    echo Debug APK (Install on your phone):
    echo   android\app\build\outputs\apk\debug\app-debug.apk
    echo.
    echo Release AAB (Upload to Google Play Console):
    echo   android\app\build\outputs\bundle\release\app-release.aab
    echo ===================================================
) else (
    echo.
    echo [ERROR] Gradle build failed. Check the errors above or open the project in Android Studio.
)

pause
