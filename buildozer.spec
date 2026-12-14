[app]

title = Pocket Analytics
package.name = pocketanalytics
package.domain = org.albarsun

source.dir = .
source.include_exts = py,png,jpg,kv,atlas,csv

version = 0.1

# Simplified requirements (we removed matplotlib + pandas temporarily)
requirements = python3,kivy,kivymd,pillow,numpy,sqlite3,pyjnius,android,openssl,requests,urllib3,certifi

orientation = portrait
fullscreen = 0

android.permissions = INTERNET,WRITE_EXTERNAL_STORAGE,READ_EXTERNAL_STORAGE
android.api = 34
android.minapi = 24
android.ndk = 25b
android.archs = arm64-v8a
android.accept_sdk_license = True

p4a.branch = develop

[buildozer]
log_level = 2
warn_on_root = 1
