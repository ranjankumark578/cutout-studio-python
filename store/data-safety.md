# Google Play "Data safety" answers

| Question | Answer |
|---|---|
| Does your app collect or share any of the required user data types? | **No** |
| Is all of the user data collected by your app encrypted in transit? | Not applicable (no data collected) |
| Do you provide a way for users to request that their data is deleted? | Not applicable (no data collected) |
| Data types (location, personal info, photos, etc.) | None collected or shared |

Why this is accurate: photos are chosen with the system picker, processed locally by the bundled model, and saved where the user chooses. There are no analytics, ads, accounts or network calls in the finished offline build (the CI smoke test blocks all internet and checks this).

**Permissions declared:** only INTERNET (needed so the app can talk to its own built-in local page server at 127.0.0.1). No storage, camera, location or media permissions.
