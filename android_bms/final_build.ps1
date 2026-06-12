# BMS APK 最终构建脚本

# 设置环境变量
$env:JAVA_HOME = "D:\Android\android-studio\jbr"
$env:ANDROID_HOME = "D:\Android\Sdk"
$env:PATH += ";$env:JAVA_HOME\bin;$env:ANDROID_HOME\tools;$env:ANDROID_HOME\platform-tools"

# 检查路径
Write-Host "=== 检查环境 ===" -ForegroundColor Cyan
if (Test-Path "$env:JAVA_HOME") { 
    Write-Host "? JAVA_HOME 存在: $env:JAVA_HOME" -ForegroundColor Green
} else { 
    Write-Host "? JAVA_HOME 不存在，请先安装 Android Studio" -ForegroundColor Red
    exit 1
}
if (Test-Path "$env:ANDROID_HOME") { 
    Write-Host "? ANDROID_HOME 存在: $env:ANDROID_HOME" -ForegroundColor Green
} else { 
    Write-Host "? ANDROID_HOME 不存在，请先安装 Android Studio" -ForegroundColor Red
    exit 1
}

# 进入项目目录
Write-Host "`n=== 进入项目目录 ===" -ForegroundColor Cyan
cd "e:\wen\MPLAB\Python\BMS_test\android_bms"
Write-Host "当前目录: $pwd" -ForegroundColor Green

# 运行构建
Write-Host "`n=== 开始构建 APK ===" -ForegroundColor Cyan
buildozer android debug