#!/usr/bin/env bash
# Downloads the AI engine + model with npm (needs internet, runs in CI) and bundles
# them into assets/web so the finished app works fully offline.
set -euo pipefail
cd "$(dirname "$0")/.."
VER="${IMGLY_VERSION:-1.5.5}"
MODELS="${MODELS:-isnet}"     # "Best" model only (the page hides model choices that are not bundled). Use "isnet_fp16 isnet" to also keep Fast

rm -rf .web_build && mkdir .web_build
echo '{"name":"web-build","version":"1.0.0","private":true}' > .web_build/package.json
( cd .web_build && npm install --no-audit --no-fund "@imgly/background-removal@$VER" esbuild )

# The data package (model + wasm) is not published to npm for every version, so fall back to
# IMG.LY's own CDN, which hosts the exact version that matches the main package.
DATA_DIR=".web_build/node_modules/@imgly/background-removal-data"
if ! ( cd .web_build && npm install --no-audit --no-fund "@imgly/background-removal-data@$VER" ) >/dev/null 2>&1; then
  echo "background-removal-data@$VER is not on npm - downloading it from the IMG.LY CDN"
  mkdir -p .web_build/dl "$DATA_DIR"
  curl -fL --retry 3 -o .web_build/dl/data.tgz \
    "${DATA_URL:-https://staticimgly.com/@imgly/background-removal-data/$VER/package.tgz}" \
    || { echo "::error::could not download the data package for $VER. Set IMGLY_VERSION=1.4.5 (published on npm) and retry."; exit 1; }
  tar -xzf .web_build/dl/data.tgz -C .web_build/dl
  cp -R .web_build/dl/package/. "$DATA_DIR"/
fi

find assets/web/vendor assets/web/data -mindepth 1 ! -name .gitkeep -delete 2>/dev/null || true

printf "export { removeBackground } from '@imgly/background-removal';\n" > .web_build/entry.mjs
( cd .web_build && npx esbuild entry.mjs --bundle --format=esm --platform=browser \
    --target=es2020 --minify --outfile=../assets/web/vendor/bgremover.bundle.mjs )

DATA=".web_build/node_modules/@imgly/background-removal-data/dist"
test -f "$DATA/resources.json" || { echo "::error::resources.json not found in data package"; ls .web_build/node_modules/@imgly/background-removal-data || true; exit 1; }
cp -R "$DATA"/. assets/web/data/
node tool/prune_models.mjs assets/web/data "$MODELS"
echo "Engine bundle: $(du -h assets/web/vendor/bgremover.bundle.mjs | cut -f1)  Data: $(du -sh assets/web/data | cut -f1)"
