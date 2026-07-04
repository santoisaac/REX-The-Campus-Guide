# Rex Mobile (Expo)

This is a minimal Expo React Native app that calls the backend API to list colleges.

Install and run:

```bash
cd mobile
npm install
npx expo start
```

Notes for running on devices/emulators:
- Android emulator (Android Studio): use `API_BASE='http://10.0.2.2:8000'` (already set in `App.js`).
- iOS simulator: `http://localhost:8000` usually works.
- Physical device: replace `API_BASE` in `App.js` with your machine IP (e.g., `http://192.168.1.42:8000`).

If you want, I can add an `.env` mechanism or build an APK/IPA next.
