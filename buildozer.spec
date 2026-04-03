[app]
# title of your application
title = Screw Cloner

# package name
package.name = screwcloner

# package domain
package.domain = com.screwco

# source code
source.dir = .

# main file
source.main = screw_cloner_mobile.py

# version
version = 2.0.0

# requirements
requirements = python3,kivy,requests,urllib3,charset-normalizer,idna,certifi,pyjnius,android

# android api
android.api = 33

# android min api
android.minapi = 21

# android ndk
android.ndk = 25b

# android sdk
android.sdk = 33

# permissions
android.permissions = INTERNET,ACCESS_NETWORK_STATE

# orientation
orientation = portrait

# fullscreen
fullscreen = 0

# icon
icon.filename = icon.png

# presplash
presplash.filename = presplash.png

# android build tools
android.build_tools = 33.0.0

# android arch
android.archs = arm64-v8a, armeabi-v7a

# release mode
android.release_artifact = apk

# gradle dependencies
android.gradle_dependencies = com.android.support:support-compat:28.0.0

# add python packages
android.add_packs = certifi

# log level
log_level = 2

# bootstrap
bootstrap = sdl2
