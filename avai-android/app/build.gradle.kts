plugins {
    // AGP 9 compiles Kotlin itself (built-in Kotlin); only the Compose
    // compiler, serialization and KSP (for Room) are applied on top.
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.compose)
    alias(libs.plugins.kotlin.serialization)
    alias(libs.plugins.ksp)
}

/**
 * Build-time endpoint settings: a Gradle property or an environment variable. Never a key.
 * Trimmed, and stripped of quotes, backslashes and control characters, so the value cannot
 * break out of the generated Java string literal.
 */
fun setting(name: String): String =
    (providers.gradleProperty(name).orNull ?: System.getenv(name) ?: "")
        .trim().filter { it != '"' && it != '\\' && !it.isISOControl() }

android {
    namespace = "dev.yazhi.avai.app"
    // Compose 1.13 (BOM 2026.12) requires API 37.1 to compile against.
    compileSdk {
        version = release(37) {
            minorApiLevel = 1
        }
    }

    defaultConfig {
        // Sits beside the Capacitor shell (dev.yazhi.avai) until one replaces the other.
        applicationId = "dev.yazhi.avai.app"
        minSdk = 26
        targetSdk = 37
        versionCode = (System.getenv("AVAI_VERSION_CODE") ?: "1").toInt()
        versionName = System.getenv("AVAI_VERSION_NAME") ?: "0.1.0"

        buildConfigField("String", "AVAI_MODEL_URL", "\"${setting("AVAI_MODEL_URL")}\"")
        buildConfigField("String", "AVAI_MODEL_PRIMARY", "\"${setting("AVAI_MODEL_PRIMARY").ifEmpty { "avai" }}\"")
        buildConfigField("String", "AVAI_MODEL_FALLBACK", "\"${setting("AVAI_MODEL_FALLBACK")}\"")
        // Where flagged model output is reported (Play AI-Generated Content policy). Empty: reports wait on the phone.
        buildConfigField("String", "AVAI_REPORT_URL", "\"${setting("AVAI_REPORT_URL")}\"")
    }

    buildFeatures {
        compose = true
        buildConfig = true
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    buildTypes {
        release {
            isMinifyEnabled = false
        }
    }

    packaging {
        resources.excludes += "/META-INF/{AL2.0,LGPL2.1}"
    }
}

// assets/corpus.json, packed from ../data/texts by the root packCorpus task
// (wired to preBuild below). AGP 9 takes extra source dirs only through the
// Variant API; the directory is created here so AGP can register it.
val corpusAssets = rootProject.layout.buildDirectory.dir("generated/corpus/assets").get().asFile.apply { mkdirs() }
androidComponents {
    onVariants { variant ->
        variant.sources.assets?.addStaticSourceDirectory(corpusAssets.path)
    }
}

ksp {
    arg("room.schemaLocation", "$projectDir/schemas")
}

tasks.named("preBuild") { dependsOn(rootProject.tasks.named("packCorpus")) }

dependencies {
    implementation(project(":core"))

    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.activity.compose)
    implementation(libs.androidx.lifecycle.viewmodel.compose)
    implementation(libs.androidx.lifecycle.runtime.compose)
    implementation(libs.kotlinx.coroutines.android)

    implementation(platform(libs.compose.bom))
    implementation(libs.compose.ui)
    implementation(libs.compose.ui.text)
    implementation(libs.compose.ui.tooling.preview)
    implementation(libs.compose.material3)
    implementation(libs.compose.material3.adaptive.navigation.suite)
    implementation(libs.compose.material.icons.core)
    debugImplementation(libs.compose.ui.tooling)

    implementation(libs.room.runtime)
    implementation(libs.room.ktx)
    ksp(libs.room.compiler)

    testImplementation(libs.junit)
}
