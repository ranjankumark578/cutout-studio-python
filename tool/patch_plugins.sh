#!/usr/bin/env bash
# Android Gradle plugin 9 rejects getDefaultProguardFile('proguard-android.txt'), but some pub.dev
# plugins (flutter_inappwebview_android 1.1.3) still use it. Switch them to the optimize variant.
# Run after `flutter pub get`.
set -euo pipefail
CACHE="${PUB_CACHE:-$HOME/.pub-cache}/hosted/pub.dev"
n=0
while IFS= read -r f; do
  sed -i "s/proguard-android\.txt/proguard-android-optimize.txt/g" "$f"
  echo "patched $f"
  n=$((n+1))
done < <(grep -rlE "proguard-android\.txt" "$CACHE" --include=build.gradle --include=build.gradle.kts 2>/dev/null || true)
echo "patched $n file(s)"
