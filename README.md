# Cutout Studio – Android + Windows app (Flutter)

Remove image backgrounds privately on-device. The app is a Flutter shell around the
bg-remover web tool. The AI model is bundled, so the finished app works **offline**.

## How it is built (nothing to install on your computer)
GitHub Actions does everything: it downloads the AI engine, bundles it, generates the
Android/Windows projects, signs, and produces store-ready files.

## First-time setup (in order)
1. Create a **private** GitHub repo and upload everything in this folder (keep the folder structure,
   including the hidden `.github` folder). Easiest from a computer: drag the folder into
   the "Upload files" page.
2. **Actions → smoke-test → Run workflow.** It must go green. It proves the engine works with the
   internet blocked. If it fails, open the log and send it to me.
3. Settings → Secrets and variables → Actions → **Variables** tab → add `APP_ORG`
   (for example `com.yourname`, lowercase, never `com.example`). This becomes your permanent Android app id.
4. **Actions → make-keystore** (private repo only) → download artifact `KEEP-PRIVATE-keystore`,
   then add these **Secrets**: `ANDROID_KEYSTORE_BASE64` (contents of keystore-base64.txt),
   `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_PASSWORD`, `ANDROID_KEY_ALIAS` (all from secrets-to-add.txt).
   Delete the artifact afterwards and keep `upload-keystore.jks` somewhere safe (back it up!).
5. **Actions → android → Run workflow.** Download `android-aab-for-play-store` (upload this to Play)
   and `android-apk-for-testing` (install on your phone first and test everything).
6. For Windows: in Partner Center copy **Product identity** into Variables
   `MS_IDENTITY_NAME`, `MS_PUBLISHER`, `MS_PUBLISHER_DISPLAY_NAME`, then
   **Actions → windows → Run workflow.** Download `windows-msix-for-microsoft-store`
   (and `windows-portable-zip` to test on a PC first).
7. Follow STORE_GUIDE.md to publish.

## Files you must edit
- `docs/privacy.html` – replace `REPLACE_ME` (name + email); publish with GitHub Pages (Settings → Pages → /docs).
- `store/*.md` – listing text to paste into the consoles.
- App name "Cutout Studio" – check it is free on both stores; if you change it, search the repo for it.

## Updating the app later
Change the files, then run the android/windows workflows again. The build number increases
automatically (required by Google Play). For a bigger "Best" model, set `MODELS: "isnet_fp16 isnet"`
in `tool/prepare_web.sh` (adds ~170 MB).
