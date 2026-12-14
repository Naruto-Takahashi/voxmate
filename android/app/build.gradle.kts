plugins {
    id("com.android.application")
}

android {
    namespace = "app.voxmate.echo"
    compileSdk = 36

    defaultConfig {
        applicationId = "app.voxmate.echo"
        // Echo Show 5 (LineageOS 18, Android 11 / API 30).
        minSdk = 26
        targetSdk = 34
        versionCode = 1
        versionName = "0.1.0"
    }

    buildTypes {
        release {
            // Debug-signed so it installs over adb without a keystore; it is a private kiosk app.
            signingConfig = signingConfigs.getByName("debug")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
}
