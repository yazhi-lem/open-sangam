// அவை — native Android app (Jetpack Compose). See README.md.
//
// `:core` is plain Kotlin/JVM: corpus, personas, yaappu analysis, prompts and the
// model interface. It builds and tests anywhere a JDK runs. `:app` is the
// Android module and needs the Android SDK; pass -PcoreOnly to leave it out
// (for a machine without the SDK).
pluginManagement {
    repositories {
        google {
            // Only Google's Android artifacts come from here; everything else
            // (Kotlin, KSP, kotlinx) resolves from Maven Central.
            content {
                includeGroupByRegex("com\\.android.*")
                includeGroupByRegex("androidx\\..*")
                includeGroupByRegex("com\\.google\\.android.*")
                includeGroupByRegex("com\\.google\\.testing.*")
            }
        }
        mavenCentral()
        gradlePluginPortal()
    }
}

dependencyResolutionManagement {
    repositoriesMode.set(RepositoriesMode.FAIL_ON_PROJECT_REPOS)
    repositories {
        google {
            // Only Google's Android artifacts come from here; everything else
            // (Kotlin, KSP, kotlinx) resolves from Maven Central.
            content {
                includeGroupByRegex("com\\.android.*")
                includeGroupByRegex("androidx\\..*")
                includeGroupByRegex("com\\.google\\.android.*")
                includeGroupByRegex("com\\.google\\.testing.*")
            }
        }
        mavenCentral()
    }
}

rootProject.name = "avai-android"

include(":core")
if (!providers.gradleProperty("coreOnly").isPresent) {
    include(":app")
}
