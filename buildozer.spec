[app]
title = Plastic Board Got Fingered
package.name = plasticboard
package.domain = org.jason.plasticboard
source.dir = .
source.include_exts = py,png,jpg,ogg,wav,json
source.exclude_patterns = build_assets.py, *_test.py, test_*.py, *.apk
source.exclude_dirs = .git, .buildozer, __pycache__, bin, build, dist, .venv
version = 0.6.0
icon.filename = icon.png

requirements = python3==3.10.14,hostpython3==3.10.14,pygame,plyer,pyjnius
p4a.env_vars = PIP_NO_BINARY=pygame
orientation = portrait
fullscreen = 1

android.archs = arm64-v8a, armeabi-v7a
android.ndk = 25b
android.api = 33
android.minapi = 24
android.allow_backup = True
android.permissions = VIBRATE, INTERNET
p4a.setup_py = false

ios.codesign.allowed = False
ios.ios_deploy_url = https://github.com/ios-control/ios-deploy
ios.ios_deploy_branch = 1.12.2

[buildozer]
log_level = 2
android.numeric_version = 12
