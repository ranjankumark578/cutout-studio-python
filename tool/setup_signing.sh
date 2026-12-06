#!/usr/bin/env bash
set -euo pipefail
cd android
if [ -n "${ANDROID_KEYSTORE_BASE64:-}" ]; then
  echo "$ANDROID_KEYSTORE_BASE64" | base64 -d > app/upload-keystore.jks
  ALIAS="$ANDROID_KEY_ALIAS"; SP="$ANDROID_KEYSTORE_PASSWORD"; KP="${ANDROID_KEY_PASSWORD:-$SP}"
  echo "Using your real upload keystore."
else
  echo "::warning::No signing secrets set - using a TEST keystore. The APK installs on phones but CANNOT be uploaded to Google Play."
  keytool -genkeypair -keystore app/upload-keystore.jks -storetype JKS -keyalg RSA -keysize 2048 \
    -validity 10000 -alias test -storepass testpass123 -keypass testpass123 -dname "CN=Test" >/dev/null 2>&1
  ALIAS=test; SP=testpass123; KP=testpass123
fi
cat > key.properties <<EOF
storePassword=$SP
keyPassword=$KP
keyAlias=$ALIAS
storeFile=upload-keystore.jks
EOF
