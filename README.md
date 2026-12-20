# BOUNTY LAUNCHER

Two native launchers with a shared monochrome BOUNTY identity:

- **Windows:** Minecraft Java Edition launcher (WPF / .NET 8 / CmlLib.Core).
- **Android:** launcher companion for an already-installed Minecraft Bedrock app (Kotlin / Jetpack Compose).
- **Bedrock add-on:** optional player radar pack for worlds and servers where behavior packs are allowed.

## Direct downloads

- [Windows x64 — BOUNTY-LAUNCHER-Windows.exe](https://github.com/black1011f-bot/BOUNTY-LAUNCHER/releases/download/windows-latest/BOUNTY-LAUNCHER-Windows.exe)
- [Android — BOUNTY-LAUNCHER-BEDROCK.apk](https://github.com/black1011f-bot/BOUNTY-LAUNCHER/releases/download/windows-latest/BOUNTY-LAUNCHER-BEDROCK.apk)
- [Bedrock player radar — BOUNTY-PLAYER-RADAR.mcpack](https://github.com/black1011f-bot/BOUNTY-LAUNCHER/releases/download/windows-latest/BOUNTY-PLAYER-RADAR.mcpack)

GitHub Actions also provides separate workflow artifacts. The direct Release links above download the actual files.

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
- Shows the BOUNTY app icon inside the launcher as well as in Android's app launcher.
- Provides a direct download button for the BOUNTY PLAYER RADAR behavior pack.
- Does not download, update, replace, downgrade, or modify Minecraft itself.

The target version shown by the app is informational; the version already installed on the phone is the version that launches.

## BOUNTY PLAYER RADAR

The optional Bedrock behavior pack uses the official `@minecraft/server` API (`PlayerWaypoint` and `LocatorBar`) to show markers for other players on the in-game locator bar. It tracks players in the same dimension and respects hidden/spectator states.

This is a radar marker, not a wallhack that draws player models through blocks. The add-on must be imported and activated in the world's Behavior Packs settings. On a multiplayer server, the server owner must install and enable it. It cannot be activated on public servers that do not allow behavior packs.

See [BedrockRadar/README.md](BedrockRadar/README.md) for installation steps.

## Limitations

- An offline Java profile is not a Microsoft account. Servers that require Microsoft authentication will reject it.
- Mod loaders, mod management, Microsoft sign-in, in-game overlays, and friend-to-friend internet relay are not implemented.
- No launcher can guarantee zero lag; performance depends on the device, Java runtime, drivers, Minecraft version, and network.
- The Android APK is signed for direct testing/sideloading. It is not a Play Store production release.

## Build and verification

GitHub Actions builds both native apps on updates to their source folders and supports manual runs from the Actions tab. The Bedrock radar workflow validates and packages the behavior pack as an importable `.mcpack` file.

This is an unofficial third-party launcher and is not affiliated with Mojang or Microsoft.
