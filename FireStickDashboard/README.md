# Fire Stick Dashboard

A standalone Android TV / Fire TV dashboard APK.

## Features

- Large local clock and date.
- Tomorrow's forecast from Open-Meteo (high/low, conditions, rain chance, sunrise, sunset).
- Upcoming Google Calendar agenda.
- TV-friendly landscape layout with remote focusable controls.
- Phone setup page opened by scanning a QR code shown in the app.
- Weather location can be changed from the phone setup page.

## Google Calendar connection

Google's OAuth device flow for TVs does not currently allow Google Calendar scopes. This app therefore uses Google's read-only **Secret address in iCal format**.

1. Open Google Calendar on a phone or computer.
2. Open Settings.
3. Under **Settings for my calendars**, select the calendar.
4. Open **Integrate calendar**.
5. Copy **Secret address in iCal format** (not the public address).
6. Launch Fire Stick Dashboard and scan the setup QR code with a phone on the same Wi-Fi.
7. Paste the URL into the setup form and save.

The secret iCal URL is a bearer-style private link. Keep it private. It is stored in the app's private preferences on the Fire Stick and is sent to the device over the local Wi-Fi setup page. Use a trusted home network. Reset the secret address in Google Calendar if it is exposed. The connection is read-only.

## Build

GitHub Actions workflow: `.github/workflows/dashboard.yml`

The workflow builds the APK and publishes it as `FireStickDashboard.apk` under release tag `firestick-dashboard-latest`.

## Install with ADB

PowerShell commands:

$adb = "C:\Users\$env:USERNAME\platform-tools\adb.exe"
$serial = "10.0.0.3:5555"
$apk = "$env:USERPROFILE\Downloads\FireStickDashboard.apk"
& $adb connect $serial
& $adb -s $serial install -r $apk

Package ID: `com.firestick.dashboard`

Weather data attribution: Open-Meteo (CC BY 4.0).
