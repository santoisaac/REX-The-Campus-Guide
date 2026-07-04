Generating a signing keystore for Android

Use the Java `keytool` (part of JDK) to create a release keystore:

```bash
# run in project root or mobile_flutter
keytool -genkey -v -keystore rex_release.jks -keyalg RSA -keysize 2048 -validity 10000 -alias rex_key
```

This produces `rex_release.jks`. Keep it secure.

Configure Android app to use the keystore:

1. Create `android/key.properties` (do NOT commit) with:

```
storePassword=YOUR_STORE_PASSWORD
keyPassword=YOUR_KEY_PASSWORD
keyAlias=rex_key
storeFile=../rex_release.jks
```

2. In `android/app/build.gradle` ensure the signing config reads `key.properties` (typical Flutter project already contains this block). If missing, add:

```groovy
def keystorePropertiesFile = rootProject.file('key.properties')
def keystoreProperties = new Properties()
keystoreProperties.load(new FileInputStream(keystorePropertiesFile))

android {
  signingConfigs {
    release {
      keyAlias keystoreProperties['keyAlias']
      keyPassword keystoreProperties['keyPassword']
      storeFile file(keystoreProperties['storeFile'])
      storePassword keystoreProperties['storePassword']
    }
  }
  buildTypes {
    release {
      signingConfig signingConfigs.release
    }
  }
}
```

3. Build the release APK locally:

```bash
cd mobile_flutter
flutter pub get
flutter build apk --release
```

The produced APK will be in `build/app/outputs/flutter-apk/app-release.apk`.

For CI builds, store `rex_release.jks` and passwords as secrets and configure the CI to place the keystore before the Gradle build.
