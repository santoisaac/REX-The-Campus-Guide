# Rex Flutter Mobile App

Minimal Flutter app that fetches the backend API to display colleges.

Requirements: Flutter SDK installed (https://flutter.dev/docs/get-started/install)

Run on Android emulator:

```bash
cd mobile_flutter
flutter pub get
flutter run
```

Notes:
- Android emulator: `API_BASE` in `lib/main.dart` is set to `http://10.0.2.2:8000` (default for Android emulator).
- iOS simulator: change `API_BASE` to `http://localhost:8000`.
- Physical device: set `API_BASE` to your machine LAN IP (e.g. `http://192.168.x.x:8000`).

Google Maps integration
-----------------------

This scaffold includes `google_maps_flutter`. To enable maps you must add an API key provided by Google Cloud:

Android:
1. Open `android/app/src/main/AndroidManifest.xml` and add inside the `<application>` tag:

```xml
<meta-data android:name="com.google.android.geo.API_KEY" android:value="YOUR_GOOGLE_MAPS_API_KEY"/>
```

iOS:
1. Open `ios/Runner/AppDelegate.swift` or use Info.plist and follow the `google_maps_flutter` plugin docs to add the API key.

Environment variables
---------------------
You can set `API_BASE` in a `.env` file at `mobile_flutter/.env` with this content:

```
API_BASE=http://10.0.2.2:8000
```

APK build
---------
Build an APK (requires Android SDK & configured keystore for release):

```bash
cd mobile_flutter
flutter build apk --release
```

For testing in debug mode, run `flutter run` which will install the debug APK on the connected device/emulator.

If you want, I can add map integration (Google Maps), permissions, or build an APK for you.

Helper scripts
--------------
I added a few helper scripts under `mobile_flutter/scripts/`:

- `create_key_properties.sh` / `create_key_properties.ps1` - create `android/key.properties` from environment variables (useful in CI).
- `encode_keystore.sh` / `encode_keystore.ps1` - convert `rex_release.jks` to base64 so you can upload it as a GitHub secret (`REX_KEYSTORE_BASE64`).

Example: base64-encode the keystore on Windows PowerShell:

```powershell
Set-Location mobile_flutter
$b64 = .\scripts\encode_keystore.ps1 -Keystore rex_release.jks
Write-Output $b64 > rex_release.jks.base64
```

On Linux/macOS:

```bash
cd mobile_flutter
./scripts/encode_keystore.sh rex_release.jks > rex_release.jks.base64
```

The workflow `.github/workflows/flutter_build_apk.yml` reads `REX_KEYSTORE_BASE64` and writes the keystore at build time.

Android manifest snippet
-----------------------
See `mobile_flutter/android/manifest_snippet.xml` for the meta-data snippet and instructions to add the Maps API key resource.

