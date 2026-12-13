[app]
title = Pocket Analytics
package.name = pocketanalytics
package.domain = org.pocketanalytics.app
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,csv,db
version = 0.1
requirements = python3,kivy,pandas,numpy,matplotlib,pillow
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,READ_EXTERNAL_STORAGE,WRITE_EXTERNAL_STORAGE
android.api = 34
android.minapi = 24
android.ndk = 25b
android.build_tools_version = 34.0.0
android.accept_sdk_license = True
android.archs = arm64-v8a
android.allow_backup = True

[buildozer]
log_level = 2
warn_on_root = 1
