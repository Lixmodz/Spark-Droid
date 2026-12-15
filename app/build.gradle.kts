plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}
android {
    namespace = "com.lixmodz.sparkdroid"
    compileSdk = 35
    defaultConfig {
        applicationId = "com.lixmodz.sparkdroid"
        minSdk = 26
        targetSdk = 35
        versionCode = 1
        versionName = "0.1.0-foundation"
    }
    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions { jvmTarget = "17" }

    // Native DroidPlay libraries are supplied by the per-game Linux/NDK build.
    // Expected: app/src/main/jniLibs/arm64-v8a/libnxloader.so,
    // libdmhost_010035F022078000.so and optional Vulkan driver helper libraries.
    sourceSets {
        getByName("main") {
            jniLibs.srcDir("src/main/jniLibs")
        }
    }
}
