#!/usr/bin/env bash
# Downloads the AI engine + model with npm (needs internet, runs in CI) and bundles
# them into assets/web so the finished app works fully offline.
set -euo pipefail
cd "$(dirname "$0")/.."
VER="${IMGLY_VERSION:-1.5.5}"
MODELS="${MODELS:-isnet_fp16}"     # add isnet for the larger "Best" model (bigger app)

rm -rf .web_build && mkdir .web_build
echo '{"name":"web-build","version":"1.0.0","private":true}' > .web_build/package.json
( cd .web_build && npm install --no-audit --no-fund "@imgly/background-removal@$VER" "@imgly/background-removal-data@$VER" esbuild )

find assets/web/vendor assets/web/data -mindepth 1 ! -name .gitkeep -delete 2>/dev/null || true

printf "export { removeBackground } from '@imgly/background-removal';\n" > .web_build/entry.mjs
( cd .web_build && npx esbuild entry.mjs --bundle --format=esm --platform=browser \
    --target=es2020 --minify --outfile=../assets/web/vendor/bgremover.bundle.mjs )

DATA=".web_build/node_modules/@imgly/background-removal-data/dist"
test -f "$DATA/resources.json" || { echo "::error::resources.json not found in data package"; ls .web_build/node_modules/@imgly/background-removal-data || true; exit 1; }
cp -R "$DATA"/. assets/web/data/
node tool/prune_models.mjs assets/web/data "$MODELS"
echo "Engine bundle: $(du -h assets/web/vendor/bgremover.bundle.mjs | cut -f1)  Data: $(du -sh assets/web/data | cut -f1)"
