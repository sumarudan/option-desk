# Option Desk (Android)

Option Desk runs your **stock60.py** scanner (SMART STOCKALPHA+ v6.0) inside an Android phone. It shows the picks with live price tracking, keeps a dated history and ships with local user management.

![logo](branding/logo.png)

## What the app does

| Screen | What it does |
|---|---|
| **Login** | Username and password. The default user is **Master** with the password **Master@54**. *Remember username and password* stores both encrypted on the phone. **Register / sign in with Google** creates a local user from your Google account, or logs you in if that account is already linked. |
| **Scanner** | Four check-boxes: **15 mins, 30 mins, 1 hr, 1 day**. **Submit** runs `stock60.py` once for each ticked timeframe, using the Upstox token from Settings. A live log is shown while it runs, and the screen stays on until the scan finishes. |
| **Results** | Shows **today only** by default. Use ◀ ▶, the date picker or *Today* to browse history. Each scan is labelled with its type (15 mins / 30 mins / 1 hr / 1 day) and shows the verdict, NIFTY regime and funnel, plus a **report.txt** button with the full report (you can share it). Each pick shows the stock, BUY CALL / BUY PUT, status (TRIGGERED / READY / WAIT / REJECTED, coloured as in stock60's report), the chosen option, and underlying and option entry, stop, T1, T2 and R:R. **Live tracking** of the option LTP turns green when it is above entry or a target is hit, and red when it is below entry or the stop is hit. T1/T2/SL hits are remembered for the day. Tap a card for full details. |
| **Settings** | Upstox token: **Test**, **Validate & save** (stored encrypted) and **Delete**. Folder path with **Check** and **Default**. Scanner options (threads, top N, max stocks, symbol list, capital, extra stock60 arguments), live-tracking interval and security options. **About** shows the app version, git commit and the stock60 / Python versions. |
| **Users** | Admins see all users. They can add a user, change any password, make a user admin or standard, unlock or delete. The default user **Master** is protected: it can't be deleted or demoted, but its password can be changed. A security log is also shown. Standard users only see their own account. |

## How the scanner runs on the phone

`stock60.py` is included **unchanged** in `app/src/main/python/`. [Chaquopy](https://chaquo.com/chaquopy/) embeds Python 3.11 with numpy, pandas 2.1.3 and requests. `optiondesk_bridge.py`:

* calls `stock60.main([...timeframe, --token, --out, --cache, ...])` in-process,
* gives each timeframe its own output folder, because stock60 names run folders by the minute and two timeframes started in the same minute would otherwise overwrite each other,
* downloads the NSE-only Upstox instrument master and keeps only the NSE_FO rows. That is all `universe_from_upstox()` uses, so the result is the same with far less memory,
* streams stock60's log to the app with the token redacted, and returns the ranked picks plus the path to `report.txt`.

`tools/test_bridge.py` runs the full stock60 pipeline offline against a simulated Upstox, using the same Python and pandas versions as the app:

```bash
python3.11 -m pip install "pandas==2.1.3" "numpy<2" requests
python3.11 -I tools/test_bridge.py
```

**To update the scanner**, replace `app/src/main/python/stock60.py`, run the test above, bump the version and rebuild.

## Folder layout on the phone

The default folder is `Android/data/com.optiondesk.app/files/OptionDesk/`, which you can see in the Files app:

```
history/2026-12-03/101502_1hour.json   saved scan (what the Results screen shows)
history/2026-12-03/tracking.json       live prices + T1/T2/SL hits of that day
runs/1hour/20261203_1015/              stock60 output: report.txt, report.html, report.json, CSVs
engine/cache/                          stock60 cache (instrument master, candles, IV history, chain snapshots)
engine/settings.json | ban_list.txt | events.csv   optional stock60 files, read as usual
```

## Build

**Requirements:** Android Studio (Ladybug or newer) or JDK 17, the Android SDK (API 35), and **Python 3.11 on the build machine** (Chaquopy uses it to pre-compile the Python files).

```bash
./gradlew assembleDebug            # app/build/outputs/apk/debug/app-debug.apk
./gradlew assembleRelease          # needs keystore.properties (see keystore.properties.example)
```

**GitHub:** copy `ci/android.yml` to `.github/workflows/android.yml` on GitHub (*Add file → Create new file*) and it builds the APK on every push. It runs the bridge test first and uploads the APK as an artifact. Pushing a tag `v*` also builds a release APK and publishes a GitHub Release. Optional repository secrets are `GOOGLE_WEB_CLIENT_ID`, `KEYSTORE_B64`, `KEYSTORE_PASSWORD`, `KEY_ALIAS` and `KEY_PASSWORD`.

### Enabling "Register with Google"

1. In Google Cloud Console, create an OAuth client of type **Web application** and copy its client ID.
2. In the same project, create an OAuth client of type **Android** for package `com.optiondesk.app` (and `com.optiondesk.app.debug` for debug builds) with your signing certificate's SHA-1 (`./gradlew signingReport`).
3. Put the *web* client ID in `~/.gradle/gradle.properties`, which keeps it out of git: `optiondesk.googleWebClientId=xxxx.apps.googleusercontent.com`

Without it the Google button is disabled and everything else works.

## Version control

* `version.properties` is the single source of the version. The `versionCode` is `major*10000 + minor*100 + patch`. The git commit is built into the app and shown under Settings › About.
* `python3 tools/bump_version.py patch "what changed"` bumps the version, adds a CHANGELOG entry, commits and tags `vX.Y.Z`.
* User data has a schema version (`users_schema`) for future migrations.

## Security

See [SECURITY.md](SECURITY.md). In short: the app uses the Internet permission only. SMS, location, contacts, camera, microphone, phone and storage permissions are explicitly stripped from the manifest. Data is encrypted with AES-256-GCM using an Android Keystore key, and passwords are hashed with PBKDF2. The app has login lockout, inactivity auto-lock and screenshot blocking. It allows HTTPS only and trusts only system CAs, cloud backup is disabled, and release builds use R8.

*Research tool only - not investment advice.*
