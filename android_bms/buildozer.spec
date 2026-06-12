[app]

title = BMS Debug Tool
package.name = bmsdebug
package.domain = org.example
source.dir = .
source.include_exts = py,png,jpg,kv,atlas
version = 1.0

description = BMS Bluetooth Debug Tool

requirements = python3,kivy,plyer,pyjnius

android.api = 33
android.ndk = 25b
android.sdk = 24

android.permissions = BLUETOOTH,BLUETOOTH_ADMIN,BLUETOOTH_CONNECT,BLUETOOTH_SCAN,ACCESS_FINE_LOCATION,ACCESS_COARSE_LOCATION,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE
android.allow_backup = True

android.icon = %(source.dir)s/icon.png

android.build_dir = ./build
android.dist_dir = ./dist

[buildozer]
log_level = 2
warn_on_root = 1

[app:debug]
android.debug = True