# Option Desk - security controls

| Area | Control |
|---|---|
| Permissions | `INTERNET` and `ACCESS_NETWORK_STATE` only. SMS, MMS, location (fine/coarse/background), contacts, accounts, camera, microphone, phone state, call log and external storage are **removed** with `tools:node="remove"`, so no library can add them back. |
| Data at rest | Users, settings, the Upstox token, remembered credentials and the audit log are encrypted with **AES-256-GCM**. The key is generated in the **Android Keystore** (hardware-backed where the phone supports it) and never leaves it. The preference key name is bound to each value as GCM associated data. |
| Passwords | **PBKDF2-HMAC-SHA256**, 120,000 iterations, 16-byte random salt, constant-time compare. Policy: 8-64 characters with upper case, lower case, a digit and a symbol, and the password must not contain the username. |
| Default user | `Master` is created on first start as an administrator. It cannot be deleted or demoted, but its password can be changed, and the app warns while the default password is still in use. |
| Login | 5 failed attempts lock the account for 30 s, and each further failure doubles the lock (max 30 min). Unknown usernames take the same time to check, so they can't be detected by timing. Admins can unlock accounts. |
| Session | Auto-lock after N idle minutes (default 15; also checked when the app returns from the background). The menu has a manual **Lock**. |
| Roles | Only admins can manage users, edit settings or see/replace the token. Standard users can scan, view results and change their own password. |
| Screen | `FLAG_SECURE` (on by default) blocks screenshots and screen recording and hides the app in recent apps. |
| Network | HTTPS only (`cleartextTrafficPermitted=false`). Only system CAs are trusted, so user-installed proxy certificates cannot intercept the token. |
| Token handling | The token is never logged: it's redacted in stock60's log (stock60's own filter plus the bridge's), in error messages and in the command line shown on screen. stock60 extra arguments cannot override `--token`, `--out` or `--cache`. |
| Backup | `allowBackup=false` and data-extraction rules exclude everything, so nothing goes to cloud backup or device-to-device transfer. |
| Files | The report viewer only opens files inside the Option Desk folder. |
| Build | Release builds are minified with R8, verbose `Log` calls are stripped, the signing key is kept out of git (`keystore.properties`, `*.jks` are git-ignored) and the CI workflow uses repository secrets. |
| Audit | Logins, failed logins, lockouts, auto-locks, user changes, password changes and token changes are kept in an encrypted log (last 300 events), shown to admins. |

Known limits: the Google sign-in result is trusted locally (there is no server to verify the ID token). Remembered passwords are protected by the Keystore key, not by a biometric prompt, and anyone who can unlock the phone and open the app gets the pre-filled fields. Turn *Remember* off on shared phones.
