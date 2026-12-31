#!/usr/bin/env bash
# Builds app/ (a resources-only APK) without Gradle.
# Needs: ANDROID_JAR=<platform>/android.jar  BUILD_TOOLS=<build-tools dir>  [KEYSTORE=<path>]
set -euo pipefail
cd "$(dirname "$0")/.."
KEYSTORE=${KEYSTORE:-$HOME/.android/debug.keystore}
mkdir -p build "$(dirname "$KEYSTORE")"
[ -f "$KEYSTORE" ] || keytool -genkeypair -keystore "$KEYSTORE" -storepass android -keypass android \
  -alias androiddebugkey -keyalg RSA -keysize 2048 -validity 10000 -dname "CN=Android Debug"
"$BUILD_TOOLS/aapt2" compile --dir app/res -o build/res.zip
"$BUILD_TOOLS/aapt2" link -o build/unsigned.apk -I "$ANDROID_JAR" --manifest app/AndroidManifest.xml \
  --min-sdk-version 34 --target-sdk-version 36 --version-code 1 --version-name 1.0 build/res.zip
"$BUILD_TOOLS/zipalign" -f 4 build/unsigned.apk build/aligned.apk
"$BUILD_TOOLS/apksigner" sign --ks "$KEYSTORE" --ks-pass pass:android --out build/cockpit.apk build/aligned.apk
"$BUILD_TOOLS/apksigner" verify build/cockpit.apk && echo "OK build/cockpit.apk"
