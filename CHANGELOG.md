# Changelog

All notable changes to Option Desk. Versions follow semantic versioning (`version.properties`).

## [1.0.1] - 2026-12-03

- Token check accepts Upstox Analytics tokens (market data); pasted tokens are cleaned; Upstox error codes shown

## [1.0.0] - 2026-12-03

- First release.
- Login with default user Master / Master@54, "remember username and password", Google registration / sign-in.
- Scanner: 15 mins / 30 mins / 1 hr / 1 day check-boxes, runs stock60.py v6.0 on the phone (Chaquopy, Python 3.11, pandas 2.1.3) with the Upstox token from Settings.
- Results: today's scans by default, date navigation for history, scan type per result, status colours as in stock60's report, report.txt viewer and share, live option-LTP tracking with sticky T1 / T2 / SL hits.
- Settings: Upstox token test / validate & save (encrypted), folder path check, scanner options, tracking, security and About (versions).
- Users: list, add, change password, admin / user role, unlock, delete (default user protected), security log.
- Security: internet permission only (SMS / location / contacts / camera stripped), Keystore AES-GCM, PBKDF2 passwords, lockout, auto-lock, FLAG_SECURE, HTTPS-only, no backups.
