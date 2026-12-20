# BOUNTY LAUNCHER MOBILE

Android launcher companion for an already-installed Minecraft Bedrock app.

## Current MVP

- Dark monochrome BOUNTY interface and shared BOUNTY cube app icon.
- Detects the installed Minecraft package `com.mojang.minecraftpe`.
- Displays the installed app version and refreshes the state when returning to the launcher.
- Launches Minecraft using Android's package launch intent.
- Shows a clear message if Minecraft cannot be opened.
- Handles Android 15/16 edge-to-edge system insets.
- Does not download, modify, replace, or downgrade Minecraft.

## Version limitation

The launcher can detect the version installed on the phone, but it cannot force Minecraft to run version 1.26.51.1. The game must already be installed at that version. If Google Play or another installer updates the game, this launcher cannot roll it back.

## Build

Open this folder in Android Studio (JDK 17, Android SDK 35), then build the `app` debug APK. GitHub Actions also builds and verifies the signed APK on pushes and manual runs.

Target: Android 6.0+ (API 23+). Target SDK: 35. App version: 1.1.0.

The CI debug signing key is retained between builds so a newer APK can update an earlier APK built by this workflow. This test-signing arrangement is for sideloading and is not a Play Store production signing setup.
