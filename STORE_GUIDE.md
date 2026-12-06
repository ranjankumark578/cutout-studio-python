# Publishing guide – Google Play + Microsoft Store

> Store rules and fees change. Treat the numbers below as "what I knew at time of writing" and
> confirm them in each console. Review is decided by Google/Microsoft; no guide can guarantee approval.

## A. Before you submit (both stores)
- [ ] smoke-test workflow is green (engine works offline, nothing tries to reach the internet).
- [ ] You installed the APK on a real phone and the .zip on a real PC and tested: pick photo → remove → save PNG → open PNG.
- [ ] Privacy policy is live (GitHub Pages) and contains your real name/email. No `REPLACE_ME` left.
- [ ] The app name is free on both stores.
- [ ] You took real screenshots from the running app.

## B. Google Play
1. Create a Play Console developer account (one-time fee; identity verification required).
2. **Create app** → name, default language, App (not game), Free.
3. **Closed testing first.** New *personal* accounts are generally required to run a closed test with a
   minimum number of testers (was 12 testers for 14 days) before Production is unlocked. Check the
   current requirement under Dashboard → "Test and release".
4. Upload `android-aab-for-play-store` (the .aab). Accept **Play App Signing** (Google keeps the final key;
   your keystore is the *upload key* – back it up).
5. Store listing: paste from `store/play-listing.md`; upload icon, feature graphic, screenshots.
6. App content: Privacy policy URL, Ads = No, Data safety = `store/data-safety.md`, Content rating questionnaire,
   Target audience, News app = No, Government app = No.
7. Make sure the build targets the API level Google currently requires (the latest stable Flutter does this;
   if the console complains, update Flutter by re-running the workflow later).
8. Submit for review. Typical first review: days. Fix anything they flag, bump nothing manually (build number auto-increments).

## C. Microsoft Store
1. Create a Partner Center developer account (individual or company; check the current registration fee).
2. **Apps and games → New product → MSIX or PWA app** → reserve the name.
3. **Product management → Product identity**: copy `Package/Identity/Name`, `Package/Identity/Publisher`
   and `PublisherDisplayName` into the GitHub Variables `MS_IDENTITY_NAME`, `MS_PUBLISHER`, `MS_PUBLISHER_DISPLAY_NAME`.
   These must match exactly or the upload is rejected.
4. Run the **windows** workflow → download `windows-msix-for-microsoft-store` (.msix). It is unsigned on purpose;
   the Store signs it for you.
5. Start a submission: Pricing (Free) → Properties (category, privacy policy URL) → Age ratings (IARC questionnaire)
   → Packages (upload the .msix) → Store listings (`store/microsoft-listing.md`, screenshots) → Submit.
6. Store version numbers must end in `.0` – the workflow already does this (`1.0.<run>.0`).
7. If Windows shows a blank window: the PC lacks the Edge WebView2 Runtime (installed by default on current Windows 10/11).

## D. Common rejection reasons and how this project avoids them
| Risk | What we did |
|---|---|
| "Just a website wrapper" | App is self-contained: local engine + model, saves files through native dialogs |
| Broken without internet | Offline model bundled; smoke test blocks the network |
| Over-broad permissions | Only INTERNET (for the built-in 127.0.0.1 server); cleartext allowed **only** for 127.0.0.1 |
| Privacy mismatch | No data collected; policy + Data safety say exactly that |
| `com.example` package name | Workflow refuses to build without your own `APP_ORG` |
| Unsigned / wrong key | Real keystore via secrets; TEST keystore builds are clearly labelled |
| Crashes on huge photos | Android pixel cap (24 MP working size); full-size export is still attempted |

## E. Known limits (be honest in testing)
- Very large photos (≥ ~50 MP) may be slow or fall back to a reduced-size PNG on low-RAM phones.
- First launch of the engine can take several seconds while the model loads.
- I could not build or run Flutter here, so expect to fix one or two small issues on the first CI run –
  send me the failing log and I will patch the project.
