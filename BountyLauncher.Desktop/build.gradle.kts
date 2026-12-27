import org.jetbrains.compose.desktop.application.dsl.TargetFormat
import org.jetbrains.kotlin.gradle.dsl.JvmTarget

plugins {
    kotlin("multiplatform") version "2.5.0"
    id("org.jetbrains.compose") version "1.13.0"
    id("org.jetbrains.kotlin.plugin.compose") version "2.5.0"
}

group = "com.bountygaming"
version = "1.0.56"

kotlin {
    jvm {
        compilerOptions {
            jvmTarget.set(JvmTarget.JVM_17)
        }
    }

    sourceSets {
        commonMain.dependencies {
            implementation(compose.runtime)
            implementation(compose.foundation)
            implementation(compose.animation)
            implementation(compose.ui)
            implementation(compose.material3)
            implementation(compose.components.resources)
            implementation("org.jetbrains.kotlinx:kotlinx-coroutines-core:1.10.2")
        }

        jvmMain.dependencies {
            implementation(compose.desktop.currentOs)
            implementation("org.openjfx:javafx-media:21.0.6")
            implementation("org.openjfx:javafx-swing:21.0.6")
            runtimeOnly("org.openjfx:javafx-base:21.0.6:win")
            runtimeOnly("org.openjfx:javafx-graphics:21.0.6:win")
            runtimeOnly("org.openjfx:javafx-media:21.0.6:win")
            runtimeOnly("org.openjfx:javafx-swing:21.0.6:win")
            implementation("com.google.code.gson:gson:2.14.0")
            implementation("com.squareup.okhttp3:okhttp:4.12.0")
            implementation("net.java.dev.jna:jna:5.18.0")
            implementation("net.java.dev.jna:jna-platform:5.18.0")
            implementation("com.github.kwhat:jnativehook:2.2.2")
        }

        commonTest.dependencies {
            implementation(kotlin("test"))
        }
    }
}

compose.desktop {
    application {
        mainClass = "com.bountygaming.bountylauncher.MainKt"

        nativeDistributions {
            targetFormats(TargetFormat.Msi, TargetFormat.Exe)
            packageName = "Bounty Launcher"
            packageVersion = "1.0.56"
            description = "Bounty Launcher for Minecraft Java Edition"
            vendor = "Bounty Gaming"

            windows {
                iconFile.set(project.file("../BountyLauncher/Resources/BOUNTY-LAUNCHER.ico"))
                menuGroup = "Bounty Launcher"
                upgradeUuid = "E2F31A3B-4A94-4C5F-9B5E-8D42A3A1D153"
                perUserInstall = true
                dirChooser = true
                shortcut = true
            }
        }
    }
}

/*
 * Keep the original BOUNTY assets as the single source of truth.
 * Only the files used by the desktop shell are copied into the packaged runtime.
 */
tasks.withType<ProcessResources>().configureEach {
    from(rootProject.file("../BL-CLIENT-ANDROID/assets")) {
        include(
            "bl_home_background.webp",
            "bl_client_icon.webp",
            "bl_bmenu_logo.webp",
            "bl_manrope.ttf",
            "bl_onest.ttf.b64",
            "bl_ru_ui.tsv",
            "bounty-launcher-background-muted.mp4"
        )
    }
}

val generatedDesktopResources = layout.buildDirectory.dir("generated/desktop-resources")
val copyBountyDesktopAssets by tasks.registering(Copy::class) {
    from(rootProject.file("../BL-CLIENT-ANDROID/assets")) {
        include(
            "bl_home_background.webp",
            "bl_client_icon.webp",
            "bl_bmenu_logo.webp",
            "bl_manrope.ttf",
            "bl_onest.ttf.b64",
            "bl_ru_ui.tsv",
            "bounty-launcher-background-muted.mp4"
        )
    }
    into(generatedDesktopResources)
}

kotlin.sourceSets.named("jvmMain") {
    resources.srcDir(generatedDesktopResources)
}

tasks.configureEach {
    if (name.contains("ProcessResources", ignoreCase = true) &&
        name.contains("jvm", ignoreCase = true)
    ) {
        dependsOn(copyBountyDesktopAssets)
    }
}
