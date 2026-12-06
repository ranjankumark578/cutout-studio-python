#!/usr/bin/env bash
# Makes older pub.dev plugins build with the new Android Gradle plugin 9 / current Flutter:
#  1. AGP 9 rejects getDefaultProguardFile('proguard-android.txt')  -> use the optimize variant
#  2. some plugins hard-code compileSdk 34 but their dependencies need 36 -> raise to 36
# Run after `flutter pub get`.
set -euo pipefail
CACHE="${PUB_CACHE:-$HOME/.pub-cache}/hosted/pub.dev"
n=0
while IFS= read -r f; do
  before="$(md5sum < "$f")"
  sed -i -E \
    -e 's/proguard-android\.txt/proguard-android-optimize.txt/g' \
    -e 's/(compileSdk(Version)?[[:space:]]*=?[[:space:]]*)([0-9]|[12][0-9]|3[0-5])([^0-9]|$)/\136\4/' "$f"
  if [ "$before" != "$(md5sum < "$f")" ]; then
    echo "patched $f"
    n=$((n+1))
  fi
done < <(find "$CACHE" -path '*/android/build.gradle*' -type f 2>/dev/null)
echo "patched $n file(s)"
