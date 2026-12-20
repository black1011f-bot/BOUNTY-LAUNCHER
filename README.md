# BOUNTY LAUNCHER

Two separate native launchers with a shared monochrome BOUNTY identity:

- **Windows:** Minecraft Java Edition launcher (WPF / .NET 8 / CmlLib.Core).
- **Android:** launcher companion for an already-installed Minecraft Bedrock app (Kotlin / Jetpack Compose).

## Direct downloads

- [Windows x64 — BOUNTY-LAUNCHER-Windows.exe](https://github.com/black1011f-bot/BOUNTY-LAUNCHER/releases/download/windows-latest/BOUNTY-LAUNCHER-Windows.exe)
- [Android — BOUNTY-LAUNCHER-BEDROCK.apk](https://github.com/black1011f-bot/BOUNTY-LAUNCHER/releases/download/windows-latest/BOUNTY-LAUNCHER-BEDROCK.apk)

The GitHub Actions artifact downloads are ZIP containers. Use the direct Release links above to get the actual EXE or APK without extracting an artifact archive.

## Windows launcher

- Loads available Minecraft versions and selects the newest release by release time.
- Allows a local offline nickname (3–16 Latin letters, digits, or underscore).
- Downloads missing files for the selected Java Edition version and launches it.
- Lets the user select the memory allocation.
- Published as a self-contained, single-file Windows x64 EXE; the .NET runtime is included.

The first game launch still needs internet access to download Minecraft libraries, assets, and the Java runtime. The EXE contains the launcher, not the Minecraft game files.

## Android launcher

- Detects the installed Minecraft Bedrock package `com.mojang.minecraftpe`.
- Displays the installed game version and launches the installed app.
- Uses the BOUNTY cube icon as the app icon.
- Does not download, update, replace, downgrade, or modify Minecraft.
- The target version shown by the app is informational; the version already installed on the phone is the version that launches.

## Limitations

- An offline Java profile is not a Microsoft account. Servers that require Microsoft authentication will reject it.
- Mod loaders, mod management, Microsoft sign-in, in-game overlays, and friend-to-friend internet relay are not implemented.
- No launcher can guarantee zero lag; performance depends on the device, Java runtime, drivers, Minecraft version, and network.
- The Android APK is signed for direct testing/sideloading. It is not a Play Store production release.

## Build and verification

GitHub Actions builds both native apps on updates to their source folders and supports manual runs from the Actions tab. Each workflow checks that the output file exists; the Android workflow also checks the APK archive and signature before publishing it.

This is an unofficial third-party launcher and is not affiliated with Mojang or Microsoft.
