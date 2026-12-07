# Rex Flutter Mobile App

Flutter app for REX Campus Guide:

- **List tab:** search colleges. Colleges with a campus map show a 🗺 button.
- **Map tab:** all colleges on a map.
- **Campus map:** the campus boundary, building outlines and color-coded places. You can search, filter by type, show your live location, and tap a place and choose **Walk** for Google Maps walking directions.

Maps use free OpenStreetMap tiles through [`flutter_map`](https://pub.dev/packages/flutter_map), so no Google API key or billing account is needed. Campus places can be edited from the web app, not from this app.

Requirements: Flutter SDK 3.19 or newer (https://flutter.dev/docs/get-started/install).

## Run

```bash
cd mobile_flutter
cp .env.example .env        # then set API_BASE
flutter create --platforms=android --org com.rex --project-name rex_campus_flutter .   # first time only, generates android/
flutter pub get
flutter run
```

After generating `android/`, add the permissions from `android/manifest_snippet.xml` to `android/app/src/main/AndroidManifest.xml`. They cover internet, location, and plain `http://` access to a local backend. The CI workflow does this automatically.

`API_BASE` in `.env`:

- Android emulator: `http://10.0.2.2:8000`
- iOS simulator: `http://localhost:8000`
- Physical device: your computer's LAN IP, e.g. `http://192.168.1.42:8000`. Start the backend with `--host 0.0.0.0`.

## APK build

```bash
cd mobile_flutter
flutter build apk --release
```

The workflow `.github/workflows/flutter_build_apk.yml` builds a release APK on every push to `main` that touches `mobile_flutter/`. The APK is attached to the workflow run as the `rex-apk` artifact. The workflow:

1. generates `android/` if it isn't committed
2. adds the manifest permissions
3. runs `flutter analyze`
4. builds the APK

Set the repository secret `API_BASE` to the URL of your deployed backend. Without it, the APK points at the Android emulator address.

## Release signing

See `keystore/README.md`. The helper scripts in `scripts/` help you put the keystore into GitHub secrets:

- `create_key_properties.sh` / `.ps1` creates `android/key.properties` from environment variables.
- `encode_keystore.sh` / `.ps1` converts `rex_release.jks` to base64 for the `REX_KEYSTORE_BASE64` secret.

The workflow writes the keystore and `key.properties` when those secrets are set. The generated `android/app/build.gradle` also has to read `key.properties` (see `keystore/README.md`). Until it does, release APKs are signed with the debug key.
