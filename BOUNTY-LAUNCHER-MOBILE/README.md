# BOUNTY LAUNCHER MOBILE

Android companion launcher for an already-installed Minecraft Bedrock app.

## Current MVP
- Dark monochrome BOUNTY interface.
- Detects the installed Minecraft package `com.mojang.minecraftpe`.
- Displays the installed app version.
- Launches Minecraft using Android's package launch intent.
- Does not download, modify, replace, or downgrade Minecraft.

## Important version limitation
The launcher can detect the version installed on the phone, but it cannot force Minecraft to run version 1.26.51.1. The game must already be installed at that version. If Google Play or another installer updates the game, this launcher cannot roll it back.

## Build
Open this folder in Android Studio (JDK 17, Android SDK 35), then build the `app` release APK. GitHub Actions also builds a release APK on pushes and manual runs.

Target: Android 6.0+ (API 23+). Designed with a compact monochrome layout for phones.
