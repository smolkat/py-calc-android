[app]

# Application metadata
title = PyCalc
package.name = pycalc
package.domain = org.pycalc
source.dir = .
source.include_exts = py,png,jpg,json
source.exclude_dirs = tests,.venv,__pycache__,.pytest_cache,.buildozer,bin

version = 1.0.0
requirements = python3,kivy==2.3.2
orientation = portrait
fullscreen = 0

# Android specific
android.permissions =
android.api = 34
android.minapi = 24
android.ndk = 25b
android.archs = arm64-v8a,armeabi-v7a
android.allow_backup = True
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
