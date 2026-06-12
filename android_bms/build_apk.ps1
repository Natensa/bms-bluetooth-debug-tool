# BMS APK 构建脚本
# 自动下载并配置所有必要的工具

$BUILD_DIR = "e:\wen\MPLAB\Python\BMS_test\android_bms"
$ANDROID_HOME = "$env:USERPROFILE\AppData\Local\Android\Sdk"
$JAVA_HOME = "$env:USERPROFILE\.jdks\corretto-17.0.11"

# 创建目录
mkdir -p $ANDROID_HOME
mkdir -p $BUILD_DIR
cd $BUILD_DIR

Write-Host "=== 安装 Java Development Kit ===" -ForegroundColor Cyan
pip install jdk
python -c "import jdk; jdk.install('17', jdk_dir='$JAVA_HOME')"
$env:JAVA_HOME = $JAVA_HOME
$env:PATH += ";$JAVA_HOME\bin"
Write-Host "Java 安装完成: $JAVA_HOME" -ForegroundColor Green

Write-Host "=== 下载 Android SDK ===" -ForegroundColor Cyan
if (-not (Test-Path "$ANDROID_HOME\cmdline-tools")) {
    Invoke-WebRequest -Uri "https://dl.google.com/android/repository/commandlinetools-win-9477386_latest.zip" -OutFile "$ANDROID_HOME\tools.zip"
    Expand-Archive -Path "$ANDROID_HOME\tools.zip" -DestinationPath "$ANDROID_HOME"
    Rename-Item -Path "$ANDROID_HOME\cmdline-tools" -NewName "$ANDROID_HOME\cmdline-tools\latest" -Force
    Remove-Item "$ANDROID_HOME\tools.zip"
}
Write-Host "SDK 下载完成" -ForegroundColor Green

# 设置环境变量
$env:ANDROID_HOME = $ANDROID_HOME
$env:PATH += ";$ANDROID_HOME\cmdline-tools\latest\bin;$ANDROID_HOME\platform-tools"

Write-Host "=== 安装 SDK 组件 ===" -ForegroundColor Cyan
sdkmanager "platforms;android-33" "build-tools;33.0.2" "ndk;25.2.9519653" --sdk_root=$ANDROID_HOME --licenses
Write-Host "SDK 组件安装完成" -ForegroundColor Green

Write-Host "=== 构建 APK ===" -ForegroundColor Cyan
python -m pythonforandroid apk --requirements=python3,kivy,plyer --arch=armeabi-v7a --bootstrap=sdl2 --dist-name=bmsdebug --ndk-api=24

Write-Host "=== 构建完成 ===" -ForegroundColor Green
Write-Host "APK 文件位置: $BUILD_DIR\dist" -ForegroundColor Yellow