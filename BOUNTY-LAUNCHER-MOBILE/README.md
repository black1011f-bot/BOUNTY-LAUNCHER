# BOUNTY LAUNCHER MOBILE

## Version 2.3

- Scans visible launcher apps and lists matching Minecraft, MCPE, and Bedrock installations.
- Lets the user select and launch a detected build.
- Opens a user-selected APK in Android's system package installer; Android handles confirmation and source permissions.
- Existing add-on and skin import features remain available.
- Does not download game APKs, bypass licensing, modify game packages, or downgrade installed versions.

## Detection and installation limits

Android package-visibility rules restrict which installed applications another app can inspect. This build queries launcher activities and filters app labels and package IDs for Minecraft, MCPE, or Bedrock. Hidden, non-launchable, or unusually named third-party packages may not appear. The APK picker hands the file to Android's package installer and never silently installs it.

## Build

Open this folder in Android Studio with JDK 17 and Android SDK 35, then build the app debug APK. GitHub Actions also builds and verifies the APK on pushes and manual runs.

Target: Android 6.0+ (API 23+). Target SDK: 35. App version: 2.3.
