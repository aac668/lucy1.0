plugins { id("com.android.application"); id("org.jetbrains.kotlin.android") }
android { namespace = "com.lucyniubi.agent"; compileSdk = 35
    defaultConfig { applicationId = "com.lucyniubi.agent"; minSdk = 26; targetSdk = 35; versionCode = 1; versionName = "1.0.1" }
}
dependencies {
    implementation("androidx.core:core-ktx:1.15.0")
    implementation("androidx.appcompat:appcompat:1.7.0")
    implementation("androidx.work:work-runtime-ktx:2.10.0")
    implementation("com.squareup.okhttp3:okhttp:4.12.0")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.9.0")
}
