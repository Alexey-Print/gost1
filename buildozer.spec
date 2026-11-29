[app]
title = ГОСТ
package.name = gost
package.domain = com.aleksey
source.dir = .
source.include_exts = py,png,pem
source.exclude_dirs = .github,bin,.buildozer
version = 1.3
requirements = python3,kivy,certifi
icon.filename = %(source.dir)s/icon.png
presplash.filename = %(source.dir)s/presplash.png
android.presplash_color = #FFFFFF
orientation = portrait
fullscreen = 0
android.permissions = INTERNET,CAMERA,READ_MEDIA_IMAGES,READ_EXTERNAL_STORAGE
android.archs = arm64-v8a, armeabi-v7a
android.allow_backup = 1
android.api = 33
android.minapi = 24
android.ndk = 25b
android.accept_sdk_license = True
android.gradle_dependencies = com.google.zxing:core:3.5.3
p4a.branch = v2024.01.21

[buildozer]
log_level = 2
warn_on_root = 1
