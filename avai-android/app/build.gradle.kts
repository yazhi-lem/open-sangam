plugins {
    // AGP 9 compiles Kotlin itself (built-in Kotlin); only the Compose
    // compiler, serialization and KSP (for Room) are applied on top.
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.compose)
    alias(libs.plugins.kotlin.serialization)
    alias(libs.plugins.ksp)
}

/** Build-time settings: a Gradle property or an environment variable. Never a key. */
fun setting(name: String): String =
    (providers.gradleProperty(name).orNull ?: System.getenv(name) ?: "").trim()

/**
 * A setting as the body of a generated Java string literal: quotes, backslashes and
 * control characters are dropped, so the value cannot break out of the literal.
 */
fun literal(name: String): String =
    setting(name).filter { it != '"' && it != '\\' && !it.isISOControl() }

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

        buildConfigField("String", "AVAI_MODEL_URL", "\"${literal("AVAI_MODEL_URL")}\"")
        buildConfigField("String", "AVAI_MODEL_PRIMARY", "\"${literal("AVAI_MODEL_PRIMARY").ifEmpty { "avai" }}\"")
        buildConfigField("String", "AVAI_MODEL_FALLBACK", "\"${literal("AVAI_MODEL_FALLBACK")}\"")
        // Where flagged model output is reported (Play AI-Generated Content policy). Empty: reports wait on the phone.
        literal("AVAI_REPORT_URL").takeIf { it.isNotEmpty() }?.let { u ->
            require(Regex("^https://[^/?#\\s]+(/\\S*)?$").matches(u)) {
                "AVAI_REPORT_URL must be an absolute https:// URL; leave it empty to keep reports on the phone"
            }
        }
        buildConfigField("String", "AVAI_REPORT_URL", "\"${literal("AVAI_REPORT_URL")}\"")

        // On-device model (llama.cpp). Phones are arm64; x86_64 is for the emulator.
        ndk { abiFilters += listOf("arm64-v8a", "x86_64") }
        externalNativeBuild {
            cmake {
                // -PllamaCppDir=/path/to/llama.cpp-1.2.0 builds from a local tree, with no download.
                setting("llamaCppDir").takeIf { it.isNotBlank() }?.let { arguments += "-DLLAMA_CPP_DIR=$it" }
            }
        }
    }

    externalNativeBuild {
        cmake { path = file("src/main/cpp/CMakeLists.txt") }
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
