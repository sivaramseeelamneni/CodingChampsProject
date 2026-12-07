# Medicine Reminder

A Python/Flet Android-first medicine reminder app. The UI, account logic, localization and SQLite data layer are Python. The official `flet-notifications` package supplies native local notification scheduling and notification actions.

## Included

- Login, multiple local profiles, guest mode, account/profile controls.
- Salted PBKDF2 password hashes; passwords are never stored as plain text. The remembered sign-in stores only a local profile ID.
- Dashboard counters and today’s reminders with Taken, Snooze, Edit and Delete actions.
- Once, daily, weekly and custom weekday schedules.
- English, Hindi and Telugu interface and notification copy.
- Private app-folder SQLite database for installed Android; the browser preview uses an in-memory database because it has no Android app-private folder.
- Local notifications with TAKEN and SNOOZE 5 MIN actions. Android's `flet-notifications` integration adds reboot restoration support. Delivery is still subject to notification permission, Android battery policy, channel settings and user device settings.

## Important Android feature boundary

The Python/Flet notification integration handles scheduled notifications and action buttons. It does **not** expose Android's system Text-to-Speech engine to Python. The voice setting is intentionally unavailable and the Test voice action reports this instead of pretending to speak. A genuine TTS feature requires an Android native bridge/plugin that calls `android.speech.tts.TextToSpeech` and sends a method/event across the Flet platform channel. That native Android code is not included in this Python-only project. Notification actions selected while the app is closed are queued by the extension and delivered to Python when the app initializes; Python does not execute inside Android's background notification receiver.

The extension's default scheduling mode does not request exact-alarm privileges. Android may defer alerts. Exact-to-the-minute delivery requires an explicit exact-alarm permission flow and can still be restricted by Android versions and device policies; do not assume reminders replace medical advice or alarm-clock reliability.

## Run in Flet Studio

Open the project in Flet Studio and use Preview. The app's Android-only notification scheduling is skipped in the browser preview; the test notification can use browser notification permission. Web preview data is in-memory and is not the app's durable SQLite store.

## Run locally

Use Python 3.12+ and Flet. Download the project, then in the project folder install the packages from `requirements.txt` and run:

```bash
pip install -r requirements.txt
flet run
```

The entry point is `src/main.py`; the app's configured source folder is `src/`.

## Build an Android APK

Install/configure Flet's Android build prerequisites (Flet can install Flutter/JDK/Android SDK on first build), then from the project root run:

```bash
flet build apk
```

The APK output is under `build/apk/`. For an installable signed APK through Flet Studio, use **Manage → Publish → Android → Android app (APK) → Create APK**. This project has not itself produced or attached an APK. Keep a backup of the signing key used for future updates.

The build uses the Android notification permission flow provided by `flet-notifications`; Android 13+ asks for notification permission at runtime. The extension handles reboot restoration with its Android boot receiver. Exact alarms may need separate user authorization if an exact scheduling mode is later enabled.
